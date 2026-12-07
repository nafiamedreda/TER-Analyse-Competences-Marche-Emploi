"""
Rapprochement des compétences extraites par le LLM avec le référentiel ESCO
(partie sémantique).

1. Embeddings : chaque libellé ESCO (libellé principal et synonymes) et chaque
   compétence extraite sont transformés en vecteurs par le modèle bge-m3. Les
   concepts ESCO dont un libellé est le plus proche en sens (similarité
   cosinus) sont proposés comme candidats.
2. LLM : le modèle lit le début de l'offre et choisit, parmi ces candidats,
   le concept qui a le même sens, ou aucun. Il corrige ainsi les confusions
   (ex. « CI/CD » rapproché de « circuits intégrés »). Un candidat quasiment
   identique (score ≥ SEUIL_AUTO) est accepté directement ; des candidats trop
   éloignés (score < SEUIL_MIN_LLM) sont rejetés sans demander au LLM.

Le fichier de sortie garde les deux résultats, pour pouvoir les comparer.

Prérequis : serveur Ollama lancé et modèle téléchargé (`ollama pull bge-m3`),
puis `extraction_llm.py` exécuté pour produire competences_llm.json.

Utilisation (depuis la racine du dépôt) :
    python src/generatif/alignement_esco.py

Auteur : Ania Aït Cherif
"""

import json

import numpy as np
import pandas as pd
import requests

from extraction_llm import (DOSSIER, FICHIER_OFFRES, MODELE, OPTIONS, URL_OLLAMA,
                            FICHIER_SORTIE as FICHIER_COMPETENCES)

# --- Chemins et paramètres ----------------------------------------------------
FICHIER_ESCO = DOSSIER / "data" / "processed" / "esco_dictionnaire_competences_fr.csv"
# Les vecteurs ESCO sont longs à calculer : on les garde dans un fichier.
FICHIER_VECTEURS_ESCO = DOSSIER / "data" / "processed" / "esco_vecteurs_bge-m3.npz"
FICHIER_ALIGNEMENT = DOSSIER / "data" / "processed" / "alignement_llm_esco.csv"
# Résultats retenus, au format commun du groupe (comparable à la baseline lexicale).
FICHIER_RESULTATS = DOSSIER / "data" / "processed" / "resultats_methode_semantique.csv"

URL_EMBED = "http://localhost:11434/api/embed"
MODELE_EMBED = "bge-m3"
TAILLE_LOT = 64
# Embeddings seuls : en dessous de ce score, la correspondance est jugée trop incertaine.
SEUIL = 0.75
# Embeddings + LLM : si même le meilleur candidat est sous ce score, les
# candidats sont trop éloignés et on ne demande pas au LLM (évite par exemple
# « Snowflake » → « snowboard »).
SEUIL_MIN_LLM = 0.60
# Au-dessus de ce score, c'est quasiment le même libellé : accepté sans LLM
# (le petit modèle rejetait parfois des correspondances évidentes).
SEUIL_AUTO = 0.90
# Nombre de concepts ESCO proposés au LLM, et longueur du début de l'offre
# qu'il lit pour comprendre le contexte.
NB_CANDIDATS = 5
LONGUEUR_CONTEXTE = 800

CONSIGNE_CHOIX = """On a extrait une compétence d'une offre d'emploi. Voici des concepts
du référentiel européen ESCO qui pourraient lui correspondre.

Choisis le numéro du concept qui a le même sens que la compétence, dans le
contexte de cette offre. Beaucoup d'outils récents n'existent pas dans ESCO :
si aucun concept n'a vraiment le même sens (sens différent, simple ressemblance
de mots, ou concept beaucoup trop général), choisis 0.

Offre : {titre}
{contexte}...

Compétence extraite : {competence}

Concepts ESCO :
{candidats}"""

FORMAT_CHOIX = {
    "type": "object",
    "properties": {"choix": {"type": "integer"}},
    "required": ["choix"],
}


def vectoriser(textes):
    """Renvoie les vecteurs normalisés des textes (un par ligne)."""
    vecteurs = []
    for i in range(0, len(textes), TAILLE_LOT):
        reponse = requests.post(URL_EMBED, json={
            "model": MODELE_EMBED, "input": textes[i:i + TAILLE_LOT]}, timeout=600)
        reponse.raise_for_status()
        vecteurs.extend(reponse.json()["embeddings"])
    vecteurs = np.array(vecteurs, dtype=np.float32)
    return vecteurs / np.linalg.norm(vecteurs, axis=1, keepdims=True)


def libelles_esco():
    """Une ligne par libellé ESCO : le libellé principal et chaque synonyme."""
    esco = pd.read_csv(FICHIER_ESCO, dtype=str, encoding="utf-8-sig")
    lignes = []
    for _, c in esco.iterrows():
        lignes.append((c["skillUri"], c["competence"], c["competence"], "principal"))
        for synonyme in json.loads(c["altLabels"]):
            lignes.append((c["skillUri"], c["competence"], synonyme, "synonyme"))
    return pd.DataFrame(lignes, columns=["skillUri", "competence_esco", "libelle", "type_libelle"])


