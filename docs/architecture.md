# Architecture

## Deux processus

| Processus | Lancement | Rôle |
| --- | --- | --- |
| Service `service/api.py` (FastAPI, port 8765) | Raccourci dans « Démarrage » de Windows, `pythonw` sans fenêtre | Enregistrement, file de traitement, API, fichiers de l'interface |
| Fenêtre `service/application.py` (pywebview) | Icône du bureau | Affiche `http://127.0.0.1:8765`, démarre le service s'il ne tourne pas |

Fermer la fenêtre n'arrête rien. Le numéro du service est dans `donnees/service.pid`.

## Données

```
donnees/
  cultes.db               table cultes (SQLite)
  service.log
  micro.json              micro choisi dans l'application (prioritaire sur ENTREE_SON)
  cultes/00012/
    etat.json             début, statut, reprises (enregistrement)
    morceaux/*.wav        morceaux de 30 s, nommés AAAAMMJJ-HHMMSS
    source.mp4            fichier importé
    audio.wav             16 kHz mono, entrée de toutes les étapes
    voix.json             tours de parole et passages (30 s max, une voix)
    langues.json          p_francais et langue de chaque passage, bilan par voix
    transcription.json    segments français, peu_sur et raison
    transcription.txt
    reperage.json, notes.json, resume.json
    versets.json          versets gardés (texte de la Bible locale) et retirés
    erreur.log
modeles/
  whisper-large-v3-french/   CTranslate2
  hf/                        cache Hugging Face (pyannote, mms-lid-512), HF_HOME
  bible_lsg1910.db
```

Le modèle de résumé est géré par Ollama (dans le profil Windows). Après l'installation,
`HF_HUB_OFFLINE=1` empêche tout accès internet.

## Enchaînement (`service/pipeline.py`)

Un seul culte à la fois. Une étape est sautée si son fichier existe : après une panne, reprise à la dernière étape terminée.
Chaque étape charge son modèle, travaille, puis le libère (`liberer()`).

Le traitement ne démarre que sur un clic (`POST /api/cultes/{id}/relancer`). Fin d'enregistrement, import ou
traitement coupé par un arrêt du service : statut `a_traiter`. La reprise repart de la dernière étape terminée.

## Enregistrement (`service/enregistrer.py`)

FFmpeg lit l'entrée DirectShow et écrit deux sorties : morceaux WAV de 30 s, et un flux brut 8 kHz lu
en direct pour le niveau et le silence. Arrêt : clic (avec confirmation), 30 min sous `SEUIL_SON_DB`,
ou 3 h 30. Au démarrage du service, un culte « en cours » de moins de 4 h reprend dans le même dossier.

Le micro est géré par `service/micros.py`. Hors enregistrement, `Ecoute` lit son niveau pour l'affichage, sans rien
garder, et s'arrête quand la fenêtre est fermée ou réduite. Micro débranché : nouvel essai toutes les quelques secondes.

## Choix techniques

- pyannote reçoit l'audio en mémoire (`waveform`), pour éviter le décodeur de fichiers (torchcodec) sous Windows.
- mms-lid-512 : seuls les scores `fra` et `fon` sont comparés (`softmax` sur ces deux valeurs).
- faster-whisper : `language="fr"`, `condition_on_previous_text=False` (moins de répétitions inventées),
  vocabulaire en `initial_prompt`.
- Ollama : schéma JSON imposé (`format`), `think: false`, `num_ctx` réglé, `keep_alive: 0` à la fin.
- Les segments peu sûrs ne sont jamais envoyés au modèle de résumé.
- Versets : référence analysée, texte lu dans la Bible locale, présence vérifiée dans la transcription
  (nom du livre suivi du chapitre en chiffres ou en lettres).
