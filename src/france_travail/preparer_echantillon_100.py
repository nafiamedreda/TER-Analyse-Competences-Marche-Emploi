# Auteur responsable : Amina Boudaouine
# Contribution : Échantillonnage diversifié et corrections ciblées des redondances textuelles.
# Attribution établie par l’historique Git de ce fichier ; assistance au développement possible.

"""Prépare ou corrige un échantillon de 100 offres sans textes exacts répétés.

Aucune annotation, aucun matching et aucune modification des fichiers sources.
Toutes les valeurs initiales restent exactes ; les colonnes supplémentaires
proviennent du corpus préparé. L'échantillon initial demeure en lecture seule.

Algorithme : à chaque ajout, minimiser lexicographiquement les effectifs déjà
sélectionnés (25 offres incluses) du code ROME, de l'intitulé ROME, du contrat,
de la région, du mois de création, puis du titre. Les égalités sont départagées
par une permutation pseudo-aléatoire fixe (graine 42), appliquée aux candidates
triées par job_id. Les compteurs sont actualisés après chaque ajout.

Si le CSV final existe, il n'est pas retiré intégralement : seuls les six
identifiants expressément autorisés dans REMPLACEMENTS sont remplacés, à leur
position actuelle. Le choix privilégie les catégories de la ligne remplacée
(ROME, intitulé ROME, contrat, région, mois), puis la diversité et la graine 42.
Les nouvelles candidates doivent être non suspectes et sans description ni
texte_normalise identiques à une offre conservée. Toute paire non autorisée
bloque la correction. Une deuxième exécution conserve les 100 lignes validées.

Il s'agit d'un équilibrage marginal hiérarchique, sans quotas croisés rigides
ni allocation proportionnelle. La priorité ROME peut limiter l'équilibrage des
dimensions suivantes. Les petites catégories peuvent être épuisées ; aucune
offre n'est dupliquée pour les compléter. Les régions absentes sont conservées
comme catégorie explicite. Cet échantillon de diversité n'est pas probabiliste
et ne permet pas une estimation représentative de tout le marché.
"""

import csv
import json
import hashlib
import random
from collections import Counter
from datetime import datetime
from pathlib import Path


RANDOM_STATE = 42
TAILLE_SOURCE = 552
TAILLE_INITIALE = 25
TAILLE_FINALE = 100
RACINE = Path(__file__).resolve().parents[2]
DOSSIER = RACINE / "data" / "processed"
SOURCE = DOSSIER / "offres_pour_extraction.csv"
INITIAL = DOSSIER / "echantillon_offres_extraction.csv"
SORTIE = DOSSIER / "echantillon_100_offres.csv"
COLONNES_REQUISES = (
    "job_id", "date_creation", "titre", "description", "texte_complet",
    "texte_normalise", "code_rome", "intitule_rome", "entreprise",
    "type_contrat", "experience", "departement", "region", "alternance", "doublon_suspect",
)
# Retraits explicitement autorisés ; les valeurs sont les références à conserver.
REMPLACEMENTS = {
    "6900265": "6899741", "215PDJS": "215MPSB",
    "7734970": "7734810", "7734872": "7734810", "7734873": "7734810",
    "8158457": "8158477",  # Paire supplémentaire, autorisée après signalement.
}
DIMENSIONS = ("code_rome", "intitule_rome", "type_contrat", "region", "mois", "titre")


# Implémentation de cette fonction : Amina Boudaouine (historique Git).
def lire_csv(chemin):
    with chemin.open(encoding="utf-8-sig", newline="") as fichier:
        lecteur = csv.DictReader(fichier)
        colonnes = lecteur.fieldnames or []
        offres = list(lecteur)
    if not colonnes or len(colonnes) != len(set(colonnes)):
        raise ValueError(f"En-tête absent ou dupliqué : {chemin.name}")
    if any(None in o or any(v is None for v in o.values()) for o in offres):
        raise ValueError(f"Ligne CSV incompatible avec l'en-tête : {chemin.name}")
    return colonnes, offres


# Implémentation de cette fonction : Amina Boudaouine (historique Git).
def categories(offre):
    """Clés d'équilibrage uniquement ; les textes enregistrés restent intacts."""
    mois = datetime.fromisoformat(offre["date_creation"].replace("Z", "+00:00")).strftime("%Y-%m")
    return (
        offre["code_rome"].strip() or "Non renseigné",
        " ".join(offre["intitule_rome"].casefold().split()) or "Non renseigné",
        offre["type_contrat"].strip(),
        offre["region"].strip() or "Non renseignée",
        mois,
        " ".join(offre["titre"].casefold().split()),
    )


