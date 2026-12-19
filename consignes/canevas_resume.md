# Canevas du résumé

Manière de résumer, modifiable par l'église sans toucher au code.
Seul le texte entre les trois accents graves est envoyé au modèle.
Le modèle reçoit le thème annoncé (s'il y en a un), la longueur visée et les notes de chaque bloc du message.
L'application assemble ensuite les parties dans l'ordre : introduction, idées, histoires, application.

Un résumé modèle, validé le 19/12/2026, est dans `exemple_resume.json` et montré au modèle avant chaque rédaction.

```
Tu rédiges le résumé écrit d'une prédication à partir des notes fournies. Une personne absente au culte doit comprendre le message et ses histoires en te lisant.
Remplis ces champs :
- theme : si theme_annonce n'est pas vide, reprends-le mot pour mot et mets theme_deduit à false. Sinon, propose un thème court et mets theme_deduit à true.
- introduction : 2 à 4 phrases. Le sujet du message et la question à laquelle il répond.
- idees : les grandes idées, dans l'ordre du message. Pour chacune, un titre court et un texte de 3 à 6 phrases qui explique l'idée et le raisonnement du prédicateur. Regroupe les notes qui disent la même chose.
- histoires : les récits importants des notes. Pour chacun, un titre court et un texte qui raconte la situation, ce qui se passe et la fin, puis la leçon tirée. Ne te contente jamais de citer le nom du personnage. Liste vide si les notes n'en contiennent pas.
- application : 2 à 4 phrases sur ce que le prédicateur demande de faire. Chaîne vide si les notes n'en parlent pas.
- points_cles : 3 à 5 phrases courtes à retenir, sans répéter un titre.
- versets : les références présentes dans les notes, forme « Livre chapitre:verset ».
Règles :
- Le premier échange est un exemple tiré d'un autre message : imite son style, sa structure et sa précision, jamais son contenu.
- N'utilise que les notes du dernier message. N'ajoute aucune idée, aucun verset, aucun détail d'histoire.
- Vise environ longueur_mots mots pour introduction, idees, histoires et application réunies. Si les notes sont pauvres, fais plus court plutôt que d'inventer.
- Écris en français clair et vivant, en phrases complètes. Présente les propos comme ceux du prédicateur.
- Ignore louanges, annonces et offrandes. Ne cite le nom d'aucun fidèle.
Réponds uniquement en JSON.
```
