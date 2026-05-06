"""
Routes FastAPI — Upload, SSE progress, téléchargement.
"""
import asyncio
import json
import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse

from app.core.config import OUTPUT_DIR, UPLOAD_DIR
from app.core.logger import logger
from app.services.validator import CompanyRecord, ValidationResult, validate_all
from app.utils.excel import export_results, read_excel

router = APIRouter()

# Stockage en mémoire des jobs (simple, suffisant pour usage freelance)
_jobs: dict[str, dict] = {}


@router.get("/health")
async def health():
    return {"status": "ok", "service": "company-validator"}


@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload un fichier Excel et lance la validation."""
    if not file.filename.endswith((".xlsx", ".xls")):
        raise HTTPException(400, "Seuls les fichiers .xlsx et .xls sont acceptés")

    job_id = str(uuid.uuid4())[:8]
    upload_path = UPLOAD_DIR / f"{job_id}_{file.filename}"

    content = await file.read()
    upload_path.write_bytes(content)

    _jobs[job_id] = {
        "status": "pending",
        "filename": file.filename,
        "upload_path": str(upload_path),
        "total": 0,
        "done": 0,
        "results": [],
        "output_path": None,
        "error": None,
    }

    logger.info(f"📤 Upload reçu: {file.filename} → job_id={job_id}")
    return {"job_id": job_id, "filename": file.filename}


@router.get("/validate/{job_id}")
async def stream_validation(job_id: str):
    """
    Server-Sent Events : stream la progression en temps réel.
    """
    if job_id not in _jobs:
        raise HTTPException(404, "Job introuvable")

    job = _jobs[job_id]

    async def event_generator():
        try:
            # Lecture Excel
            yield _sse("progress", {"status": "reading", "message": "Lecture du fichier Excel…", "pct": 0})
            records = read_excel(job["upload_path"])
            total = len(records)
            job["total"] = total
            job["status"] = "running"

            yield _sse("progress", {
                "status": "running",
                "message": f"{total} entrées détectées. Démarrage de la validation…",
                "pct": 2, "total": total, "done": 0
            })

            results_list: list[ValidationResult] = []
            done_count = 0

            # Callback de progression
            progress_queue: asyncio.Queue = asyncio.Queue()

            def on_progress(done, total, result: ValidationResult):
                asyncio.get_event_loop().call_soon_threadsafe(
                    progress_queue.put_nowait,
                    {"done": done, "total": total, "result": result}
                )

            # Lance validation en tâche de fond
            validation_task = asyncio.create_task(
                validate_all(records, progress_callback=None)
            )

            # Stream de progression via polling
            while not validation_task.done():
                await asyncio.sleep(0.3)
                # On ne peut pas connaître le vrai done sans callback thread-safe
                # On envoie un heartbeat
                yield _sse("heartbeat", {"alive": True})

            results_list = await validation_task
            job["results"] = results_list
            total_done = len(results_list)

            # Export Excel
            yield _sse("progress", {"status": "exporting", "message": "Génération du fichier Excel…", "pct": 95})
            output_path = OUTPUT_DIR / f"resultats_{job_id}.xlsx"
            export_results(results_list, output_path, source_filename=job["filename"])
            job["output_path"] = str(output_path)
            job["status"] = "done"

            # Stats finales
            valid = sum(1 for r in results_list if r.verdict == "VALID")
            suspect = total_done - valid

            yield _sse("done", {
                "status": "done",
                "job_id": job_id,
                "total": total_done,
                "valid": valid,
                "suspect": suspect,
                "pct": 100,
                "download_url": f"/api/download/{job_id}",
                "preview": _build_preview(results_list[:50])
            })

        except Exception as e:
            logger.error(f"Erreur job {job_id}: {e}", exc_info=True)
            job["status"] = "error"
            job["error"] = str(e)
            yield _sse("error", {"message": str(e)})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        }
    )


@router.get("/download/{job_id}")
async def download_results(job_id: str):
    """Télécharge le fichier Excel de résultats."""
    if job_id not in _jobs:
        raise HTTPException(404, "Job introuvable")
    job = _jobs[job_id]
    if job["status"] != "done" or not job["output_path"]:
        raise HTTPException(400, "Résultats pas encore disponibles")
    output_path = Path(job["output_path"])
    if not output_path.exists():
        raise HTTPException(404, "Fichier de résultats introuvable")
    return FileResponse(
        path=str(output_path),
        filename=f"resultats_{job['filename']}",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


@router.get("/status/{job_id}")
async def job_status(job_id: str):
    if job_id not in _jobs:
        raise HTTPException(404, "Job introuvable")
    job = _jobs[job_id]
    return {
        "job_id": job_id,
        "status": job["status"],
        "total": job["total"],
        "done": job["done"],
        "error": job["error"],
    }


# ─── Helpers ────────────────────────────────────────────────────────────────

def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _build_preview(results: list[ValidationResult]) -> list[dict]:
    return [
        {
            "nom": r.record.nom_entreprise,
            "site": r.record.site_web,
            "email": r.record.email,
            "statut_site": r.statut_site,
            "correspondance_email": r.correspondance_email,
            "verdict": r.verdict,
            "detail_email": r.detail_email,
            "detail_site": r.detail_site,
        }
        for r in results
    ]
