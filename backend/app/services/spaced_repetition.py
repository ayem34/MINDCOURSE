"""Répétition espacée (algorithme SM-2 simplifié, celui d'Anki).

Plus une carte est facile, plus on attend avant de la revoir :
1 jour, puis 3, puis environ 2,5 fois l'intervalle précédent. Une carte oubliée
revient le lendemain et devient un peu plus fréquente.
"""

from dataclasses import dataclass
from datetime import date, timedelta

MIN_EASE = 1.3


@dataclass
class CardState:
    ease: float
    interval_days: int
    repetitions: int
    lapses: int


def review(state: CardState, grade: str, today: date) -> tuple[CardState, date]:
    """Renvoie le nouvel état de la carte et sa prochaine date de révision."""
    ease, interval, repetitions, lapses = state.ease, state.interval_days, state.repetitions, state.lapses
    if grade == "again":
        repetitions, lapses, interval = 0, lapses + 1, 1
        ease = max(MIN_EASE, ease - 0.2)
    else:
        if repetitions == 0:
            interval = 1 if grade != "easy" else 3
        elif repetitions == 1:
            interval = 3 if grade != "easy" else 6
        else:
            factor = {"hard": 1.2, "good": ease, "easy": ease * 1.3}[grade]
            interval = max(interval + 1, round(interval * factor))
        repetitions += 1
        ease = max(MIN_EASE, ease + {"hard": -0.15, "good": 0.0, "easy": 0.15}[grade])
    return CardState(ease, interval, repetitions, lapses), today + timedelta(days=interval)