# Implémentation de cette fonction : Amina Boudaouine (historique Git).
def selectionner(source, initial, colonnes_initiales):
    if len(source) != TAILLE_SOURCE:
        raise ValueError(f"{TAILLE_SOURCE} offres sources attendues, {len(source)} reçues.")
    index = {o["job_id"]: o for o in source}
    if len(index) != len(source):
        raise ValueError("job_id dupliqué dans le corpus source.")
    for offre in source:
        for champ in ("job_id", "titre", "description", "texte_normalise"):
            if not offre[champ].strip():
                raise ValueError(f"{champ} vide pour l'offre {offre['job_id']!r}.")
        if offre["type_contrat"] not in {"CDI", "CDD", "alternance"}:
            raise ValueError("Contrat hors des catégories attendues.")
        categories(offre)  # Vérifie aussi les dates avant toute écriture.
    ids_initiaux = [o["job_id"] for o in initial]
    if len(initial) != TAILLE_INITIALE or len(set(ids_initiaux)) != TAILLE_INITIALE:
        raise ValueError("L'échantillon initial doit contenir 25 job_id distincts.")
    selection = []
    for offre in initial:
        if offre["job_id"] not in index:
            raise ValueError(f"Offre initiale absente : {offre['job_id']}")
        originale = index[offre["job_id"]]
        if any(offre[c] != originale[c] for c in colonnes_initiales):
            raise ValueError(f"Offre initiale modifiée dans le corpus : {offre['job_id']}")
        selection.append(dict(originale))

    verifier_textes_uniques(selection)
    candidats = sorted((o for o in source if o["job_id"] not in set(ids_initiaux)
                        and non_suspect(o) and o["job_id"] not in REMPLACEMENTS),
                       key=lambda o: o["job_id"])
    generateur = random.Random(RANDOM_STATE)
    generateur.shuffle(candidats)
    priorites = {o["job_id"]: rang for rang, o in enumerate(candidats)}
    cles = {o["job_id"]: categories(o) for o in source}
    compteurs = [Counter() for _ in DIMENSIONS]

    # Implémentation de cette fonction : Amina Boudaouine (historique Git).
    def compter(offre):
        for compteur, cle in zip(compteurs, cles[offre["job_id"]]):
            compteur[cle] += 1

    for offre in selection:
        compter(offre)
    while len(selection) < TAILLE_FINALE:
        if not candidats:
            raise ValueError("Pas assez de candidates distinctes.")
        candidats = [o for o in candidats if texte_distinct(o, selection)]
        if not candidats:
            raise ValueError("Pas assez de candidates sans duplication exacte de texte.")
        choisie = min(candidats, key=lambda o: (
            *(compteur[cle] for compteur, cle in zip(compteurs, cles[o["job_id"]])),
            priorites[o["job_id"]],
        ))
        candidats.remove(choisie)
        selection.append(dict(choisie))
        compter(choisie)

    for ordre, offre in enumerate(selection, 1):
        offre["origine_echantillon"] = (
            "echantillon_initial_25" if ordre <= TAILLE_INITIALE else "extension_75"
        )
        offre["ordre_echantillon"] = str(ordre)
    # Équivalent CSV standard de len(df) == 100 et df.job_id.nunique() == 100.
    assert len(selection) == 100
    assert len({o["job_id"] for o in selection}) == 100
    assert set(ids_initiaux) <= {o["job_id"] for o in selection}
    assert all(selection[i][c] == o[c] for i, o in enumerate(initial) for c in colonnes_initiales)
    nouveaux = selection[TAILLE_INITIALE:]
    assert len(nouveaux) == 75
    assert not {o["job_id"] for o in nouveaux} & set(ids_initiaux)
    assert all(o[c].strip() for o in nouveaux
               for c in ("job_id", "titre", "description", "texte_normalise"))
    verifier_textes_uniques(selection)
    return selection


# Implémentation de cette fonction : Amina Boudaouine (historique Git).
def non_suspect(offre):
    """Seules les valeurs explicitement fausses sont admises en candidature."""
    return offre["doublon_suspect"].strip().lower() in {"false", "0", "faux", "non"}


# Implémentation de cette fonction : Amina Boudaouine (historique Git).
def texte_distinct(offre, selection):
    return all(offre[c] != autre[c] for autre in selection
               for c in ("description", "texte_normalise"))


