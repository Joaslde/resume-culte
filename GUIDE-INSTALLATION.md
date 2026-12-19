# Guide d'installation pas à pas

Ce guide dit tout ce que tu as à faire, dans l'ordre. Le reste est automatique.

| Où | Durée | Quoi |
| --- | --- | --- |
| Chez toi | 10 min | Hugging Face (étape A) |
| Magasin ou église | | Le câble de la console (étape B) |
| À l'église | 15 min de clics + environ 1 h d'attente | Installation (étape C) |
| À l'église | 20 min | Réglages Windows, une seule fois (étape D) |
| À l'église | | Tests avec trois cultes (étape E) |

Sur ton PC de développement, il n'y a rien à installer.

---

## A. Chez toi : Hugging Face (10 min)

Tu as déjà un compte. Il reste deux choses à faire, connecté à ce compte.

**A1. Accepter les conditions de pyannote** (le modèle qui sépare les voix)

1. Ouvrir https://huggingface.co/pyannote/speaker-diarization-community-1
2. En haut de la page, remplir le petit formulaire (nom de l'église ou ton nom, et un site web si demandé).
3. Cliquer sur **« Agree and access repository »**.
4. La page doit maintenant afficher les fichiers du modèle, sans formulaire.

**A2. Créer un jeton en lecture**

1. Ouvrir https://huggingface.co/settings/tokens/new?tokenType=read
2. Nom du jeton : `eglise-resume-culte`. Le type « Read » est déjà choisi.
3. Cliquer sur **« Create token »**.
4. Copier le jeton (il commence par `hf_`) et le garder dans une note sur ton téléphone. Il sera demandé une seule fois, à l'église.

> Le jeton ne s'affiche qu'une fois. S'il est perdu, en créer un autre avec le même lien.

---

## B. Le câble entre la console et l'ordinateur

Le son doit venir de la **console de mixage**, pas d'un micro posé dans la salle.

1. Repérer sur la console une sortie libre : **REC OUT**, **2-TRACK OUT**, **AUX OUT** ou **TAPE OUT**.
2. Repérer à l'arrière de l'ordinateur la prise **entrée ligne** (souvent bleue, icône de flèche entrant dans des ondes).
3. Prendre le câble qui va de l'une à l'autre :

| Sortie de la console | Câble à acheter |
| --- | --- |
| 2 prises RCA (rouge et blanche) | Câble « 2 RCA mâles vers jack 3,5 mm stéréo mâle » |
| 2 prises jack 6,35 mm | Câble « 2 jacks 6,35 mm mâles vers jack 3,5 mm stéréo mâle » |
| 1 prise jack 6,35 mm (AUX mono) | Câble « jack 6,35 mm mâle vers jack 3,5 mm mâle » |

**Solution la plus fiable** si l'entrée ligne grésille ou n'existe pas : une petite carte son USB à entrée RCA, par exemple la **Behringer UCA202** (environ 30 €), avec le câble RCA de la console. Elle apparaîtra dans la liste des entrées son sous le nom « USB Audio CODEC ».

4. Demander à la personne du son que cette sortie reçoive **toutes les voix** (prédicateur et traducteur) et le moins possible de musique pendant le message.

---

## C. À l'église : installation (une seule fois)

Prévoir une bonne connexion internet : environ 14 Go à télécharger.

**C1. Ouvrir le terminal en administrateur**

Ouvrir la session Windows qui servira le dimanche (pas un autre compte). Clic droit sur le bouton Démarrer, puis **« Terminal (administrateur) »**. Répondre **Oui** à la question de Windows.

**C2. Coller cette commande** (clic droit dans le terminal pour coller), puis Entrée :

```powershell
winget install -e --id Git.Git --accept-source-agreements --accept-package-agreements; $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User'); git clone https://github.com/Joaslde/resume-culte.git C:\resume-culte; cd C:\resume-culte; .\installer.bat
```

Elle installe Git, récupère le projet dans `C:\resume-culte` et lance l'installation.

**C3. Connexion à GitHub** (le dépôt est privé)

Une fenêtre GitHub s'ouvre : cliquer sur **« Sign in with your browser »**, se connecter avec ton compte **Joaslde**, puis **« Authorize »**. Cette connexion reste enregistrée : elle servira aux mises à jour.

**C4. Répondre aux questions**

- Windows demande plusieurs fois l'autorisation d'installer (Python, FFmpeg, Ollama) : répondre **Oui** à chaque fois.
- **Pilote NVIDIA** : si le script dit qu'il est trop ancien, télécharger le pilote sur https://www.nvidia.com/fr-fr/drivers/ (choisir NVIDIA RTX / Quadro, Quadro P4000, Windows 11), l'installer, redémarrer, puis relancer `C:\resume-culte\installer.bat` d'un double-clic.
- **Entrée son** : une liste numérotée s'affiche. Taper le numéro de l'entrée où est branchée la console (le script signale celle qui y ressemble). Le câble doit être branché avant.
- **Jeton** : coller le jeton `hf_...` de l'étape A2. Le script vérifie qu'il marche et que l'accès à pyannote est accepté.

**C5. Attendre**

Le script installe les bibliothèques puis télécharge les modèles. Comptez environ 1 h selon la connexion. Ne pas fermer la fenêtre.
À la fin, l'application s'ouvre seule et deux icônes sont créées :

- sur le bureau, **« Resume du culte »** (la fenêtre) ;
- dans le démarrage de Windows, le service qui enregistre (invisible).

> Si une étape échoue, le script s'arrête avec « ERREUR ». Fais une photo de l'écran et envoie-la moi. On peut relancer `installer.bat` autant de fois que nécessaire : il reprend où il s'est arrêté.

**C6. Premier essai (10 min)**

1. Demander à quelqu'un de parler dans un micro de la console.
2. Cliquer sur **« Enregistrer le culte »**. La barre verte doit bouger avec la voix. Un message rouge « Aucun son » veut dire mauvaise entrée : relancer `C:\resume-culte\configurer.bat` pour en choisir une autre.
3. Parler 5 minutes, puis cliquer sur **« Terminer le culte »** et confirmer.
4. Le culte passe par « Transcription », puis « Résumé ». Sur 5 minutes de paroles sans vraie prédication, le résumé peut être vide ou en erreur « Aucun bloc reconnu comme la prédication » : c'est normal. L'important est que la transcription apparaisse.
5. **Couper internet** (câble ou Wi-Fi) et recommencer les points 2 à 4. Tout doit marcher pareil.

---

## D. À l'église : réglages Windows (une seule fois, 20 min)

Pour que l'enregistrement reprenne seul après une coupure de courant.

**D1. Redémarrage automatique au retour du courant (BIOS)**

1. Redémarrer l'ordinateur et appuyer plusieurs fois sur **F2** dès le logo Dell.
2. Aller dans **Power Management**, puis **AC Recovery**.
3. Choisir **Power On**, puis **Apply** et **Exit**.

**D2. Ouverture de session automatique**

Le plus simple est l'outil officiel Microsoft **Autologon** :

1. Le télécharger : https://learn.microsoft.com/fr-fr/sysinternals/downloads/autologon
2. Ouvrir le fichier zip, lancer `Autologon64.exe`.
3. Le nom d'utilisateur est déjà rempli : taper le mot de passe de la session, cliquer sur **Enable**.

**D3. Pas de redémarrage pour mise à jour pendant le culte**

Paramètres, **Windows Update**, **Options avancées**, **Heures d'activité** : choisir « Manuellement », de **6 h** à **23 h**.

**D4. Onduleur (conseillé)**

Un petit onduleur (environ 80 à 120 €) évite la plupart des coupures courtes. Brancher l'ordinateur dessus, pas l'écran de projection.

La mise en veille est déjà désactivée par `installer.bat`.

---

## E. Tester avec trois vrais cultes

1. Copier trois enregistrements de cultes déjà faits (mp3, wav, mp4...) sur l'ordinateur de l'église, avec une clé USB par exemple.
2. Dans l'application : **« Importer un enregistrement »**, choisir le fichier et la date du culte, **« Importer »**.
3. Le traitement d'un culte de 2 h prend du temps (de l'ordre d'une heure). Les trois peuvent être importés d'un coup : ils passent l'un après l'autre.
4. Pour chaque culte prêt, regarder :
   - la **transcription** : est-ce qu'on y trouve des phrases en fon déformées en faux français ?
   - le **thème** et le **résumé** : est-ce fidèle au message ?
   - les **alertes** : versets retirés, passages peu sûrs.
5. M'envoyer ce que tu remarques. Pour une erreur, m'envoyer le fichier `C:\resume-culte\donnees\cultes\00001\erreur.log` (le numéro change selon le culte) et `C:\resume-culte\donnees\service.log`.

**Mesurer la précision (plus tard, phase 4)**

Pour gagner du temps : prends 10 minutes du message, passe-les dans **ton propre modèle de transcription** sur ton PC, puis corrige le texte à la main en réécoutant. Ça va beaucoup plus vite que de tout taper. Enregistre le résultat corrigé en `reference.txt`, puis sur l'ordinateur de l'église, dans un terminal ouvert dans `C:\resume-culte` :

```bat
.venv\Scripts\python.exe outils\mesurer_wer.py reference.txt donnees\cultes\00001\transcription.json 1800 2400
```

`1800 2400` = de la 30e à la 40e minute de l'enregistrement (en secondes). Le résultat donne les mots faux sur 100 et les références bibliques manquantes ou fausses.

---

## F. Les mises à jour

Quand je modifie le code et qu'on l'a poussé sur GitHub :

1. À l'église, double-cliquer sur **`C:\resume-culte\mettre_a_jour.bat`**.
2. C'est tout. Il refuse de se lancer pendant un enregistrement et le dimanche avant 14 h. Les cultes déjà enregistrés ne sont jamais touchés.

Pour changer d'entrée son ou de jeton : double-cliquer sur **`C:\resume-culte\configurer.bat`**.

Pour changer de modèle de résumé (si le 4B manque de finesse) : ouvrir `C:\resume-culte\.env` avec le Bloc-notes, remplacer `MODELE_RESUME=qwen3.5:4b` par `MODELE_RESUME=qwen3.5:9b`, enregistrer, puis dans un terminal :

```bat
ollama pull qwen3.5:9b
```

Ensuite, dans la fiche d'un culte, **« Refaire le résumé »**.

---

## G. Mode d'emploi pour l'équipe du dimanche (à imprimer)

1. Allumer l'ordinateur (en général, il est déjà allumé).
2. Double-cliquer sur l'icône **« Resume du culte »**.
3. Au début du culte : cliquer sur **« Enregistrer le culte »**. Vérifier que la **barre verte bouge**.
   - Message rouge « Aucun son » : vérifier le câble de la console et que la console est allumée.
4. À la fin du culte : cliquer sur **« Terminer le culte »**, puis **« Confirmer »**.
   - Si vous oubliez, l'ordinateur s'arrête seul après 30 minutes de silence.
5. On peut fermer la fenêtre pendant le culte : l'enregistrement continue.
6. Ne pas éteindre l'ordinateur juste après : la transcription et le résumé se font dans l'heure qui suit.
7. En cas de coupure de courant : rien à faire, l'enregistrement reprend seul.

---

## H. Dépannage

| Problème | Que faire |
| --- | --- |
| « Aucun son » en rouge | Câble, console allumée, bonne sortie. Sinon `configurer.bat` pour choisir une autre entrée. |
| La fenêtre dit « Le service ne répond pas » | Redémarrer l'ordinateur. Si ça continue, double-cliquer `lancer_service.bat` et m'envoyer une photo de la fenêtre noire. |
| Un culte reste en « Erreur » | M'envoyer son `erreur.log`. Après correction, bouton « Reprendre le traitement » dans sa fiche. |
| Le résumé invente ou oublie | Le corriger dans la fiche avant de publier, et me le dire : on ajustera la consigne ou le modèle. |
| Disque presque plein (message en haut) | Me prévenir : on compressera les anciens enregistrements. |

---

## Ce qui attend encore

- La publication sur le site (WordPress) viendra après, quand les résumés seront bons. Il faudra alors un accès administrateur au site.
- Avant le lancement réel : accord du pasteur, information de l'assemblée, formalités auprès de l'APDP.
