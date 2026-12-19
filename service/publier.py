"""Publication sur le site (phase 10, plus tard).

Le résumé sera envoyé à Supabase ; une Edge Function crée ou met à jour l'article WordPress
et renvoie wp_post_id. Tant que SUPABASE_URL et SUPABASE_CLE sont vides, le bouton reste grisé.
"""
from . import reglages


def active() -> bool:
    return bool(reglages.SUPABASE_URL and reglages.SUPABASE_CLE)


def publier(culte: dict) -> dict:
    if not active():
        raise RuntimeError("La publication n'est pas encore branchée (Supabase et WordPress).")
    raise NotImplementedError("Publication à écrire en phase 10.")
