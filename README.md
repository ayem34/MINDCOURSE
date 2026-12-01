# MindCourse

> Ne perds plus le fil de tes cours. Transforme-les en connaissances.

MindCourse est un carnet de cours intelligent pour les étudiants d'Afrique francophone.
Il enregistre le cours entier (sans limite de durée), le transcrit, le rédige proprement
au niveau universitaire, explique ce que l'étudiant n'a pas compris et suit ses tâches
(devoirs, rendus, examens).

## Fonctionnalités (V1)

| Lot | Contenu |
| --- | --- |
| 0 | Socle : structure, configuration, base de données, page de santé |
| 1 | Compte et connexion ; matières, plan du cours, séances |
| 2 | Enregistrement dans le navigateur par tranches d'1 minute, hors ligne ; marqueurs « Important » / « Pas compris » ; photo du tableau ; documents du cours (PDF, Word, PowerPoint, photo) |
| 3 | Transcription horodatée + notes rédigées (Fidèle, Polycopié, Simplifié), formules LaTeX, sources cliquables |
| 4 | Assistant qui répond à partir des cours avec citations (vu en cours / en partie / prévu au plan / hors cours) + « Explique-moi » |
| 5 | Tâches (dont celles annoncées par le professeur), emploi du temps, écran « Aujourd'hui », rappels |
| 6 | Export Word (séance ou cours complet) et PDF |
| 7 | Glossaire par matière, import du plan et de l'emploi du temps par photo |
| 8 | Flashcards à répétition espacée, quiz, progression, fiche de synthèse, plan de révision avant examen |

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

Prérequis : Python 3.12+, Node 20+, Docker, et ffmpeg (pour importer un fichier audio).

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

## Brancher une vraie IA

Par défaut (`*_PROVIDER=fake`), l'application tourne sans clé avec des réponses de démonstration.
Pour de vraies transcriptions et de vraies notes, dans `backend/.env` :

```bash
TRANSCRIPTION_PROVIDER=groq
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_...            # clé gratuite sur https://console.groq.com
EMBEDDING_PROVIDER=openai       # recherche de l'assistant (ou "ollama" en local)
OPENAI_API_KEY=sk-...
```

Puis redémarre le backend. Les modèles se changent avec `TRANSCRIPTION_MODEL`, `LLM_MODEL`, `VISION_MODEL`, `EMBEDDING_MODEL`.

## Tester sur le téléphone

Le navigateur n'autorise le micro que sur une adresse sécurisée (HTTPS) ou `localhost`.
Depuis le téléphone, `http://192.168.x.x:5173` ne suffit donc pas pour enregistrer : il faut
soit mettre l'application en ligne en HTTPS, soit créer un tunnel HTTPS vers ton ordinateur,
par exemple `cloudflared tunnel --url http://localhost:5173`.

Une fois ouverte sur le téléphone, ajoute-la à l'écran d'accueil (menu du navigateur →
« Ajouter à l'écran d'accueil ») : elle s'ouvre alors comme une application.

## Tests

Les tests utilisent une base séparée `mindcourse_test` (à créer une fois) :

```bash
docker compose exec db createdb -U mindcourse mindcourse_test
cd backend
pytest
```

## Auteure

AYEMOU BAHE Marie Laure Thérèse — Master 2 Data Science, INP-HB Yamoussoukro.
