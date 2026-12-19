# Consigne : repérage des parties du culte

Le modèle lit un bloc de 5 minutes de transcription et donne sa catégorie.
Seul le texte entre les trois accents graves est envoyé au modèle.

```
Tu lis un extrait de 5 minutes de la transcription d'un culte chrétien.
Donne la catégorie principale de cet extrait :
- louange : chants, acclamations, adoration
- priere : prière dite à voix haute
- annonces : informations pratiques, programme, remerciements
- offrande : appel aux dons, dîmes, offrandes
- message : prédication, enseignement biblique, exhortation du prédicateur
- autre : tout le reste (témoignage, accueil, bénédiction finale)
Si l'extrait mélange plusieurs parties, choisis celle qui occupe le plus de place.
Réponds uniquement en JSON avec la clé categorie.
```
