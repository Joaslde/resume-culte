# Cahier des charges

Le détail fonctionnel complet est dans `../Résumé automatique du culte plan du projet.md` (version du 17 déc. 2026).
Ce fichier résume les exigences vérifiables et tient le journal des décisions.

## Exigences

### Enregistrement
- E1. Un bouton « Enregistrer la prédication » devient « Terminer la prédication » pendant l'enregistrement.
- E2. « Terminer » demande une confirmation.
- E3. FFmpeg écrit un morceau WAV toutes les 30 secondes dans le dossier du culte.
- E4. Après une coupure, si le culte a commencé il y a moins de 4 h, l'enregistrement reprend dans le même culte. Sinon le culte est clos et passe « À traiter ».
- E5. Arrêt automatique après 30 min sans son, ou après 3 h 30 d'enregistrement.
- E6. Affichage de la durée, du niveau du son, alerte rouge si aucun son n'arrive.
- E7. La mise en veille est bloquée pendant l'enregistrement.
- E8. Les trous entre morceaux sont notés dans la fiche du culte.

### Import
- I1. Import d'un fichier audio ou vidéo avec la date du culte.
- I2. Si la date a déjà un culte, choisir : remplacer ou ajouter un second culte.

### Traitement
- T0. Le traitement ne démarre que sur un clic « Traiter maintenant » (après un enregistrement, un import ou une coupure).
- T1. Séparation des voix (pyannote community-1).
- T2. Langue par passage (mms-lid-512, scores `fra` et `fon` seulement), avec la voix comme repli pour les passages courts.
- T3. Les passages qui se chevauchent sont marqués peu sûrs et non cités.
- T4. Transcription du français seul (faster-whisper, whisper-large-v3-french, `int8`), avec vocabulaire fourni.
- T5. Chaque étape sauvegarde son résultat ; une panne reprend à la dernière étape terminée.
- T6. Les modèles se chargent l'un après l'autre.

### Résumé
- R1. Trois passages : repérage par blocs de 5 min, notes par bloc du message, rédaction.
- R2. Thème annoncé repris mot pour mot, sinon « thème déduit ».
- R3. Sortie JSON : theme, theme_deduit, resume, points_cles, versets.
- R4. Ollama local, `think: false`, `num_ctx` réglable (16 384), `keep_alive: 0` à la fin, 3 essais.
- R5. Nom du modèle dans `.env`.

### Versets
- V1. Texte tiré d'une Bible Louis Segond 1910 locale (SQLite).
- V2. Référence inexistante ou absente de la transcription : retirée et signalée.

### Application
- A1. Icône sur le bureau, fenêtre pywebview, sans navigateur visible.
- A2. Le service continue si la fenêtre est fermée.
- A3. Liste des cultes (date, thème, état), fiche (audio, transcription, résumé modifiable, versets, passages peu sûrs, alertes).
- A4. Bouton « Publier sur le site » grisé tant que WordPress n'est pas connecté.

### Publication (plus tard)
- P1. Supabase garde une copie des résumés, une Edge Function publie sur WordPress, `wp_post_id` évite les doublons.
- P2. Requête quotidienne pour éviter la pause du projet Supabase gratuit.

## Journal des décisions

| Date | Décision |
| --- | --- |
| 17/12/2026 | Plan du projet validé (voir le fichier du plan). |
| 19/12/2026 | Rien ne s'installe sur le PC de développement : on y écrit le code, tout s'installe à l'église. |
| 19/12/2026 | Interface Vue sans compilation : fichier Vue unique téléchargé à l'installation, pas de Node à l'église. |
| 19/12/2026 | Le service (FastAPI) et la fenêtre (pywebview) sont deux processus : fermer la fenêtre n'arrête pas l'enregistrement. |
| 19/12/2026 | Le dépôt est la racine du dossier `AI-resume-agent` (le plan parlait de `resume-culte/`). |
| 19/12/2026 | Bible : fichier Louis Segond 1910 de getbible.net (distribution CrossWire), converti en SQLite par `outils/creer_bible.py` à l'installation. |
| 19/12/2026 | Repérage du message : la plus longue suite de blocs « message », un bloc isolé d'un autre type entre deux blocs « message » est rattaché au message. |
| 19/12/2026 | Installation la plus automatique possible : outils installés par winget, réglages par un assistant, une seule commande à coller à l'église. Projet installé dans `C:\resume-culte`. |
| 19/12/2026 | Cache des modèles Hugging Face dans `modeles/hf`, pour ne pas dépendre du profil Windows. |
| 19/12/2026 | Prise de son : n'importe quel micro (intégré ou branché), rien à acheter. La sortie de la console devient une amélioration possible plus tard, si la transcription est mauvaise. |
| 19/12/2026 | Le micro se choisit dans l'application, même pendant l'enregistrement, avec un indicateur de son en direct. Ce choix passe avant `.env`. |
| 19/12/2026 | L'audio d'un culte peut être supprimé à la main une fois la transcription faite. Transcription et résumé sont gardés. |
| 19/12/2026 | Si aucune prédication n'est reconnue, tout l'enregistrement est résumé, avec une alerte dans la fiche. |
| 19/12/2026 | Case « Orateur » à remplir avant l'enregistrement. Si elle est vide, l'application demande confirmation mais ne bloque pas, pour ne jamais rater un début de culte. Modifiable pendant et après. |
| 19/12/2026 | Résumé structuré imposé par le code : introduction, idées expliquées, histoires racontées avec leur leçon, mise en pratique. Longueur selon la durée du message (200 à 900 mots). |
| 19/12/2026 | Style de résumé validé par Joas sur le message « La vraie crainte de Dieu se voit dans le secret ». Il sert d'exemple au modèle (`consignes/exemple_resume.json`). |
| 20/12/2026 | Pendant le traitement : barre de 0 à 100 %, description courte de l'étape et temps restant mis à jour. |
| 20/12/2026 | Ordre de « Copier le résumé » : orateur, thème, versets de base, résumé, points à retenir. |
| 20/12/2026 | On enregistre seulement la prédication (30 min au plus en général), pas tout le culte. |
| 20/12/2026 | Le PC est celui de la régie (versets et projection) : aucun traitement ne démarre seul, il faut cliquer sur « Traiter maintenant ». Traitement pendant le culte et transcription par lots écartés pour l'instant. |
