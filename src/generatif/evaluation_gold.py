"""
Évaluation des méthodes par rapport au gold standard (plan de projet, phase 5).

Le gold standard liste, pour chaque offre annotée, toutes les compétences
demandées (span, compétence, URI ESCO correcte). Chaque méthode est comparée à
cette référence à trois niveaux :

1. Extraction : les compétences repérées dans le texte correspondent-elles à
   celles du gold ? Une compétence extraite correspond à une ligne du gold si
   ses mots significatifs sont tous dans la compétence ou dans le span de la
   ligne, ou l'inverse. → précision, rappel, F1.
2. Retrieval ESCO (méthode sémantique, qui classe ses candidats) : pour les
   compétences bien extraites, la bonne URI est-elle parmi les K premiers
   candidats ? → Recall@1, Recall@5, MRR.
3. Alignement final : concepts ESCO retenus par offre, comparés aux URI du
   gold. → précision, rappel, F1 ; et exactitude du rapprochement : part des
   compétences bien extraites reliées au bon concept.

Le fichier des erreurs sépare les oublis (erreurs d'extraction), les mauvais
concepts (erreurs de rapprochement) et les concepts en trop, pour l'analyse
qualitative.

Prérequis : les fichiers gold remplis (.xlsx, onglet « gold ») dans
data/annotation/gold_annotes/, et les résultats des méthodes.

Option --sans-faible : les concepts annotés en confiance « faible » (rapprochements
discutables) sont retirés de l'évaluation des concepts ; une méthode qui les propose
n'est ni récompensée ni pénalisée. L'extraction n'est pas concernée (la compétence
est bien dans le texte). Comparer les deux versions vérifie que les conclusions ne
dépendent pas des annotations incertaines.

Utilisation (depuis la racine du dépôt) :
    python src/generatif/evaluation_gold.py
    python src/generatif/evaluation_gold.py --sans-faible

Auteur : Ania Aït Cherif
"""

import re
import sys
import unicodedata

import pandas as pd

from alignement_esco import FICHIER_ALIGNEMENT, FICHIER_ESCO
from extraction_llm import DOSSIER

DOSSIER_GOLD = DOSSIER / "data" / "annotation" / "gold_annotes"
# Résultats sur les 100 offres du gold standard ; à défaut, sur les 25 offres communes.
FICHIER_LEXICAL = DOSSIER / "data" / "processed" / "alignements_lexicaux_v2_100.csv"
FICHIER_LEXICAL_25 = DOSSIER / "data" / "processed" / "alignements_lexicaux_v2_25.csv"
# Méthode sémantique : 25 offres communes + 75 offres ajoutées.
FICHIER_ALIGNEMENT_75 = DOSSIER / "data" / "processed" / "alignement_llm_esco_75.csv"
FICHIER_RESULTATS = DOSSIER / "data" / "annotation" / "resultats_gold.csv"
FICHIER_ERREURS = DOSSIER / "data" / "annotation" / "erreurs_gold.csv"

MOTS_VIDES = {"de", "du", "des", "la", "le", "les", "l", "d", "et", "en", "a", "à", "un", "une",
              "pour", "sur", "avec", "dans", "au", "aux", "ou"}
NOMS = {"lexicale": "lexicale (baseline)", "embeddings": "embeddings seuls",
        "embeddings_llm": "embeddings + LLM"}


def mots(texte):
    """Mots significatifs d'un texte, sans accents ni majuscules."""
    texte = unicodedata.normalize("NFKD", str(texte).lower())
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    return {m for m in re.findall(r"[a-z0-9+#]+", texte) if m not in MOTS_VIDES}


def correspond(extrait, ligne):
    """Une compétence extraite correspond-elle à une ligne du gold ?"""
    e = mots(extrait)
    if not e:
        return False
    c, s = mots(ligne["competence"]), mots(ligne["span"])
    return e <= c or (c and c <= e) or e <= s


def lire_gold(esco):
    """Lignes remplies des fichiers gold ; URI retrouvée par le libellé si besoin."""
    fichiers = sorted(DOSSIER_GOLD.glob("*.xlsx"))
    if not fichiers:
        raise SystemExit(f"Aucun fichier gold dans {DOSSIER_GOLD.relative_to(DOSSIER)}")
    gold = pd.concat(pd.read_excel(f, sheet_name="gold", dtype=str) for f in fichiers)
    gold = gold[gold["competence"].notna()].drop_duplicates(["offre", "competence", "span"]).reset_index(drop=True)
    gold["span"] = gold["span"].fillna("")

    # Certains libellés ESCO contiennent des espaces insécables : on compare
    # les libellés sans tenir compte des espaces ni des majuscules.
    simplifier = lambda s: " ".join(str(s).split()).lower()
    par_libelle = dict(zip(esco["competence"].map(simplifier), esco["skillUri"]))
    uri = gold["uri_esco"].where(gold["uri_esco"].str.startswith("http", na=False))
    gold["uri_esco"] = uri.fillna(gold["libelle_esco"].dropna().map(simplifier).map(par_libelle))
    introuvables = gold[gold["libelle_esco"].notna() & gold["uri_esco"].isna()]
    if len(introuvables):
        print(f"Libellés ESCO introuvables (comptés comme absents d'ESCO) : {len(introuvables)}")
        print(introuvables[["offre", "competence", "libelle_esco"]].to_string(index=False))
    print(f"Gold : {gold['offre'].nunique()} offres, {len(gold)} compétences, "
          f"dont {gold['uri_esco'].notna().sum()} avec un concept ESCO")
    return gold.reset_index(drop=True)


