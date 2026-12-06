# Auteur responsable : Amina Boudaouine
# Contribution : Vérification de la copie du dataset nettoyé par Ania ; aucun nettoyage approfondi.
# Attribution établie par l’historique Git de ce fichier ; assistance au développement possible.

"""Valide le dataset nettoyé sans le modifier (bibliothèque standard uniquement).

Source : feature/nettoyage-offres, commit d'Ania du 30 novembre 2026
82137f1a3eb25aea08f13b6bdc2a71260d01aad6, data/processed/offres_propres.csv.
La version finale comporte 552 offres : 615 - 22 stages - 9 offres à
l'étranger - 18 métiers hors périmètre - 14 exclusions manuelles.
Les doublons suspects sont conservés.
"""

import csv
from collections import Counter
from pathlib import Path


FICHIER = Path(__file__).resolve().parents[2] / "data/processed/offres_propres.csv"
OBLIGATOIRES = (
    "job_id", "date_creation", "titre", "description", "type_contrat",
    "date_collecte", "source",
)
CHAMPS_ANALYSE = ("code_rome",)
LOCALISATION = ("lieu_libelle", "commune", "departement", "region")


# Implémentation de cette fonction : Amina Boudaouine (historique Git).
def main():
    erreurs = []
    with FICHIER.open(encoding="utf-8-sig", newline="") as fichier:
        lecteur = csv.DictReader(fichier)
        colonnes = lecteur.fieldnames or []
        offres = list(lecteur)

    print("Fichier :", FICHIER)
    print(f"Lignes (offres, hors en-tête) : {len(offres)}")
    print(f"Colonnes : {len(colonnes)}")
    print("Colonnes disponibles :", ", ".join(colonnes))
    if not offres:
        erreurs.append("Le dataset est vide.")
    if len(colonnes) != len(set(colonnes)):
        erreurs.append("Des noms de colonnes sont dupliqués.")
    if any(None in offre or any(v is None for v in offre.values()) for offre in offres):
        erreurs.append("Certaines lignes CSV ne correspondent pas à l'en-tête.")

    print("\nValeurs manquantes dans les champs essentiels et code_rome :")
    for champ in OBLIGATOIRES + CHAMPS_ANALYSE:
        if champ not in colonnes:
            print(f"  {champ} : COLONNE ABSENTE")
            erreurs.append(f"Colonne attendue absente : {champ}")
            continue
        manquantes = sum(not (offre.get(champ) or "").strip() for offre in offres)
        print(f"  {champ} : {manquantes}/{len(offres)}")
        if manquantes and champ in OBLIGATOIRES:
            erreurs.append(f"Champ obligatoire incomplet : {champ}")

    identifiants = [(offre.get("job_id") or "").strip() for offre in offres]
    doublons = sum(n - 1 for valeur, n in Counter(identifiants).items() if valeur and n > 1)
    print(f"\nIdentifiants non vides distincts : {len(set(identifiants) - {''})}")
    print(f"Occurrences supplémentaires de job_id : {doublons}")
    if doublons:
        erreurs.append("Les job_id ne sont pas uniques.")

    contrats = Counter((offre.get("type_contrat") or "").strip() for offre in offres)
    print("\nValeurs de type_contrat :", dict(sorted(contrats.items())))
    if set(contrats) - {"CDI", "CDD", "alternance"}:
        erreurs.append("Des contrats ne correspondent pas au périmètre attendu.")

    print("\nLocalisation (champs facultatifs) :")
    for champ in LOCALISATION:
        if champ not in colonnes:
            print(f"  {champ} : absent")
        else:
            n = sum(bool((offre.get(champ) or "").strip()) for offre in offres)
            print(f"  {champ} : {n}/{len(offres)} renseignés")

    print("\nDrapeaux et décisions à examiner :")
    for champ in ("doublon_suspect", "metier_a_verifier"):
        if champ not in colonnes:
            print(f"  {champ} : absent")
    drapeaux = [c for c in colonnes if any(mot in c.lower() for mot in (
        "suspect", "verifier", "validation", "statut", "motif", "decision",
    ))]
    for champ in drapeaux:
        valeurs = Counter((offre.get(champ) or "").strip() for offre in offres)
        print(f"  {champ} : {dict(sorted(valeurs.items()))}")
        if champ in {"doublon_suspect", "metier_a_verifier"}:
            actifs = sum(n for valeur, n in valeurs.items() if valeur.lower() in {"true", "1", "vrai", "oui"})
            print(f"    {actifs} offres signalées ; aucune suppression effectuée.")

    print("\nRéférence historique : 597 après retrait des seuls 18 stages.")
    print("Historique : 615 → 597 → 577 → 552 offres.")
    print("Version finale d'Ania : 552 offres après 63 retraits tracés.")
    if len(offres) != 552:
        erreurs.append(f"Effectif différent du corpus de référence : 552 attendues, {len(offres)} reçues.")
    if erreurs:
        for erreur in erreurs:
            print("ERREUR :", erreur)
        return 1
    print("\nValidation structurelle réussie. Les drapeaux ne valent pas résolution métier.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
