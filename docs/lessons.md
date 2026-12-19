# Leçons

## Pièges à retenir

- Le PC de développement n'installe rien : ni bibliothèque, ni modèle. Vérifier seulement la syntaxe.
- La transcription doit être en `int8` sur la Quadro P4000 (le `float16` des exemples ne convient pas).
- PyTorch 2.15 et plus ne gèrent plus la P4000 : rester en 2.14, CUDA 12.6, version fixée dans `installer.bat`.
- Ollama coupe le texte trop long : toujours passer `num_ctx`.
- Whisper invente du français quand on lui donne du fon : trier la langue avant de transcrire.
- winget refuse les paquets « portables » (FFmpeg) depuis un terminal administrateur : télécharger FFmpeg dans le projet.
- Certains sites refusent (403) le client par défaut de Python : toujours envoyer un `User-Agent` avec `urllib`.
- mms-lid-512 : `label2id` est vide dans la fiche du modèle, utiliser `id2label`.
- Windows met un numéro dans le nom des micros (« 7- USB Audio Device ») et peut le changer au rebranchement : ne pas le comparer tel quel.
- pyannote envoie des statistiques d'usage par défaut (pas l'audio) : `PYANNOTE_METRICS_ENABLED=0` dans `service/reglages.py`.
- pywebview bloque la sélection du texte par défaut : `text_select=True` dans `create_window`.

## Entrées

### 19/12/2026 : FFmpeg non installé par winget à l'église
- **Ce qui s'est passé** : `installer.bat` lancé depuis un terminal administrateur ; Git, Python et Ollama s'installent, FFmpeg échoue avec « The requested operation is not permitted from an administrator context on packages installed within the user scope ».
- **Cause** : `Gyan.FFmpeg` est un paquet portable installé dans le profil de l'utilisateur, que winget refuse en mode administrateur.
- **Solution** : `installer.bat` télécharge le zip de gyan.dev et l'extrait dans `ffmpeg/` du projet ; `service/reglages.py` ajoute `ffmpeg/bin` au PATH.
- **Règle** : pour un outil sans installateur classique, une copie locale dans le projet plutôt que winget.

### 19/12/2026 : téléchargement de la Bible refusé (403)
- **Ce qui s'est passé** : `installer.bat` s'arrête à l'étape 6, `outils/creer_bible.py` reçoit « HTTP Error 403: Forbidden ».
- **Cause** : getbible.net refuse le `User-Agent` par défaut de Python. La vérification faite avant d'écrire le script utilisait `curl`, qui est accepté.
- **Solution** : `creer_bible.py` envoie le `User-Agent` `resume-culte/1.0`. Dépannage : télécharger avec `curl.exe`, puis passer le fichier au script.
- **Règle** : tester un téléchargement avec le même outil que celui du script.

### 19/12/2026 : tri des langues en erreur, « 'NoneType' object is not subscriptable »
- **Cause** : `config.json` de mms-lid-512 contient `label2id: null`, et `trier_langue.py` le lisait.
- **Solution** : numéros du français et du fon retrouvés à partir de `id2label`.
- **Règle** : vérifier le champ exact que le code lit, pas seulement que la langue existe dans le modèle.

### 19/12/2026 : mauvais micro choisi à l'installation (probable)
- **Cause** : sept entrées dans la liste, et un micro nommé « 7- USB Audio Device » : le 7 du nom a sans doute été pris pour le numéro de la liste.
- **Solution** : choix du micro dans l'application avec le niveau en direct (`service/micros.py`), micro retrouvé même si son numéro change.
- **Règle** : un réglage qui change souvent se fait dans l'application, avec un retour visible, pas dans un terminal.

### 19/12/2026 : champs vides et traitement bloqué sur un essai court
- **Ce qui s'est passé** : essai de 1 min 40 bien transcrit, puis « Aucun bloc n'a été reconnu comme la prédication » ; thème et résumé absents de la fiche ; la case « peu sûrs » vidait la transcription.
- **Cause** : l'absence de prédication était une erreur bloquante ; les champs n'étaient pas remplis si la fiche était déjà ouverte à la fin du traitement ; la case filtrait même sans passage douteux.
- **Solution** : résumé de tout l'enregistrement avec une alerte, champs remplis à chaque changement d'état et affichés même en erreur, case visible seulement s'il y a des passages à vérifier.
- **Règle** : un doute du modèle donne une alerte, pas un blocage ; tester la fiche ouverte pendant le traitement.

### 19/12/2026 : Hébreux 4:13 retiré à tort
- **Cause** : la transcription écrit « Hébreu 4, 13 », sans le x final, et le nom du livre n'était pas reconnu.
- **Solution** : `service/livres.py` accepte les noms de livres sans leur s ou x final.
- **Règle** : comparer les noms comme ils s'entendent, pas comme ils s'écrivent.
