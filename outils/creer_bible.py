"""Crée la base SQLite de la Bible Louis Segond 1910 (lancé par installer.bat).

Source : getbible.net, module LS1910 distribué par CrossWire (texte de 1910, domaine public).
Usage : python outils/creer_bible.py [fichier.json]
Sans fichier, le JSON est téléchargé.
"""
import json
import sqlite3
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from service import reglages  # noqa: E402

URL = "https://api.getbible.net/v2/ls1910.json"


def main() -> None:
    if len(sys.argv) > 1:
        donnees = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    else:
        print("Téléchargement de la Louis Segond 1910...")
        # Le site répond 403 au nom de client par défaut de Python (Python-urllib)
        requete = urllib.request.Request(URL, headers={"User-Agent": "resume-culte/1.0"})
        with urllib.request.urlopen(requete, timeout=300) as r:
            donnees = json.loads(r.read().decode("utf-8"))

    cible = reglages.BIBLE_DB
    cible.parent.mkdir(parents=True, exist_ok=True)
    tmp = cible.with_suffix(".tmp")
    tmp.unlink(missing_ok=True)
    con = sqlite3.connect(tmp)
    con.execute("CREATE TABLE versets (livre INTEGER, nom TEXT, chapitre INTEGER, verset INTEGER, texte TEXT)")
    nb = 0
    for livre in donnees["books"]:
        for chapitre in livre["chapters"]:
            for v in chapitre["verses"]:
                con.execute(
                    "INSERT INTO versets VALUES (?,?,?,?,?)",
                    (int(livre["nr"]), livre["name"], int(v["chapter"]), int(v["verse"]), v["text"].strip()),
                )
                nb += 1
    con.execute("CREATE INDEX idx_ref ON versets (livre, chapitre, verset)")
    con.commit()
    con.close()
    tmp.replace(cible)
    print(f"{nb} versets enregistrés dans {cible}")
    if nb < 31000:
        print("Attention : nombre de versets inattendu (environ 31 100 attendus).")


if __name__ == "__main__":
    main()
