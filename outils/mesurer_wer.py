"""Mesure la précision d'une transcription par rapport à une transcription faite à la main.

Donne le nombre de mots faux sur 100 (taux d'erreur de mots) et compare les références bibliques.
Objectif du projet : moins de 10 mots faux sur 100, aucune référence biblique fausse.

Usage :
    python outils/mesurer_wer.py reference.txt transcription.json [debut_s fin_s]
    python outils/mesurer_wer.py reference.txt transcription.txt

La référence est un texte brut couvrant le même extrait (par exemple 10 minutes).
Avec un fichier .json, debut_s et fin_s limitent la comparaison à cet extrait.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from service.livres import normaliser  # noqa: E402
from service.verifier_versets import analyser, texte_reference  # noqa: E402


def mots(texte: str) -> list[str]:
    t = normaliser(texte).replace("-", " ").replace("'", " ")
    t = re.sub(r"[^\w\s]", " ", t)
    return t.split()


def distance(ref: list[str], hyp: list[str]) -> tuple[int, int, int]:
    """Substitutions, suppressions, insertions (distance de Levenshtein sur les mots)."""
    precedente = [(j, 0, 0, j) for j in range(len(hyp) + 1)]  # (coût, sub, sup, ins)
    for i in range(1, len(ref) + 1):
        courante = [(i, 0, i, 0)]
        for j in range(1, len(hyp) + 1):
            if ref[i - 1] == hyp[j - 1]:
                courante.append(precedente[j - 1])
                continue
            s, d, n = precedente[j - 1], precedente[j], courante[j - 1]
            choix = min(
                (s[0] + 1, s[1] + 1, s[2], s[3]),
                (d[0] + 1, d[1], d[2] + 1, d[3]),
                (n[0] + 1, n[1], n[2], n[3] + 1),
            )
            courante.append(choix)
        precedente = courante
    _, sub, sup, ins = precedente[-1]
    return sub, sup, ins


_REF_DANS_TEXTE = re.compile(r"((?:[1-3]\s*)?[A-ZÉÈÀÂÎÔa-zéèàâîôûç]+\s+\d+\s*[:.,]\s*\d+(?:\s*-\s*\d+)?)")


def references(texte: str) -> set[str]:
    trouvees = set()
    for m in _REF_DANS_TEXTE.finditer(texte):
        r = analyser(m.group(1))
        if r:
            trouvees.add(texte_reference(r))
    return trouvees


def lire_hypothese(f: Path, debut: float | None, fin: float | None) -> str:
    if f.suffix == ".json":
        segments = json.loads(f.read_text(encoding="utf-8"))["segments"]
        if debut is not None:
            segments = [s for s in segments if s["debut"] >= debut and s["fin"] <= fin]
        return " ".join(s["texte"] for s in segments)
    texte = f.read_text(encoding="utf-8")
    return re.sub(r"^\[[\d:]+\]\s*[^:]+:\s*", "", texte, flags=re.M)


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    ref_texte = Path(sys.argv[1]).read_text(encoding="utf-8")
    debut = float(sys.argv[3]) if len(sys.argv) > 4 else None
    fin = float(sys.argv[4]) if len(sys.argv) > 4 else None
    hyp_texte = lire_hypothese(Path(sys.argv[2]), debut, fin)

    ref, hyp = mots(ref_texte), mots(hyp_texte)
    sub, sup, ins = distance(ref, hyp)
    taux = 100 * (sub + sup + ins) / max(1, len(ref))
    print(f"Mots de référence : {len(ref)}")
    print(f"Substitutions {sub}, oublis {sup}, ajouts {ins}")
    print(f"Mots faux sur 100 : {taux:.1f} ({'objectif atteint' if taux < 10 else 'objectif non atteint'})")

    r_ref, r_hyp = references(ref_texte), references(hyp_texte)
    if r_ref or r_hyp:
        print(f"Références trouvées : {len(r_ref & r_hyp)} / {len(r_ref)}")
        for r in sorted(r_ref - r_hyp):
            print("  manquante :", r)
        for r in sorted(r_hyp - r_ref):
            print("  fausse ou en trop :", r)


if __name__ == "__main__":
    main()
