# Résumé automatique du culte : plan du projet

17 déc. 2026 · @Joas LAADE

## En bref

Une personne ouvre l’application avec une icône, clique sur « Enregistrer le culte », puis sur « Terminer » à la fin. Si elle oublie ce second clic, l’application s’arrête seule. La transcription et le résumé du message (thème, idées fortes, versets) se font ensuite automatiquement et se rangent dans l’application. Un bouton « Publier sur le site » enverra le résumé sur WordPress, une fois la connexion au site en place.

Quatre choix portent le projet :

- **Un seul enregistrement, trié par des modèles.** Le script sépare les voix, reconnaît la langue de chacune, écarte le fon et ne transcrit que le français.
- **Enregistrement par morceaux de 30 secondes.** Une coupure fait perdre 30 secondes au plus, et l’enregistrement reprend dans le même culte.
- **Traitement sur l’ordinateur de l’église.** Internet ne sert qu’à envoyer le résumé final.
- **Résumé automatique, publication par un bouton.** Quelqu’un peut lire le résumé avant de le publier. La publication sans clic reste possible plus tard.

## Un dimanche, du clic à la publication

*Diagram: Le résumé se fait seul, la publication se fait par un bouton (Parcours d'un culte · 9 étapes)*

Un enregistrement importé à la main entre à l’étape 2, avec la date du culte choisie par l’utilisateur. Chaque étape sauvegarde son résultat : en cas de panne, le traitement repart de la dernière étape terminée.

## Outils retenus

L’application est une interface Vue posée sur un service Python, tous deux installés sur l’ordinateur de l’église.

| Rôle | Outil | Raison |
| --- | --- | --- |
| Interface | Vue | Boutons, liste des cultes, import, relecture |
| Service | Python avec FastAPI | Continue même si la fenêtre est fermée |
| Prise de son | Sortie de la console reliée à l’ordinateur | Un seul enregistrement, sans l’écho de la salle |
| Enregistrement | FFmpeg | Écrit des morceaux de 30 secondes |
| Séparation des voix | [pyannote community-1](https://huggingface.co/pyannote/speaker-diarization-community-1) | Repère qui parle et à quel moment |
| Reconnaissance de la langue | [mms-lid-512](https://huggingface.co/facebook/mms-lid-512) | Connaît le français et le fon |
| Transcription | [faster-whisper](https://github.com/SYSTRAN/faster-whisper) avec [whisper-large-v3-french](https://huggingface.co/bofenghuang/whisper-large-v3-french/blob/main/README.md?code=true) | Spécialisé en français, testé sur du français à accent africain |
| Résumé | Ollama avec Qwen3.5 4B | API locale simple |
| Versets | Bible Louis Segond 1910 dans une base SQLite | Texte exact, hors ligne |
| Archive et site | Supabase, Edge Function, WordPress | Consultation et publication |

La fiche de whisper-large-v3-french annonce 4,2 % de mots faux sur un jeu de test de français à accent africain. Une vraie prédication, avec foule et interprète, donnera un résultat moins bon : il faut le mesurer sur place. Voxtral, le modèle ouvert de Mistral, est le concurrent à tester sur les mêmes extraits.

### Faire tourner le modèle de résumé sans ouvrir de logiciel

Ollama est le choix retenu. Sous Windows, il [tourne en arrière-plan](https://docs.ollama.com/windows) et répond à l’adresse `http://localhost:11434`. Personne n’ouvre Ollama : l’application lui envoie le texte et reçoit le résumé.

1. `installer.bat` installe Ollama et télécharge le modèle une seule fois avec `ollama pull`.
2. Avant chaque résumé, `resumer.py` vérifie qu’Ollama répond. Sinon, il lance lui-même `ollama serve`.
3. Il envoie les notes et la consigne à l’API, puis enregistre la réponse.
4. Il libère la mémoire avec `keep_alive: 0`. En cas d’échec, il réessaie trois fois, puis affiche une erreur dans la fiche du culte.

LM Studio peut aussi [fonctionner sans fenêtre](https://lmstudio.ai/docs/developer/core/headless), mais demande plus de réglages. Colibri sert aux modèles trop gros pour la mémoire, ce qui n’est pas le cas ici.

Les modèles de séparation des voix, de langue et de transcription ne passent pas par Ollama : les scripts Python les chargent directement.

Les modèles se chargent l’un après l’autre, jamais ensemble, pour ne pas saturer la mémoire.

### L’ordinateur de l’église

La machine suffit pour tout le projet. Sa carte graphique date de 2017 et demande trois réglages précis.

| Élément | Mesuré | Conséquence |
| --- | --- | --- |
| Modèle | Dell Precision 7920 Tower, Windows | Scripts `.bat` adaptés |
| Processeur | 2 × Intel Xeon Gold 6134 à 3,2 GHz | Peut prendre le relais de la carte graphique |
| Mémoire vive | 64 Go | Permet un modèle de résumé plus grand |
| Carte graphique | NVIDIA Quadro P4000, 8 Go | Suffit pour la transcription en `int8` |
| Stockage | 3,83 To utilisés sur 4,55 To | Environ 0,7 To libre |

- **Transcription en `int8`.** Le mode `float16`, proposé par défaut dans beaucoup d’exemples, n’est pas adapté à cette génération de carte.
- **PyTorch 2.14 au maximum, en version CUDA 12.6.** Les versions suivantes [ne prennent plus en charge cette génération](https://dev-discuss.pytorch.org/t/notice-cuda-12-6-wheels-will-no-longer-be-published-from-pytorch-2-15-drops-maxwell-pascal-volta/3432). Le numéro de version doit être fixé dans `installer.bat`.
- **Pilote NVIDIA 570 ou plus récent**, [exigé par Ollama](https://docs.ollama.com/gpu) pour cette carte.

### Choix du modèle de résumé

Le modèle de départ est Qwen3.5 4B, choisi pour sa légèreté. Il occupe moins de la moitié de la mémoire de la carte graphique et reçoit le message par petits blocs, ce qui convient à un petit modèle. Le nom du modèle est un réglage du fichier `.env` : en changer ne demande aucune modification du code.

| Ordre | Modèle | Commande | Téléchargement | Vitesse attendue ici (estimation) |
| --- | --- | --- | --- | --- |
| 1, retenu | Qwen3.5 4B | `ollama pull qwen3.5:4b` | 3,4 Go | 30 à 45 tokens par seconde |
| 2, si le résumé manque de finesse | Qwen3.5 9B | `ollama pull qwen3.5:9b` | 6,6 Go | 20 à 30 tokens par seconde |
| 3, en dernier recours | Gemma 4 26B | `ollama pull gemma4:26b` | 18 Go | 10 à 20 tokens par seconde |

La vitesse réelle se lit avec `ollama run qwen3.5:4b --verbose`. Le mode réflexion est désactivé (`think: false` dans l’API), car il ralentit beaucoup la réponse.

On passe au modèle suivant seulement si, sur trois vrais messages, le résumé oublie une idée centrale ou en invente une.

## L’application sur l’ordinateur de l’église

Une icône sur le bureau ouvre une fenêtre simple, sans navigateur ni ligne de commande. Cette fenêtre affiche l’interface Vue grâce à pywebview, un petit outil Python.

| Zone de l’écran | Contenu |
| --- | --- |
| Bouton principal | « Enregistrer le culte », qui devient « Terminer le culte » pendant l’enregistrement |
| Pendant l’enregistrement | Durée, niveau du son, alerte si aucun son n’arrive |
| Importer | Choix d’un fichier et de la date du culte |
| Liste des cultes | Date, thème et état : en cours, transcription, résumé, prêt, publié, erreur |
| Fiche d’un culte | Lecteur audio, transcription, résumé modifiable, versets, passages peu sûrs |
| Publier sur le site | Bouton grisé tant que WordPress n’est pas connecté |

Les cultes sont enregistrés dans une base SQLite sur l’ordinateur. L’application fonctionne donc entièrement avant d’être reliée à Supabase et à WordPress.

## Du développement à l’installation

Le projet se crée sur l’ordinateur de Joas, passe par un dépôt GitHub privé, puis s’installe sur l’ordinateur de l’église.

### Structure du dépôt

```
resume-culte/
  interface/            interface Vue
  service/
    enregistrer.py      morceaux de 30 s, reprise, arrêt
    separer_voix.py     pyannote
    trier_langue.py     mms-lid-512
    transcrire.py       whisper-large-v3-french
    resumer.py          Ollama
    verifier_versets.py Bible locale
    publier.py          WordPress, plus tard
    application.py      fenêtre et enchaînement des étapes
  consignes/
    canevas_resume.md   manière de résumer
    vocabulaire.txt     noms et livres bibliques
  installer.bat         première installation
  mettre_a_jour.bat     mises à jour
  config.exemple.env    réglages à copier
  README.md
```

### Ce qui ne va jamais sur GitHub

- Les modèles d’IA : ils pèsent plusieurs Go et GitHub refuse les fichiers de plus de 100 Mo. `installer.bat` les télécharge.
- Les enregistrements, transcriptions et résumés de l’église.
- Le fichier `.env`, avec le jeton Hugging Face et les futurs accès WordPress.

Ces éléments sont listés dans `.gitignore` dès le premier envoi.

### Première installation à l’église

1. Installer Git, Python, FFmpeg et Ollama.
2. Récupérer le projet avec `git clone`. Cette commande sert une seule fois.
3. Copier `config.exemple.env` en `.env`, puis choisir les modèles et l’entrée son.
4. Lancer `installer.bat` : il installe les bibliothèques, télécharge les modèles et crée l’icône sur le bureau.
5. Faire un essai de 5 minutes, puis couper internet et recommencer.

Prévoir une bonne connexion ce jour-là, car les modèles représentent plusieurs Go. Ils peuvent aussi être apportés sur une clé USB.

### Mises à jour

Après chaque `git push` depuis l’ordinateur de Joas, il suffit de lancer `mettre_a_jour.bat` à l’église. Ce script fait le `git pull`, met à jour les bibliothèques et garde les cultes déjà enregistrés. Il refuse de démarrer pendant un enregistrement. Ne jamais mettre à jour le dimanche matin.

### Deux ordinateurs différents

Si l’ordinateur de développement est moins puissant, son fichier `.env` indique des modèles plus petits pour tester l’enchaînement. La précision se juge uniquement avec les modèles de l’église.

## Enregistrer sans rien perdre

L’enregistrement est écrit sur le disque toutes les 30 secondes, par un service qui tourne même si la fenêtre de l’application est fermée.

### Coupure de courant ou redémarrage

Une coupure n’est jamais prise pour la fin du culte. Sans clic sur « Terminer », le culte reste « en cours » : l’application reprend seule dans le même culte et ne crée pas un second enregistrement.

1. Au clic, l’application crée un dossier pour le culte et un fichier d’état « en cours ».
2. FFmpeg y dépose un morceau audio daté toutes les 30 secondes.
3. Au redémarrage, l’application lit l’état. Si le culte a commencé il y a moins de 4 heures, elle relance l’enregistrement dans le même dossier.
4. Sinon, elle clôt le culte et traite ce qui a été enregistré.
5. À la fin, les morceaux sont assemblés dans l’ordre. Le trou est noté dans la fiche du culte.

Pour que cela marche sans personne, trois réglages sont nécessaires sur l’ordinateur : redémarrage automatique au retour du courant (dans le BIOS), ouverture de session automatique, lancement de l’application au démarrage. Un onduleur évite la plupart des coupures courtes.

### Fin du culte : manuelle ou automatique

Le signal normal est un clic sur « Terminer le culte ». L’application demande une confirmation, pour éviter un clic par erreur, puis la transcription et le résumé démarrent aussitôt.

Si personne ne clique, l’enregistrement s’arrête au premier de ces deux signaux, et le traitement démarre de la même façon :

- 30 minutes sans parole ni musique
- 3 h 30 d’enregistrement, car après le culte les gens parlent encore et le silence peut ne jamais venir

### Importer un enregistrement

L’utilisateur dépose un fichier audio ou vidéo et indique la date du culte. Le fichier suit ensuite le même parcours. Si cette date a déjà un résumé, l’application demande s’il faut le remplacer ou ajouter un second culte.

## Garder le français, écarter le fon

Le tri se fait avant la transcription. Whisper ne connaît pas le fon : si on lui en donne, il invente des phrases en français, et ces phrases finiraient dans le résumé.

### Un seul enregistrement, trois modèles à la suite

L’application enregistre une seule fois, toutes voix mélangées. Un script enchaîne ensuite trois modèles spécialisés, sans intervention humaine :

1. **Séparer les voix.** [pyannote community-1](https://huggingface.co/pyannote/speaker-diarization-community-1) indique qui parle et à quel moment : voix A, voix B, et ainsi de suite.
2. **Reconnaître la langue.** [mms-lid-512](https://huggingface.co/facebook/mms-lid-512) écoute les passages de chaque voix. Seuls ses scores de français et de fon sont comparés. La voix en fon est écartée.
3. **Transcrire.** whisper-large-v3-french ne reçoit que les passages en français.

### Cas difficiles

La langue est vérifiée par voix, puis passage par passage, ce qui couvre la plupart des situations d’un culte traduit.

- **Le prédicateur glisse une phrase en fon.** Ce passage est écarté, le reste de sa voix est gardé.
- **Le traducteur commence avant la fin de la phrase.** Les deux voix se chevauchent : le passage est marqué peu sûr et n’est pas cité dans le résumé.
- **Un passage très court, comme « Amen ».** La langue est difficile à reconnaître : il prend celle de la voix qui parle.

La licence de mms-lid-512 interdit l’usage commercial. Elle convient à un usage interne de l’église, pas à une revente de l’application. pyannote community-1 est sous licence CC-BY-4.0 : il faut accepter ses conditions une fois sur Hugging Face, puis il fonctionne hors ligne.

### Rendre la transcription précise

- **Le son d’abord.** Une sortie directe de la console, sans musique de fond pendant le message.
- **Le modèle le plus précis, pas le plus rapide.** Le culte est traité après coup, donc la durée compte peu.
- **Un vocabulaire fourni.** Livres de la Bible, noms des pasteurs, nom de l’église, expressions courantes.
- **Aucune correction par le modèle de résumé.** Il pourrait remplacer un mot mal entendu par un mot inventé. Les passages peu sûrs sont marqués, pas réécrits.
- **Une mesure, pas une impression.** Transcrire à la main 10 minutes de trois messages différents, puis comparer. Objectif proposé : moins de 10 mots faux sur 100, et aucune référence biblique fausse.

## Trouver le message et le résumer

Le modèle local travaille en trois passages courts plutôt qu’en une seule grande demande : il se trompe moins et chaque passage peut être contrôlé.

1. **Repérer.** La transcription est découpée en blocs de 5 minutes. Le modèle classe chaque bloc : louange, prière, annonces, offrande, message, autre. Le message est la plus longue suite de blocs « message ».
2. **Prendre des notes.** Pour chaque bloc du message, il relève les idées, les exemples et les versets, sans rien ajouter.
3. **Rédiger.** À partir des notes, il écrit le thème, le résumé et les points à retenir.

Le thème est celui que le prédicateur annonce, même s’il le donne au milieu du message. S’il ne l’annonce jamais, le modèle en propose un, marqué « thème déduit ».

### Consigne de départ pour la rédaction

```
Tu résumes la prédication d'un culte à partir des notes fournies.
Règles :
- N'utilise que les notes. N'ajoute aucune idée, aucun verset, aucun exemple.
- Si le thème est annoncé, reprends-le mot pour mot. Sinon, propose-le et mets theme_deduit à true.
- Ignore louanges, annonces, offrandes et témoignages personnels.
- Ne cite le nom d'aucun fidèle.
Réponds uniquement en JSON avec :
theme, theme_deduit, resume (3 à 5 paragraphes), points_cles (3 à 5), versets (références)
```

Cette consigne est rangée dans `consignes/canevas_resume.md`. L’église pourra y imposer son canevas plus tard, sans toucher au code.

### Versets

Le modèle ne fournit que la référence. Le texte du verset vient d’une Bible enregistrée sur l’ordinateur, par exemple la Louis Segond 1910, du domaine public. Une référence qui n’existe pas ou qui n’apparaît pas dans la transcription est retirée et signalée.

### Piège à éviter

Ollama limite la longueur lue par défaut et coupe le reste du texte. Il faut régler `num_ctx` (16 384 pour commencer), sinon le résumé ignore une partie du message.

## Base de données et publication WordPress

Cette partie vient après, quand l’application donne de bons résumés. Supabase garde alors une copie des résumés et une Edge Function les publie. L’audio et la transcription complète restent sur l’ordinateur de l’église.

### Table `cultes`

| Champ | Contenu |
| --- | --- |
| `date_culte` | Date choisie ou date du jour |
| `statut` | en\_cours, transcription, resume, pret, publie, erreur |
| `theme`, `theme_deduit` | Thème et son origine |
| `resume`, `points_cles`, `versets` | Texte et listes validées |
| `alertes` | Contrôles échoués, coupures |
| `wp_post_id` | Numéro de l’article, évite les doublons |

### Publication

1. Un clic sur « Publier sur le site » envoie le résumé à Supabase. Sans internet, l’application le garde et réessaie.
2. L’ajout déclenche l’Edge Function.
3. La fonction crée l’article avec l’API REST de WordPress, dans la catégorie « Résumés de culte ».
4. Elle enregistre `wp_post_id`. Si ce numéro existe déjà, elle met à jour l’article au lieu d’en créer un autre.

Pour publier sans clic plus tard, il suffira de déclencher l’étape 1 dès que le résumé passe tous les contrôles.

La connexion utilise un [mot de passe d’application WordPress](https://developer.wordpress.org/advanced-administration/security/application-passwords/), sur un compte réservé à cet usage. Le site doit être en HTTPS. Le mot de passe reste dans les secrets Supabase, jamais dans l’application.

### Limites de l’offre gratuite Supabase

Un projet gratuit est [mis en pause après une semaine sans activité](https://supabase.com/pricing), alors que le culte a lieu une fois par semaine. L’application doit donc faire une petite requête chaque jour. L’offre gratuite limite aussi à 2 projets actifs, 1 Go de stockage et 50 Mo par fichier : l’audio n’y a pas sa place.

## Problèmes à prévoir

Le risque principal est de publier, au nom de l’église, une phrase que le prédicateur n’a pas dite.

| Problème | Solution |
| --- | --- |
| Le résumé déforme le message | Lecture du résumé dans l’application avant de cliquer sur « Publier sur le site » |
| Micro de l’ordinateur posé dans la salle : écho, foule, musique | Prendre le son à la sortie de la console |
| Noms propres et livres bibliques mal écrits | Liste de vocabulaire donnée au modèle, corrigée chaque semaine |
| Le prédicateur prêche en fon et le traducteur parle français | Le tri suit la langue, pas la personne : la voix en français est gardée |
| Personne ne clique sur « Enregistrer » | Alerte, ou démarrage automatique le dimanche à heure fixe |
| Mise en veille ou mise à jour Windows pendant le culte | Les bloquer pendant l’enregistrement |
| Mauvaise entrée son choisie, aucun son enregistré | Test du niveau au clic, alerte visible en rouge |
| Disque plein | Vérifier l’espace au démarrage, compresser l’audio après traitement |
| Témoignages ou sujets de prière nominatifs | Les exclure du résumé, limiter l’accès aux transcriptions |
| Voix enregistrées et données liées à la religion | Prévenir l’assemblée et vérifier les formalités auprès de l’APDP avant le lancement |

## Étapes de construction

La précision se prouve en premier, avec de simples scripts. L’interface et WordPress viennent seulement quand le résumé est fiable.

1. **Dépôt.** Créer le dépôt GitHub privé avec sa structure et son `.gitignore`. Terminé quand un `git clone` fonctionne sur un second ordinateur.
2. **Prise de son.** Enregistrer un vrai culte depuis la console, en un seul fichier. Terminé quand les deux voix s’entendent clairement.
3. **Tri français et fon.** Tester la séparation des voix, puis la reconnaissance de la langue, sur trois extraits de 10 minutes. Terminé quand aucune phrase en fon n’arrive à la transcription.
4. **Transcription.** Comparer whisper-large-v3-french, whisper-large-v3 et Voxtral sur ces extraits, transcrits aussi à la main. Terminé quand un modèle passe sous 10 mots faux sur 100.
5. **Résumé et versets.** Faire tourner le résumé sur trois messages. Terminé quand le pasteur valide les trois sans corriger le fond.
6. **Enregistrement robuste.** Ajouter les morceaux, la reprise et l’arrêt automatique. Terminé quand on débranche l’ordinateur en plein enregistrement et qu’il reprend seul.
7. **Interface.** Construire la fenêtre, la liste des cultes, la fiche et l’import. Terminé quand une personne de l’église s’en sert sans aide.
8. **Installation à l’église.** Écrire `installer.bat` et `mettre_a_jour.bat`, puis installer. Terminé après deux dimanches sans intervention.
9. **Canevas.** Régler la manière de résumer avec le pasteur.
10. **Publication.** Brancher Supabase et WordPress, puis activer le bouton « Publier sur le site ».

## À vérifier avant de commencer

- [ ] Ordinateur : version du pilote NVIDIA, et usage pendant le culte (projection, diffusion en direct)
- [ ] Console de son : a-t-elle une sortie libre à relier à l’ordinateur ?
- [ ] Site WordPress : accès administrateur, HTTPS, catégorie réservée aux résumés
- [ ] Responsable qui relit les premiers résumés et reçoit les alertes
- [ ] Accord du pasteur pour l’enregistrement et la publication
- [ ] Trois enregistrements de cultes déjà existants, pour les premiers tests

## Sources

- [whisper-large-v3-french, fiche du modèle](https://huggingface.co/bofenghuang/whisper-large-v3-french/blob/main/README.md?code=true)
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
- [pyannote community-1, fiche du modèle](https://huggingface.co/pyannote/speaker-diarization-community-1)
- [mms-lid-512, fiche du modèle](https://huggingface.co/facebook/mms-lid-512)
- [Tarifs et limites Supabase](https://supabase.com/pricing)
- [Mots de passe d’application WordPress](https://developer.wordpress.org/advanced-administration/security/application-passwords/)
