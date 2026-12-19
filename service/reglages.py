"""Lecture des réglages du fichier .env (sans bibliothèque externe)."""
import os
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def _charger_env() -> None:
    fichier = RACINE / ".env"
    if not fichier.exists():
        return
    for ligne in fichier.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#") or "=" not in ligne:
            continue
        cle, valeur = ligne.split("=", 1)
        os.environ.setdefault(cle.strip(), valeur.strip().strip('"').strip("'"))


_charger_env()

# FFmpeg installé dans le projet par installer.bat
_FFMPEG = RACINE / "ffmpeg" / "bin"
if _FFMPEG.exists() and str(_FFMPEG) not in os.environ.get("PATH", ""):
    os.environ["PATH"] = str(_FFMPEG) + os.pathsep + os.environ.get("PATH", "")

# Modèles Hugging Face rangés dans le projet (pas dans le profil Windows de l'utilisateur).
os.environ.setdefault("HF_HOME", str(RACINE / "modeles" / "hf"))
# Les modèles sont téléchargés à l'installation : ensuite, aucun accès internet n'est tenté.
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", os.environ["HF_HUB_OFFLINE"])
# pyannote envoie par défaut des statistiques d'usage (durée des fichiers, nombre de voix demandé).
os.environ.setdefault("PYANNOTE_METRICS_ENABLED", "0")


def texte(nom: str, defaut: str = "") -> str:
    return os.environ.get(nom, defaut)


def entier(nom: str, defaut: int) -> int:
    try:
        return int(os.environ.get(nom, defaut))
    except ValueError:
        return defaut


def decimal(nom: str, defaut: float) -> float:
    try:
        return float(os.environ.get(nom, defaut))
    except ValueError:
        return defaut


def chemin(nom: str, defaut: str) -> Path:
    p = Path(texte(nom, defaut))
    return p if p.is_absolute() else RACINE / p


DOSSIER_DONNEES = chemin("DOSSIER_DONNEES", "donnees")
DOSSIER_CULTES = DOSSIER_DONNEES / "cultes"
BASE = DOSSIER_DONNEES / "cultes.db"
PORT = entier("PORT", 8765)

ENTREE_SON = texte("ENTREE_SON")
DUREE_MORCEAU_S = entier("DUREE_MORCEAU_S", 30)
ARRET_SILENCE_MIN = entier("ARRET_SILENCE_MIN", 30)
DUREE_MAX_MIN = entier("DUREE_MAX_MIN", 210)
REPRISE_MAX_H = entier("REPRISE_MAX_H", 4)
SEUIL_SON_DB = decimal("SEUIL_SON_DB", -50.0)
SEUIL_AUCUN_SON_DB = decimal("SEUIL_AUCUN_SON_DB", -60.0)

HF_TOKEN = texte("HF_TOKEN") or None
APPAREIL = texte("APPAREIL", "cuda")

MODELE_VOIX = texte("MODELE_VOIX", "pyannote/speaker-diarization-community-1")
MODELE_LANGUE = texte("MODELE_LANGUE", "facebook/mms-lid-512")
SEUIL_FRANCAIS = decimal("SEUIL_FRANCAIS", 0.5)
PASSAGE_COURT_S = decimal("PASSAGE_COURT_S", 2.0)

MODELE_TRANSCRIPTION = texte("MODELE_TRANSCRIPTION", "modeles/whisper-large-v3-french")
TYPE_CALCUL = texte("TYPE_CALCUL", "int8")
SEUIL_LOGPROB = decimal("SEUIL_LOGPROB", -1.0)

OLLAMA_URL = texte("OLLAMA_URL", "http://localhost:11434").rstrip("/")
MODELE_RESUME = texte("MODELE_RESUME", "qwen3.5:4b")
NUM_CTX = entier("NUM_CTX", 16384)
TEMPERATURE = decimal("TEMPERATURE", 0.2)
DUREE_BLOC_MIN = entier("DUREE_BLOC_MIN", 5)

BIBLE_DB = chemin("BIBLE_DB", "modeles/bible_lsg1910.db")
DOSSIER_CONSIGNES = RACINE / "consignes"

SUPABASE_URL = texte("SUPABASE_URL")
SUPABASE_CLE = texte("SUPABASE_CLE")

TAUX = 16000  # fréquence d'échantillonnage utilisée par tous les modèles


def chemin_modele(valeur: str) -> str:
    """Chemin local s'il existe, sinon nom Hugging Face."""
    p = Path(valeur)
    if not p.is_absolute():
        p = RACINE / p
    return str(p) if p.exists() else valeur
