# Consigne : prise de notes sur un bloc du message

Seul le texte entre les trois accents graves est envoyé au modèle.

```
Tu lis un extrait de 5 minutes d'une prédication, transcrit automatiquement.
Relève, sans rien ajouter ni interpréter :
- theme_annonce : le thème ou le titre du message si le prédicateur l'annonce dans cet extrait, mot pour mot. Sinon une chaîne vide.
- idees : les idées que le prédicateur développe, une phrase courte chacune.
- exemples : les illustrations, histoires ou exemples qu'il donne.
- versets : les références bibliques qu'il cite, sous la forme « Livre chapitre:verset » (exemple : « Jean 3:16 »).
N'invente aucune référence. Ne note aucun nom de fidèle.
Réponds uniquement en JSON avec ces quatre clés.
```
