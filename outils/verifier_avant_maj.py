"""Refuse une mise à jour le dimanche matin ou pendant un enregistrement (code de sortie 1)."""
import json
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from service import reglages  # noqa: E402

maintenant = datetime.now()
if maintenant.weekday() == 6 and maintenant.hour < 14:
    sys.exit("Pas de mise à jour le dimanche matin. Recommencer après 14 h.")

try:
    url = f"http://127.0.0.1:{reglages.PORT}/api/enregistrement"
    with urllib.request.urlopen(url, timeout=3) as r:
        etat = json.loads(r.read().decode("utf-8"))
    if etat.get("en_cours"):
        sys.exit("Un enregistrement est en cours : mise à jour refusée.")
except OSError:
    pass  # service arrêté : rien en cours

print("Mise à jour possible.")
