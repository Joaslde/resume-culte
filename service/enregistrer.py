"""Enregistrement par morceaux avec FFmpeg, reprise après coupure, arrêt automatique.

FFmpeg a deux sorties :
1. des morceaux WAV de 30 s (16 kHz, mono) dans donnees/cultes/NNNNN/morceaux/
2. un flux brut à 8 kHz lu en direct pour le niveau du son et la détection du silence.

Usage en ligne de commande (phase 2) :
    python -m service.enregistrer --lister
    python -m service.enregistrer --essai 300
"""
import argparse
import json
import math
import re
import subprocess
import sys
import threading
import time
from array import array
from datetime import datetime, timedelta
from pathlib import Path

from . import reglages, stockage

TAUX_NIVEAU = 8000
OCTETS_DEMI_SECONDE = TAUX_NIVEAU  # 0,5 s en 16 bits mono = 8000 octets

# Blocage de la mise en veille (Windows)
ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001


def _bloquer_veille(actif: bool) -> None:
    if sys.platform != "win32":
        return
    import ctypes

    etat = ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if actif else 0)
    ctypes.windll.kernel32.SetThreadExecutionState(etat)


def lister_entrees() -> list[str]:
    """Noms des entrées son DirectShow connues de FFmpeg."""
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-list_devices", "true", "-f", "dshow", "-i", "dummy"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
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
    return noms


def _niveau_db(octets: bytes) -> float:
    echantillons = array("h")
    echantillons.frombytes(octets[: len(octets) - len(octets) % 2])
    if not echantillons:
        return -100.0
    carre = sum(e * e for e in echantillons) / len(echantillons)
    if carre <= 0:
        return -100.0
    return 20 * math.log10(math.sqrt(carre) / 32768)


