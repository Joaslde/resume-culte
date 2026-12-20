"""Étape 4 : repérer le message, prendre des notes, rédiger le résumé (Ollama local).

Trois passages courts, chacun sauvegardé :
    reperage.json  catégorie de chaque bloc de 5 min
    notes.json     notes de chaque bloc du message
    resume.json    thème, résumé, points clés, versets

Les segments marqués peu sûrs ne sont jamais montrés au modèle : ils ne peuvent pas être cités.

Usage seul : python -m service.resumer transcription.json dossier_sortie
"""
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from . import reglages
from .audio import ecrire_json, lire_json

CATEGORIES = ["louange", "priere", "annonces", "offrande", "message", "autre"]

SCHEMA_REPERAGE = {
    "type": "object",
    "properties": {"categorie": {"type": "string", "enum": CATEGORIES}},
    "required": ["categorie"],
}
SCHEMA_NOTES = {
    "type": "object",
    "properties": {
        "theme_annonce": {"type": "string"},
        "idees": {"type": "array", "items": {"type": "string"}},
        "exemples": {"type": "array", "items": {"type": "string"}},
        "applications": {"type": "array", "items": {"type": "string"}},
        "versets": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["theme_annonce", "idees", "exemples", "applications", "versets"],
}
_PARTIES = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {"titre": {"type": "string"}, "texte": {"type": "string"}},
        "required": ["titre", "texte"],
    },
}
SCHEMA_RESUME = {
    "type": "object",
    "properties": {
        "theme": {"type": "string"},
        "theme_deduit": {"type": "boolean"},
        "introduction": {"type": "string"},
        "idees": _PARTIES,
        "histoires": _PARTIES,
        "application": {"type": "string"},
        "points_cles": {"type": "array", "items": {"type": "string"}},
        "versets": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["theme", "theme_deduit", "introduction", "idees", "histoires", "application", "points_cles", "versets"],
}


class ErreurResume(RuntimeError):
    pass


# Ollama


def _requete(chemin: str, corps: dict | None = None, delai: int = 900) -> dict:
    donnees = json.dumps(corps).encode("utf-8") if corps is not None else None
    req = urllib.request.Request(
        reglages.OLLAMA_URL + chemin,
        data=donnees,
        headers={"Content-Type": "application/json"},
        method="POST" if corps is not None else "GET",
    )
    with urllib.request.urlopen(req, timeout=delai) as r:
        return json.loads(r.read().decode("utf-8"))


def assurer_ollama() -> None:
    """Vérifie qu'Ollama répond, sinon lance `ollama serve` sans fenêtre."""
    try:
        _requete("/api/version", delai=5)
        return
    except (urllib.error.URLError, OSError):
        pass
    drapeaux = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    subprocess.Popen(["ollama", "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=drapeaux)
    for _ in range(30):
        time.sleep(2)
        try:
            _requete("/api/version", delai=5)
            return
        except (urllib.error.URLError, OSError):
            continue
    raise ErreurResume("Ollama ne répond pas à " + reglages.OLLAMA_URL)


def _exemple() -> list[dict]:
    """Résumé modèle validé par l'église, montré comme un échange déjà fait. Facultatif."""
    f = reglages.DOSSIER_CONSIGNES / "exemple_resume.json"
    if not f.exists():
        return []
    ex = lire_json(f)
    return [
        {"role": "user", "content": json.dumps(ex["entree"], ensure_ascii=False, indent=1)},
        {"role": "assistant", "content": json.dumps(ex["sortie"], ensure_ascii=False)},
    ]


def _discuter(consigne: str, texte: str, schema: dict, exemple: list[dict] | None = None) -> dict:
    corps = {
        "model": reglages.MODELE_RESUME,
        "messages": [{"role": "system", "content": consigne}, *(exemple or []), {"role": "user", "content": texte}],
        "stream": False,
        "think": False,
        "format": schema,
        "keep_alive": "10m",
        "options": {"num_ctx": reglages.NUM_CTX, "temperature": reglages.TEMPERATURE},
    }
    derniere = None
    for essai in range(3):
        try:
            reponse = _requete("/api/chat", corps)
            return json.loads(reponse["message"]["content"])
        except (urllib.error.URLError, OSError, KeyError, json.JSONDecodeError) as e:
            derniere = e
            time.sleep(5 * (essai + 1))
    raise ErreurResume(f"Ollama a échoué trois fois : {derniere}")


def liberer_modele() -> None:
    try:
        _requete("/api/generate", {"model": reglages.MODELE_RESUME, "keep_alive": 0}, delai=30)
    except (urllib.error.URLError, OSError):
        pass


# Préparation du texte


def _consigne(nom: str) -> str:
    """Texte du premier bloc ``` du fichier de consigne, sinon le fichier entier."""
    contenu = (reglages.DOSSIER_CONSIGNES / nom).read_text(encoding="utf-8")
    if "```" in contenu:
        return contenu.split("```")[1].strip()
    return contenu.strip()


def decouper_blocs(segments: list[dict]) -> list[dict]:
    """Blocs de DUREE_BLOC_MIN minutes, sans les segments peu sûrs."""
    duree = reglages.DUREE_BLOC_MIN * 60
    blocs: dict[int, list[str]] = {}
    for s in segments:
        if s["peu_sur"]:
            continue
        blocs.setdefault(int(s["debut"] // duree), []).append(s["texte"])
    return [
        {"numero": n, "debut_s": n * duree, "texte": " ".join(textes)}
        for n, textes in sorted(blocs.items())
    ]


def choisir_message(categories: list[str]) -> list[int]:
    """Indices de la plus longue suite de blocs « message ».

    Un bloc isolé d'un autre type entre deux blocs « message » est rattaché au message.
    """
    cats = list(categories)
    for i in range(1, len(cats) - 1):
        if cats[i] != "message" and cats[i - 1] == "message" and cats[i + 1] == "message":
            cats[i] = "message"
    meilleur, courant = [], []
    for i, c in enumerate(cats):
        if c == "message":
            courant.append(i)
            if len(courant) > len(meilleur):
                meilleur = list(courant)
        else:
            courant = []
    return meilleur


def longueur_visee(minutes: float) -> int:
    """Mots du résumé selon la durée du message : 6 min vers 240, 45 min vers 825, jamais plus de 900."""
    return int(max(200, min(900, 150 + 15 * minutes)))


def assembler_texte(r: dict) -> str:
    """Texte final, toujours dans le même ordre, avec un titre par partie."""
    parties = [r.get("introduction", "").strip()]
    for p in [*r.get("idees", []), *r.get("histoires", [])]:
        if p["texte"].strip():
            parties.append(f"{p['titre'].strip()}\n{p['texte'].strip()}".strip())
    if r.get("application", "").strip():
        parties.append("Mise en pratique\n" + r["application"].strip())
    return "\n\n".join(p for p in parties if p)


def resumer(transcription_json: Path, dossier: Path, avancer=lambda f, texte=None: None) -> dict:
    segments = lire_json(transcription_json)["segments"]
    if not segments:
        raise ErreurResume("La transcription est vide : aucun passage en français.")
    doutes = sum(1 for s in segments if s["peu_sur"])
    alertes = []
    if doutes / len(segments) > 0.3:
        alertes.append(f"{doutes} segments sur {len(segments)} sont peu sûrs et ont été écartés du résumé.")

    blocs = decouper_blocs(segments)
    if not blocs:
        raise ErreurResume("Tous les passages transcrits sont peu sûrs : aucun texte fiable à résumer.")
    assurer_ollama()

    # Poids : un repérage 1, une prise de notes 3, la rédaction 4
    total = len(blocs) + 3 * max(1, round(0.6 * len(blocs))) + 4

    # 1. Repérer
    f_reperage = dossier / "reperage.json"
    if f_reperage.exists():
        reperage = lire_json(f_reperage)
    else:
        consigne = _consigne("reperage.md")
        reperage = []
        for n_bloc, b in enumerate(blocs):
            avancer(n_bloc / total, "Recherche de la prédication")
            r = _discuter(consigne, b["texte"], SCHEMA_REPERAGE)
            reperage.append({"numero": b["numero"], "debut_s": b["debut_s"], "categorie": r.get("categorie", "autre")})
        ecrire_json(f_reperage, reperage)

    indices = choisir_message([r["categorie"] for r in reperage])
    if not indices:
        # Essai court ou culte atypique : résumer tout plutôt que bloquer, la relecture tranchera.
        indices = list(range(len(blocs)))
        alertes.append("Prédication non reconnue : le résumé porte sur tout l'enregistrement. À relire avec attention.")
    blocs_message = [blocs[i] for i in indices]

    total = len(blocs) + 3 * len(blocs_message) + 4

    # 2. Prendre des notes
    f_notes = dossier / "notes.json"
    if f_notes.exists():
        notes = lire_json(f_notes)
    else:
        consigne = _consigne("notes.md")
        notes = []
        for n_bloc, b in enumerate(blocs_message):
            avancer((len(blocs) + 3 * n_bloc) / total, "Lecture du message")
            n = _discuter(consigne, b["texte"], SCHEMA_NOTES)
            n["numero"] = b["numero"]
            notes.append(n)
        ecrire_json(f_notes, notes)

    # 3. Rédiger
    avancer(1 - 4 / total, "Rédaction du résumé")
    themes = [n["theme_annonce"].strip() for n in notes if n.get("theme_annonce", "").strip()]
    numeros = {b["numero"] for b in blocs_message}
    duree_bloc = reglages.DUREE_BLOC_MIN * 60
    parle_s = sum(s["fin"] - s["debut"] for s in segments if not s["peu_sur"] and int(s["debut"] // duree_bloc) in numeros)
    entree = {
        "longueur_mots": longueur_visee(parle_s / 60),
        "theme_annonce": themes[0] if themes else "",
        "notes": [{k: n.get(k, []) for k in ("idees", "exemples", "applications", "versets")} for n in notes],
    }
    resume = _discuter(_consigne("canevas_resume.md"), json.dumps(entree, ensure_ascii=False, indent=1), SCHEMA_RESUME, _exemple())
    liberer_modele()
    resume["resume"] = assembler_texte(resume)

    # Garde-fous : un thème ne peut être « annoncé » que si une note l'a relevé
    if not themes:
        resume["theme_deduit"] = True
    elif not resume.get("theme_deduit"):
        resume["theme"] = themes[0]
    notes_versets = {v for n in notes for v in n.get("versets", [])}
    resume["versets_notes"] = sorted(notes_versets)
    resume["message_debut_s"] = blocs_message[0]["debut_s"]
    resume["message_fin_s"] = blocs_message[-1]["debut_s"] + reglages.DUREE_BLOC_MIN * 60
    resume["alertes"] = alertes
    resume["modele"] = reglages.MODELE_RESUME
    ecrire_json(dossier / "resume.json", resume)
    return resume


if __name__ == "__main__":
    r = resumer(Path(sys.argv[1]), Path(sys.argv[2]))
    print(json.dumps(r, ensure_ascii=False, indent=2))