# Implémentation de cette fonction : Amina Boudaouine (historique Git).
def groupes_doublons(offres):
    resultat = {}
    for champ in ("description", "texte_normalise"):
        groupes = {}
        for offre in offres:
            groupes.setdefault(offre[champ], []).append(offre["job_id"])
        resultat[champ] = [ids for ids in groupes.values() if len(ids) > 1]
    return resultat


# Implémentation de cette fonction : Amina Boudaouine (historique Git).
def verifier_textes_uniques(offres):
    groupes = groupes_doublons(offres)
    if any(groupes.values()):
        raise ValueError("Doublons de texte à examiner, aucun retrait automatique : "
                         + json.dumps(groupes, ensure_ascii=False))


# Implémentation de cette fonction : Amina Boudaouine (historique Git).
def corriger_existant(source, initial, colonnes_initiales, existant, colonnes_source):
    """Remplace seulement les six lignes autorisées ; conserve les autres valeurs."""
    if len(source) != TAILLE_SOURCE:
        raise ValueError(f"{TAILLE_SOURCE} offres sources attendues.")
    index = {o["job_id"]: o for o in source}
    ids = {o["job_id"] for o in existant}
    if len(existant) != 100 or len(ids) != 100 or len(index) != len(source):
        raise ValueError("Corpus ou échantillon incohérent : taille/identifiants.")
    initiaux = {o["job_id"]: o for o in initial}
    if len(initial) != 25 or len(initiaux) != 25 or not initiaux.keys() <= ids:
        raise ValueError("Les 25 offres historiques doivent être présentes.")
    if initiaux.keys() & REMPLACEMENTS.keys():
        raise ValueError("Un retrait toucherait une offre historique : accord requis.")
    for position, offre in enumerate(existant, 1):
        if offre["job_id"] not in index or any(
            offre[c] != index[offre["job_id"]][c] for c in colonnes_source
        ):
            raise ValueError("Une offre existante diffère du corpus source.")
        if offre["ordre_echantillon"] != str(position):
            raise ValueError("Ordre de l'échantillon incohérent.")
        if offre["job_id"] in initiaux and any(
            offre[c] != initiaux[offre["job_id"]][c] for c in colonnes_initiales
        ):
            raise ValueError("Une offre historique a été modifiée.")
    for retrait, reference in REMPLACEMENTS.items():
        if reference not in ids:
            raise ValueError(f"Référence obligatoire absente : {reference}")
        if retrait in ids and not any(index[retrait][c] == index[reference][c]
                                      for c in ("description", "texte_normalise")):
            raise ValueError(f"Le doublon autorisé n'est plus confirmé : {retrait}")
    selection = [dict(o) for o in existant if o["job_id"] not in REMPLACEMENTS]
    # Toute autre paire bloque AVANT l'écriture et doit être signalée au groupe.
    verifier_textes_uniques(selection)
    candidats = sorted((o for o in source if o["job_id"] not in ids
                        and o["job_id"] not in REMPLACEMENTS and non_suspect(o)
                        and all(o[c].strip() for c in
                                ("job_id", "titre", "description", "texte_normalise"))),
                       key=lambda o: o["job_id"])
    random.Random(RANDOM_STATE).shuffle(candidats)
    priorites = {o["job_id"]: i for i, o in enumerate(candidats)}
    resultat = [dict(o) for o in existant]
    changements = []
    for position, ancienne in enumerate(existant):
        if ancienne["job_id"] not in REMPLACEMENTS:
            continue
        possibles = [o for o in candidats if texte_distinct(o, selection)]
        if not possibles:
            raise ValueError("Pas de remplacement admissible sans texte répété.")
        compteurs = [Counter(categories(o)[i] for o in selection) for i in range(len(DIMENSIONS))]
        cible = categories(ancienne)
        # Implémentation de cette fonction : Amina Boudaouine (historique Git).
        def score(offre):
            cles = categories(offre)
            return (*(int(a != b) for a, b in zip(cles[:5], cible[:5])),
                    *(compteur[cle] for compteur, cle in zip(compteurs, cles)),
                    priorites[offre["job_id"]])
        choisie = min(possibles, key=score)
        nouvelle = dict(choisie)
        nouvelle["origine_echantillon"] = ancienne["origine_echantillon"]
        nouvelle["ordre_echantillon"] = ancienne["ordre_echantillon"]
        resultat[position] = nouvelle
        selection.append(nouvelle)
        candidats.remove(choisie)
        changements.append((ancienne["job_id"], nouvelle))
    verifier_textes_uniques(resultat)
    assert len(resultat) == len({o["job_id"] for o in resultat}) == 100
    assert not {o["job_id"] for o in resultat} & REMPLACEMENTS.keys()
    assert all(resultat[i] == o for i, o in enumerate(existant)
               if o["job_id"] not in REMPLACEMENTS)
    print(f"Avant : {len(existant)} offres ; {len(changements)} remplacements autorisés nécessaires.")
    for ancien_id, offre in changements:
        print("Remplacement :", ancien_id, "->", json.dumps({c: offre[c] for c in (
            "job_id", "titre", "code_rome", "intitule_rome", "type_contrat", "region")}, ensure_ascii=False))
    return resultat


