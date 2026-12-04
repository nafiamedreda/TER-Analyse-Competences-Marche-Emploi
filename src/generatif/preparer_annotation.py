"""
Prépare le fichier d'annotation commun pour évaluer les méthodes d'alignement.

Principe (« pooling ») : pour chaque offre, on rassemble tous les concepts ESCO
proposés par au moins une méthode. Les annotateurs jugent chaque couple
offre–concept sans savoir quelle méthode l'a proposé. La correspondance entre
couples et méthodes est gardée à part, dans cle_methodes.csv, pour calculer
ensuite la précision de chaque méthode.

Méthodes prises en compte :
- embeddings seuls et embeddings + LLM (alignement_llm_esco.csv) ;
- baseline lexicale, si un fichier est donné (colonnes job_id et skillUri).

Utilisation (depuis la racine du dépôt) :
    python src/generatif/preparer_annotation.py
    python src/generatif/preparer_annotation.py chemin/resultats_lexicaux.csv
"""

import sys

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from alignement_esco import FICHIER_ALIGNEMENT, FICHIER_ESCO
from extraction_llm import DOSSIER, FICHIER_OFFRES

DOSSIER_ANNOTATION = DOSSIER / "data" / "annotation"
FICHIER_ANNOTATION = DOSSIER_ANNOTATION / "annotation_alignement.xlsx"
FICHIER_CLE = DOSSIER_ANNOTATION / "cle_methodes.csv"
ANNOTATEURS = ["Amina", "Ania", "Rayid", "Reda"]

CONSIGNES = [
    "Annotation des correspondances offre – compétence ESCO",
    "",
    "Pour chaque ligne de l'onglet « a_annoter », lire l'offre (onglet « offres ») et répondre :",
    "« Ce concept ESCO correspond-il à une compétence demandée dans cette offre ? »",
    "",
    "oui : la compétence est demandée dans l'offre (explicitement ou très clairement).",
    "non : elle n'est pas demandée, ou le concept a un autre sens (ex. « CI » = intégration continue, pas circuits intégrés).",
    "incertain : impossible de trancher ; expliquer dans « commentaire ».",
    "",
    "Ne pas modifier les autres colonnes. Chacun annote les lignes à son nom (colonne « annotateur »).",
    "On ne sait pas quelle méthode a proposé chaque ligne : c'est voulu, pour ne pas influencer le jugement.",
]


def couples_par_methode(lexical=None):
    """Une ligne par (offre, concept ESCO, méthode qui l'a proposé)."""
    alignement = pd.read_csv(FICHIER_ALIGNEMENT, dtype={"job_id": str}).fillna("")
    morceaux = [
        alignement[alignement["aligne_embeddings"]][["job_id", "skillUri_embeddings"]]
        .rename(columns={"skillUri_embeddings": "skillUri"}).assign(methode="embeddings"),
        alignement[alignement["choix_llm"] > 0][["job_id", "skillUri_llm"]]
        .rename(columns={"skillUri_llm": "skillUri"}).assign(methode="embeddings_llm"),
    ]
    if lexical:
        lex = pd.read_csv(lexical, dtype={"job_id": str}, encoding="utf-8-sig")
        lex = lex[lex["job_id"].isin(alignement["job_id"])]
        morceaux.append(lex[["job_id", "skillUri"]].assign(methode="lexicale"))
    return pd.concat(morceaux).drop_duplicates()


def main():
    lexical = sys.argv[1] if len(sys.argv) > 1 else None
    couples = couples_par_methode(lexical)
    offres = pd.read_csv(FICHIER_OFFRES, dtype=str).set_index("job_id")
    esco = pd.read_csv(FICHIER_ESCO, dtype=str, encoding="utf-8-sig").set_index("skillUri")

    # Couples distincts, mélangés dans chaque offre pour cacher l'ordre des méthodes.
    a_annoter = (couples[["job_id", "skillUri"]].drop_duplicates()
                 .sample(frac=1, random_state=42).sort_values("job_id", kind="stable"))
    a_annoter.insert(0, "id", range(1, len(a_annoter) + 1))
    a_annoter["titre"] = a_annoter["job_id"].map(offres["titre"])
    a_annoter["concept_esco"] = a_annoter["skillUri"].map(esco["competence"])

    # Répartition des offres entre annotateurs : chaque offre (de la plus
    # chargée à la moins chargée) va à celui qui a le moins de lignes.
    ids_offres = list(dict.fromkeys(a_annoter["job_id"]))
    charge = {nom: 0 for nom in ANNOTATEURS}
    qui = {}
    for job_id, nombre in a_annoter["job_id"].value_counts().items():
        nom = min(charge, key=charge.get)
        qui[job_id] = nom
        charge[nom] += nombre
    a_annoter["annotateur"] = a_annoter["job_id"].map(qui)
    a_annoter["pertinent"] = ""
    a_annoter["commentaire"] = ""

    cle = couples.merge(a_annoter[["id", "job_id", "skillUri"]], on=["job_id", "skillUri"])
    DOSSIER_ANNOTATION.mkdir(exist_ok=True)
    cle[["id", "job_id", "skillUri", "methode"]].sort_values("id").to_csv(FICHIER_CLE, index=False)

    liste_offres = offres.loc[ids_offres, ["titre", "description"]].reset_index()
    liste_offres.insert(0, "annotateur", liste_offres["job_id"].map(qui))
    colonnes = ["id", "annotateur", "job_id", "titre", "concept_esco", "pertinent",
                "commentaire", "skillUri"]
    with pd.ExcelWriter(FICHIER_ANNOTATION, engine="openpyxl") as excel:
        pd.DataFrame({"consignes": CONSIGNES}).to_excel(
            excel, sheet_name="consignes", index=False, header=False)
        a_annoter[colonnes].to_excel(excel, sheet_name="a_annoter", index=False)
        liste_offres.to_excel(excel, sheet_name="offres", index=False)
        mettre_en_forme(excel.book)

    print(f"{len(a_annoter)} couples offre–concept à annoter ({len(ids_offres)} offres)")
    print(couples["methode"].value_counts().to_string())
    print(f"→ {FICHIER_ANNOTATION.relative_to(DOSSIER)} et {FICHIER_CLE.relative_to(DOSSIER)}")


def mettre_en_forme(classeur):
    """Largeurs de colonnes, en-têtes, et liste déroulante oui / non / incertain."""
    classeur["consignes"]["A1"].font = Font(bold=True, size=13)
    classeur["consignes"].column_dimensions["A"].width = 120

    feuille = classeur["a_annoter"]
    for colonne, largeur in zip("ABCDEFGH", [6, 12, 10, 45, 55, 12, 40, 30]):
        feuille.column_dimensions[colonne].width = largeur
    choix = DataValidation(type="list", formula1='"oui,non,incertain"', allow_blank=True)
    feuille.add_data_validation(choix)
    choix.add(f"F2:F{feuille.max_row}")
    for cellule in feuille["F"][1:]:
        cellule.fill = PatternFill("solid", fgColor="FFF2CC")

    feuille_offres = classeur["offres"]
    for colonne, largeur in zip("ABCD", [12, 10, 45, 120]):
        feuille_offres.column_dimensions[colonne].width = largeur
    for ligne in feuille_offres.iter_rows(min_row=2):
        ligne[3].alignment = Alignment(wrap_text=True, vertical="top")

    for f in (feuille, feuille_offres):
        f.freeze_panes = "A2"
        for cellule in f[1]:
            cellule.font = Font(bold=True)


if __name__ == "__main__":
    main()
