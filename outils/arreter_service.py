"""Arrête le service à partir du numéro de processus noté dans donnees/service.pid."""
import os
import signal
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from service import reglages  # noqa: E402

fichier = reglages.DOSSIER_DONNEES / "service.pid"
if not fichier.exists():
    print("Service non lancé.")
    sys.exit(0)
try:
    os.kill(int(fichier.read_text().strip()), signal.SIGTERM)
    print("Service arrêté.")
except (OSError, ValueError):
    print("Service déjà arrêté.")
fichier.unlink(missing_ok=True)
