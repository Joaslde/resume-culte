"""Service local : API pour l'interface, enregistrement et file de traitement.

Tourne sans fenêtre (lancé au démarrage de Windows). Fermer la fenêtre de l'application
n'arrête ni l'enregistrement ni le traitement.

Lancement : python -m service.api
"""
import logging
import os
import shutil
import sys
from contextlib import asynccontextmanager
from datetime import date

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import diagnostic, enregistrer, micros, publier, reglages, stockage
from .audio import lire_json
from .pipeline import FileTraitement, refaire_resume

ESPACE_MIN_GO = 50
journal = logging.getLogger("resume-culte")

file_traitement: FileTraitement | None = None
enregistreur: enregistrer.Enregistreur | None = None
ecoute = micros.Ecoute()


@asynccontextmanager
async def cycle(_app: FastAPI):
    global file_traitement, enregistreur
    stockage.initialiser()
    file_traitement = FileTraitement()
    enregistreur = enregistrer.Enregistreur(au_terme=file_traitement.ajouter)
    enregistreur.reprendre_au_demarrage()
    file_traitement.reprendre_inacheves()
    journal.info("Service démarré sur le port %s", reglages.PORT)
    yield
    ecoute.arreter()
    if enregistreur.etat()["en_cours"]:
        # Arrêt du service (extinction de Windows) : le culte reste « en cours » et reprendra.
        enregistreur._arret_demande = True
        enregistreur._arreter_ffmpeg()


app = FastAPI(title="Résumé du culte", lifespan=cycle)


def _culte_ou_404(culte_id: int) -> dict:
    culte = stockage.lire(culte_id)
    if culte is None:
        raise HTTPException(404, "Culte introuvable.")
    return culte


# Système et enregistrement


@app.get("/api/systeme")
def systeme():
    libre_go = shutil.disk_usage(reglages.DOSSIER_DONNEES if reglages.DOSSIER_DONNEES.exists() else reglages.RACINE).free / 1e9
    return {
        "espace_libre_go": round(libre_go, 1),
        "espace_faible": libre_go < ESPACE_MIN_GO,
        "publication_active": publier.active(),
        "traitement_en_cours": file_traitement.en_cours if file_traitement else None,
        "modele_resume": reglages.MODELE_RESUME,
    }


@app.get("/api/enregistrement")
def etat_enregistrement():
    return enregistreur.etat()


class Demarrage(BaseModel):
    orateur: str = ""


@app.post("/api/enregistrement/demarrer")
def demarrer(d: Demarrage):
    ecoute.arreter()
    try:
        culte_id = enregistreur.demarrer(orateur=d.orateur)
    except Exception as e:
        raise HTTPException(400, str(e))
    return {"culte_id": culte_id}


@app.post("/api/enregistrement/terminer")
def terminer():
    return {"culte_id": enregistreur.terminer("manuel")}


@app.get("/api/micros")
def liste_micros():
    noms = micros.lister_entrees()
    return {"micros": noms, "choisi": micros.choisi(), "actuel": micros.retrouver(micros.choisi(), noms)}


class ChoixMicro(BaseModel):
    nom: str


@app.post("/api/micro")
def choisir_micro(c: ChoixMicro):
    if c.nom not in micros.lister_entrees():
        raise HTTPException(400, "Ce micro n'est plus branché.")
    micros.choisir(c.nom)
    enregistreur.changer_micro()
    return {"actuel": c.nom}


@app.get("/api/niveau")
def niveau():
    """Niveau du son en direct : celui de l'enregistrement, sinon celui du micro choisi."""
    etat = enregistreur.etat()
    if etat["en_cours"]:
        return {"niveau_db": etat["niveau_db"], "erreur": None}
    nom = micros.actuel()
    if nom is None:
        return {"niveau_db": -100.0, "erreur": "Le micro choisi n'est pas branché."}
    return ecoute.niveau(nom)


# Cultes


@app.get("/api/cultes")
def lister():
    return [
        {k: c[k] for k in ("id", "date_culte", "statut", "etape", "theme", "source", "erreur", "orateur")}
        | {"progression": file_traitement.progression(c["id"])}
        for c in stockage.lister()
    ]


