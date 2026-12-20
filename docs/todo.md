# Todo

## État actuel

- **Date** : 20/12/2026
- **Fait** : application installée sur l'ordinateur de l'église dans `C:\resume-culte`, modèles téléchargés, fenêtre ouverte. PyTorch 2.14.1+cu126 détecte la carte graphique.
- **Dernier ajout** : le traitement ne démarre que sur un clic « Traiter maintenant », car le PC sert à la régie.
- **Où on en est** : à l'église, un essai de 50 s est allé jusqu'au résumé (transcription jugée parfaite par Joas).
- **Prochaine étape** : mettre à jour l'église, juger le nouveau résumé sur un autre message que celui de l'exemple.
- **Attend Joas** : ce résultat ; capture du Gestionnaire des tâches pendant un traitement ; logiciels utilisés par la régie ; le diagnostic de l'enregistrement où le fon a été transcrit ; essai internet coupé ; lettre du disque qui a de la place (C: n'a plus que 20,3 Go).
- **Vigilance** : durée mesurée sur 3 min 20 d'audio : 1 min 38 (voix 10 s, langues 18 s, transcription 32 s, résumé 37 s). Estimation pour 2 h : 35 à 50 min.

Légende : `[ ]` à faire, `[~]` en cours, `[x]` fait, `[-]` abandonné.

## Avant de commencer (Joas)

- [ ] Pilote NVIDIA de l'ordinateur de l'église (570 ou plus) et usage pendant le culte (projection, direct)
- [ ] Console de son : sortie libre reliée à l'entrée ligne de l'ordinateur
- [ ] Site WordPress : accès administrateur, HTTPS, catégorie « Résumés de culte »
- [ ] Responsable qui relit les premiers résumés
- [ ] Accord du pasteur (enregistrement et publication)
- [ ] Trois enregistrements de cultes existants
- [ ] Conditions de `pyannote/speaker-diarization-community-1` acceptées et jeton en lecture (compte Hugging Face déjà existant)
- [ ] Formalités APDP et information de l'assemblée

## Phase 0 : documentation

- [x] `docs/projet.md`, `docs/cahier-des-charges.md`, `docs/todo.md`, `docs/lessons.md`, `docs/architecture.md`, `CLAUDE.md`

## Phase 1 : dépôt

- [x] Structure du dépôt (`service/`, `interface/`, `consignes/`, `outils/`)
- [x] `.gitignore` (`.env`, `donnees/`, `modeles/`, `interface/vendor/`, `.venv/`)
- [x] `config.exemple.env`, `requirements.txt`, `contraintes.txt`, `README.md`
- [x] Dépôt privé https://github.com/Joaslde/resume-culte créé et poussé (19/12/2026, 2 commits, `.gitattributes` pour les `.bat`)
- [x] `git clone` réussi sur l'ordinateur de l'église (19/12/2026)

## Phase 1 bis : réduire le travail de Joas

- [x] `GUIDE-INSTALLATION.md` : étapes pas à pas, liens, commande unique à coller, réglages Windows, mode d'emploi du dimanche, dépannage
- [x] `installer.bat` installe Python 3.11, Git, FFmpeg et Ollama avec winget, vérifie le pilote NVIDIA, désactive la veille, ouvre l'application à la fin (non testé)
- [x] `outils/configurer.py` et `configurer.bat` : choix de l'entrée son dans une liste, jeton vérifié en direct avec l'accès à pyannote (lecture des entrées testée sur le PC de dev)
- [x] Cache Hugging Face dans `modeles/hf` (indépendant du compte Windows), `service/reglages.py`
- [x] Changements poussés sur GitHub (19/12/2026)

## Phase 2 : prise de son (à l'église)

- [x] Liste des entrées son : `python -m service.enregistrer --lister`
- [x] Enregistrement d'essai en un fichier : `python -m service.enregistrer --essai 300`
- [ ] Relier la console, choisir l'entrée dans `.env`, enregistrer un vrai culte (à tester)
- [ ] Les deux voix (prédicateur et traducteur) s'entendent clairement

## Phase 3 : tri français et fon

- [x] `service/separer_voix.py` (pyannote, audio passé en mémoire pour éviter le décodeur de fichiers)
- [x] `service/trier_langue.py` (mms-lid-512, comparaison `fra` / `fon`, repli sur la voix pour les passages courts, chevauchements peu sûrs)
- [ ] Essai sur trois extraits de 10 minutes (à tester)
- [ ] Aucune phrase en fon dans la transcription

## Phase 4 : transcription

- [x] `service/transcrire.py` (faster-whisper, `int8`, vocabulaire en consigne initiale, marquage des passages peu sûrs)
- [x] `outils/mesurer_wer.py` (mots faux sur 100 et références bibliques)
- [ ] Transcrire à la main 10 minutes de trois messages
- [ ] Comparer whisper-large-v3-french, whisper-large-v3 et Voxtral (Voxtral : script à écrire si besoin)
- [ ] Un modèle sous 10 mots faux sur 100

## Phase 5 : résumé et versets

