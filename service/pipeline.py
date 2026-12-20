"""Enchaînement des étapes d'un culte, une à la fois, avec reprise après panne.

Chaque étape écrit son fichier dans le dossier du culte. Si le fichier existe déjà,
l'étape est sautée : après une panne, le traitement repart de la dernière étape terminée.

    audio.wav            assembler (enregistrement) ou convertir (import)
    voix.json            separer_voix
    langues.json         trier_langue
    transcription.json   transcrire
    resume.json          resumer (avec reperage.json et notes.json)
    versets.json         verifier_versets

Usage seul, sur un culte déjà créé : python -m service.pipeline 12
"""
import queue
import sys
import threading
import traceback

from . import enregistrer, stockage
from .audio import lire_json
from .progression import Suivi

ETAPES = [
    ("audio", "audio.wav", "transcription"),
    ("voix", "voix.json", "transcription"),
    ("langue", "langues.json", "transcription"),
    ("transcription", "transcription.json", "transcription"),
    ("resume", "resume.json", "resume"),
    ("versets", "versets.json", "resume"),
]


def _executer(nom: str, culte: dict, dossier, avancer):
    if nom == "audio":
        if culte["source"] == "enregistrement":
            enregistrer.assembler(culte["id"])
        else:
            sources = sorted(dossier.glob("source.*"))
            if not sources:
                raise RuntimeError("Fichier importé introuvable.")
            enregistrer.convertir(sources[0], dossier / "audio.wav")
    elif nom == "voix":
        from .separer_voix import separer
        separer(dossier / "audio.wav", dossier / "voix.json", avancer)
    elif nom == "langue":
        from .trier_langue import trier
        trier(dossier / "audio.wav", dossier / "voix.json", dossier / "langues.json", avancer)
    elif nom == "transcription":
        from .transcrire import transcrire
        transcrire(dossier / "audio.wav", dossier / "langues.json", dossier / "transcription.json", avancer)
    elif nom == "resume":
        from .resumer import resumer
        resumer(dossier / "transcription.json", dossier, avancer)
    elif nom == "versets":
        from .verifier_versets import verifier
        verifier(dossier / "resume.json", dossier / "transcription.json", dossier / "versets.json")


def _ranger_resultat(culte_id: int, dossier) -> None:
    resume = lire_json(dossier / "resume.json")
    versets = lire_json(dossier / "versets.json")
    for message in resume.get("alertes", []):
        stockage.ajouter_alerte(culte_id, message)
    for retire in versets["retires"]:
        stockage.ajouter_alerte(culte_id, f"Verset retiré : {retire}")
    if resume.get("theme_deduit"):
        stockage.ajouter_alerte(culte_id, "Thème non annoncé par le prédicateur : thème déduit.")
    stockage.modifier(
        culte_id,
        statut="pret",
        etape=None,
        erreur=None,
        theme=resume.get("theme"),
        theme_deduit=resume.get("theme_deduit", False),
        resume=resume.get("resume"),
        points_cles=resume.get("points_cles", []),
        versets=versets["versets"],
    )


def _a_faire(dossier) -> list[tuple[str, str]]:
    """Étapes restantes. Une fois la transcription faite, l'audio a pu être supprimé : on n'y revient pas."""
    transcrit = (dossier / "transcription.json").exists()
    return [
        (nom, statut)
        for nom, fichier, statut in ETAPES
        if not (dossier / fichier).exists() and not (transcrit and nom in ("audio", "voix", "langue"))
    ]


def _duree_audio(dossier) -> float:
    """Secondes d'audio, 0 si elle n'est pas encore connue (fichier importé pas encore converti)."""
    if (dossier / "audio.wav").exists():
        return enregistrer._duree_wav(dossier / "audio.wav")
    if (dossier / "voix.json").exists():
        return lire_json(dossier / "voix.json")["duree_s"]
    return sum(enregistrer._duree_wav(f) for f in (dossier / "morceaux").glob("*.wav"))


def traiter(culte_id: int, publier_suivi=lambda suivi: None) -> None:
    culte = stockage.lire(culte_id)
    if culte is None:
        return
    dossier = stockage.dossier(culte_id)
    etapes = _a_faire(dossier)
    suivi = Suivi([nom for nom, _ in etapes], _duree_audio(dossier))
    publier_suivi(suivi)
    for nom, statut in etapes:
        stockage.modifier(culte_id, statut=statut, etape=nom, erreur=None)
        suivi.commencer(nom)
        _executer(nom, culte, dossier, suivi.avancer)
        if nom == "audio":
            suivi.audio_s = _duree_audio(dossier)
        suivi.finir()
    _ranger_resultat(culte_id, dossier)


def refaire_resume(culte_id: int) -> None:
    """Efface le résumé pour le refaire (après changement de canevas ou de modèle)."""
    dossier = stockage.dossier(culte_id)
    for f in ("reperage.json", "notes.json", "resume.json", "versets.json"):
        (dossier / f).unlink(missing_ok=True)


class FileTraitement:
    """Un seul culte traité à la fois, dans un fil séparé du service."""

    def __init__(self):
        self._file: queue.Queue[int] = queue.Queue()
        self._attente: set[int] = set()
        self.en_cours: int | None = None
        self._suivi: Suivi | None = None
        threading.Thread(target=self._boucle, daemon=True).start()

    def ajouter(self, culte_id: int) -> None:
        if culte_id in self._attente or culte_id == self.en_cours:
            return
        self._attente.add(culte_id)
        self._file.put(culte_id)

    def _publier_suivi(self, suivi: Suivi) -> None:
        self._suivi = suivi

    def progression(self, culte_id: int) -> dict | None:
        suivi = self._suivi
        if culte_id == self.en_cours and suivi is not None:
            return suivi.etat()
        if culte_id in self._attente:
            return {"pourcent": 0, "texte": "En attente du culte précédent", "reste_s": None}
        return None

    def mettre_en_attente_inacheves(self) -> None:
        """Traitement coupé (PC éteint, mise à jour) : il attend un clic, pour ne pas gêner la régie."""
        for culte in stockage.par_statut("transcription", "resume"):
            stockage.modifier(culte["id"], statut="a_traiter", etape=None)

    def _boucle(self) -> None:
        while True:
            culte_id = self._file.get()
            self._attente.discard(culte_id)
            self.en_cours = culte_id
            try:
                traiter(culte_id, self._publier_suivi)
            except Exception as e:
                detail = traceback.format_exc()
                (stockage.dossier(culte_id) / "erreur.log").write_text(detail, encoding="utf-8")
                stockage.modifier(culte_id, statut="erreur", erreur=str(e)[:500])
            finally:
                self.en_cours = self._suivi = None


if __name__ == "__main__":
    stockage.initialiser()
    traiter(int(sys.argv[1]))
    print(stockage.lire(int(sys.argv[1]))["statut"])
