"""Outils communs aux étapes : lecture audio, choix du calcul, libération de la mémoire."""
import gc
import json
from pathlib import Path

from . import reglages


def charger(audio_wav: Path):
    """Audio en numpy float32 mono 16 kHz (le fichier est déjà converti par FFmpeg)."""
    import numpy as np
    import soundfile as sf

    signal, taux = sf.read(str(audio_wav), dtype="float32", always_2d=False)
    if signal.ndim > 1:
        signal = signal.mean(axis=1)
    if taux != reglages.TAUX:
        raise RuntimeError(f"Fréquence inattendue {taux} Hz dans {audio_wav} (attendu {reglages.TAUX}).")
    return np.ascontiguousarray(signal)


def extrait(signal, debut: float, fin: float):
    return signal[int(debut * reglages.TAUX): int(fin * reglages.TAUX)]


def appareil() -> str:
    if reglages.APPAREIL != "cuda":
        return "cpu"
    try:
        import torch

        return "cuda" if torch.cuda.is_available() else "cpu"
    except ImportError:
        return "cpu"


def liberer() -> None:
    gc.collect()
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except ImportError:
        pass


def lire_json(f: Path):
    return json.loads(f.read_text(encoding="utf-8"))


def ecrire_json(f: Path, donnees) -> None:
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(donnees, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(f)
