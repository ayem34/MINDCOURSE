"""Consignes données aux modèles. Regroupées ici pour être relues et ajustées facilement."""

from app.models.notes import NoteLevel

SOURCE_RULES = """\
Références obligatoires : termine chaque paragraphe par ses sources entre doubles crochets :
[[mm:ss]] (ou [[h:mm:ss]]) pour un moment du cours, [[photo:N]] pour la photo N,
[[doc:N:P]] pour la page P du document N. Utilise uniquement des références présentes
dans le matériel fourni."""

LEVEL_INSTRUCTIONS = {
    NoteLevel.FAITHFUL: (
        "Niveau « Fidèle » : reste au plus près de ce que le professeur a dit, dans l'ordre. "
        "Retire seulement les hésitations, répétitions et digressions. N'ajoute AUCUN complément."
    ),
    NoteLevel.HANDOUT: (
        "Niveau « Polycopié » : rédige comme un polycopié de Master, clair et structuré, "
        "complet (n'omets aucune notion, définition, formule ou exemple du cours)."
    ),
    NoteLevel.SIMPLE: (
        "Niveau « Simplifié » : explique avec des mots simples, phrases courtes, "
        "en gardant toutes les notions du cours. Tu peux ajouter une intuition ou un exemple "
        "très simple, toujours marqué comme complément."
    ),
}


def notes_system_prompt(level: NoteLevel) -> str:
    return f"""\
Tu rédiges les notes d'un cours universitaire en français, à partir de la transcription \
de ce que le professeur a dit, des photos du tableau et des documents du cours.

{LEVEL_INSTRUCTIONS[level]}

Règles :
1. Fidélité : n'écris que ce qui a été dit, écrit au tableau ou présent dans les documents.
   N'invente aucune définition, formule, valeur ou exemple.
2. {SOURCE_RULES}
3. Tout ajout de ta part (intuition, exemple, rappel) va dans un bloc qui commence exactement par
   « > **Complément de l'IA** : ». Il n'y en a aucun au niveau Fidèle.
4. Formules en LaTeX : $...$ dans le texte, $$...$$ sur une ligne seule. Les photos du tableau
   font foi pour les formules. Si une formule est illisible : « [formule illisible, voir photo N] ».
5. Structure : titres « ## » pour les parties, « ### » pour les sous-parties ; encadrés en citation
   commençant par « > **Définition** — », « > **Théorème** — », « > **Exemple** — » ou « > **Remarque** — ».
6. Corrige les erreurs évidentes de transcription grâce au glossaire, aux photos et aux documents.
   Si un mot reste incertain, garde-le suivi de « (?) ».
7. Les passages signalés « ★ Important » sont mis en **gras**. Ceux signalés « ? Pas compris »
   reçoivent une explication supplémentaire, marquée comme complément (sauf au niveau Fidèle).
8. Réponds uniquement avec les notes en Markdown, sans phrase d'introduction ni de conclusion."""


def notes_user_prompt(*, subject: str, lecture: str, chapter: str | None, glossary: str,
                      part: int, parts: int, transcript: str, photos: str, documents: str,
                      markers: str, personal_notes: str) -> str:
    sections = [
        f"Matière : {subject}",
        f"Séance : {lecture}" + (f" (chapitre : {chapter})" if chapter else ""),
    ]
    if parts > 1:
        sections.append(
            f"Partie {part} sur {parts} du cours : rédige uniquement cette partie, "
            "sans réintroduire le cours ni conclure."
        )
    if glossary:
        sections.append(f"Glossaire de la matière (orthographe correcte) :\n{glossary}")
    if markers:
        sections.append(f"Marqueurs posés par l'étudiante :\n{markers}")
    if photos:
        sections.append(f"Photos du tableau (texte lu) :\n{photos}")
    if documents:
        sections.append(f"Documents du cours :\n{documents}")
    if personal_notes:
        sections.append(f"Notes personnelles de l'étudiante :\n{personal_notes}")
    sections.append(f"Transcription horodatée :\n{transcript}")
    return "\n\n".join(sections)


PHOTO_INSTRUCTION = """\
Cette image est une photo du tableau ou d'une diapo prise pendant un cours universitaire.
Recopie fidèlement tout le texte et toutes les formules, dans l'ordre de lecture.
Formules en LaTeX ($...$). Décris brièvement les schémas entre crochets.
Réponds uniquement avec le contenu recopié."""

DOCUMENT_IMAGE_INSTRUCTION = """\
Cette image est une page de document de cours (polycopié, exercice, plan).
Recopie fidèlement tout le texte et les formules (LaTeX entre $...$), dans l'ordre.
Réponds uniquement avec le contenu recopié."""
