"""
Extraction des compétences d'une offre d'emploi par un LLM (partie générative).

Le modèle tourne en local avec Ollama (aucune clé API, aucune donnée envoyée
à l'extérieur). Pour chaque offre, il lit la description et renvoie la liste
des compétences demandées, au format JSON.

Prérequis : le serveur Ollama doit tourner (`ollama serve`) et le modèle être
téléchargé (`ollama pull qwen2.5:7b`).

Utilisation (depuis la racine du dépôt) :
    python src/generatif/extraction_llm.py          # 3 offres de test
    python src/generatif/extraction_llm.py 30       # 30 offres tirées au hasard
    python src/generatif/extraction_llm.py data/processed/offres_baseline_test_20.csv
        # les offres d'un fichier (ex. échantillon de la baseline lexicale)

Auteur : Ania Aït Cherif
"""

import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

# --- Chemins et paramètres ----------------------------------------------------
DOSSIER = Path(__file__).resolve().parents[2]
FICHIER_OFFRES = DOSSIER / "data" / "processed" / "offres_propres.csv"
FICHIER_SORTIE = DOSSIER / "data" / "processed" / "competences_llm.json"

URL_OLLAMA = "http://localhost:11434/api/chat"
MODELE = "qwen2.5:7b"
# Température 0 et graine fixe : le modèle répond toujours de la même façon,
# ce qui rend les résultats reproductibles.
OPTIONS = {"temperature": 0, "seed": 42}

CONSIGNE = """Tu es un expert du recrutement. On te donne une offre d'emploi.
Extrais les compétences demandées au candidat.

Règles :
- une compétence = un savoir-faire, un outil, une technologie ou une qualité professionnelle ;
- formulation courte (1 à 6 mots), en français, sans phrase ;
- un outil par élément : « Python » et « SQL », pas « Python/SQL » ;
- garde le nom exact des outils (Power BI, Talend, Spark…) ;
- n'inclus pas : diplômes, années d'expérience, salaire, avantages, lieu, missions de l'entreprise ;
- n'invente rien : seulement ce qui est écrit dans l'offre ;
- pas de doublons.

Offre :
{description}"""

# Format de réponse imposé au modèle (sortie structurée d'Ollama).
FORMAT_REPONSE = {
    "type": "object",
    "properties": {"competences": {"type": "array", "items": {"type": "string"}}},
    "required": ["competences"],
}


def extraire_competences(description):
    """Envoie une description au modèle et renvoie la liste de compétences."""
    reponse = requests.post(URL_OLLAMA, json={
        "model": MODELE,
        "messages": [{"role": "user", "content": CONSIGNE.format(description=description)}],
        "format": FORMAT_REPONSE,
        "options": OPTIONS,
        "stream": False,
    }, timeout=600)
    reponse.raise_for_status()
    contenu = json.loads(reponse.json()["message"]["content"])
    # Nettoyage léger : espaces en trop et doublons (sans tenir compte des majuscules).
    vues, competences = set(), []
    for c in contenu.get("competences", []):
        c = c.strip()
        if c and c.lower() not in vues:
            vues.add(c.lower())
            competences.append(c)
    return competences


def main():
    argument = sys.argv[1] if len(sys.argv) > 1 else "3"
    offres = pd.read_csv(FICHIER_OFFRES, dtype=str)
    if argument.isdigit():
        # Échantillon tiré au hasard, mais toujours le même (random_state fixe).
        echantillon = offres.sample(int(argument), random_state=42)
    else:
        # Offres d'un fichier : seules celles du dataset final sont traitées.
        ids = pd.read_csv(argument, dtype=str, encoding="utf-8-sig")["job_id"]
        echantillon = offres[offres["job_id"].isin(ids)]
        print(f"{len(echantillon)} offres sur {len(ids)} présentes dans le dataset final\n")
    nombre = len(echantillon)

    resultats = []
    for i, (_, offre) in enumerate(echantillon.iterrows(), start=1):
        debut = time.time()
        competences = extraire_competences(offre["description"])
        print(f"[{i}/{nombre}] {offre['titre']} : {len(competences)} compétences "
              f"({time.time() - debut:.0f} s)")
        resultats.append({"job_id": offre["job_id"], "titre": offre["titre"],
                          "modele": MODELE, "competences": competences})

    with open(FICHIER_SORTIE, "w", encoding="utf-8") as f:
        json.dump(resultats, f, ensure_ascii=False, indent=2)
    print(f"\nRésultats écrits dans {FICHIER_SORTIE.name}")


if __name__ == "__main__":
    main()