def _lire_etat(dossier: Path) -> dict:
    f = dossier / "etat.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def _ecrire_etat(dossier: Path, etat: dict) -> None:
    f = dossier / "etat.json"
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(etat, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(f)


class Enregistreur:
    """Un seul enregistrement à la fois. `au_terme(culte_id)` lance le traitement."""

    def __init__(self, au_terme):
        self.au_terme = au_terme
        self.processus: subprocess.Popen | None = None
        self.culte_id: int | None = None
        self.debut: datetime | None = None
        self.niveau_db = -100.0
        self.dernier_son = 0.0
        self.dernier_signal = 0.0
        self.alerte: str | None = None
        self._arret_demande = False
        self._verrou = threading.Lock()

    # Informations pour l'interface

    def etat(self) -> dict:
        en_cours = self.culte_id is not None
        return {
            "en_cours": en_cours,
            "culte_id": self.culte_id,
            "debut": self.debut.isoformat(timespec="seconds") if self.debut else None,
            "duree_s": int((datetime.now() - self.debut).total_seconds()) if en_cours and self.debut else 0,
            "niveau_db": round(self.niveau_db, 1) if en_cours else None,
            "alerte": self.alerte if en_cours else None,
            "entree_son": reglages.ENTREE_SON,
        }

    # Démarrage et arrêt

    def demarrer(self, date_culte: str | None = None) -> int:
        with self._verrou:
            if self.culte_id is not None:
                return self.culte_id
            if not reglages.ENTREE_SON:
                raise RuntimeError("Aucune entrée son dans le fichier .env (ENTREE_SON).")
            date_culte = date_culte or datetime.now().date().isoformat()
            culte_id = stockage.creer(date_culte, "enregistrement", "en_cours")
            dossier = stockage.dossier(culte_id)
            self.debut = datetime.now()
            _ecrire_etat(dossier, {"debut": self.debut.isoformat(timespec="seconds"), "statut": "en_cours", "reprises": []})
            self.culte_id = culte_id
            self._lancer()
            return culte_id

    def terminer(self, raison: str = "manuel") -> int | None:
        with self._verrou:
            culte_id = self.culte_id
            if culte_id is None:
                return None
            self._arret_demande = True
            self._arreter_ffmpeg()
            dossier = stockage.dossier(culte_id)
            etat = _lire_etat(dossier)
            etat.update(statut="termine", fin=datetime.now().isoformat(timespec="seconds"), raison_fin=raison)
            _ecrire_etat(dossier, etat)
            if raison == "silence":
                stockage.ajouter_alerte(culte_id, f"Arrêt automatique : {reglages.ARRET_SILENCE_MIN} min sans son.")
            elif raison == "duree_max":
                stockage.ajouter_alerte(culte_id, f"Arrêt automatique : durée maximale de {reglages.DUREE_MAX_MIN} min atteinte.")
            stockage.modifier(culte_id, statut="transcription", etape="assembler")
            self.culte_id, self.debut, self.alerte = None, None, None
        self.au_terme(culte_id)
        return culte_id

    def reprendre_au_demarrage(self) -> None:
        """Après une coupure : reprendre le culte en cours s'il a moins de REPRISE_MAX_H heures."""
        a_reprendre = None
        for culte in stockage.par_statut("en_cours"):
            dossier = stockage.dossier(culte["id"])
            etat = _lire_etat(dossier)
            debut = datetime.fromisoformat(etat["debut"]) if etat.get("debut") else None
            recent = debut and datetime.now() - debut < timedelta(hours=reglages.REPRISE_MAX_H)
            if recent and a_reprendre is None:
                a_reprendre = (culte["id"], debut, dossier, etat)
            else:
                stockage.ajouter_alerte(culte["id"], "Enregistrement interrompu et non repris : traité tel quel.")
                etat.update(statut="termine", raison_fin="coupure")
                _ecrire_etat(dossier, etat)
                stockage.modifier(culte["id"], statut="transcription", etape="assembler")
                self.au_terme(culte["id"])
        if a_reprendre:
            culte_id, debut, dossier, etat = a_reprendre
            morceaux = sorted((dossier / "morceaux").glob("*.wav"))
            if morceaux:
                coupure = datetime.fromtimestamp(morceaux[-1].stat().st_mtime)
                etat.setdefault("reprises", []).append({
                    "coupure": coupure.isoformat(timespec="seconds"),
                    "reprise": datetime.now().isoformat(timespec="seconds"),
                })
                _ecrire_etat(dossier, etat)
                stockage.ajouter_alerte(
                    culte_id, f"Coupure de {coupure:%H:%M} à {datetime.now():%H:%M}, enregistrement repris."
                )
            with self._verrou:
                self.culte_id, self.debut = culte_id, debut
                self._lancer()

    # FFmpeg

    def _commande(self, dossier_morceaux: Path) -> list[str]:
        motif = str(dossier_morceaux / "%Y%m%d-%H%M%S.wav")
        return [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "dshow", "-audio_buffer_size", "50", "-i", f"audio={reglages.ENTREE_SON}",
            "-map", "0:a", "-ac", "1", "-ar", str(reglages.TAUX), "-c:a", "pcm_s16le",
            "-f", "segment", "-segment_time", str(reglages.DUREE_MORCEAU_S),
            "-reset_timestamps", "1", "-strftime", "1", motif,
            "-map", "0:a", "-ac", "1", "-ar", str(TAUX_NIVEAU), "-f", "s16le", "pipe:1",
        ]

    def _lancer(self) -> None:
        dossier_morceaux = stockage.dossier(self.culte_id) / "morceaux"
        dossier_morceaux.mkdir(exist_ok=True)
        self._arret_demande = False
        maintenant = time.monotonic()
        self.dernier_son = self.dernier_signal = maintenant
        self.alerte = None
        drapeaux = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        self.processus = subprocess.Popen(
            self._commande(dossier_morceaux),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            creationflags=drapeaux,
        )
        threading.Thread(target=self._lire_niveau, args=(self.processus,), daemon=True).start()
        threading.Thread(target=self._surveiller, args=(self.processus,), daemon=True).start()

    def _arreter_ffmpeg(self) -> None:
        p = self.processus
        if p is None or p.poll() is not None:
            return
        try:
            p.stdin.write(b"q")
            p.stdin.flush()
            p.wait(timeout=15)
        except Exception:
            p.terminate()
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()

    def _lire_niveau(self, p: subprocess.Popen) -> None:
        while True:
            octets = p.stdout.read(OCTETS_DEMI_SECONDE)
            if not octets:
                return
            db = _niveau_db(octets)
            self.niveau_db = db
            maintenant = time.monotonic()
            if db > reglages.SEUIL_SON_DB:
                self.dernier_son = maintenant
            if db > reglages.SEUIL_AUCUN_SON_DB:
                self.dernier_signal = maintenant
                if self.alerte and self.alerte.startswith("Aucun son"):
                    self.alerte = None

    def _surveiller(self, p: subprocess.Popen) -> None:
        _bloquer_veille(True)
        try:
            while True:
                time.sleep(2)
                if self._arret_demande:
                    return
                maintenant = time.monotonic()
                if p.poll() is not None:
                    erreur = p.stderr.read().decode("utf-8", "replace")[-300:] if p.stderr else ""
                    self.alerte = "L'enregistrement s'est arrêté, nouvelle tentative. " + erreur.strip()
                    time.sleep(10)
                    with self._verrou:
                        if not self._arret_demande and self.culte_id is not None:
                            self._lancer()
                    return
                if maintenant - self.dernier_signal > 15:
                    self.alerte = "Aucun son n'arrive : vérifier l'entrée son et la console."
                if maintenant - self.dernier_son > reglages.ARRET_SILENCE_MIN * 60:
                    threading.Thread(target=self.terminer, args=("silence",), daemon=True).start()
                    return
                if self.debut and datetime.now() - self.debut > timedelta(minutes=reglages.DUREE_MAX_MIN):
                    threading.Thread(target=self.terminer, args=("duree_max",), daemon=True).start()
                    return
        finally:
            _bloquer_veille(False)


# Assemblage des morceaux


def _debut_morceau(f: Path) -> datetime | None:
    try:
        return datetime.strptime(f.stem, "%Y%m%d-%H%M%S")
    except ValueError:
        return None


def _duree_wav(f: Path) -> float:
    octets = max(0, f.stat().st_size - 44)
    return octets / (2 * reglages.TAUX)


def assembler(culte_id: int) -> Path:
    """Colle les morceaux dans l'ordre en un seul audio.wav et note les trous."""
    dossier = stockage.dossier(culte_id)
    sortie = dossier / "audio.wav"
    morceaux = [f for f in sorted((dossier / "morceaux").glob("*.wav")) if f.stat().st_size > 1024]
    if not morceaux:
        raise RuntimeError("Aucun morceau audio enregistré.")
    precedent_fin = None
    for f in morceaux:
        debut = _debut_morceau(f)
        if debut and precedent_fin:
            trou = (debut - precedent_fin).total_seconds()
            if trou > 5:
                stockage.ajouter_alerte(
                    culte_id, f"Trou de {trou / 60:.1f} min dans l'enregistrement entre {precedent_fin:%H:%M:%S} et {debut:%H:%M:%S}."
                )
        if debut:
            precedent_fin = debut + timedelta(seconds=_duree_wav(f))
    liste = dossier / "morceaux.txt"
    liste.write_text("".join(f"file '{f.as_posix()}'\n" for f in morceaux), encoding="utf-8")
    tmp = dossier / "audio.tmp.wav"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(liste),
         "-ac", "1", "-ar", str(reglages.TAUX), "-c:a", "pcm_s16le", str(tmp)],
        check=True,
    )
    tmp.replace(sortie)
    return sortie


