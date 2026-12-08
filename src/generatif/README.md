# Méthode sémantique (LLM + embeddings) et évaluation sur le gold standard

Auteur : Ania Aït Cherif

## Objectif dans le TER

Composante sémantique de l'approche hybride : rapprocher les compétences des offres France Travail des concepts ESCO, là où la baseline lexicale (`src/esco/`) échoue (formulations différentes, ambiguïtés, compétences implicites). Les méthodes sont comparées sur les **100 offres du gold standard**.

Ce dossier contient aussi la préparation du gold standard et le script d'évaluation commun à toutes les méthodes.

## Méthode

```text
offre → 1. extraction des compétences (LLM) → 2. candidats ESCO (embeddings) → 3. choix du concept (LLM) → concept ESCO + URI
```

1. **Extraction** (`extraction_llm.py`) : le LLM lit la description et renvoie la liste des compétences demandées, au format JSON (consigne dans le script).
2. **Candidats** (`alignement_esco.py`) : chaque compétence extraite et chaque libellé ESCO (libellé principal et synonymes, 20 555 libellés) sont transformés en vecteurs. Les 5 concepts ESCO les plus proches (similarité cosinus) sont retenus.
3. **Choix** (`alignement_esco.py`) : le LLM lit le début de l'offre et choisit le concept qui a le même sens, ou « aucun ». Deux règles encadrent ce choix :
   - score ≥ 0,90 : quasiment le même libellé, accepté sans LLM ;
   - score < 0,60 : candidats trop éloignés, rejetés sans LLM.

Pour mesurer l'apport du LLM, la variante **embeddings seuls** (concept le plus proche si score ≥ 0,75, sans l'étape 3) est aussi évaluée. Ce n'est pas une méthode à part : c'est la même chaîne sans le choix du LLM.

