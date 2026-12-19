"""Assistant de configuration : crée ou met à jour le fichier .env en posant deux questions.

1. Quelle entrée son utiliser (liste numérotée).
2. Le jeton Hugging Face (vérifié en direct, avec l'accès à pyannote).

Lancé par installer.bat. Peut être relancé à tout moment : configurer.bat
N'utilise que la bibliothèque standard de Python.
"""
import sys
import urllib.error
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

PYANNOTE = "https://huggingface.co/pyannote/speaker-diarization-community-1"
LIEN_JETON = "https://huggingface.co/settings/tokens/new?tokenType=read"


def lire_env(f: Path) -> list[str]:
    return f.read_text(encoding="utf-8").splitlines() if f.exists() else []


def valeur(lignes: list[str], cle: str) -> str:
    for l in lignes:
        if l.startswith(cle + "="):
            return l.split("=", 1)[1].strip()
    return ""


def remplacer(lignes: list[str], cle: str, val: str) -> list[str]:
    sortie, trouve = [], False
    for l in lignes:
        if l.startswith(cle + "="):
            sortie.append(f"{cle}={val}")
            trouve = True
        else:
            sortie.append(l)
    if not trouve:
        sortie.append(f"{cle}={val}")
    return sortie


def choisir_entree(actuelle: str) -> str:
    from service.enregistrer import lister_entrees

    print("\n=== Entrée son ===")
    try:
        entrees = lister_entrees()
    except FileNotFoundError:
        print("FFmpeg introuvable : l'entrée son sera choisie plus tard (relancer configurer.bat).")
        return actuelle
    if not entrees:
        print("Aucun micro trouvé. Brancher un micro ou activer celui de l'ordinateur, puis relancer configurer.bat.")
        return actuelle
    mots_conseilles = ("micro", "mic", "ligne", "line", "usb")
    for i, nom in enumerate(entrees, 1):
        conseil = "   <- micro ou entree son" if any(m in nom.lower() for m in mots_conseilles) else ""
        actif = "   (choix actuel)" if nom == actuelle else ""
        print(f"  {i}. {nom}{conseil}{actif}")
    print("Taper le numéro du début de ligne (pas celui écrit entre parenthèses dans le nom).")
    print("Choisir le micro à utiliser (celui de l'ordinateur ou un micro branché).")
    while True:
        rep = input(f"Numéro (1 à {len(entrees)}, Entrée pour garder le choix actuel) : ").strip()
        if not rep and actuelle:
            return actuelle
        if rep.isdigit() and 1 <= int(rep) <= len(entrees):
            return entrees[int(rep) - 1]
        print("Réponse non valide.")


def tester_jeton(jeton: str) -> tuple[bool, bool, str]:
    """(jeton valide, accès pyannote, nom du compte)"""
    def appel(url: str):
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {jeton}"})
        return urllib.request.urlopen(req, timeout=20)

    try:
        import json

        with appel("https://huggingface.co/api/whoami-v2") as r:
            nom = json.loads(r.read().decode("utf-8")).get("name", "?")
    except urllib.error.HTTPError:
        return False, False, ""
    except OSError:
        print("Pas d'internet : jeton non vérifié.")
        return True, True, "?"
    try:
        with appel(PYANNOTE + "/resolve/main/config.yaml"):
            return True, True, nom
    except urllib.error.HTTPError:
        return True, False, nom


def choisir_jeton(actuel: str) -> str:
    print("\n=== Jeton Hugging Face ===")
    if actuel:
        print("Un jeton est déjà enregistré.")
    else:
        print(f"Créer un jeton en lecture ici (connecté à ton compte) : {LIEN_JETON}")
    while True:
        jeton = input("Coller le jeton (commence par hf_, Entrée pour garder l'actuel) : ").strip()
        if not jeton:
            jeton = actuel
        if not jeton:
            print("Un jeton est nécessaire pour télécharger pyannote.")
            continue
        valide, acces, nom = tester_jeton(jeton)
        if not valide:
            print("Jeton refusé par Hugging Face. Vérifier qu'il est bien copié en entier.")
            continue
        if not acces:
            print(f"Jeton du compte « {nom} » valide, mais pas encore d'accès à pyannote.")
            print(f"Ouvrir {PYANNOTE} , remplir le petit formulaire et cliquer sur « Agree and access repository ».")
            input("Appuyer sur Entrée une fois fait...")
            continue
        print(f"Jeton valide (compte « {nom} »), accès à pyannote confirmé.")
        return jeton


def main() -> None:
    env = RACINE / ".env"
    lignes = lire_env(env) or lire_env(RACINE / "config.exemple.env")
    entree = choisir_entree(valeur(lignes, "ENTREE_SON"))
    jeton = choisir_jeton(valeur(lignes, "HF_TOKEN"))
    lignes = remplacer(lignes, "ENTREE_SON", entree)
    lignes = remplacer(lignes, "HF_TOKEN", jeton)
    env.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    if entree:
        from service import micros

        micros.choisir(entree)
    print(f"\nRéglages enregistrés dans {env}")


if __name__ == "__main__":
    main()
