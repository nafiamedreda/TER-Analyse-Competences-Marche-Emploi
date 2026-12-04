"""
Évaluation des méthodes d'alignement à partir de l'annotation commune.

Rassemble les fichiers annotés (un par membre du groupe), retrouve quelle
méthode a proposé chaque couple offre–concept (cle_methodes.csv) et calcule,
pour chaque méthode :
- précision : part des couples jugés « oui » parmi ceux jugés oui ou non
  (les « incertain » sont mis de côté) ;
- précision stricte : les « incertain » comptent comme des erreurs ;
- rappel relatif : part des couples « oui » de l'ensemble des méthodes
  (pooling) que la méthode retrouve. Les compétences qu'aucune méthode n'a
  proposées ne sont pas connues : ce n'est donc pas un rappel absolu.

Deux combinaisons sont aussi évaluées (approche hybride) : l'union et
l'intersection de la méthode lexicale et de la méthode embeddings + LLM.

Prérequis : cle_methodes.csv (produit par preparer_annotation.py) et les
fichiers annotés, au format .xlsx, dans data/annotation/annotes/.

Utilisation (depuis la racine du dépôt) :
    python src/generatif/evaluation.py
"""

from pathlib import Path

import pandas as pd

# --- Chemins -------------------------------------------------------------------
DOSSIER = Path(__file__).resolve().parents[2]
DOSSIER_ANNOTATION = DOSSIER / "data" / "annotation"
DOSSIER_ANNOTES = DOSSIER_ANNOTATION / "annotes"
FICHIER_CLE = DOSSIER_ANNOTATION / "cle_methodes.csv"
FICHIER_RESULTATS = DOSSIER_ANNOTATION / "resultats_evaluation.csv"

REPONSES = ["oui", "non", "incertain"]
NOMS_METHODES = {
    "lexicale": "lexicale (baseline)",
    "embeddings": "embeddings seuls",
    "embeddings_llm": "embeddings + LLM",
}


def lire_annotations():
    """Toutes les lignes jugées, tous fichiers confondus (une ligne par id)."""
    morceaux = []
    for fichier in sorted(DOSSIER_ANNOTES.glob("*.xlsx")):
        feuille = pd.read_excel(fichier, sheet_name="a_annoter", dtype=str)
        feuille["fichier"] = fichier.name
        morceaux.append(feuille)
    if not morceaux:
        raise SystemExit(f"Aucun fichier annoté dans {DOSSIER_ANNOTES.relative_to(DOSSIER)}")
    annotations = pd.concat(morceaux)
    annotations["id"] = annotations["id"].astype(int)
    annotations["pertinent"] = annotations["pertinent"].str.strip().str.lower()
    # Un fichier complet contient aussi les lignes des autres, vides : on ne
    # garde que les lignes jugées.
    annotations = annotations[annotations["pertinent"].notna()]

    invalides = annotations[~annotations["pertinent"].isin(REPONSES)]
    if len(invalides):
        print(f"Réponses non reconnues, ignorées : {len(invalides)}")
        print(invalides[["fichier", "id", "pertinent"]].to_string(index=False))
    annotations = annotations[annotations["pertinent"].isin(REPONSES)]

    doublons = annotations[annotations["id"].duplicated(keep=False)]
    if len(doublons):
        print(f"Lignes jugées dans plusieurs fichiers (première réponse gardée) : "
              f"{doublons['id'].nunique()}")
    return annotations.drop_duplicates("id")


def verifier_couverture(annotations, cle):
    """Affiche le nombre de lignes jugées et de lignes encore vides."""
    attendu = cle.drop_duplicates("id")
    print(f"Lignes jugées : {len(annotations)} / {len(attendu)}")
    manquantes = attendu[~attendu["id"].isin(annotations["id"])]
    if len(manquantes):
        print(f"Lignes non jugées : {len(manquantes)} (exclues des calculs)")


def scores(ids, jugements, total_oui):
    """Indicateurs d'un ensemble de couples (ids) proposés par une méthode."""
    reponses = jugements.reindex(list(ids)).dropna()
    oui, non = (reponses == "oui").sum(), (reponses == "non").sum()
    incertain = (reponses == "incertain").sum()
    return {
        "couples_proposes": len(ids),
        "couples_juges": len(reponses),
        "oui": oui,
        "non": non,
        "incertain": incertain,
        "precision": round(oui / (oui + non), 3) if oui + non else None,
        "precision_stricte": round(oui / len(reponses), 3) if len(reponses) else None,
        "rappel_relatif": round(oui / total_oui, 3) if total_oui else None,
    }


def main():
    cle = pd.read_csv(FICHIER_CLE)
    annotations = lire_annotations()
    verifier_couverture(annotations, cle)

    jugements = annotations.set_index("id")["pertinent"]
    total_oui = (jugements == "oui").sum()
    ids = {m: set(cle.loc[cle["methode"] == m, "id"]) for m in cle["methode"].unique()}

    lignes = []
    for methode, nom in NOMS_METHODES.items():
        if methode in ids:
            lignes.append({"methode": nom, **scores(ids[methode], jugements, total_oui)})
    if "lexicale" in ids and "embeddings_llm" in ids:
        lex, llm = ids["lexicale"], ids["embeddings_llm"]
        lignes.append({"methode": "hybride : lexicale OU embeddings + LLM",
                       **scores(lex | llm, jugements, total_oui)})
        lignes.append({"methode": "hybride : lexicale ET embeddings + LLM",
                       **scores(lex & llm, jugements, total_oui)})

    resultats = pd.DataFrame(lignes)
    resultats.to_csv(FICHIER_RESULTATS, index=False)
    print(f"\nCouples jugés « oui » (toutes méthodes) : {total_oui}\n")
    print(resultats.to_string(index=False))
    print(f"\n→ {FICHIER_RESULTATS.relative_to(DOSSIER)}")


if __name__ == "__main__":
    main()