def convertir(source: Path, sortie: Path) -> Path:
    """Fichier importé (audio ou vidéo) vers WAV 16 kHz mono."""
    tmp = sortie.with_suffix(".tmp.wav")
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(source), "-vn",
         "-ac", "1", "-ar", str(reglages.TAUX), "-c:a", "pcm_s16le", str(tmp)],
        check=True,
    )
    tmp.replace(sortie)
    return sortie


def _essai(secondes: int) -> None:
    sortie = reglages.DOSSIER_DONNEES / f"essai-{datetime.now():%Y%m%d-%H%M%S}.wav"
    sortie.parent.mkdir(parents=True, exist_ok=True)
    print(f"Enregistrement de {secondes} s depuis « {reglages.ENTREE_SON} » vers {sortie}")
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-f", "dshow", "-i", f"audio={reglages.ENTREE_SON}",
         "-t", str(secondes), "-ac", "1", "-ar", str(reglages.TAUX), str(sortie)],
        check=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Prise de son")
    parser.add_argument("--lister", action="store_true", help="liste les entrées son")
    parser.add_argument("--essai", type=int, metavar="SECONDES", help="enregistre un fichier d'essai")
    args = parser.parse_args()
    if args.lister:
        for nom in lister_entrees():
            print(nom)
    elif args.essai:
        _essai(args.essai)
    else:
        parser.print_help()
