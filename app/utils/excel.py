"""
Gestion des fichiers Excel : lecture intelligente et export enrichi.
"""
from pathlib import Path
from datetime import datetime
from typing import Any

import pandas as pd
import openpyxl
from openpyxl.styles import (
    PatternFill, Font, Alignment, Border, Side
)
from openpyxl.utils import get_column_letter

from app.core.config import EXPECTED_COLUMNS
from app.core.logger import logger
from app.services.validator import CompanyRecord, ValidationResult


# ─── Couleurs ───────────────────────────────────────────────────────────────
COLOR_VALID      = "D4EDDA"   # vert clair
COLOR_SUSPECT    = "F8D7DA"   # rouge clair
COLOR_HEADER     = "1A1A2E"   # bleu nuit
COLOR_SUBHEADER  = "16213E"
COLOR_ACCENT     = "E94560"   # accent rouge
COLOR_GOLD       = "C9A84C"
FONT_WHITE       = "FFFFFF"


# ─── Lecture ────────────────────────────────────────────────────────────────

def _find_column(df_columns: list[str], aliases: list[str]) -> str | None:
    """Trouve la colonne correspondant à un alias (insensible à la casse)."""
    cols_lower = {c.lower().strip().replace(" ", "_"): c for c in df_columns}
    for alias in aliases:
        if alias.lower() in cols_lower:
            return cols_lower[alias.lower()]
    return None


def read_excel(filepath: str | Path) -> list[CompanyRecord]:
    """
    Lit un fichier Excel et retourne une liste de CompanyRecord.
    Gestion intelligente des noms de colonnes.
    """
    filepath = Path(filepath)
    logger.info(f"📂 Lecture du fichier : {filepath.name}")

    df = pd.read_excel(filepath, dtype=str).fillna("")
    df.columns = [str(c).strip() for c in df.columns]

    logger.info(f"   → {len(df)} lignes, colonnes: {list(df.columns)}")

    # Mapping des colonnes
    col_map: dict[str, str | None] = {}
    for field_key, aliases in EXPECTED_COLUMNS.items():
        found = _find_column(list(df.columns), aliases)
        col_map[field_key] = found
        if found:
            logger.debug(f"   Colonne '{field_key}' → '{found}'")
        else:
            logger.warning(f"   ⚠️  Colonne '{field_key}' non trouvée")

    records: list[CompanyRecord] = []
    for idx, row in df.iterrows():
        def get(field: str) -> str:
            col = col_map.get(field)
            return str(row[col]).strip() if col and col in row else ""

        records.append(CompanyRecord(
            row_index=int(idx),  # type: ignore[arg-type]
            nom_entreprise=get("nom_entreprise"),
            siret=get("siret"),
            adresse=get("adresse"),
            site_web=get("site_web"),
            email=get("email"),
        ))

    logger.info(f"✅ {len(records)} enregistrements chargés")
    return records


# ─── Export ─────────────────────────────────────────────────────────────────

def _header_cell(ws, row, col, value, bg=COLOR_HEADER, font_color=FONT_WHITE,
                  bold=True, size=11):
    cell = ws.cell(row=row, column=col, value=value)
    cell.fill = PatternFill("solid", fgColor=bg)
    cell.font = Font(bold=bold, color=font_color, size=size, name="Calibri")
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    return cell


def _thin_border():
    s = Side(style="thin", color="CCCCCC")
    return Border(left=s, right=s, top=s, bottom=s)


