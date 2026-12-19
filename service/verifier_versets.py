"""Étape 5 : contrôle des versets avec la Bible locale (Louis Segond 1910, SQLite).

Une référence est gardée seulement si :
1. elle existe dans la Bible locale ;
2. le livre et le chapitre apparaissent dans la transcription.
Le texte du verset vient toujours de la Bible locale, jamais du modèle.

Usage seul : python -m service.verifier_versets resume.json transcription.json
"""
import re
import sqlite3
import sys
from pathlib import Path

from . import reglages
from .audio import ecrire_json, lire_json
from .livres import NOMS, formes_longues, normaliser, numero_livre

VERSETS_MAX = 12  # au-delà, seule la référence est affichée
FENETRE = 80      # caractères après le nom du livre où chercher le chapitre

_REFERENCE = re.compile(
    r"^\s*(?P<livre>(?:[1-3]\s*)?[^\d]+?)\s*(?P<chap>\d+)"
    r"(?:(?:\s*[:,v]\s*|\s+)(?P<v1>\d+)(?:\s*(?:[-\u2013\u2014]|a)\s*(?P<v2>\d+))?)?\s*$"
)

_UNITES = ["", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix",
           "onze", "douze", "treize", "quatorze", "quinze", "seize"]
_DIZAINES = {2: "vingt", 3: "trente", 4: "quarante", 5: "cinquante", 6: "soixante"}


def en_lettres(n: int) -> str:
    """Nombre de 1 à 199 en lettres, sans accents ni tirets (forme normalisée)."""
    if n >= 100:
        reste = n - 100
        return "cent" + (" " + en_lettres(reste) if reste else "")
    if n <= 16:
        return _UNITES[n]
    if n < 20:
        return "dix " + _UNITES[n - 10]
    if n < 70:
        d, u = divmod(n, 10)
        if u == 0:
            return _DIZAINES[d]
        return _DIZAINES[d] + (" et un" if u == 1 else " " + _UNITES[u])
    if n < 80:
        return "soixante " + ("et onze" if n == 71 else en_lettres(n - 60))
    if n == 80:
        return "quatre vingts"
    return "quatre vingt " + en_lettres(n - 80)


def analyser(reference: str) -> dict | None:
    m = _REFERENCE.match(normaliser(reference))
    if not m:
        return None
    nr = numero_livre(m.group("livre"))
    if nr is None:
        return None
    v1 = int(m.group("v1")) if m.group("v1") else None
    v2 = int(m.group("v2")) if m.group("v2") else v1
    if v1 and v2 and v2 < v1:
        v1, v2 = v2, v1
    return {"livre": nr, "chapitre": int(m.group("chap")), "v1": v1, "v2": v2}


def texte_reference(r: dict) -> str:
    base = f"{NOMS[r['livre']]} {r['chapitre']}"
    if r["v1"] is None:
        return base
    return f"{base}:{r['v1']}" + (f"-{r['v2']}" if r["v2"] != r["v1"] else "")


def dans_transcription(r: dict, texte: str) -> bool:
    chap_chiffres = re.compile(rf"\b{r['chapitre']}\b")
    chap_lettres = en_lettres(r["chapitre"]) if r["chapitre"] < 200 else None
    for forme in formes_longues(r["livre"]):
        for m in re.finditer(rf"\b{re.escape(forme)}\b", texte):
            suite = texte[m.end(): m.end() + FENETRE]
            if chap_chiffres.search(suite) or (chap_lettres and re.search(rf"\b{chap_lettres}\b", suite)):
                return True
    return False


def verifier(resume_json: Path, transcription_json: Path, sortie: Path | None = None) -> dict:
    if not reglages.BIBLE_DB.exists():
        raise RuntimeError(f"Bible introuvable : {reglages.BIBLE_DB}. Lancer outils/creer_bible.py.")
    resume = lire_json(resume_json)
    segments = lire_json(transcription_json)["segments"]
    texte = normaliser(" ".join(s["texte"] for s in segments)).replace("-", " ")

    gardes, retires, vus = [], [], set()
    con = sqlite3.connect(reglages.BIBLE_DB)
    try:
        for brut in resume.get("versets", []):
            r = analyser(brut)
            if r is None:
                retires.append(f"{brut} (référence illisible)")
                continue
            ref = texte_reference(r)
            if ref in vus:
                continue
            vus.add(ref)
            if r["v1"] is None:
                existe = con.execute(
                    "SELECT 1 FROM versets WHERE livre=? AND chapitre=? LIMIT 1", (r["livre"], r["chapitre"])
                ).fetchone()
                lignes = []
            else:
                lignes = con.execute(
                    "SELECT verset, texte FROM versets WHERE livre=? AND chapitre=? AND verset BETWEEN ? AND ? ORDER BY verset",
                    (r["livre"], r["chapitre"], r["v1"], r["v2"]),
                ).fetchall()
                existe = len(lignes) == r["v2"] - r["v1"] + 1
            if not existe:
                retires.append(f"{ref} (n'existe pas dans la Bible)")
                continue
            if not dans_transcription(r, texte):
                retires.append(f"{ref} (absent de la transcription)")
                continue
            contenu = " ".join(f"{v}. {t.strip()}" for v, t in lignes) if 0 < len(lignes) <= VERSETS_MAX else ""
            gardes.append({"reference": ref, "texte": contenu})
    finally:
        con.close()

    resultat = {"versets": gardes, "retires": retires}
    if sortie:
        ecrire_json(sortie, resultat)
    return resultat


if __name__ == "__main__":
    r = verifier(Path(sys.argv[1]), Path(sys.argv[2]))
    for v in r["versets"]:
        print("gardé :", v["reference"])
    for v in r["retires"]:
        print("retiré :", v)
