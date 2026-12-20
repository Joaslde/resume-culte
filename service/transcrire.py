"""Étape 3 : transcription des seuls passages en français (faster-whisper).

Un segment est marqué peu sûr si sa voix chevauche une autre, ou si le modèle doute
(probabilité moyenne basse, texte répétitif, probable absence de parole).

Sortie transcription.json et transcription.txt.

Usage seul : python -m service.transcrire audio.wav langues.json transcription.json
"""
import sys
from pathlib import Path

from . import reglages
from .audio import appareil, charger, ecrire_json, extrait, liberer, lire_json

LONGUEUR_MAX_CONSIGNE = 800  # caractères : Whisper ne lit qu'environ 220 tokens de consigne


def consigne_vocabulaire() -> str:
    f = reglages.DOSSIER_CONSIGNES / "vocabulaire.txt"
    if not f.exists():
        return ""
    mots = [l.strip() for l in f.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    texte = "Prédication. " + ", ".join(mots) + "."
    return texte[:LONGUEUR_MAX_CONSIGNE]


def _raison_doute(passage: dict, s) -> str | None:
    if passage.get("chevauchement"):
        return "voix superposées"
    if s.avg_logprob < reglages.SEUIL_LOGPROB:
        return "modèle peu sûr"
    if s.compression_ratio > 2.4:
        return "texte répétitif"
    if s.no_speech_prob > 0.6:
        return "parole douteuse"
    return None


def transcrire(audio_wav: Path, langues_json: Path, sortie: Path, avancer=lambda f, texte=None: None) -> dict:
    from faster_whisper import WhisperModel

    signal = charger(audio_wav)
    passages = [p for p in lire_json(langues_json)["passages"] if p["langue"] == "fr"]
    dev = appareil()
    modele = WhisperModel(
        reglages.chemin_modele(reglages.MODELE_TRANSCRIPTION),
        device=dev,
        compute_type=reglages.TYPE_CALCUL if dev == "cuda" else "int8",
    )
    consigne = consigne_vocabulaire() or None

    segments = []
    total_s, fait_s = sum(p["fin"] - p["debut"] for p in passages), 0.0
    for p in passages:
        avancer(fait_s / total_s)
        fait_s += p["fin"] - p["debut"]
        morceau = extrait(signal, p["debut"], p["fin"])
        resultat, _ = modele.transcribe(
            morceau,
            language="fr",
            beam_size=5,
            initial_prompt=consigne,
            condition_on_previous_text=False,
            vad_filter=False,
        )
        for s in resultat:
            texte = s.text.strip()
            if not texte:
                continue
            raison = _raison_doute(p, s)
            segments.append({
                "debut": round(p["debut"] + s.start, 2),
                "fin": round(p["debut"] + s.end, 2),
                "voix": p["voix"],
                "texte": texte,
                "peu_sur": raison is not None,
                "raison": raison,
            })

    del modele
    liberer()

    donnees = {"segments": segments, "modele": reglages.MODELE_TRANSCRIPTION}
    ecrire_json(sortie, donnees)
    lignes = []
    for s in segments:
        m, sec = divmod(int(s["debut"]), 60)
        marque = f" [peu sûr : {s['raison']}]" if s["peu_sur"] else ""
        lignes.append(f"[{m // 60:01d}:{m % 60:02d}:{sec:02d}] {s['voix']} : {s['texte']}{marque}")
    sortie.with_suffix(".txt").write_text("\n".join(lignes), encoding="utf-8")
    return donnees


if __name__ == "__main__":
    d = transcrire(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
    doutes = sum(1 for s in d["segments"] if s["peu_sur"])
    print(f"{len(d['segments'])} segments, dont {doutes} peu sûrs")
