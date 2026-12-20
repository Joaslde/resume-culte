"""Base SQLite des cultes et dossiers sur le disque."""
import json
import shutil
import sqlite3
import threading
from datetime import datetime
from pathlib import Path

from . import reglages

STATUTS = ("en_cours", "a_traiter", "transcription", "resume", "pret", "publie", "erreur")
_verrou = threading.Lock()


def _connexion() -> sqlite3.Connection:
    reglages.DOSSIER_DONNEES.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(reglages.BASE, timeout=30)
    con.row_factory = sqlite3.Row
    return con


def initialiser() -> None:
    with _verrou, _connexion() as con:
        con.execute(
            """CREATE TABLE IF NOT EXISTS cultes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date_culte TEXT NOT NULL,
                source TEXT NOT NULL,
                statut TEXT NOT NULL,
                etape TEXT,
                theme TEXT,
                theme_deduit INTEGER DEFAULT 0,
                resume TEXT,
                points_cles TEXT DEFAULT '[]',
                versets TEXT DEFAULT '[]',
                alertes TEXT DEFAULT '[]',
                erreur TEXT,
                wp_post_id INTEGER,
                cree_le TEXT NOT NULL,
                maj_le TEXT NOT NULL,
                orateur TEXT DEFAULT ''
            )"""
        )
        # Bases créées avant l'ajout de l'orateur
        if "orateur" not in {c["name"] for c in con.execute("PRAGMA table_info(cultes)")}:
            con.execute("ALTER TABLE cultes ADD COLUMN orateur TEXT DEFAULT ''")


def _maintenant() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _vers_dict(ligne: sqlite3.Row) -> dict:
    d = dict(ligne)
    for cle in ("points_cles", "versets", "alertes"):
        d[cle] = json.loads(d[cle] or "[]")
    d["theme_deduit"] = bool(d["theme_deduit"])
    return d


def dossier(culte_id: int) -> Path:
    p = reglages.DOSSIER_CULTES / f"{culte_id:05d}"
    p.mkdir(parents=True, exist_ok=True)
    return p


def creer(date_culte: str, source: str, statut: str, orateur: str = "") -> int:
    with _verrou, _connexion() as con:
        cur = con.execute(
            "INSERT INTO cultes (date_culte, source, statut, orateur, cree_le, maj_le) VALUES (?,?,?,?,?,?)",
            (date_culte, source, statut, orateur.strip(), _maintenant(), _maintenant()),
        )
        culte_id = cur.lastrowid
    dossier(culte_id)
    return culte_id


def lire(culte_id: int) -> dict | None:
    with _connexion() as con:
        ligne = con.execute("SELECT * FROM cultes WHERE id=?", (culte_id,)).fetchone()
    return _vers_dict(ligne) if ligne else None


def lister() -> list[dict]:
    with _connexion() as con:
        lignes = con.execute("SELECT * FROM cultes ORDER BY date_culte DESC, id DESC").fetchall()
    return [_vers_dict(l) for l in lignes]


def par_date(date_culte: str) -> list[dict]:
    with _connexion() as con:
        lignes = con.execute("SELECT * FROM cultes WHERE date_culte=?", (date_culte,)).fetchall()
    return [_vers_dict(l) for l in lignes]


def par_statut(*statuts: str) -> list[dict]:
    marques = ",".join("?" * len(statuts))
    with _connexion() as con:
        lignes = con.execute(f"SELECT * FROM cultes WHERE statut IN ({marques}) ORDER BY id", statuts).fetchall()
    return [_vers_dict(l) for l in lignes]


def modifier(culte_id: int, **champs) -> None:
    if not champs:
        return
    for cle in ("points_cles", "versets", "alertes"):
        if cle in champs and not isinstance(champs[cle], str):
            champs[cle] = json.dumps(champs[cle], ensure_ascii=False)
    if "theme_deduit" in champs:
        champs["theme_deduit"] = int(bool(champs["theme_deduit"]))
    champs["maj_le"] = _maintenant()
    colonnes = ", ".join(f"{c}=?" for c in champs)
    with _verrou, _connexion() as con:
        con.execute(f"UPDATE cultes SET {colonnes} WHERE id=?", (*champs.values(), culte_id))


def ajouter_alerte(culte_id: int, message: str) -> None:
    culte = lire(culte_id)
    if culte is None:
        return
    alertes = culte["alertes"]
    if message not in alertes:
        alertes.append(message)
        modifier(culte_id, alertes=alertes)


def supprimer(culte_id: int) -> None:
    with _verrou, _connexion() as con:
        con.execute("DELETE FROM cultes WHERE id=?", (culte_id,))
    shutil.rmtree(reglages.DOSSIER_CULTES / f"{culte_id:05d}", ignore_errors=True)


def _fichiers_audio(culte_id: int) -> list[Path]:
    d = dossier(culte_id)
    return [f for f in (d / "audio.wav", *d.glob("source.*"), *(d / "morceaux").glob("*.wav")) if f.exists()]


def taille_audio(culte_id: int) -> int:
    return sum(f.stat().st_size for f in _fichiers_audio(culte_id))


def supprimer_audio(culte_id: int) -> None:
    """Efface l'audio (assemblé, importé, morceaux). La transcription et le résumé restent."""
    for f in _fichiers_audio(culte_id):  # audio.wav d'abord : s'il est en cours d'écoute, rien n'est effacé
        f.unlink()