def charger_vecteurs_esco(libelles):
    """Calcule les vecteurs ESCO une seule fois, puis les relit depuis le fichier."""
    if FICHIER_VECTEURS_ESCO.exists():
        sauvegarde = np.load(FICHIER_VECTEURS_ESCO, allow_pickle=True)
        if list(sauvegarde["libelles"]) == libelles["libelle"].tolist():
            return sauvegarde["vecteurs"]
    print(f"Calcul des vecteurs de {len(libelles)} libellés ESCO (une seule fois)...")
    vecteurs = vectoriser(libelles["libelle"].tolist())
    np.savez(FICHIER_VECTEURS_ESCO, vecteurs=vecteurs,
             libelles=np.array(libelles["libelle"].tolist(), dtype=object))
    return vecteurs


def meilleurs_candidats(scores):
    """Indices des libellés des NB_CANDIDATS concepts ESCO les plus proches
    (un seul libellé par concept : le plus proche)."""
    candidats, vus = [], set()
    for i in np.argsort(-scores):
        uri = LIBELLES.iat[i, 0]
        if uri not in vus:
            vus.add(uri)
            candidats.append(i)
            if len(candidats) == NB_CANDIDATS:
                break
    return candidats


def choisir_avec_llm(titre, description, competence, candidats):
    """Demande au LLM de choisir un concept parmi les candidats (0 = aucun)."""
    # « Aucun » est écrit dans la liste : un petit modèle le choisit plus
    # facilement quand il le voit parmi les réponses possibles.
    liste = "0. aucun de ces concepts\n" + "\n".join(
        f"{n}. {LIBELLES.iloc[i]['competence_esco']}" for n, i in enumerate(candidats, start=1))
    consigne = CONSIGNE_CHOIX.format(titre=titre, contexte=description[:LONGUEUR_CONTEXTE],
                                     competence=competence, candidats=liste)
    reponse = requests.post(URL_OLLAMA, json={
        "model": MODELE, "messages": [{"role": "user", "content": consigne}],
        "format": FORMAT_CHOIX, "options": OPTIONS, "stream": False}, timeout=600)
    reponse.raise_for_status()
    choix = json.loads(reponse.json()["message"]["content"]).get("choix", 0)
    return choix if 1 <= choix <= len(candidats) else 0


def extrait(description, competence, marge=60):
    """Passage de l'offre où la compétence apparaît mot pour mot (sinon vide :
    le LLM a pu reformuler)."""
    position = description.lower().find(competence.lower())
    if position < 0:
        return ""
    debut, fin = max(0, position - marge), position + len(competence) + marge
    return " ".join(description[debut:fin].split())


def main():
    global LIBELLES
    LIBELLES = libelles_esco()
    vecteurs_esco = charger_vecteurs_esco(LIBELLES)
    descriptions = pd.read_csv(FICHIER_OFFRES, dtype=str).set_index("job_id")["description"]

    with open(FICHIER_COMPETENCES, encoding="utf-8") as f:
        offres = json.load(f)

    lignes = []
    for numero, offre in enumerate(offres, start=1):
        if not offre["competences"]:
            continue
        print(f"[{numero}/{len(offres)}] {offre['titre']}")
        similarites = vectoriser(offre["competences"]) @ vecteurs_esco.T
        for competence, scores in zip(offre["competences"], similarites):
            candidats = meilleurs_candidats(scores)
            # 1. Embeddings seuls : le concept le plus proche, si le score dépasse le seuil.
            proche = LIBELLES.iloc[candidats[0]]
            # 2. Choix du LLM parmi les candidats, s'ils ne sont pas trop éloignés.
            choix = 0
            if scores[candidats[0]] >= SEUIL_AUTO:
                choix = 1
            elif scores[candidats[0]] >= SEUIL_MIN_LLM:
                choix = choisir_avec_llm(offre["titre"], descriptions[offre["job_id"]],
                                         competence, candidats)
            choisi = LIBELLES.iloc[candidats[choix - 1]] if choix else None
            lignes.append({
                "job_id": offre["job_id"],
                "titre": offre["titre"],
                "competence_extraite": competence,
                "skillUri_embeddings": proche["skillUri"],
                "competence_esco_embeddings": proche["competence_esco"],
                "libelle_proche": proche["libelle"],
                "score": round(float(scores[candidats[0]]), 3),
                "aligne_embeddings": bool(scores[candidats[0]] >= SEUIL),
                "candidats": " | ".join(LIBELLES.iloc[i]["competence_esco"] for i in candidats),
                "choix_llm": choix,
                "skillUri_llm": choisi["skillUri"] if choix else "",
                "competence_esco_llm": choisi["competence_esco"] if choix else "",
            })

    resultat = pd.DataFrame(lignes)
    resultat.to_csv(FICHIER_ALIGNEMENT, index=False)

    retenus = resultat[resultat["choix_llm"] > 0]
    pd.DataFrame({
        "job_id": retenus["job_id"],
        "titre": retenus["titre"],
        "competence_detectee": retenus["competence_extraite"],
        "skillUri": retenus["skillUri_llm"],
        "preferredLabel": retenus["competence_esco_llm"],
        "score_similarite": retenus["score"],
        "evidence": [extrait(descriptions[j], c) for j, c in
                     zip(retenus["job_id"], retenus["competence_extraite"])],
    }).to_csv(FICHIER_RESULTATS, index=False)
    print(f"\n{len(resultat)} compétences rapprochées → {FICHIER_ALIGNEMENT.name}")
    print(f"- embeddings seuls (score ≥ {SEUIL}) : {resultat['aligne_embeddings'].sum()} alignées")
    print(f"- embeddings + choix du LLM : {(resultat['choix_llm'] > 0).sum()} alignées")


if __name__ == "__main__":
    main()
