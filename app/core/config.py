"""
Configuration centrale de l'application.
"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"

UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# HTTP settings
HTTP_TIMEOUT = 10          # secondes
HTTP_MAX_CONNECTIONS = 50
HTTP_CONCURRENT = 20       # requêtes simultanées

# Colonnes Excel attendues (insensible à la casse)
EXPECTED_COLUMNS = {
    "nom_entreprise": ["nom", "nom_entreprise", "company", "entreprise", "raison sociale"],
    "siret":          ["siret", "siren"],
    "adresse":        ["adresse", "address"],
    "site_web":       ["site", "site_web", "website", "url"],
    "email":          ["email", "mail", "courriel"],
}
