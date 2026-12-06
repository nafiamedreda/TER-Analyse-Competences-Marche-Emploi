# Auteur responsable : Amina Boudaouine
# Contribution : Préparation légère des textes et validation de l’échantillon commun inchangé.
# Attribution établie par l’historique Git de ce fichier ; assistance au développement possible.

"""Prépare les textes France Travail sans matching ni modification de la source.

Les 21 colonnes sources sont conservées, dont description intégralement.
L'échantillon commun de 25 offres est lu et validé sans être réécrit.
Il sert aux tests, pas à l'inférence.
"""

import csv
import re
from collections import Counter
from pathlib import Path


RACINE = Path(__file__).resolve().parents[2]
DOSSIER = RACINE / "data" / "processed"
SOURCE = DOSSIER / "offres_propres.csv"
SORTIE = DOSSIER / "offres_pour_extraction.csv"
ECHANTILLON = DOSSIER / "echantillon_offres_extraction.csv"
COLONNES_REQUISES = (
    "job_id", "date_creation", "titre", "description", "code_rome",
    "intitule_rome", "entreprise", "type_contrat", "experience",
    "departement", "region", "alternance", "doublon_suspect",
)
COLONNES_ECHANTILLON = (
    "job_id", "titre", "description", "texte_normalise", "code_rome",
    "intitule_rome", "type_contrat",
)


# Implémentation de cette fonction : Amina Boudaouine (historique Git).
def normaliser_texte(texte):
    """Minuscules et espaces uniquement ; ponctuation et accents préservés."""
    return re.sub(r"\s+", " ", texte.lower()).strip()


# Implémentation de cette fonction : Amina Boudaouine (historique Git).
def verifier_echantillon(offres):
    """Vérifie les 25 offres communes sans sélectionner ni écrire de fichier."""
    with ECHANTILLON.open(encoding="utf-8-sig", newline="") as fichier:
        lecteur = csv.DictReader(fichier)
        if tuple(lecteur.fieldnames or []) != COLONNES_ECHANTILLON:
            raise ValueError("Colonnes inattendues dans l'échantillon commun.")
        selection = list(lecteur)
    ids = [o.get("job_id") for o in selection]
    if len(selection) != 25 or len(set(ids)) != 25:
        raise ValueError("25 offres communes distinctes sont attendues.")
    index = {o["job_id"]: o for o in offres}
    absents = [identifiant for identifiant in ids if identifiant not in index]
    if absents:
        raise ValueError(f"Offres communes absentes du corpus : {absents}")
    if any(o != {c: index[o["job_id"]][c] for c in COLONNES_ECHANTILLON}
           for o in selection):
        raise ValueError("Le contenu d'une offre commune diffère du corpus préparé.")
    return selection


# Implémentation de cette fonction : Amina Boudaouine (historique Git).
def ecrire_csv(chemin, colonnes, offres):
    with chemin.open("w", encoding="utf-8-sig", newline="") as fichier:
        writer = csv.DictWriter(fichier, fieldnames=colonnes, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(offres)


# Implémentation de cette fonction : Amina Boudaouine (historique Git).
def main():
    with SOURCE.open(encoding="utf-8-sig", newline="") as fichier:
        lecteur = csv.DictReader(fichier)
        colonnes = lecteur.fieldnames or []
        offres = list(lecteur)
    absentes = set(COLONNES_REQUISES) - set(colonnes)
    if absentes:
        raise ValueError(f"Colonnes requises absentes : {sorted(absentes)}")
    if len(offres) != 552:
        raise ValueError(f"552 offres attendues, {len(offres)} présentes.")
    if len(set(colonnes)) != len(colonnes) or any(
        None in offre or any(v is None for v in offre.values()) for offre in offres
    ):
        raise ValueError("Structure CSV incohérente avec l'en-tête.")
    ids = [o["job_id"] for o in offres]
    if any(not identifiant.strip() for identifiant in ids) or len(set(ids)) != len(ids):
        raise ValueError("Les job_id doivent être renseignés et uniques.")
    if any(not o["description"].strip() or not o["titre"].strip() for o in offres):
        raise ValueError("Titre ou description vide dans le corpus source.")

    preparees = []
    for offre in offres:
        copie = dict(offre)
        copie["texte_complet"] = offre["titre"] + " " + offre["description"]
        copie["texte_normalise"] = normaliser_texte(copie["texte_complet"])
        preparees.append(copie)
    if any(not o["texte_normalise"] for o in preparees):
        raise ValueError("Un texte normalisé est vide.")
    selection = verifier_echantillon(preparees)
    colonnes_sortie = [c for c in colonnes if c not in ("texte_complet", "texte_normalise")]
    ecrire_csv(SORTIE, colonnes_sortie + ["texte_complet", "texte_normalise"], preparees)

    # Contrôle après sérialisation : chaque valeur source doit être inchangée.
    with SORTIE.open(encoding="utf-8-sig", newline="") as fichier:
        relues = list(csv.DictReader(fichier))
    if len(relues) != len(offres) or any(
        any(original[c] != relue[c] for c in colonnes)
        for original, relue in zip(offres, relues)
    ):
        raise ValueError("Une donnée source a changé dans le fichier préparé.")
    suspects = sum(o["doublon_suspect"].strip().lower() in {"true", "1", "vrai"} for o in relues)
    print(f"Lignes avant traitement : {len(offres)}")
    print(f"Lignes après traitement : {len(relues)}")
    print(f"job_id uniques : {len({o['job_id'] for o in relues})}")
    print(f"Descriptions vides : {sum(not o['description'].strip() for o in relues)}")
    print(f"Textes complets vides : {sum(not o['texte_complet'].strip() for o in relues)}")
    print(f"Textes normalisés vides : {sum(not o['texte_normalise'] for o in relues)}")
    print(f"doublon_suspect : {suspects} (conservés)")
    print(f"Échantillon : {len(selection)} offres, {len({o['code_rome'] for o in selection})} codes ROME")
    print("Contrats dans l'échantillon :", dict(Counter(o["type_contrat"] for o in selection)))
    print("Données originales conservées à l'identique.")
    print("Fichier régénéré :", SORTIE.relative_to(RACINE))
    print("Échantillon commun inchangé :", ECHANTILLON.relative_to(RACINE))


if __name__ == "__main__":
    main()