def export_results(
    results: list[ValidationResult],
    output_path: str | Path,
    source_filename: str = "data",
) -> Path:
    """
    Génère un fichier Excel enrichi et formaté de niveau professionnel.
    """
    output_path = Path(output_path)
    wb = openpyxl.Workbook()

    # ── Feuille principale : Résultats ────────────────────────────────────
    ws = wb.active
    ws.title = "Résultats"

    # Titre principal
    ws.merge_cells("A1:J1")
    title_cell = ws["A1"]
    title_cell.value = f"🔍 Company Validator — Résultats d'analyse"
    title_cell.fill = PatternFill("solid", fgColor=COLOR_HEADER)
    title_cell.font = Font(bold=True, color=COLOR_GOLD, size=14, name="Calibri")
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 35

    # Sous-titre
    ws.merge_cells("A2:J2")
    sub = ws["A2"]
    sub.value = (
        f"Source : {source_filename}  │  "
        f"Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}  │  "
        f"{len(results)} entrées analysées"
    )
    sub.fill = PatternFill("solid", fgColor=COLOR_SUBHEADER)
    sub.font = Font(color="AAAAAA", size=9, name="Calibri")
    sub.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[2].height = 20

    # En-têtes
    headers = [
        "Nom Entreprise", "SIRET", "Adresse",
        "Site Web", "Email",
        "Statut Site", "Code HTTP",
        "Correspondance Email", "Détail Email",
        "⚑ VERDICT"
    ]
    HEADER_ROW = 3
    for col_idx, h in enumerate(headers, 1):
        _header_cell(ws, HEADER_ROW, col_idx, h, bg="0F3460", size=10)
    ws.row_dimensions[HEADER_ROW].height = 28

    # Données
    for row_num, res in enumerate(results, HEADER_ROW + 1):
        rec = res.record
        is_valid = res.verdict == "VALID"
        row_color = COLOR_VALID if is_valid else COLOR_SUSPECT

        row_data = [
            rec.nom_entreprise,
            rec.siret,
            rec.adresse,
            rec.site_web,
            rec.email,
            res.statut_site,
            res.site_result.status_code if res.site_result else "—",
            res.correspondance_email,
            res.detail_email,
            res.verdict,
        ]

        for col_idx, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_num, column=col_idx, value=value)
            cell.border = _thin_border()
            cell.alignment = Alignment(vertical="center", wrap_text=False)
            cell.font = Font(name="Calibri", size=9)

            # Coloriser la ligne selon verdict
            if col_idx >= 6:
                cell.fill = PatternFill("solid", fgColor=row_color)

        # Verdict en gras
        verdict_cell = ws.cell(row=row_num, column=10)
        verdict_cell.font = Font(
            bold=True, name="Calibri", size=10,
            color="1B5E20" if is_valid else "B71C1C"
        )
        verdict_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[row_num].height = 18

    # Largeurs des colonnes
    col_widths = [28, 16, 30, 35, 30, 16, 10, 16, 35, 12]
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # Freeze panes
    ws.freeze_panes = "A4"

    # Auto-filter
    ws.auto_filter.ref = f"A3:J{HEADER_ROW + len(results)}"

    # ── Feuille synthèse ─────────────────────────────────────────────────
    ws2 = wb.create_sheet("Synthèse")
    _write_summary_sheet(ws2, results)

    wb.save(output_path)
    logger.info(f"📊 Export sauvegardé : {output_path}")
    return output_path


def _write_summary_sheet(ws, results: list[ValidationResult]):
    """Feuille de synthèse avec statistiques."""
    total = len(results)
    valid = sum(1 for r in results if r.verdict == "VALID")
    suspect = total - valid
    accessible = sum(1 for r in results if r.site_result and r.site_result.is_accessible)
    email_ok = sum(1 for r in results if r.email_result and r.email_result.is_matching)

    ws.merge_cells("A1:D1")
    t = ws["A1"]
    t.value = "📊 Synthèse de l'analyse"
    t.fill = PatternFill("solid", fgColor=COLOR_HEADER)
    t.font = Font(bold=True, color=COLOR_GOLD, size=13, name="Calibri")
    t.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 32

    rows = [
        ("Metric", "Valeur", "Pourcentage", ""),
        ("Total entrées analysées", total, "100%", ""),
        ("✅ VALID", valid, f"{valid/total*100:.1f}%" if total else "0%", ""),
        ("⚠️ SUSPECT", suspect, f"{suspect/total*100:.1f}%" if total else "0%", ""),
        ("Sites accessibles", accessible, f"{accessible/total*100:.1f}%" if total else "0%", ""),
        ("Emails cohérents", email_ok, f"{email_ok/total*100:.1f}%" if total else "0%", ""),
    ]

    for r_idx, row_data in enumerate(rows, 2):
        is_header = r_idx == 2
        for c_idx, val in enumerate(row_data, 1):
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            cell.border = _thin_border()
            cell.alignment = Alignment(vertical="center")
            if is_header:
                cell.fill = PatternFill("solid", fgColor="0F3460")
                cell.font = Font(bold=True, color=FONT_WHITE, name="Calibri")
            else:
                cell.font = Font(name="Calibri", size=10)
                if c_idx == 1 and "VALID" in str(val):
                    cell.fill = PatternFill("solid", fgColor=COLOR_VALID)
                elif c_idx == 1 and "SUSPECT" in str(val):
                    cell.fill = PatternFill("solid", fgColor=COLOR_SUSPECT)

    for col, width in zip("ABCD", [30, 15, 15, 10]):
        ws.column_dimensions[col].width = width
