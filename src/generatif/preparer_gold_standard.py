"""
Prépare le fichier d'annotation du gold standard (plan de projet, phase 5).

L'annotateur ne regarde pas les propositions des méthodes : il lit chaque
offre et relève toutes les compétences demandées, selon le schéma du plan de projet :
offre, passage (span dans le texte), compétence, URI ESCO correcte,
confiance, commentaire. Les méthodes sont ensuite comparées à ce jeu de
référence, ce qui permet de distinguer les erreurs d'extraction (compétence
oubliée ou inventée) des erreurs de rapprochement vers ESCO (mauvais concept).

Si gold_standard.xlsx existe déjà, ses offres gardent leur annotateur ;
les nouvelles offres sont réparties selon PARTS.

Utilisation (depuis la racine du dépôt) :
    python src/generatif/preparer_gold_standard.py                      # 25 offres communes
    python src/generatif/preparer_gold_standard.py chemin/echantillon.csv   # ex. les 100 offres

Auteur : Ania Aït Cherif
"""

import json
import sys

import pandas as pd
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

from alignement_esco import FICHIER_ESCO
from extraction_llm import DOSSIER

DOSSIER_ANNOTATION = DOSSIER / "data" / "annotation"
ANNOTATEURS = ["Amina", "Ania", "Rayid", "Reda"]
FICHIER_ECHANTILLON = DOSSIER / "data" / "processed" / "echantillon_offres_extraction.csv"
FICHIER_GOLD = DOSSIER_ANNOTATION / "gold_standard.xlsx"
# Lignes vides prévues par offre (une par compétence relevée).
LIGNES_PAR_OFFRE = 25
# Part des nouvelles offres pour chacun (1 = part normale, 0 = aucune).
PARTS = {nom: 1 for nom in ANNOTATEURS}

COLONNES = ["annotateur", "offre", "titre", "span", "competence", "libelle_esco",
            "uri_esco", "confiance", "commentaire"]
CONSIGNES = [
    "Gold standard : relever toutes les compétences demandées dans chaque offre",
    "",
    "Pour chacune de vos offres (colonne « annotateur » de l'onglet « offres »), lire la description et remplir,",
    "dans le bloc de l'offre de l'onglet « gold », une ligne par compétence demandée au candidat :",
    "",
    "  span          bout de phrase copié de l'offre où la compétence apparaît ;",
    "  competence    la compétence en clair, telle que dans l'offre (ex. « Apache Spark », « esprit d'équipe ») ;",
    "  libelle_esco  le libellé exact du concept ESCO qui correspond (chercher dans l'onglet « esco » avec Cmd + F,",
    "                synonymes compris). uri_esco se remplit toute seule ; « NON TROUVÉ » = libellé mal copié.",
    "                Laisser vide si aucun concept ESCO ne correspond (ex. Power BI, Databricks) ;",
    "  confiance     forte / moyenne / faible, sur le choix du concept ESCO ;",
    "  commentaire   facultatif ; obligatoire si la confiance est faible.",
    "",
    "Ce qu'on relève : les compétences demandées au candidat, y compris celles citées comme « un plus » ou « apprécié ».",
    "Ce qu'on ne relève pas : ce qui décrit seulement l'employeur ou le secteur (présentation de l'entreprise, avantages),",
    "le diplôme ou la formation demandés, le lieu. Un même concept ne se note qu'une fois par offre.",
    "Lignes vides inutiles : les laisser vides. S'il en manque, insérer une ligne dans le bloc de l'offre et recopier",
    "annotateur, offre et titre.",
]


def repartir(offres, deja):
    """Garde l'annotateur déjà attribué ; répartit les autres offres selon PARTS."""
    charge = {nom: sum(1 for a in deja.values() if a == nom) for nom in ANNOTATEURS}
    qui = {}
    for job_id in offres:
        if job_id in deja:
            qui[job_id] = deja[job_id]
            continue
        nom = min((n for n in PARTS if PARTS[n] > 0), key=lambda n: charge[n] / PARTS[n])
        qui[job_id] = nom
        charge[nom] += 1
    return qui


