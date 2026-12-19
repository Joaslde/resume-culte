"""Texte unique à copier pour l'assistance : durées, tri des langues, transcription, résumé."""
from datetime import datetime
from pathlib import Path

from .audio import lire_json

ETAPES = ("audio.wav", "voix.json", "langues.json", "transcription.json", "reperage.json", "notes.json", "resume.json", "versets.json")


def composer(dossier: Path) -> str:
    lignes, precedent = ["=== Fin de chaque étape ==="], None
    for nom in ETAPES:
        f = dossier / nom
        if f.exists():
            fin = f.stat().st_mtime
            duree = f" (+{fin - precedent:.0f} s)" if precedent is not None else ""
            lignes.append(f"{datetime.fromtimestamp(fin):%H:%M:%S} {nom}{duree}")
            precedent = fin
    f = dossier / "langues.json"
    if f.exists():
        donnees = lire_json(f)
        lignes += ["", f"=== Langues (audio de {donnees.get('duree_s', '?')} s) ==="]
        for voix, b in donnees.get("par_voix", {}).items():
            lignes.append(f"{voix} : {b['langue']}, p_francais {b['p_francais']}, {b['duree_s']} s")
        for p in donnees["passages"]:
            lignes.append(
                f"{p['debut']}-{p['fin']} {p['voix']} {p['langue']} p={p['p_francais']} top={p.get('langue_top', '-')}"
                + (" superposé" if p.get("chevauchement") else "")
            )
    for nom in ("transcription.txt", "reperage.json", "notes.json", "resume.json", "versets.json", "erreur.log"):
        f = dossier / nom
        if f.exists():
            lignes += ["", f"=== {nom} ===", f.read_text(encoding="utf-8")]
    return "\n".join(lignes)
