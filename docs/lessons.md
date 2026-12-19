# Leçons

## Pièges à retenir

- Le PC de développement n'installe rien : ni bibliothèque, ni modèle. Vérifier seulement la syntaxe.
- La transcription doit être en `int8` sur la Quadro P4000 (le `float16` des exemples ne convient pas).
- PyTorch 2.15 et plus ne gèrent plus la P4000 : rester en 2.14, CUDA 12.6, version fixée dans `installer.bat`.
- Ollama coupe le texte trop long : toujours passer `num_ctx`.
- Whisper invente du français quand on lui donne du fon : trier la langue avant de transcrire.
- winget refuse les paquets « portables » (FFmpeg) depuis un terminal administrateur : télécharger FFmpeg dans le projet.

## Entrées

### 19/12/2026 : FFmpeg non installé par winget à l'église
- **Ce qui s'est passé** : `installer.bat` lancé depuis un terminal administrateur ; Git, Python et Ollama s'installent, FFmpeg échoue avec « The requested operation is not permitted from an administrator context on packages installed within the user scope ».
- **Cause** : `Gyan.FFmpeg` est un paquet portable installé dans le profil de l'utilisateur, que winget refuse en mode administrateur.
- **Solution** : `installer.bat` télécharge le zip de gyan.dev et l'extrait dans `ffmpeg/` du projet ; `service/reglages.py` ajoute `ffmpeg/bin` au PATH.
- **Règle** : pour un outil sans installateur classique, une copie locale dans le projet plutôt que winget.