def main():
    fichier = sys.argv[1] if len(sys.argv) > 1 else FICHIER_ECHANTILLON
    echantillon = pd.read_csv(fichier, dtype=str, encoding="utf-8-sig")
    deja = {}
    if FICHIER_GOLD.exists():
        anciens = pd.read_excel(FICHIER_GOLD, sheet_name="offres", dtype=str)
        deja = anciens.set_index("offre")["annotateur"].to_dict()
    qui = repartir(echantillon["job_id"], deja)

    offres = echantillon[["job_id", "titre", "description"]].copy()
    offres.insert(0, "annotateur", offres["job_id"].map(qui))
    offres = offres.sort_values(["annotateur", "job_id"]).rename(columns={"job_id": "offre"})
    gold = pd.DataFrame([
        {"annotateur": o["annotateur"], "offre": o["job_id"], "titre": o["titre"]}
        for _, o in offres.rename(columns={"offre": "job_id"}).iterrows() for _ in range(LIGNES_PAR_OFFRE)
    ], columns=COLONNES)

    esco = pd.read_csv(FICHIER_ESCO, dtype=str, encoding="utf-8-sig")
    liste_esco = pd.DataFrame({
        "libelle_esco": esco["competence"],
        "uri_esco": esco["skillUri"],
        "synonymes": esco["altLabels"].map(lambda s: " ; ".join(json.loads(s))),
        "type": esco["type_competence"],
    }).sort_values("libelle_esco")

    DOSSIER_ANNOTATION.mkdir(exist_ok=True)
    with pd.ExcelWriter(FICHIER_GOLD, engine="openpyxl") as excel:
        pd.DataFrame({"consignes": CONSIGNES}).to_excel(excel, sheet_name="consignes", index=False, header=False)
        gold.to_excel(excel, sheet_name="gold", index=False)
        offres.to_excel(excel, sheet_name="offres", index=False)
        liste_esco.to_excel(excel, sheet_name="esco", index=False)
        mettre_en_forme(excel.book, len(liste_esco))

    print(f"{len(offres)} offres, {LIGNES_PAR_OFFRE} lignes prévues par offre")
    print(offres["annotateur"].value_counts().reindex(ANNOTATEURS, fill_value=0).to_string())
    print(f"→ {FICHIER_GOLD.relative_to(DOSSIER)}")


def mettre_en_forme(classeur, nb_esco):
    """Blocs par offre, cases à remplir en blanc, URI ESCO retrouvée par formule."""
    consignes = classeur["consignes"]
    consignes["A1"].font = Font(bold=True, size=13)
    consignes.column_dimensions["A"].width = 125
    for cellule in consignes["A"]:
        cellule.font = Font(name="Courier New", bold=cellule.row == 1, size=13 if cellule.row == 1 else 10)

    feuille = classeur["gold"]
    for colonne, largeur in zip("ABCDEFGHI", [10, 10, 30, 50, 28, 38, 30, 11, 35]):
        feuille.column_dimensions[colonne].width = largeur
    gris = PatternFill("solid", fgColor="EDEDED")
    fin, violet = Side(style="thin", color="BFBFBF"), Side(style="medium", color="6D3BE6")
    plage_esco = f"esco!$A$2:$B${nb_esco + 1}"
    precedent = None
    for ligne in feuille.iter_rows(min_row=2):
        n = ligne[0].row
        ligne[6].value = (f'=IF(F{n}="","",IFERROR(VLOOKUP(F{n},{plage_esco},2,0),"NON TROUVÉ"))')
        nouvelle_offre = ligne[1].value != precedent
        for i, cellule in enumerate(ligne):
            if i not in (3, 4, 5, 7, 8):
                cellule.fill = gris
            cellule.border = Border(left=fin, right=fin, bottom=fin, top=violet if nouvelle_offre else fin)
        precedent = ligne[1].value
    confiance = DataValidation(type="list", formula1='"forte,moyenne,faible"', allow_blank=True)
    feuille.add_data_validation(confiance)
    confiance.add(f"H2:H{feuille.max_row}")

    for nom, largeurs in [("offres", [10, 10, 40, 120]), ("esco", [45, 30, 70, 16])]:
        for colonne, largeur in zip("ABCD", largeurs):
            classeur[nom].column_dimensions[colonne].width = largeur
    for ligne in classeur["offres"].iter_rows(min_row=2):
        ligne[3].alignment = Alignment(wrap_text=True, vertical="top")
    for f in (feuille, classeur["offres"], classeur["esco"]):
        f.freeze_panes = "A2"
        for cellule in f[1]:
            cellule.font = Font(bold=True)


if __name__ == "__main__":
    main()
