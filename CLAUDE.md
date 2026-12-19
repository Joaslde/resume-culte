# Résumé automatique du culte

Avant d'agir, lire `docs/lessons.md`, puis le bloc « État actuel » de `docs/todo.md`.
Le plan détaillé (source du cahier des charges) est `Résumé automatique du culte plan du projet.md`.

## Règles propres au projet

- **Rien ne s'installe sur l'ordinateur de développement** (portable de Joas, 8 Go, sans carte NVIDIA).
  Pas de `pip install`, pas de `npm install`, pas de téléchargement de modèle ici.
  On y écrit le code et on vérifie seulement la syntaxe (`python -m py_compile`).
- Tout s'installe et tourne sur l'ordinateur de l'église (Dell Precision 7920, Quadro P4000 8 Go, 64 Go)
  via `installer.bat`.
- Contraintes de la carte graphique : transcription en `int8`, PyTorch 2.14 au maximum en CUDA 12.6,
  pilote NVIDIA 570 ou plus.
- Les modèles se chargent l'un après l'autre et sont libérés après usage.
- Le modèle de résumé ne corrige jamais la transcription. Les passages peu sûrs sont marqués, pas réécrits.
- L'interface Vue n'a pas d'étape de compilation : Vue est un fichier unique téléchargé par `installer.bat`
  dans `interface/vendor/`. Pas de Node à l'église.
- Les fichiers `.bat` restent en ASCII (sans accents) pour éviter les soucis d'encodage de `cmd`.
- Jamais sur GitHub : `.env`, `donnees/`, `modeles/`, `interface/vendor/`, la base de la Bible.
