"""Télécharge les modèles une seule fois (lancé par installer.bat, à l'église).

- whisper-large-v3-french, format CTranslate2, dans modeles/whisper-large-v3-french
- mms-lid-512 et pyannote community-1 dans le cache Hugging Face
- le modèle de résumé avec `ollama pull`

Usage : python outils/telecharger_modeles.py
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "0"  # le reste de l'application travaille hors ligne
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from service import reglages  # noqa: E402


def whisper_francais() -> None:
    from huggingface_hub import snapshot_download

    cible = reglages.RACINE / "modeles" / "whisper-large-v3-french"
    if (cible / "model.bin").exists():
        print("whisper-large-v3-french : déjà présent")
        return
    print("whisper-large-v3-french (environ 3 Go)...")
    tmp = reglages.RACINE / "modeles" / "_whisper_tmp"
    snapshot_download("bofenghuang/whisper-large-v3-french", allow_patterns=["ctranslate2/*"], local_dir=tmp)
    if cible.exists():
        shutil.rmtree(cible)
    shutil.move(str(tmp / "ctranslate2"), str(cible))
    shutil.rmtree(tmp, ignore_errors=True)


def langue() -> None:
    from huggingface_hub import snapshot_download

    print("mms-lid-512 (environ 4 Go)...")
    snapshot_download(reglages.MODELE_LANGUE, allow_patterns=["*.json", "*.txt", "model.safetensors"])


def voix() -> None:
    from huggingface_hub import snapshot_download
    from huggingface_hub.utils import GatedRepoError

    if not reglages.HF_TOKEN:
        sys.exit("HF_TOKEN manquant dans .env : créer un jeton en lecture sur huggingface.co.")
    print("pyannote community-1...")
    try:
        snapshot_download(reglages.MODELE_VOIX, token=reglages.HF_TOKEN)
    except GatedRepoError:
        sys.exit(
            "Accès refusé à pyannote : accepter les conditions sur "
            "https://huggingface.co/pyannote/speaker-diarization-community-1 avec le compte du jeton."
        )


def resume() -> None:
    print(f"Modèle de résumé {reglages.MODELE_RESUME} avec Ollama...")
    subprocess.run(["ollama", "pull", reglages.MODELE_RESUME], check=True)


if __name__ == "__main__":
    whisper_francais()
    langue()
    voix()
    resume()
    print("Modèles prêts.")
