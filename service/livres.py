"""Les 66 livres de la Bible : numéro, nom Louis Segond, autres écritures et abréviations."""
import re
import unicodedata

LIVRES = [
    (1, "Genèse", ["gn", "gen"]),
    (2, "Exode", ["ex"]),
    (3, "Lévitique", ["lv", "lev"]),
    (4, "Nombres", ["nb", "nom"]),
    (5, "Deutéronome", ["dt", "deut"]),
    (6, "Josué", ["jos"]),
    (7, "Juges", ["jg"]),
    (8, "Ruth", ["rt", "rth"]),
    (9, "1 Samuel", ["1 s", "1 sam"]),
    (10, "2 Samuel", ["2 s", "2 sam"]),
    (11, "1 Rois", ["1 r"]),
    (12, "2 Rois", ["2 r"]),
    (13, "1 Chroniques", ["1 ch", "1 chr"]),
    (14, "2 Chroniques", ["2 ch", "2 chr"]),
    (15, "Esdras", ["esd"]),
    (16, "Néhémie", ["ne", "neh"]),
    (17, "Esther", ["est"]),
    (18, "Job", ["jb"]),
    (19, "Psaumes", ["ps", "psaume"]),
    (20, "Proverbes", ["pr", "prov", "proverbe"]),
    (21, "Ecclésiaste", ["ec", "qo", "eccl"]),
    (22, "Cantique des cantiques", ["ct", "cantique", "cantiques"]),
    (23, "Ésaïe", ["es", "esaie", "is", "isaie"]),
    (24, "Jérémie", ["jr", "jer"]),
    (25, "Lamentations", ["lm", "lam"]),
    (26, "Ézéchiel", ["ez", "ezech"]),
    (27, "Daniel", ["dn", "dan"]),
    (28, "Osée", ["os"]),
    (29, "Joël", ["jl"]),
    (30, "Amos", ["am"]),
    (31, "Abdias", ["ab", "abd"]),
    (32, "Jonas", ["jon"]),
    (33, "Michée", ["mi"]),
    (34, "Nahum", ["na"]),
    (35, "Habacuc", ["ha", "hab"]),
    (36, "Sophonie", ["so", "soph"]),
    (37, "Aggée", ["ag"]),
    (38, "Zacharie", ["za", "zach"]),
    (39, "Malachie", ["ml", "mal"]),
    (40, "Matthieu", ["mt", "matt"]),
    (41, "Marc", ["mc", "mr"]),
    (42, "Luc", ["lc"]),
    (43, "Jean", ["jn"]),
    (44, "Actes", ["ac", "actes des apotres"]),
    (45, "Romains", ["rm", "rom"]),
    (46, "1 Corinthiens", ["1 co", "1 cor"]),
    (47, "2 Corinthiens", ["2 co", "2 cor"]),
    (48, "Galates", ["ga", "gal"]),
    (49, "Éphésiens", ["ep", "eph"]),
    (50, "Philippiens", ["ph", "phil"]),
    (51, "Colossiens", ["col"]),
    (52, "1 Thessaloniciens", ["1 th", "1 thess"]),
    (53, "2 Thessaloniciens", ["2 th", "2 thess"]),
    (54, "1 Timothée", ["1 tm", "1 tim"]),
    (55, "2 Timothée", ["2 tm", "2 tim"]),
    (56, "Tite", ["tt"]),
    (57, "Philémon", ["phm"]),
    (58, "Hébreux", ["he", "heb"]),
    (59, "Jacques", ["jc", "jac"]),
    (60, "1 Pierre", ["1 p", "1 pi"]),
    (61, "2 Pierre", ["2 p", "2 pi"]),
    (62, "1 Jean", ["1 jn"]),
    (63, "2 Jean", ["2 jn"]),
    (64, "3 Jean", ["3 jn"]),
    (65, "Jude", ["jd"]),
    (66, "Apocalypse", ["ap", "apoc"]),
]

_ORDINAUX = [
    (r"\b(premiere|premier|1ere|1er|1re|i)\b", "1"),
    (r"\b(deuxieme|seconde|second|2eme|2e|ii)\b", "2"),
    (r"\b(troisieme|3eme|3e|iii)\b", "3"),
]


def normaliser(texte: str) -> str:
    """Minuscules, sans accents, ponctuation réduite, ordinaux en chiffres."""
    t = unicodedata.normalize("NFD", texte.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = t.replace("\u2019", "'").replace(".", " ")
    for motif, chiffre in _ORDINAUX:
        t = re.sub(motif, chiffre, t)
    t = re.sub(r"(\d)([a-z])", r"\1 \2", t)
    return re.sub(r"\s+", " ", t).strip()


def _sans_pluriel(forme: str) -> str:
    """La transcription oublie souvent la lettre muette finale : « Hébreu », « Romain »."""
    return forme[:-1] if len(forme) >= 5 and forme[-1] in "sx" else forme


def _table() -> dict[str, int]:
    table = {}
    for nr, nom, autres in LIVRES:
        for forme in [nom, *autres]:
            table[normaliser(forme)] = nr
            table.setdefault(_sans_pluriel(normaliser(forme)), nr)
    return table


TABLE = _table()
NOMS = {nr: nom for nr, nom, _ in LIVRES}


def numero_livre(nom: str) -> int | None:
    return TABLE.get(normaliser(nom))


def formes_longues(nr: int) -> list[str]:
    """Formes à chercher dans la transcription : jamais les abréviations (« est », « mal »...).

    Nom complet, nom sans le numéro (« première épître de Jean » contient « jean »),
    et autres écritures d'au moins 5 lettres (« psaume », « isaie »).
    """
    _, nom, autres = LIVRES[nr - 1]
    formes = {normaliser(nom)}
    formes.add(re.sub(r"^[1-3] ", "", normaliser(nom)))
    formes.update(normaliser(a) for a in autres if len(a.replace(" ", "")) >= 5)
    formes |= {_sans_pluriel(f) for f in formes}
    return sorted(formes, key=len, reverse=True)
