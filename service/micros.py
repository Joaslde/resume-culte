"""Micros : liste, choix fait dans l'application, niveau du son en direct.

Le choix est gardé dans donnees/micro.json et passe avant ENTREE_SON du fichier .env.
Windows ajoute parfois un numéro au nom (« 7- USB Audio Device ») et le change quand le micro
est rebranché sur une autre prise : le micro est alors retrouvé sans tenir compte de ce numéro.
"""
import json
import math
import re
import subprocess
import sys
import threading
import time
from array import array

from . import reglages

TAUX_NIVEAU = 8000
OCTETS_NIVEAU = TAUX_NIVEAU * 2 // 10  # 0,1 s en 16 bits mono
SANS_FENETRE = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

_derniere_liste: list[str] = []


def lister_entrees() -> list[str]:
    """Noms des entrées son DirectShow connues de FFmpeg."""
    global _derniere_liste
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-list_devices", "true", "-f", "dshow", "-i", "dummy"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        stdin=subprocess.DEVNULL, creationflags=SANS_FENETRE, timeout=20,
    )
    noms, section_audio = [], False
    for ligne in r.stderr.splitlines():
        if "DirectShow audio devices" in ligne:
            section_audio = True
            continue
        if "DirectShow video devices" in ligne:
            section_audio = False
            continue
        if "Alternative name" in ligne:
            continue
        m = re.search(r'"(.+?)"(\s*\((audio|video|none)\))?', ligne)
        if not m:
            continue
        type_ = m.group(3)
        if type_ == "audio" or (type_ is None and section_audio):
            noms.append(m.group(1))
    _derniere_liste = noms
    return noms


def choisi() -> str:
    try:
        nom = json.loads((reglages.DOSSIER_DONNEES / "micro.json").read_text(encoding="utf-8")).get("nom")
    except (OSError, ValueError, AttributeError):
        nom = None
    return nom or reglages.ENTREE_SON


def choisir(nom: str) -> None:
    reglages.DOSSIER_DONNEES.mkdir(parents=True, exist_ok=True)
    f = reglages.DOSSIER_DONNEES / "micro.json"
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps({"nom": nom}, ensure_ascii=False), encoding="utf-8")
    tmp.replace(f)


def _sans_numero(nom: str) -> str:
    return re.sub(r"\(\d+-\s*", "(", nom)


def retrouver(nom: str, noms: list[str]) -> str | None:
    """Nom actuel du micro choisi, ou None s'il est débranché (ou si deux micros se confondent)."""
    if nom in noms:
        return nom
    proches = [n for n in noms if _sans_numero(n) == _sans_numero(nom)]
    return proches[0] if nom and len(proches) == 1 else None


def actuel(relire: bool = False) -> str | None:
    noms = lister_entrees() if relire or not _derniere_liste else _derniere_liste
    return retrouver(choisi(), noms)


def entree_ffmpeg(nom: str) -> list[str]:
    return ["-f", "dshow", "-audio_buffer_size", "50", "-i", f"audio={nom}"]


def sortie_niveau() -> list[str]:
    """Flux brut lu en direct. Sans flush_packets, FFmpeg l'envoie par paquets de 2 s."""
    return ["-map", "0:a", "-ac", "1", "-ar", str(TAUX_NIVEAU), "-flush_packets", "1", "-f", "s16le", "pipe:1"]


def niveau_db(octets: bytes) -> float:
    echantillons = array("h")
    echantillons.frombytes(octets[: len(octets) - len(octets) % 2])
    if not echantillons:
        return -100.0
    carre = sum(e * e for e in echantillons) / len(echantillons)
    return 20 * math.log10(math.sqrt(carre) / 32768) if carre > 0 else -100.0


class Ecoute:
    """Niveau d'un micro hors enregistrement. Rien n'est gardé.

    S'arrête seule quand l'interface ne demande plus le niveau depuis 5 s.
    """

    def __init__(self):
        self._verrou = threading.Lock()
        self._processus: subprocess.Popen | None = None
        self._nom: str | None = None
        self._niveau = -100.0
        self._dernier_appel = 0.0
        self._derniere_donnee = 0.0

    def niveau(self, nom: str) -> dict:
        with self._verrou:
            maintenant = time.monotonic()
            self._dernier_appel = maintenant
            muet = maintenant - self._derniere_donnee > 5
            if self._processus is None or nom != self._nom or muet:
                self._fermer()
                self._demarrer(nom)
            repond = self._processus.poll() is None
            return {"niveau_db": round(self._niveau, 1), "erreur": None if repond else "Ce micro ne répond pas."}

    def arreter(self) -> None:
        with self._verrou:
            self._fermer()

    def _fermer(self) -> None:
        p, self._processus = self._processus, None
        if p is not None:
            if p.poll() is None:
                p.kill()
            p.wait(timeout=5)

    def _demarrer(self, nom: str) -> None:
        self._nom, self._niveau, self._derniere_donnee = nom, -100.0, time.monotonic()
        p = self._processus = subprocess.Popen(
            ["ffmpeg", "-hide_banner", "-loglevel", "quiet", *entree_ffmpeg(nom), *sortie_niveau()],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=SANS_FENETRE,
        )
        threading.Thread(target=self._lire, args=(p,), daemon=True).start()
        threading.Thread(target=self._veiller, args=(p,), daemon=True).start()

    def _lire(self, p: subprocess.Popen) -> None:
        while octets := p.stdout.read(OCTETS_NIVEAU):
            if p is not self._processus:
                break
            self._niveau = niveau_db(octets)
            self._derniere_donnee = time.monotonic()
        p.stdout.close()

    def _veiller(self, p: subprocess.Popen) -> None:
        while p is self._processus:
            time.sleep(1)
            with self._verrou:
                if p is self._processus and time.monotonic() - self._dernier_appel > 5:
                    self._fermer()
