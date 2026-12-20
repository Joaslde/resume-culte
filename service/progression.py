"""Avancement d'un traitement : pourcentage, description courte et temps restant.

Le temps de chaque étape est d'abord estimé selon la durée de l'audio, puis corrigé de deux façons :
- par l'avancement réel de l'étape en cours ;
- par les durées mesurées sur ce PC lors des cultes précédents (donnees/durees.json).
"""
import json
import math
import time
from statistics import median

from . import reglages

LIBELLES = {
    "audio": "Préparation du son",
    "voix": "Séparation des voix",
    "langue": "Tri français et fon",
    "transcription": "Transcription du français",
    "resume": "Rédaction du résumé",
    "versets": "Contrôle des versets",
}


def _estimation(etape: str, audio_s: float) -> float:
    """Secondes attendues, d'après l'essai du 19/12/2026 (200 s d'audio à l'église)."""
    blocs = max(1, math.ceil(audio_s / (reglages.DUREE_BLOC_MIN * 60)))
    return {
        "audio": 1 + 0.003 * audio_s,
        "voix": 4 + 0.03 * audio_s,
        "langue": 8 + 0.05 * audio_s,
        "transcription": 10 + 0.11 * audio_s,
        "resume": 20 + 17 * blocs,
        "versets": 1,
    }[etape]


def _fichier():
    return reglages.DOSSIER_DONNEES / "durees.json"


def _lire_mesures() -> dict:
    try:
        return json.loads(_fichier().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


class Suivi:
    def __init__(self, etapes: list[str], audio_s: float):
        self.audio_s = audio_s
        self._mesures = _lire_mesures()
        self._restantes = list(etapes)
        self._debut = time.monotonic()
        self._etape: str | None = None
        self._debut_etape = self._debut
        self._fraction = 0.0
        self._texte = "Démarrage"
        self._max = 0

    def _attendu(self, etape: str) -> float:
        rapports = self._mesures.get(etape, [])[-5:]
        return _estimation(etape, self.audio_s) * (median(rapports) if rapports else 1)

    def commencer(self, etape: str) -> None:
        self._etape, self._debut_etape, self._fraction = etape, time.monotonic(), 0.0
        self._texte = LIBELLES[etape]
        self._restantes = [e for e in self._restantes if e != etape]

    def avancer(self, fraction: float, texte: str | None = None) -> None:
        self._fraction = max(self._fraction, min(1.0, fraction))
        self._texte = texte or self._texte

    def finir(self) -> None:
        """Garde la durée réelle de l'étape pour les prochaines estimations."""
        if self.audio_s >= 60 and self._etape not in (None, "audio", "versets"):
            rapport = (time.monotonic() - self._debut_etape) / _estimation(self._etape, self.audio_s)
            self._mesures[self._etape] = [*self._mesures.get(self._etape, []), round(rapport, 3)][-5:]
            try:
                _fichier().write_text(json.dumps(self._mesures), encoding="utf-8")
            except OSError:
                pass  # simple confort d'affichage : ne doit jamais arrêter un traitement

    def etat(self) -> dict:
        maintenant = time.monotonic()
        passe = maintenant - self._debut
        reste = None
        if self.audio_s > 0:
            reste = sum(self._attendu(e) for e in self._restantes)
            if self._etape:
                attendu, ecoule, f = self._attendu(self._etape), maintenant - self._debut_etape, self._fraction
                if f > 0:  # plus l'étape avance, plus on se fie à sa vitesse réelle
                    reste += (1 - f) * ((1 - f) * attendu + ecoule)
                else:
                    reste += max(attendu - ecoule, attendu * 0.05)
            self._max = max(self._max, min(99, int(100 * passe / (passe + reste)))) if passe + reste else 0
        return {"pourcent": self._max, "texte": self._texte, "reste_s": None if reste is None else int(reste)}
