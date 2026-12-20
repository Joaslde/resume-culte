"""Étape 1 du tri : qui parle et à quel moment (pyannote community-1).

Sortie voix.json :
    tours     : tours de parole bruts de pyannote
    passages  : morceaux de 30 s au plus, d'une seule voix, avec la durée de chevauchement

Usage seul : python -m service.separer_voix audio.wav voix.json
"""
import sys
from pathlib import Path

from . import reglages
from .audio import appareil, charger, ecrire_json, liberer

PASSAGE_MAX_S = 30.0
ECART_FUSION_S = 1.0
CHEVAUCHEMENT_PEU_SUR_S = 1.0


def _charger_pipeline():
    from pyannote.audio import Pipeline

    try:
        return Pipeline.from_pretrained(reglages.MODELE_VOIX, token=reglages.HF_TOKEN)
    except TypeError:  # pyannote 3.x
        return Pipeline.from_pretrained(reglages.MODELE_VOIX, use_auth_token=reglages.HF_TOKEN)


def _chevauchement(tour: dict, tours: list[dict]) -> float:
    total = 0.0
    for autre in tours:
        if autre["debut"] >= tour["fin"]:
            break
        if autre is tour or autre["voix"] == tour["voix"]:
            continue
        total += max(0.0, min(tour["fin"], autre["fin"]) - max(tour["debut"], autre["debut"]))
    return total


def _passages(tours: list[dict]) -> list[dict]:
    """Fusionne les tours proches d'une même voix, puis coupe à 30 s."""
    groupes: list[dict] = []
    for t in tours:
        g = groupes[-1] if groupes else None
        if (
            g
            and g["voix"] == t["voix"]
            and t["debut"] - g["fin"] <= ECART_FUSION_S
            and t["fin"] - g["debut"] <= PASSAGE_MAX_S
        ):
            g["fin"] = max(g["fin"], t["fin"])
            g["chevauchement_s"] += t["chevauchement_s"]
        else:
            groupes.append({"debut": t["debut"], "fin": t["fin"], "voix": t["voix"], "chevauchement_s": t["chevauchement_s"]})
    passages = []
    for g in groupes:
        debut = g["debut"]
        while debut < g["fin"] - 0.05:
            fin = min(g["fin"], debut + PASSAGE_MAX_S)
            passages.append({
                "id": len(passages),
                "debut": round(debut, 2),
                "fin": round(fin, 2),
                "voix": g["voix"],
                "chevauchement_s": round(g["chevauchement_s"], 2),
                "chevauchement": g["chevauchement_s"] >= CHEVAUCHEMENT_PEU_SUR_S,
            })
            debut = fin
    return passages


def _suivre_pyannote(avancer):
    """Traduit les étapes internes de pyannote en une fraction de 0 à 1."""
    parts = {"segmentation": (0.0, 0.35), "embeddings": (0.35, 0.6)}

    def hook(nom, _resultat=None, file=None, total=None, completed=None):
        if nom in parts and total and completed is not None:
            depart, part = parts[nom]
            avancer(depart + part * completed / total)

    return hook


def separer(audio_wav: Path, sortie: Path, avancer=lambda f, texte=None: None) -> dict:
    import torch

    signal = charger(audio_wav)
    pipeline = _charger_pipeline()
    if appareil() == "cuda":
        pipeline.to(torch.device("cuda"))
    entree = {"waveform": torch.from_numpy(signal).unsqueeze(0), "sample_rate": reglages.TAUX}
    resultat = pipeline(entree, hook=_suivre_pyannote(avancer))
    annotation = getattr(resultat, "speaker_diarization", resultat)
    tours = sorted(
        ({"debut": round(s.start, 2), "fin": round(s.end, 2), "voix": str(v)}
         for s, _, v in annotation.itertracks(yield_label=True)),
        key=lambda t: t["debut"],
    )
    for t in tours:
        t["chevauchement_s"] = round(_chevauchement(t, tours), 2)
    del pipeline, resultat, annotation
    liberer()
    donnees = {"duree_s": round(len(signal) / reglages.TAUX, 2), "tours": tours, "passages": _passages(tours)}
    ecrire_json(sortie, donnees)
    return donnees


if __name__ == "__main__":
    d = separer(Path(sys.argv[1]), Path(sys.argv[2]))
    voix = sorted({p["voix"] for p in d["passages"]})
    print(f"{len(d['passages'])} passages, voix : {', '.join(voix)}")
