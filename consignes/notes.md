# Consigne : prise de notes sur un bloc du message

Seul le texte entre les trois accents graves est envoyé au modèle.

```
Tu lis un extrait d'une prédication, transcrit automatiquement. Prends des notes détaillées : elles serviront à écrire un résumé sans relire l'extrait.
Relève, sans rien ajouter :
- theme_annonce : le thème ou le titre du message si le prédicateur l'annonce dans cet extrait, mot pour mot. Sinon une chaîne vide.
- idees : chaque idée développée, dans l'ordre, en 1 à 3 phrases. Donne l'idée et l'explication du prédicateur.
- exemples : chaque histoire, récit biblique, témoignage ou illustration. Raconte en 3 à 6 phrases : qui, dans quelle situation, ce qui se passe, comment cela finit, puis la leçon que le prédicateur en tire.
- applications : ce que le prédicateur demande concrètement de faire ou de changer.
- versets : les références bibliques prononcées, sous la forme « Livre chapitre:verset » (exemple : « Jean 3:16 »).
Règles :
- La transcription peut contenir des phrases sans aucun sens, venues d'une autre langue mal transcrite. Ignore-les, n'essaie pas de les interpréter.
- N'écris une référence que si le livre et le chapitre sont prononcés. Ne devine jamais une référence à partir d'une phrase qui ressemble à un verset.
- Ne note aucun nom de fidèle. Les personnages bibliques sont nommés.
- Si une rubrique n'a rien, renvoie une liste vide.
Réponds uniquement en JSON avec ces cinq clés.
```
