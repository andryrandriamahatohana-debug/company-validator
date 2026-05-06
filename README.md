# 🔍 Company Validator

> Validation automatique de fiches entreprises — Site web & Cohérence email

![Version](https://img.shields.io/badge/version-1.0.0-blue)
![Python](https://img.shields.io/badge/python-3.12+-green)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-teal)

---

## 🚀 Démarrage rapide

### Option 1 — Python direct (recommandé)

```bash
# 1. Installer les dépendances
pip install -r requirements.txt

# 2. Lancer le serveur
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 3. Ouvrir l'interface
# → http://localhost:8000
```

### Option 2 — Docker

```bash
docker-compose up --build
# → http://localhost:8000
```

---

## 📊 Utilisation

1. **Ouvrir** `http://localhost:8000`
2. **Glisser** votre fichier Excel (.xlsx)
3. **Cliquer** sur "Lancer l'analyse"
4. **Suivre** la progression en temps réel
5. **Télécharger** le fichier Excel enrichi

---

## 📂 Format du fichier d'entrée

| Colonne         | Aliases acceptés                        |
|-----------------|------------------------------------------|
| Nom Entreprise  | nom, entreprise, company, raison sociale |
| SIRET           | siret, siren                             |
| Adresse         | adresse, address                         |
| Site Web        | site, site_web, website, url             |
| Email           | email, mail, courriel                    |

> Les noms de colonnes sont insensibles à la casse.

---

## 🧠 Logique métier

| Cas      | Site Web     | Email       | Verdict     |
|----------|-------------|-------------|-------------|
| CAS 1    | ✅ Accessible | ✅ Cohérent  | **VALID**   |
| CAS 2    | ❌ Inaccessible | N/A       | **SUSPECT** |
| CAS 3    | ✅ Accessible | ❌ Différent | **SUSPECT** |

---

## 📋 Colonnes ajoutées dans l'export

| Colonne               | Description                          |
|-----------------------|--------------------------------------|
| `statut_site`         | Accessible / Inaccessible + code HTTP|
| `correspondance_email`| Cohérent / Suspect                   |
| `verdict`             | **VALID** ou **SUSPECT**             |
| `detail_site`         | Message d'erreur ou code HTTP        |
| `detail_email`        | Explication de la décision           |

---

## 🧪 Tests

```bash
pytest tests/ -v
```

---

## 🏗️ Architecture

```
company-validator/
├── app/
│   ├── core/
│   │   ├── config.py       # Configuration centralisée
│   │   └── logger.py       # Logging coloré
│   ├── services/
│   │   ├── site_checker.py # Vérification HTTP async
│   │   ├── email_checker.py# Comparaison domaines
│   │   └── validator.py    # Orchestrateur principal
│   ├── utils/
│   │   └── excel.py        # Lecture + export Excel formaté
│   ├── api/
│   │   └── routes.py       # API FastAPI + SSE
│   └── main.py             # Point d'entrée
├── static/
│   └── index.html          # Interface web
├── tests/
│   └── test_validator.py   # Tests unitaires
├── generate_demo.py         # Générateur de données de test
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## ⚡ Performance

- Traitement asynchrone avec `aiohttp`
- **20 requêtes simultanées** (configurable dans `config.py`)
- Timeout HTTP : 10 secondes par site
- Fallback automatique HTTPS → HTTP

---

## 🔧 Configuration

Éditer `app/core/config.py` :

```python
HTTP_TIMEOUT     = 10   # Timeout en secondes
HTTP_CONCURRENT  = 20   # Requêtes simultanées
```

---

*Développé avec ❤️ — Prêt pour production*