@app.get("/api/cultes/{culte_id}")
def fiche(culte_id: int):
    culte = _culte_ou_404(culte_id)
    dossier = stockage.dossier(culte_id)
    f = dossier / "transcription.json"
    culte["transcription"] = lire_json(f)["segments"] if f.exists() else []
    culte["audio"] = (dossier / "audio.wav").exists()
    culte["audio_mo"] = round(stockage.taille_audio(culte_id) / 1e6, 1)
    culte["audio_supprimable"] = culte["audio_mo"] > 0 and f.exists() and culte["statut"] in ("pret", "publie", "erreur")
    return culte


@app.get("/api/cultes/{culte_id}/diagnostic")
def texte_diagnostic(culte_id: int):
    _culte_ou_404(culte_id)
    return {"texte": diagnostic.composer(stockage.dossier(culte_id))}


class Modification(BaseModel):
    orateur: str | None = None
    theme: str | None = None
    resume: str | None = None
    points_cles: list[str] | None = None


@app.put("/api/cultes/{culte_id}")
def modifier(culte_id: int, m: Modification):
    _culte_ou_404(culte_id)
    stockage.modifier(culte_id, **{k: v for k, v in m.model_dump().items() if v is not None})
    return stockage.lire(culte_id)


@app.get("/api/cultes/{culte_id}/audio")
def audio(culte_id: int):
    f = stockage.dossier(culte_id) / "audio.wav"
    if not f.exists():
        raise HTTPException(404, "Audio pas encore assemblé.")
    return FileResponse(f, media_type="audio/wav")


@app.delete("/api/cultes/{culte_id}/audio")
def supprimer_audio(culte_id: int):
    if not fiche(culte_id)["audio_supprimable"]:
        raise HTTPException(400, "L'audio est encore nécessaire : attendre la fin de la transcription.")
    try:
        stockage.supprimer_audio(culte_id)
    except PermissionError:
        raise HTTPException(409, "L'audio est en cours d'écoute. Le mettre en pause et réessayer.")
    return {"ok": True}


@app.post("/api/cultes/import")
def importer(fichier: UploadFile = File(...), date_culte: str = Form(...), mode: str = Form(""), orateur: str = Form("")):
    try:
        date.fromisoformat(date_culte)
    except ValueError:
        raise HTTPException(400, "Date invalide.")
    existants = stockage.par_date(date_culte)
    if existants and mode not in ("remplacer", "ajouter"):
        raise HTTPException(409, {"message": "Un culte existe déjà à cette date.", "existants": [c["id"] for c in existants]})
    if mode == "remplacer":
        for c in existants:
            if c["statut"] == "en_cours":
                raise HTTPException(400, "Le culte de cette date est en cours d'enregistrement.")
            stockage.supprimer(c["id"])
    extension = (fichier.filename or "").rsplit(".", 1)[-1].lower()[:5] or "bin"
    culte_id = stockage.creer(date_culte, "import", "transcription", orateur)
    with open(stockage.dossier(culte_id) / f"source.{extension}", "wb") as sortie:
        shutil.copyfileobj(fichier.file, sortie, length=1024 * 1024)
    file_traitement.ajouter(culte_id)
    return {"culte_id": culte_id}


class Relance(BaseModel):
    refaire_resume: bool = False


@app.post("/api/cultes/{culte_id}/relancer")
def relancer(culte_id: int, r: Relance):
    culte = _culte_ou_404(culte_id)
    if culte["statut"] == "en_cours":
        raise HTTPException(400, "Le culte est en cours d'enregistrement.")
    if r.refaire_resume:
        refaire_resume(culte_id)
    stockage.modifier(culte_id, statut="transcription", erreur=None)
    file_traitement.ajouter(culte_id)
    return {"ok": True}


@app.post("/api/cultes/{culte_id}/publier")
def publier_culte(culte_id: int):
    culte = _culte_ou_404(culte_id)
    try:
        return publier.publier(culte)
    except RuntimeError as e:
        raise HTTPException(503, str(e))


# Interface (fichiers statiques), montée après les routes de l'API
app.mount("/", StaticFiles(directory=reglages.RACINE / "interface", html=True), name="interface")


def main() -> None:
    import uvicorn

    reglages.DOSSIER_DONNEES.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=reglages.DOSSIER_DONNEES / "service.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        encoding="utf-8",
    )
    if sys.stdout is None:  # lancé avec pythonw : pas de console
        sys.stdout = sys.stderr = open(reglages.DOSSIER_DONNEES / "service.log", "a", encoding="utf-8")
    (reglages.DOSSIER_DONNEES / "service.pid").write_text(str(os.getpid()))
    uvicorn.run(app, host="127.0.0.1", port=reglages.PORT, log_config=None)


if __name__ == "__main__":
    main()
