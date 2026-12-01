# Règles du projet MindCourse (pour les assistants IA)

Ce fichier est lu par tout assistant IA qui travaille sur ce dépôt. Il s'applique à chaque lot.

## Le produit en bref

MindCourse est un carnet de cours intelligent pour les étudiants d'Afrique francophone.
Boucle principale de la V1 : **j'enregistre mon cours (2 h, sans limite) → je reçois des
notes rédigées propres et mes tâches → je pose mes questions et je me fais réexpliquer**.

Principes non négociables :

- La transcription brute n'est jamais modifiée : c'est la preuve de ce que le professeur a dit.
- Toute réponse de l'IA distingue *Dit en cours* / *Complément de l'IA* / *Non trouvé dans tes cours*,
  et cite sa source (séance + minute, photo, ou page du document).
- L'agent sait dire « pas encore vu, prévu au chapitre X » grâce au plan du cours.
- L'enregistrement fonctionne sans réseau : tranches d'1 minute gardées dans le navigateur,
  envoyées au retour de la connexion.
- L'utilisatrice de départ est la propriétaire du dépôt, puis ses amis testeurs. Pas de paiement en V1.

## Stack

- `frontend/` : React + TypeScript + Vite + Tailwind CSS v4, application web installable (PWA).
- `backend/` : Python 3.12+, FastAPI, SQLAlchemy 2, PostgreSQL + pgvector, Alembic (à partir du lot 1).
- IA derrière deux interfaces : `TranscriptionProvider` et `LLMProvider`, chacune avec une version
  `local` (développement) et une version API (`groq`, `openai`). On change par configuration, jamais dans le code métier.

## Ordre des lots

0. Socle (structure, configuration, santé) — fait
1. Compte et connexion ; matières, séances, plan du cours
2. Enregistrement web par tranches, hors ligne ; marqueurs ; photo du tableau ; chargement des documents
3. Transcription horodatée + notes rédigées
4. « Explique-moi » + agent RAG avec citations
5. Tâches, agenda, rappels
6. Export PDF et Word
7. Glossaire par matière, import de l'emploi du temps
8. Quiz, flashcards, planning de révision

## Façon de travailler

1. **Concevoir avant de coder.** Pour chaque lot : ce qu'on construit, les règles métier,
   les tables, les routes, les questions ouvertes. Faire valider, puis coder.
2. **Un lot = une branche = une pull request.** Nom de branche : `lot-N/description-courte`.
   Ne jamais pousser directement sur `main`.
3. **Commits au nom de la propriétaire du dépôt**, messages en français, sans ligne
   `Co-Authored-By` ni lien de session.
4. **Expliquer simplement** chaque changement : le problème résolu, avec un exemple concret.
5. **Tester** : chaque route a au moins un test `pytest` ; le frontend doit passer `npm run build`.

## Conventions de code

- Noms de variables, fonctions, tables et routes en anglais ; textes affichés à l'utilisateur en français ;
  commentaires en français.
- Backend en couches : `api/` (routes HTTP, aucune logique métier) → `services/` (règles métier)
  → `repositories/` (accès base). Un service ne dépend jamais d'une route.
- Schémas Pydantic dans `schemas/`, modèles SQLAlchemy dans `models/`.
- Toute la configuration passe par `app/core/config.py` (`pydantic-settings`, lit `.env`).
  Aucune clé, aucun mot de passe écrit dans le code. Toute nouvelle variable est ajoutée à `.env.example`.
- Dates toujours avec fuseau : `datetime.now(timezone.utc)`, jamais `datetime.utcnow()`.
- Colonnes de date en base avec `server_default=func.now()`.
- Frontend : tous les appels HTTP passent par `src/lib/api.ts`. Chaque écran gère les états
  chargement / vide / erreur / succès.
- Pas de code dupliqué : extraire une fonction partagée plutôt que copier.
