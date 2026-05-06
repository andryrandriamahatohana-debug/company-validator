"""
Orchestrateur principal de validation.
Gère la concurrence, le suivi de progression et l'agrégation des résultats.
"""
import asyncio
from dataclasses import dataclass, field
from typing import AsyncGenerator, Callable

import aiohttp

from app.core.config import HTTP_CONCURRENT, HTTP_MAX_CONNECTIONS
from app.core.logger import logger
from app.services.email_checker import EmailCheckResult, check_email_domain
from app.services.site_checker import SiteCheckResult, check_site


@dataclass
class CompanyRecord:
    row_index: int
    nom_entreprise: str = ""
    siret: str = ""
    adresse: str = ""
    site_web: str = ""
    email: str = ""


@dataclass
class ValidationResult:
    record: CompanyRecord
    site_result: SiteCheckResult | None = None
    email_result: EmailCheckResult | None = None

    # Colonnes enrichies
    statut_site: str = ""
    correspondance_email: str = ""
    verdict: str = ""
    detail_site: str = ""
    detail_email: str = ""

    def compute_verdict(self) -> None:
        """Applique la logique métier et calcule le verdict final."""
        site_ok = self.site_result.is_accessible if self.site_result else False
        email_ok = self.email_result.is_matching if self.email_result else False

        self.statut_site = "✅ Accessible" if site_ok else "❌ Inaccessible"
        self.correspondance_email = "✅ Cohérent" if email_ok else "❌ Suspect"
        self.detail_site = self.site_result.error or (
            f"HTTP {self.site_result.status_code}" if self.site_result else "—"
        )
        self.detail_email = self.email_result.detail if self.email_result else "—"

        # CAS 1 — VALID : site OK + email OK
        # CAS 2 — SUSPECT : l'un des deux échoue
        self.verdict = "VALID" if (site_ok and email_ok) else "SUSPECT"


async def validate_record(
    session: aiohttp.ClientSession,
    record: CompanyRecord,
    semaphore: asyncio.Semaphore,
) -> ValidationResult:
    """Valide un enregistrement unique (site + email)."""
    result = ValidationResult(record=record)

    async with semaphore:
        # Vérification site
        site_res = await check_site(session, record.site_web)
        result.site_result = site_res

        # Vérification email
        email_res = check_email_domain(record.email, site_res.domain)
        result.email_result = email_res

        result.compute_verdict()

    logger.info(
        f"[{result.verdict}] {record.nom_entreprise or record.row_index} │ "
        f"site={result.statut_site} │ email={result.correspondance_email}"
    )
    return result


async def validate_all(
    records: list[CompanyRecord],
    progress_callback: Callable[[int, int, ValidationResult], None] | None = None,
) -> list[ValidationResult]:
    """
    Valide tous les enregistrements en parallèle avec gestion de concurrence.
    
    Args:
        records: Liste des enregistrements à valider
        progress_callback: Appelé après chaque validation (done, total, result)
    
    Returns:
        Liste des résultats triée par index de ligne
    """
    if not records:
        return []

    semaphore = asyncio.Semaphore(HTTP_CONCURRENT)
    connector = aiohttp.TCPConnector(
        limit=HTTP_MAX_CONNECTIONS,
        ssl=False,
        force_close=False,
        enable_cleanup_closed=True,
    )

    results: list[ValidationResult] = []
    done_count = 0
    total = len(records)

    logger.info(f"🚀 Démarrage validation de {total} enregistrements (concurrence: {HTTP_CONCURRENT})")

    async with aiohttp.ClientSession(
        connector=connector,
        headers={"User-Agent": "Mozilla/5.0 (CompanyValidator/1.0)"},
    ) as session:
        tasks = [
            validate_record(session, rec, semaphore)
            for rec in records
        ]

        for coro in asyncio.as_completed(tasks):
            res = await coro
            results.append(res)
            done_count += 1

            if progress_callback:
                progress_callback(done_count, total, res)

    results.sort(key=lambda r: r.record.row_index)
    valid_count = sum(1 for r in results if r.verdict == "VALID")
    suspect_count = total - valid_count
    logger.info(
        f"✅ Terminé │ VALID: {valid_count} │ SUSPECT: {suspect_count} │ Total: {total}"
    )
    return results