def resultats_methodes(offres):
    """Pour chaque méthode : une ligne par compétence extraite, avec le
    concept retenu (ou vide) et, pour la méthode sémantique, les candidats."""
    fichiers = [f for f in (FICHIER_ALIGNEMENT, FICHIER_ALIGNEMENT_75) if f.exists()]
    alignement = pd.concat(pd.read_csv(f, dtype=str) for f in fichiers)
    alignement = alignement[alignement["job_id"].isin(offres)]
    fichier_lexical = FICHIER_LEXICAL if FICHIER_LEXICAL.exists() else FICHIER_LEXICAL_25
    lexical = pd.read_csv(fichier_lexical, dtype=str, encoding="utf-8-sig")
    lexical = lexical[lexical["job_id"].isin(offres)]
    # Les offres sans résultat d'une méthode faussent la comparaison : on le signale.
    for nom, sortie in [("sémantique", alignement), (f"lexicale ({fichier_lexical.name})", lexical)]:
        manquantes = set(offres) - set(sortie["job_id"])
        if manquantes:
            print(f"Attention : méthode {nom} sans résultat pour {len(manquantes)} offres du gold")
    base = alignement[["job_id", "competence_extraite", "candidats"]].rename(columns={"competence_extraite": "extrait"})
    return {
        "lexicale": pd.DataFrame({"job_id": lexical["job_id"], "extrait": lexical["expression_detectee"],
                                  "uri": lexical["skillUri"], "candidats": None}),
        "embeddings": base.assign(uri=alignement["skillUri_embeddings"].where(alignement["aligne_embeddings"] == "True")),
        "embeddings_llm": base.assign(uri=alignement["skillUri_llm"]),
    }


def f1(p, r):
    return round(2 * p * r / (p + r), 3) if p and r else 0.0


def evaluer(nom, sortie, gold, uri_par_libelle, erreurs, sans_faible=False):
    """Indicateurs d'une méthode, et ajout de ses erreurs à la liste."""
    ligne = {"methode": NOMS.get(nom, nom)}
    sortie = sortie.drop_duplicates(["job_id", "extrait", "uri"]).reset_index(drop=True)

    # 1. Extraction
    trouve = {}  # index gold → lignes de la sortie qui y correspondent
    extrait_ok = 0
    for i, s in sortie.iterrows():
        lignes = gold[(gold["offre"] == s["job_id"])]
        touches = [j for j, g in lignes.iterrows() if correspond(s["extrait"], g)]
        extrait_ok += bool(touches)
        for j in touches:
            trouve.setdefault(j, []).append(i)
    p_ext, r_ext = extrait_ok / len(sortie), len(trouve) / len(gold)
    ligne.update({"extraction_precision": round(p_ext, 3), "extraction_rappel": round(r_ext, 3),
                  "extraction_f1": f1(p_ext, r_ext)})

    # 2. Retrieval ESCO, si la méthode classe ses candidats
    if sortie["candidats"].notna().any():
        rangs = []
        for j, indices in trouve.items():
            cible = gold.at[j, "uri_esco"]
            if pd.isna(cible):
                continue
            meilleur = None
            for i in indices:
                uris = [uri_par_libelle.get(l.strip()) for l in str(sortie.at[i, "candidats"]).split(" | ")]
                if cible in uris:
                    rang = uris.index(cible) + 1
                    meilleur = rang if meilleur is None else min(meilleur, rang)
            rangs.append(meilleur)
        if rangs:
            ligne.update({
                "recall_at_1": round(sum(r == 1 for r in rangs) / len(rangs), 3),
                "recall_at_5": round(sum(r is not None for r in rangs) / len(rangs), 3),
                "mrr": round(sum(1 / r for r in rangs if r) / len(rangs), 3),
            })

    # 3. Alignement final : concepts par offre
    predits = {(j, u) for j, u in zip(sortie["job_id"], sortie["uri"]) if isinstance(u, str) and u}
    attendus = {(o, u) for o, u in zip(gold["offre"], gold["uri_esco"]) if isinstance(u, str)}
    faibles = gold["confiance"].eq("faible") if sans_faible else pd.Series(False, index=gold.index)
    if sans_faible:
        incertains = {(o, u) for o, u, k in zip(gold["offre"], gold["uri_esco"], faibles) if k and isinstance(u, str)}
        attendus -= incertains
        predits -= incertains
    vp = len(predits & attendus)
    p_ali = vp / len(predits) if predits else 0
    r_ali = vp / len(attendus) if attendus else 0
    ligne.update({"alignement_precision": round(p_ali, 3), "alignement_rappel": round(r_ali, 3),
                  "alignement_f1": f1(p_ali, r_ali)})

    # Exactitude du rapprochement, sur les compétences bien extraites
    bons = 0
    trouve_sur = {j: i for j, i in trouve.items() if not faibles[j]}
    for j, indices in trouve_sur.items():
        cible = gold.at[j, "uri_esco"]
        choisis = {sortie.at[i, "uri"] for i in indices if isinstance(sortie.at[i, "uri"], str) and sortie.at[i, "uri"]}
        juste = (cible in choisis) if isinstance(cible, str) else not choisis
        bons += juste
        if not juste:
            erreurs.append({"methode": ligne["methode"], "type": "mauvais concept (rapprochement)",
                            "offre": gold.at[j, "offre"], "competence": gold.at[j, "competence"],
                            "span": gold.at[j, "span"], "concept_attendu": gold.at[j, "libelle_esco"],
                            "concept_propose": " ; ".join(sorted(choisis)) or "aucun"})
    ligne["exactitude_rapprochement"] = round(bons / len(trouve_sur), 3) if trouve_sur else None

    for j in gold.index.difference(list(trouve)):
        erreurs.append({"methode": ligne["methode"], "type": "oubli (extraction)", "offre": gold.at[j, "offre"],
                        "competence": gold.at[j, "competence"], "span": gold.at[j, "span"],
                        "concept_attendu": gold.at[j, "libelle_esco"], "concept_propose": ""})
    for j, u in sorted(predits - attendus):
        erreurs.append({"methode": ligne["methode"], "type": "concept en trop", "offre": j, "competence": "",
                        "span": "", "concept_attendu": "", "concept_propose": u})
    return ligne


