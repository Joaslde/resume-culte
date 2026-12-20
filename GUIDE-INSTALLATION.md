# Guide d'installation pas à pas

Ce guide dit tout ce que tu as à faire, dans l'ordre. Le reste est automatique.

| Où | Durée | Quoi |
| --- | --- | --- |
| Chez toi | 10 min | Hugging Face (étape A) |
| À l'église | 1 min | Choisir le micro (étape B) |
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

## B. Le micro : rien à acheter

N'importe quel micro marche : celui intégré à l'ordinateur, une webcam avec micro, ou un micro branché.
Pendant l'installation, la liste de tous les micros que Windows voit s'affiche : il suffit de taper le numéro de celui qu'on veut.

Pour un meilleur résultat, sans rien acheter :

- placer l'ordinateur (ou le micro) **près d'un haut-parleur de la salle**, pour bien entendre le prédicateur et le traducteur ;
- éviter de le mettre juste à côté des instruments de musique.

Plus tard, si la transcription est mauvaise à cause du son, on pourra brancher la sortie de la console de mixage sur l'ordinateur. Ce n'est pas nécessaire pour commencer.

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
- **Entrée son** : une liste numérotée des micros s'affiche. Taper le numéro du micro à utiliser. Si un micro externe doit servir, le brancher avant.
- **Jeton** : coller le jeton `hf_...` de l'étape A2. Le script vérifie qu'il marche et que l'accès à pyannote est accepté.

**C5. Attendre**

Le script installe les bibliothèques puis télécharge les modèles. Comptez environ 1 h selon la connexion. Ne pas fermer la fenêtre.
À la fin, l'application s'ouvre seule et deux icônes sont créées :

- sur le bureau, **« Resume du culte »** (la fenêtre) ;
- dans le démarrage de Windows, le service qui enregistre (invisible).

> Si une étape échoue, le script s'arrête avec « ERREUR ». Fais une photo de l'écran et envoie-la moi. On peut relancer `installer.bat` autant de fois que nécessaire : il reprend où il s'est arrêté.

**C6. Premier essai (10 min)**

1. Demander à quelqu'un de parler normalement dans la salle (ou au micro de la salle).
2. Cliquer sur **« Enregistrer la prédication »**. Les barres vertes doivent bouger avec la voix. Un message rouge « Aucun son » veut dire mauvaise entrée : choisir un autre micro dans la liste.
3. Parler 5 minutes, puis cliquer sur **« Terminer la prédication »** et confirmer. Cliquer ensuite sur **« Traiter maintenant »**.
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
3. Le traitement d'un culte de 2 h prend du temps (de l'ordre d'une heure). Après chaque import, cliquer sur **« Traiter maintenant »** dans la fiche : les cultes passent l'un après l'autre.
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

1. À l'église, fermer l'application, puis clic droit sur **`C:\resume-culte\mettre_a_jour.bat`** et **« Exécuter en tant qu'administrateur »**.
2. C'est tout : pas besoin d'ouvrir un terminal. Attendre « Mise a jour terminee », puis rouvrir l'application. Ne pas le lancer pendant un traitement. Il refuse de se lancer pendant un enregistrement et le dimanche avant 14 h. Les cultes déjà enregistrés ne sont jamais touchés.

Pour changer de micro : le choisir dans l'application, sous le bouton « Enregistrer la prédication ». Les barres bougent quand il reçoit du son.

Pour libérer de la place : dans la fiche d'un culte, **« Supprimer l'audio »**. La transcription et le résumé sont gardés.

Pour changer de jeton : double-cliquer sur **`C:\resume-culte\configurer.bat`**.

Pour changer de modèle de résumé (si le 4B manque de finesse) : ouvrir `C:\resume-culte\.env` avec le Bloc-notes, remplacer `MODELE_RESUME=qwen3.5:4b` par `MODELE_RESUME=qwen3.5:9b`, enregistrer, puis dans un terminal :

```bat
ollama pull qwen3.5:9b
```

Ensuite, dans la fiche d'un culte, **« Refaire le résumé »**.

---

## G. Mode d'emploi pour l'équipe du dimanche (à imprimer)

1. Allumer l'ordinateur (en général, il est déjà allumé).
2. Double-cliquer sur l'icône **« Resume du culte »**.
3. Au début de la prédication : cliquer sur **« Enregistrer la prédication »**. Vérifier que **les barres vertes bougent**.
   - Message rouge « Aucun son » : vérifier que le micro est branché et non coupé dans Windows.
4. À la fin de la prédication : cliquer sur **« Terminer la prédication »**, puis **« Confirmer »**.
   - Si vous oubliez, l'ordinateur s'arrête seul après 30 minutes de silence.
5. On peut fermer la fenêtre pendant le culte : l'enregistrement continue.
6. Après le culte, quand la projection est finie : ouvrir la fiche marquée « À traiter » et cliquer sur **« Traiter maintenant »**. Laisser l'ordinateur allumé jusqu'à la fin (le temps restant s'affiche).
7. En cas de coupure de courant : rien à faire, l'enregistrement reprend seul. Si c'est le traitement qui a été coupé, cliquer à nouveau sur « Traiter maintenant ».

---

## H. Dépannage

| Problème | Que faire |
| --- | --- |
| « Aucun son » en rouge | Micro branché et non coupé (Paramètres, Système, Son, Entrée). Sinon, choisir un autre micro dans l'application. |
| La fenêtre dit « Le service ne répond pas » | Redémarrer l'ordinateur. Si ça continue, double-cliquer `lancer_service.bat` et m'envoyer une photo de la fenêtre noire. |
| Un culte reste en « Erreur » | M'envoyer son `erreur.log`. Après correction, bouton « Reprendre le traitement » dans sa fiche. |
| Le résumé invente ou oublie | Le corriger dans la fiche avant de publier, et me le dire : on ajustera la consigne ou le modèle. |
| Disque presque plein (message en haut) | Me prévenir : on compressera les anciens enregistrements. |

---

## Ce qui attend encore

- La publication sur le site (WordPress) viendra après, quand les résumés seront bons. Il faudra alors un accès administrateur au site.
- Avant le lancement réel : accord du pasteur, information de l'assemblée, formalités auprès de l'APDP.