| Élément | Choix |
| --- | --- |
| LLM | `qwen2.5:7b`, en local avec Ollama (aucune donnée envoyée à l'extérieur) |
| Embeddings | `bge-m3`, multilingue, en local avec Ollama |
| Reproductibilité | température 0 et graine fixe (42) : mêmes résultats à chaque exécution |
| Machine utilisée | Mac Apple M1, 16 Go, macOS 12.6, Ollama 0.5.7 |

## Prérequis

- **Ollama** lancé (`ollama serve`) avec les deux modèles : `ollama pull qwen2.5:7b` et `ollama pull bge-m3`. Les versions récentes d'Ollama demandent macOS 14 ; sur un Mac plus ancien, la version 0.5.7 (programme autonome `ollama-darwin` sur GitHub) fonctionne.
- Python 3 avec **pandas**, **numpy**, **requests** et **openpyxl** :

  ```bash
  python -m pip install pandas numpy requests openpyxl
  ```

- Les fichiers d'entrée, dans `data/processed/` :

| Fichier | Origine |
| --- | --- |
| `offres_propres.csv` | dataset final de 552 offres (`src/france_travail/nettoyage.py`) |
| `echantillon_100_offres.csv` | 100 offres du gold standard (`src/france_travail/preparer_echantillon_100.py`) |
| `esco_dictionnaire_competences_fr.csv` | dictionnaire ESCO 1.2.1 (`src/esco/`) |
| `alignements_lexicaux_v2_100.csv` | résultats de la baseline lexicale V2 sur les 100 offres (`src/esco/`) |

## Reproduire les résultats

Depuis la racine du dépôt, dans l'ordre :

```bash
# 1. Méthode sémantique sur les 100 offres (environ 1 h 50 sur la machine ci-dessus)
python src/generatif/extraction_llm.py data/processed/echantillon_100_offres.csv
python src/generatif/alignement_esco.py

# 2. Fichier d'annotation du gold standard (vide, 25 lignes prévues par offre)
python src/generatif/preparer_gold_standard.py data/processed/echantillon_100_offres.csv

# 3. Évaluation des méthodes (golds remplis dans data/annotation/gold_annotes/)
python src/generatif/evaluation_gold.py
python src/generatif/evaluation_gold.py --sans-faible   # test sans les concepts de confiance « faible »
```

Au premier lancement de l'étape 1, les vecteurs ESCO sont calculés (environ 9 min) puis gardés dans `esco_vecteurs_bge-m3.npz` (exclu de Git).

Les scripts écrivent toujours dans les mêmes fichiers de sortie. Pendant le projet, la méthode a d'abord été lancée sur les 25 offres communes (`competences_llm.json`, `alignement_llm_esco.csv`, `resultats_methode_semantique.csv`), puis sur les 75 offres ajoutées ; ces sorties ont été renommées avec le suffixe `_75`. `evaluation_gold.py` lit les deux fichiers d'alignement. Pour tout relancer en une fois sur les 100 offres comme ci-dessus, supprimer d'abord les fichiers `_75`, sinon les offres seraient comptées deux fois.

## Fichiers produits

| Fichier | Contenu |
| --- | --- |
| `data/processed/competences_llm.json` (+ `_75`) | compétences extraites par offre |
| `data/processed/alignement_llm_esco.csv` (+ `_75`) | détail : candidats, scores, résultat des embeddings seuls et choix du LLM |
| `data/processed/resultats_methode_semantique.csv` (+ `_75`) | correspondances retenues, au format commun : `job_id`, `titre`, `competence_detectee`, `skillUri`, `preferredLabel`, `score_similarite`, `evidence` |
| `data/annotation/gold_standard.xlsx` | fichier d'annotation commun du gold standard (vide) |
| `data/annotation/resultats_gold.csv` | scores de chaque méthode |
| `data/annotation/erreurs_gold.csv` | liste des erreurs de chaque méthode, par type |
| `data/annotation/*_sans_faible.csv` | mêmes fichiers sans les concepts de confiance « faible » |

`evidence` est le passage de l'offre où la compétence apparaît mot pour mot. Il est vide quand le LLM a reformulé la compétence.

## Gold standard

Le plan de projet (phase 5) prévoit un **gold standard** : pour chaque offre, l'annotateur lit le texte et relève **toutes** les compétences demandées, sans regarder les résultats des méthodes. Les 100 offres sont réparties entre les quatre membres du groupe (25 chacun).

Le fichier `data/annotation/gold_standard.xlsx` suit le schéma d'annotation du plan de projet : une ligne par compétence relevée.

| Colonne | Contenu |
| --- | --- |
| `offre` | identifiant de l'offre (`job_id`) |
| `span` | bout de phrase copié de l'offre |
| `competence` | la compétence en clair |
| `libelle_esco` | libellé du concept ESCO correct (vide si aucun ne convient) |
| `uri_esco` | URI ESCO, retrouvée automatiquement à partir du libellé |
| `confiance` | forte / moyenne / faible |
| `commentaire` | raison si pas de concept (« absent d'ESCO » ou « pas de concept assez pertinent »), obligatoire si la confiance est faible |

**Règle commune** : un concept avec une confiance forte ou moyenne s'il correspond vraiment ; « faible » s'il est le plus proche mais discutable ; sinon pas de concept, avec la raison en commentaire. On relève les compétences demandées au candidat, y compris celles citées comme « un plus » ; pas ce qui décrit seulement l'employeur, ni le diplôme demandé.

Contenu final : **1 985 compétences**, dont 1 423 avec un concept ESCO (497 forte, 807 moyenne, 119 faible) ; 335 absentes d'ESCO et 227 sans concept assez pertinent.

## Évaluation

`evaluation_gold.py` lit tous les golds remplis de `data/annotation/gold_annotes/` et compare chaque méthode au gold standard, avec les métriques du plan de projet :

| Niveau | Métriques | Ce qui est comparé |
| --- | --- | --- |
| Extraction | précision, rappel, F1 | compétences repérées dans le texte / lignes du gold (correspondance des mots avec la compétence ou le span) |
| Retrieval ESCO | Recall@1, Recall@5, MRR | rang de la bonne URI parmi les 5 candidats (méthode sémantique seulement) |
| Alignement final | précision, rappel, F1, exactitude du rapprochement | concepts ESCO retenus par offre / URI du gold |

Les erreurs sont classées en trois types : **oubli** (erreur d'extraction), **mauvais concept** (erreur de rapprochement vers ESCO), **concept en trop**.

La méthode hybride est l'union de la baseline lexicale et de la méthode embeddings + LLM : elle garde tout concept trouvé par au moins l'une des deux.

## Résultats finaux (100 offres)

| Indicateur | Lexicale | Embeddings seuls | Embeddings + LLM | Hybride |
| --- | --- | --- | --- | --- |
| Extraction P / R / F1 | 0,61 / 0,23 / 0,33 | 0,71 / 0,51 / 0,60 | 0,71 / 0,51 / 0,60 | 0,68 / 0,58 / 0,62 |
| Alignement P / R / F1 | 0,43 / 0,20 / 0,27 | 0,44 / 0,19 / 0,26 | 0,42 / 0,28 / 0,33 | 0,35 / 0,34 / 0,35 |
| Exactitude du rapprochement | 0,60 | 0,51 | 0,48 | 0,50 |
| Recall@1 / Recall@5 / MRR | – | 0,44 / 0,61 / 0,51 | 0,44 / 0,61 / 0,51 | – |

- La méthode sémantique repère **deux fois plus de compétences** que la baseline lexicale (rappel d'extraction 0,51 contre 0,23).
- La baseline lexicale rattache **plus souvent au bon concept** les compétences qu'elle trouve (0,60 contre 0,48).
- Le choix du LLM améliore l'alignement par rapport aux embeddings seuls (F1 0,33 contre 0,26).
- L'**hybride** obtient le meilleur F1 d'extraction et d'alignement.
- Sans les concepts « faible », le F1 d'alignement vaut 0,29 / 0,27 / 0,34 / 0,35 : les conclusions ne changent pas.

La baseline lexicale n'a trouvé aucune compétence pour 4 des 100 offres ; ces offres sont comptées avec zéro compétence trouvée.

## Limites à connaître

- **Outils récents absents d'ESCO** (React, Snowflake, Databricks, Power BI…) : ils restent sans correspondance, ou sont rapprochés d'un concept trop général.
- **Erreurs de rapprochement** : ex. « Intégration et déploiement continu Jenkins » → *systèmes embarqués*.
- **Synonymes ESCO surprenants** : « développement logiciel » est un synonyme officiel d'*environnement de développement intégré*, et la règle du score ≥ 0,90 l'accepte.
- **Choix final perfectible** : le bon concept est parmi les 5 candidats dans 61 % des cas, mais choisi en premier dans 44 % des cas.
- **Seuils (0,60 ; 0,75 ; 0,90) fixés à la main**, sur un premier test de 18 offres (`offres_baseline_test_20.csv`). 3 de ces offres (7165131, 7734810, 8017050) font aussi partie des 100 offres d'évaluation, ce qui introduit un léger biais.
- **Petit modèle (7 milliards de paramètres)** : il oublie parfois des outils quand une offre en cite beaucoup.
- **Évaluation** : un seul annotateur par offre (pas de mesure d'accord entre annotateurs), et correspondance des compétences par mots communs pour l'extraction.