def main():
    sans_faible = "--sans-faible" in sys.argv
    fichier_resultats, fichier_erreurs = FICHIER_RESULTATS, FICHIER_ERREURS
    if sans_faible:
        fichier_resultats = FICHIER_RESULTATS.with_name("resultats_gold_sans_faible.csv")
        fichier_erreurs = FICHIER_ERREURS.with_name("erreurs_gold_sans_faible.csv")
    esco = pd.read_csv(FICHIER_ESCO, dtype=str, encoding="utf-8-sig")
    uri_par_libelle = dict(zip(esco["competence"], esco["skillUri"]))
    libelle_par_uri = dict(zip(esco["skillUri"], esco["competence"]))
    gold = lire_gold(esco)
    methodes = resultats_methodes(set(gold["offre"]))
    # Comparaison juste : seulement les offres pour lesquelles toutes les méthodes ont tourné.
    # Une offre où une méthode a tourné sans rien trouver compte comme un échec, pas
    # comme une offre manquante : le fichier lexical sur 100 offres couvre tout le gold.
    communes = set(gold["offre"])
    for nom, sortie in methodes.items():
        if not (nom == "lexicale" and FICHIER_LEXICAL.exists()):
            communes &= set(sortie["job_id"])
    if len(communes) < gold["offre"].nunique():
        print(f"Évaluation restreinte aux {len(communes)} offres couvertes par toutes les méthodes")
        gold = gold[gold["offre"].isin(communes)].reset_index(drop=True)
        methodes = {nom: s[s["job_id"].isin(communes)] for nom, s in methodes.items()}

    erreurs, lignes = [], []
    for nom, sortie in methodes.items():
        lignes.append(evaluer(nom, sortie, gold, uri_par_libelle, erreurs, sans_faible))
    # Hybride : la méthode lexicale complétée par la méthode sémantique.
    hybride = pd.concat([methodes["lexicale"].assign(candidats=None), methodes["embeddings_llm"]])
    lignes.append(evaluer("hybride : lexicale OU embeddings + LLM", hybride.assign(candidats=None),
                          gold, uri_par_libelle, erreurs, sans_faible))

    resultats = pd.DataFrame(lignes)
    resultats.to_csv(fichier_resultats, index=False)
    erreurs = pd.DataFrame(erreurs)
    erreurs["concept_propose"] = erreurs["concept_propose"].map(
        lambda t: " ; ".join(libelle_par_uri.get(u, u) for u in t.split(" ; ")) if t else t)
    erreurs.to_csv(fichier_erreurs, index=False)

    print()
    print(resultats.set_index("methode").T.to_string())
    print(f"\nErreurs par type :\n{erreurs.groupby(['methode', 'type']).size().unstack(fill_value=0).to_string()}")
    print(f"\n→ {fichier_resultats.relative_to(DOSSIER)} et {fichier_erreurs.relative_to(DOSSIER)}")


if __name__ == "__main__":
    main()