# Implémentation de cette fonction : Amina Boudaouine (historique Git).
def afficher_repartitions(offres):
    for champ in ("type_contrat", "code_rome", "region", "mois"):
        if champ == "mois":
            effectifs = Counter(categories(o)[4] for o in offres)
        else:
            effectifs = Counter(o[champ].strip() or "Non renseignée" for o in offres)
        print(f"\nRépartition par {champ} :")
        for valeur, n in sorted(effectifs.items()):
            print(f"  {valeur} : {n}")


# Implémentation de cette fonction : Amina Boudaouine (historique Git).
def main():
    empreinte_initiale = hashlib.sha256(INITIAL.read_bytes()).hexdigest()
    empreinte_source = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    colonnes, source = lire_csv(SOURCE)
    absentes = set(COLONNES_REQUISES) - set(colonnes)
    if absentes:
        raise ValueError(f"Colonnes sources absentes : {sorted(absentes)}")
    if {"origine_echantillon", "ordre_echantillon"} & set(colonnes):
        raise ValueError("Le fichier source doit être le corpus, pas un échantillon déjà enrichi.")
    colonnes_initiales, initial = lire_csv(INITIAL)
    if "job_id" not in colonnes_initiales or not set(colonnes_initiales) <= set(colonnes):
        raise ValueError("Colonnes initiales incompatibles avec le corpus source.")
    print("Méthode : équilibrage progressif par ROME, intitulé ROME, contrat, région, mois, titre.")
    print(f"Égalités départagées par une permutation fixe ; RANDOM_STATE = {RANDOM_STATE}.")
    print("Les 25 offres initiales participent aux compteurs et sont conservées en tête.")
    print("Aucun quota rigide ; les petites catégories ne sont jamais complétées par duplication.")
    if SORTIE.exists():
        colonnes_existantes, existant = lire_csv(SORTIE)
        if colonnes_existantes != colonnes + ["origine_echantillon", "ordre_echantillon"]:
            raise ValueError("Colonnes de l'échantillon existant inattendues.")
        print("Mode correction ciblée : seules les six lignes autorisées peuvent être remplacées.")
        final = corriger_existant(source, initial, colonnes_initiales, existant, colonnes)
    else:
        print("Mode création : nouvelles offres non suspectes, descriptions et textes normalisés distincts.")
        final = selectionner(source, initial, colonnes_initiales)
    verifier_textes_uniques(final)
    colonnes_sortie = colonnes + ["origine_echantillon", "ordre_echantillon"]
    with SORTIE.open("w", encoding="utf-8-sig", newline="") as fichier:
        writer = csv.DictWriter(fichier, fieldnames=colonnes_sortie)
        writer.writeheader()
        writer.writerows(final)
    _, relues = lire_csv(SORTIE)
    assert relues == final
    assert hashlib.sha256(INITIAL.read_bytes()).hexdigest() == empreinte_initiale
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == empreinte_source
    print(f"\nCorpus source : {len(source)} offres")
    print(f"Offres initiales : {len(initial)} ; candidates restantes : {len(source)-len(initial)}")
    print(f"Nouvelles offres ajoutées : {len(final)-len(initial)}")
    print(f"Total final : {len(final)} ; job_id uniques : {len({o['job_id'] for o in final})}")
    print("Doublons exacts de description / texte_normalise : 0 / 0")
    afficher_repartitions(final)
    print(f"\nCodes ROME distincts : {len({o['code_rome'] for o in final})}")
    print(f"Régions renseignées distinctes : {len({o['region'] for o in final if o['region'].strip()})}")
    dates = [datetime.fromisoformat(o["date_creation"].replace("Z", "+00:00")) for o in final]
    print(f"Période de création : {min(dates).date()} au {max(dates).date()}")
    print("25 offres originales conservées exactement ; fichier initial et corpus source inchangés.")
    print("Empreinte SHA-256 du corpus :", empreinte_source)
    print("Empreinte SHA-256 de l'échantillon initial :", empreinte_initiale)
    print("Fichier généré :", SORTIE.relative_to(RACINE))


if __name__ == "__main__":
    main()
