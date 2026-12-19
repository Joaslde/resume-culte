# Leçons

## Pièges à retenir

- Le PC de développement n'installe rien : ni bibliothèque, ni modèle. Vérifier seulement la syntaxe.
- La transcription doit être en `int8` sur la Quadro P4000 (le `float16` des exemples ne convient pas).
- PyTorch 2.15 et plus ne gèrent plus la P4000 : rester en 2.14, CUDA 12.6, version fixée dans `installer.bat`.
- Ollama coupe le texte trop long : toujours passer `num_ctx`.
- Whisper invente du français quand on lui donne du fon : trier la langue avant de transcrire.

## Entrées

(aucune pour l'instant)
