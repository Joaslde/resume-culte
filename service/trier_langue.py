"""Étape 2 du tri : français ou fon, passage par passage (mms-lid-512).

Seuls les scores `fra` et `fon` du modèle sont comparés.
Un passage plus court que PASSAGE_COURT_S (ex. « Amen ») prend la langue de sa voix.

Sortie langues.json : passages de voix.json avec p_francais, langue, source_langue, langue_top,
et un bilan par voix.

Usage seul : python -m service.trier_langue audio.wav voix.json langues.json
"""
import sys
from collections import defaultdict
from pathlib import Path

from . import reglages
from .audio import appareil, charger, ecrire_json, extrait, liberer, lire_json


def trier(audio_wav: Path, voix_json: Path, sortie: Path, avancer=lambda f, texte=None: None) -> dict:
    import torch
    from transformers import AutoFeatureExtractor, Wav2Vec2ForSequenceClassification

    signal = charger(audio_wav)
    donnees = lire_json(voix_json)
    passages = donnees["passages"]

    nom = reglages.chemin_modele(reglages.MODELE_LANGUE)
    dev = appareil()
    extracteur = AutoFeatureExtractor.from_pretrained(nom)
    modele = Wav2Vec2ForSequenceClassification.from_pretrained(nom).to(dev).eval()
    # La fiche du modèle laisse label2id vide (null) : seul id2label est rempli.
    noms_langues = {int(i): langue for i, langue in modele.config.id2label.items()}
    numeros = {langue: i for i, langue in noms_langues.items()}
    i_fra, i_fon = numeros["fra"], numeros["fon"]

    for n, p in enumerate(passages):
        avancer(n / len(passages))
        duree = p["fin"] - p["debut"]
        if duree < reglages.PASSAGE_COURT_S:
            p["p_francais"] = None
            continue
        morceau = extrait(signal, p["debut"], p["fin"])
        entrees = extracteur(morceau, sampling_rate=reglages.TAUX, return_tensors="pt").to(dev)
        with torch.no_grad():
            logits = modele(**entrees).logits[0]
        deux = torch.stack([logits[i_fra], logits[i_fon]]).softmax(0)
        p["p_francais"] = round(float(deux[0]), 3)
        p["langue_top"] = noms_langues[int(logits.argmax())]

    del modele, extracteur
    liberer()

    # Bilan par voix, pondéré par la durée
    somme, poids = defaultdict(float), defaultdict(float)
    for p in passages:
        if p["p_francais"] is not None:
            d = p["fin"] - p["debut"]
            somme[p["voix"]] += p["p_francais"] * d
            poids[p["voix"]] += d
    par_voix = {
        v: {"p_francais": round(somme[v] / poids[v], 3), "duree_s": round(poids[v], 1)}
        for v in poids
    }

    for p in passages:
        if p["p_francais"] is None:
            p["source_langue"] = "voix"
            bilan = par_voix.get(p["voix"])
            p["p_francais"] = bilan["p_francais"] if bilan else 0.0
        else:
            p["source_langue"] = "passage"
        p["langue"] = "fr" if p["p_francais"] >= reglages.SEUIL_FRANCAIS else "fon"

    for v, bilan in par_voix.items():
        bilan["langue"] = "fr" if bilan["p_francais"] >= reglages.SEUIL_FRANCAIS else "fon"

    resultat = {**donnees, "passages": passages, "par_voix": par_voix}
    ecrire_json(sortie, resultat)
    return resultat


if __name__ == "__main__":
    r = trier(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
    for v, b in r["par_voix"].items():
        print(f"{v} : {b['langue']} (p_francais {b['p_francais']}, {b['duree_s']} s)")
    fr = sum(p["fin"] - p["debut"] for p in r["passages"] if p["langue"] == "fr")
    print(f"Français gardé : {fr / 60:.1f} min")
