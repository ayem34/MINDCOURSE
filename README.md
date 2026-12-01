# MindCourse

> Ne perds plus le fil de tes cours. Transforme-les en connaissances.

MindCourse est un carnet de cours intelligent pour les étudiants d'Afrique francophone.
Il enregistre le cours entier (sans limite de durée), le transcrit, le rédige proprement
au niveau universitaire, explique ce que l'étudiant n'a pas compris et suit ses tâches
(devoirs, rendus, examens).

## Fonctionnalités prévues (V1, livrées par lots)

| Lot | Contenu |
| --- | --- |
| 0 | Socle du projet : structure, configuration, base de données, page de santé |
| 1 | Compte et connexion ; matières, séances, plan du cours |
| 2 | Enregistrement dans le navigateur par tranches d'1 minute (hors ligne), marqueurs, photo du tableau, chargement des documents du cours |
| 3 | Transcription horodatée + notes rédigées |
| 4 | « Explique-moi » + agent qui répond aux questions à partir des cours (RAG), avec citations |
| 5 | Tâches (manuelles et suggérées), agenda, rappels |
| 6 | Export PDF et Word |
| 7 | Glossaire par matière, import de l'emploi du temps |
| 8 | Quiz, flashcards, planning de révision |

## Stack technique

- **Frontend** : React + TypeScript + Vite + Tailwind CSS (application web installable, PWA)
- **Backend** : Python + FastAPI + SQLAlchemy
- **Base de données** : PostgreSQL + pgvector (recherche dans les cours)
- **IA** : Whisper (transcription), LLM (rédaction, explications), derrière une interface interchangeable : modèles locaux en développement, API (Groq / OpenAI) en production

## Structure

```
mindcourse/
├── backend/            API FastAPI
│   ├── app/
│   │   ├── api/v1/     routes HTTP
│   │   ├── core/       configuration
│   │   └── db/         connexion à la base
│   └── tests/
├── frontend/           application web React
├── docker-compose.yml  PostgreSQL + pgvector pour le développement
└── CLAUDE.md           règles pour les assistants IA qui travaillent sur le projet
```

## Lancer le projet en local

Prérequis : Python 3.12+, Node 20+, Docker.

**1. La base de données**

```bash
docker compose up -d db
```

**2. Le backend** (dans un premier terminal)

```bash
cd backend
python -m venv .venv
# Windows : .venv\Scripts\activate    |    Linux/Mac : source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
copy .env.example .env      # Linux/Mac : cp .env.example .env
alembic upgrade head        # crée les tables
uvicorn app.main:app --reload
```

Vérifier : <http://localhost:8000/api/v1/health> doit répondre `"status": "ok"`.

**3. Le frontend** (dans un second terminal)

```bash
cd frontend
npm install
npm run dev
```

Ouvrir <http://localhost:5173> : la page affiche l'état de l'API et de la base de données.

## Tests

Les tests utilisent une base séparée `mindcourse_test` (à créer une fois) :

```bash
docker compose exec db createdb -U mindcourse mindcourse_test
cd backend
pytest
```

## Auteure

AYEMOU BAHE Marie Laure Thérèse — Master 2 Data Science, INP-HB Yamoussoukro.
