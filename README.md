# Résumé automatique du culte

Application installée sur l'ordinateur de l'église : elle enregistre le culte, garde le français,
écarte le fon, transcrit, repère la prédication et en fait un résumé (thème, idées fortes, versets).
Tout le traitement se fait sur place, sans internet.

Plan complet : `Résumé automatique du culte plan du projet.md`. Avancement : `docs/todo.md`.

## Installation à l'église (première fois)

**Guide détaillé pas à pas, avec liens et commandes à copier : [GUIDE-INSTALLATION.md](GUIDE-INSTALLATION.md).**

Résumé :

1. Python 3.11, FFmpeg et Ollama sont installés par `installer.bat` avec winget s'ils manquent.
   Il vérifie aussi le pilote NVIDIA (570 ou plus).
2. Créer un compte Hugging Face, accepter les conditions de
   [pyannote/speaker-diarization-community-1](https://huggingface.co/pyannote/speaker-diarization-community-1),
   créer un jeton en lecture.
3. `git clone` du dépôt (une seule fois).
4. Lancer `installer.bat`. Il demande l'entrée son (liste numérotée) et le jeton (vérifié en direct),
   installe les bibliothèques, télécharge les modèles (plusieurs Go), crée la Bible locale et les icônes.
   `configurer.bat` permet de changer ces deux réglages plus tard.
5. Essai de 5 minutes avec l'icône « Résumé du culte », puis couper internet et recommencer.

## Utilisation

- Icône « Résumé du culte » : « Enregistrer la prédication », puis « Terminer la prédication ».
- Rien ne se traite tout seul : après le culte, ouvrir la fiche « À traiter » et cliquer sur « Traiter maintenant ».
- Sans clic sur « Terminer » : arrêt seul après 30 min de silence ou 3 h 30.
- « Importer un enregistrement » : un fichier audio ou vidéo et la date du culte.
- La fiche d'un culte montre le résumé (modifiable), les versets, la transcription et les alertes.

## Mise à jour

Lancer `mettre_a_jour.bat`. Il refuse pendant un enregistrement et le dimanche matin.
Les cultes enregistrés (`donnees/`) ne sont jamais touchés.

## Tester une étape seule (à l'église)

```
.venv\Scripts\activate
python -m service.enregistrer --lister
python -m service.enregistrer --essai 300
python -m service.separer_voix audio.wav voix.json
python -m service.trier_langue audio.wav voix.json langues.json
python -m service.transcrire audio.wav langues.json transcription.json
python -m service.resumer transcription.json dossier_sortie
python -m service.verifier_versets dossier_sortie\resume.json transcription.json
python outils\mesurer_wer.py reference.txt transcription.json 600 1200
```

`audio.wav` doit être en 16 kHz mono :
`ffmpeg -i culte.mp3 -ac 1 -ar 16000 audio.wav`.

## Dépannage

- `lancer_service.bat` lance le service dans une console visible.
- Journal : `donnees/service.log`. Erreur d'un culte : `donnees/cultes/NNNNN/erreur.log`.

## Licences des modèles

mms-lid-512 interdit l'usage commercial : usage interne de l'église seulement.
pyannote community-1 est sous CC-BY-4.0. La Louis Segond 1910 est du domaine public.
