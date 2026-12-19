"""Fenêtre de l'application (icône du bureau).

Démarre le service s'il ne tourne pas, puis affiche l'interface dans une fenêtre pywebview.
Fermer la fenêtre n'arrête pas le service.

Lancement : pythonw -m service.application
"""
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from . import reglages

URL = f"http://127.0.0.1:{reglages.PORT}"


def service_actif() -> bool:
    try:
        with urllib.request.urlopen(URL + "/api/systeme", timeout=2):
            return True
    except OSError:
        return False


def lancer_service() -> None:
    executable = Path(sys.executable)
    sans_console = executable.with_name("pythonw.exe")
    if sans_console.exists():
        executable = sans_console
    drapeaux = 0
    if sys.platform == "win32":
        drapeaux = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    subprocess.Popen([str(executable), "-m", "service.api"], cwd=reglages.RACINE, creationflags=drapeaux, close_fds=True)


def main() -> None:
    import webview

    if not service_actif():
        lancer_service()
        for _ in range(60):
            if service_actif():
                break
            time.sleep(0.5)
    webview.create_window("Résumé du culte", URL, width=1280, height=820, min_size=(900, 600), text_select=True)
    webview.start()


if __name__ == "__main__":
    main()
