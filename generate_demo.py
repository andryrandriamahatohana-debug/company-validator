"""
Génère un fichier Excel de démonstration avec des cas variés.
Usage : python generate_demo.py
"""
import pandas as pd
from pathlib import Path

data = [
    # CAS VALID — site accessible + email cohérent
    {"Nom Entreprise": "Cabinet Patrimoniale",  "SIRET": "12345678901234", "Adresse": "15 Rue de Rivoli, 75001 Paris",     "Site Web": "https://www.google.com",   "Email": "contact@google.com"},
    {"Nom Entreprise": "TechSolutions SAS",      "SIRET": "98765432109876", "Adresse": "42 Av. des Champs, 75008 Paris", "Site Web": "https://github.com",        "Email": "support@github.com"},
    {"Nom Entreprise": "Innovation Corp",        "SIRET": "11223344556677", "Adresse": "8 Rue du Faubourg, 69001 Lyon",  "Site Web": "https://www.wikipedia.org", "Email": "info@wikipedia.org"},
    {"Nom Entreprise": "Digital Agency Pro",     "SIRET": "55667788991122", "Adresse": "3 Place Bellecour, 69002 Lyon",  "Site Web": "https://stackoverflow.com","Email": "hello@stackoverflow.com"},

    # CAS SUSPECT — email domaine différent
    {"Nom Entreprise": "Conseil & Finance SA",   "SIRET": "33445566778899", "Adresse": "27 Cours d'Alsace, 33000 Bordeaux", "Site Web": "https://www.python.org", "Email": "contact@gmail.com"},
    {"Nom Entreprise": "Import Export SARL",     "SIRET": "44556677889900", "Adresse": "12 Rue Paradis, 13001 Marseille",   "Site Web": "https://fastapi.tiangolo.com", "Email": "info@yahoo.fr"},

    # CAS SUSPECT — site inaccessible
    {"Nom Entreprise": "Ancien Prestataire",     "SIRET": "77889900112233", "Adresse": "1 Rue Vide, 00000 Nulle Part",     "Site Web": "https://ce-site-nexiste-vraiment-pas-du-tout.fr", "Email": "contact@ce-site-nexiste-vraiment-pas-du-tout.fr"},
    {"Nom Entreprise": "Site Mort SARL",         "SIRET": "00112233445566", "Adresse": "5 Impasse Fermée, 75020 Paris",    "Site Web": "http://sitedead-1928376.com",  "Email": "info@sitedead-1928376.com"},

    # CAS SUSPECT — email vide
    {"Nom Entreprise": "Mystère Consulting",     "SIRET": "99001122334455", "Adresse": "Adresse inconnue",                 "Site Web": "https://www.anthropic.com",   "Email": ""},

    # CAS VALID — grands sites bien connus
    {"Nom Entreprise": "Le Monde Numérique",     "SIRET": "66778899001122", "Adresse": "100 Rue de Bretagne, 75003 Paris","Site Web": "https://www.npmjs.com",       "Email": "contact@npmjs.com"},
]

df = pd.DataFrame(data)
output = Path("demo_entreprises.xlsx")
df.to_excel(output, index=False)
print(f"✅ Fichier de démonstration créé : {output}")
print(f"   {len(df)} entreprises · 4 VALID attendus · 6 SUSPECT attendus")