- [x] `service/resumer.py` (Ollama, trois passages, schémas JSON, `num_ctx`, `think: false`, 3 essais, `keep_alive: 0`)
- [x] Consignes : `consignes/reperage.md`, `consignes/notes.md`, `consignes/canevas_resume.md`, `consignes/vocabulaire.txt`
- [x] `outils/creer_bible.py` (Louis Segond 1910 en SQLite)
- [x] `service/verifier_versets.py` (référence existante et présente dans la transcription)
- [ ] Compléter `consignes/vocabulaire.txt` (noms des pasteurs, nom de l'église)
- [ ] Résumé de trois messages validés par le pasteur (à tester)

## Découvert en route

- [~] Boutons renommés « Enregistrer la prédication » et « Terminer la prédication » (`interface/app.js`, guide, README) : à tester à l'église
- [~] Bouton « Traiter maintenant », statut « À traiter » après enregistrement, import ou coupure (`service/enregistrer.py`, `service/pipeline.py`, `service/api.py`, `interface/`) : testé ici avec de fausses données, à tester à l'église
- [ ] Mesurer la charge de la carte graphique pendant un traitement, avec le logiciel de projection ouvert
- [~] Barre d'avancement, description et temps restant (`service/progression.py`, `service/pipeline.py`, fiche et liste) : testé ici avec de fausses étapes, à tester à l'église
- [~] Nouvel ordre de « Copier le résumé » et bouton « Copier le rapport de dépannage » renommé : à tester à l'église
- [ ] Culte du 20/12/2026 enregistré bien après la fin de la prédication : vérifier que le résumé ne garde que la prédication
- [~] Noms de livres sans s ou x final reconnus, « Hébreu 4, 13 » (`service/livres.py`) : testé ici, à tester à l'église
- [x] Résumé modèle validé par Joas et ajouté comme exemple (`consignes/exemple_resume.json`, `service/resumer.py`)
- [ ] Vérifier à l'église, sur un autre message, que Qwen suit le style sans recopier l'histoire de Joseph
- [~] Texte sélectionnable, boutons pour copier résumé, transcription et diagnostic (`interface/app.js`, `service/diagnostic.py`) : à tester à l'église
- [~] Consigne de résumé refaite : structure, longueur, histoires racontées (`consignes/`, `service/resumer.py`) : qualité à juger à l'église avec « Refaire le résumé »
- [~] Case « Orateur » (accueil, import, fiche, liste, copie ; colonne ajoutée à la base existante) : à tester à l'église
- [ ] Fon transcrit en faux français : comprendre pourquoi le tri le laisse passer (attend le diagnostic)
- [ ] Rubrique séparée « Versets en lien avec le message », jamais présentés comme cités
- [ ] Accélérer la transcription, après mesure des durées réelles
- [~] Statistiques d'usage de pyannote coupées (`service/reglages.py`) : reste à pousser
- [~] Choix du micro dans l'application, pulsations du son en direct, micro débranché puis rebranché (`service/micros.py`, `service/enregistrer.py`, `interface/`) : testé avec un faux signal, à tester à l'église
- [~] Bouton « Supprimer l'audio » qui garde transcription et résumé (`service/stockage.py`, `service/api.py`, fiche du culte) : à tester à l'église
- [x] Erreur du tri des langues (`label2id` vide) corrigée dans `service/trier_langue.py`, transcription obtenue à l'église (19/12/2026)
- [~] Résumé sans prédication reconnue, champs remplis en direct, case des passages à vérifier (`service/resumer.py`, `interface/app.js`) : à tester à l'église
- [ ] Déplacer les données sur un disque avec de la place (`DOSSIER_DONNEES` dans `.env`)
- [~] Téléchargement de la Bible refusé (403) : corrigé dans `outils/creer_bible.py`, reste à pousser
- [ ] Compresser `audio.wav` et les morceaux après traitement (disque : 0,7 To libre)
- [ ] Alerte ou démarrage automatique le dimanche à heure fixe si personne ne clique
- [ ] Bloquer les mises à jour Windows pendant le culte (heures d'activité, ou pause des mises à jour)
- [ ] Icône `interface/icone.ico` pour le raccourci du bureau
- [ ] Figer les versions dans `requirements.txt` après la première installation réussie (`donnees/versions.txt`)
- [ ] Script de comparaison Voxtral (phase 4), si whisper-large-v3-french ne suffit pas

## Phase 6 : enregistrement robuste

- [x] Morceaux de 30 s, état du culte, reprise sous 4 h, arrêt après 30 min de silence ou 3 h 30
- [x] Niveau du son en direct, alerte « aucun son », blocage de la mise en veille
- [x] Assemblage des morceaux et trous notés dans les alertes
- [ ] Débrancher l'ordinateur en plein enregistrement : reprise seule (à tester)
- [ ] Réglages Windows : redémarrage au retour du courant (BIOS), session automatique, onduleur

## Phase 7 : interface

- [x] `service/api.py` (FastAPI), `service/application.py` (pywebview)
- [x] `interface/` : bouton principal, niveau, liste, fiche, import, résumé modifiable, bouton publier grisé
- [ ] Une personne de l'église s'en sert sans aide (à tester)

## Phase 8 : installation à l'église

- [x] `installer.bat`, `mettre_a_jour.bat`, `lancer_service.bat`
- [x] Installation réelle : `installer.bat` terminé, application ouverte (19/12/2026)
- [ ] Essai de 5 minutes, puis essai sans internet (à tester)
- [ ] Deux dimanches sans intervention

## Phase 9 : canevas

- [ ] Régler `consignes/canevas_resume.md` avec le pasteur

## Phase 10 : publication

- [x] `service/publier.py` : point d'entrée, désactivé tant que la configuration manque
- [ ] Projet Supabase, table `cultes`, Edge Function WordPress
- [ ] Requête quotidienne contre la pause Supabase
- [ ] Activer le bouton « Publier sur le site »
