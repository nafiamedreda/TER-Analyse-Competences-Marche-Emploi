# Méthode sémantique : LLM + embeddings

## Objectif dans le TER

Composante sémantique de l'approche hybride : rapprocher les compétences des offres France Travail des concepts ESCO, là où la baseline lexicale (`src/esco/`) échoue (formulations différentes, ambiguïtés, compétences implicites). Les deux méthodes sont appliquées aux mêmes **25 offres communes** pour être comparées.

## Méthode

```text
offre → 1. extraction des compétences (LLM) → 2. candidats ESCO (embeddings) → 3. choix du concept (LLM) → concept ESCO + URI
```

1. **Extraction** (`extraction_llm.py`) : le LLM lit la description et renvoie la liste des compétences demandées, au format JSON (consigne dans le script).
2. **Candidats** (`alignement_esco.py`) : chaque compétence extraite et chaque libellé ESCO (libellé principal et synonymes, 20 555 libellés) sont transformés en vecteurs. Les 5 concepts ESCO les plus proches (similarité cosinus) sont retenus.
3. **Choix** (`alignement_esco.py`) : le LLM lit le début de l'offre et choisit le concept qui a le même sens, ou « aucun ». Deux règles encadrent ce choix :
   - score ≥ 0,90 : quasiment le même libellé, accepté sans LLM ;
   - score < 0,60 : candidats trop éloignés, rejetés sans LLM.

| Élément | Choix |
| --- | --- |
| LLM | `qwen2.5:7b`, en local avec Ollama (aucune donnée envoyée à l'extérieur) |
| Embeddings | `bge-m3`, multilingue, en local avec Ollama |
| Reproductibilité | température 0 et graine fixe : mêmes résultats à chaque exécution |

## Prérequis

- **Ollama** lancé (`ollama serve`) avec les deux modèles : `ollama pull qwen2.5:7b` et `ollama pull bge-m3`. Les versions récentes d'Ollama demandent macOS 14 ; sur un Mac plus ancien, la version 0.5.7 (programme autonome `ollama-darwin` sur GitHub) fonctionne.
- Python avec **pandas**, **numpy**, **requests** et **openpyxl**.
- Les fichiers d'entrée, dans `data/processed/` :

| Fichier | Origine |
| --- | --- |
| `offres_propres.csv` | dataset final (`feature/nettoyage-offres`) |
| `echantillon_offres_extraction.csv` | 25 offres communes (branche `amina-france-travail`) |
| `esco_dictionnaire_competences_fr.csv` | dictionnaire ESCO 1.2.1 (branche `feature/esco`) |
| `alignements_lexicaux_v2_25.csv` | résultats de la baseline lexicale (branche `feature/esco`), pour l'annotation |

## Lancer la méthode

Depuis la racine du dépôt :

```bash
python src/generatif/extraction_llm.py data/processed/echantillon_offres_extraction.csv
python src/generatif/alignement_esco.py
python src/generatif/preparer_annotation.py data/processed/alignements_lexicaux_v2_25.csv
python src/generatif/evaluation.py          # une fois les fichiers annotés rassemblés
```

Durée sur un Mac M1 (16 Go) : environ 10 min pour l'extraction et 15 min pour l'alignement. Au premier lancement, les vecteurs ESCO sont calculés (environ 9 min) puis gardés dans `esco_vecteurs_bge-m3.npz` (exclu de Git).

## Fichiers produits

| Fichier | Contenu |
| --- | --- |
| `data/processed/competences_llm.json` | compétences extraites par offre |
| `data/processed/alignement_llm_esco.csv` | détail : candidats, score, résultat des embeddings seuls et choix du LLM |
| `data/processed/resultats_methode_semantique.csv` | correspondances retenues, au format commun : `job_id`, `titre`, `competence_detectee`, `skillUri`, `preferredLabel`, `score_similarite`, `evidence` |
| `data/annotation/annotation_alignement.xlsx` | fichier d'annotation commun (voir ci-dessous) |
| `data/annotation/resultats_evaluation.csv` | précision et rappel relatif de chaque méthode (voir « Évaluation ») |

`evidence` est le passage de l'offre où la compétence apparaît mot pour mot. Il est vide quand le LLM a reformulé la compétence.

## Annotation commune

Le fichier d'annotation rassemble, pour chaque offre, tous les concepts ESCO proposés par au moins une méthode (embeddings seuls, embeddings + LLM, baseline lexicale). Chaque couple offre–concept est jugé une seule fois (*oui / non / incertain*), **sans indiquer quelle méthode l'a proposé**, pour ne pas biaiser le jugement. Les offres sont réparties entre les quatre membres du groupe.

La correspondance entre couples et méthodes est écrite dans `data/annotation/cle_methodes.csv`. Ce fichier est gardé hors du dépôt pendant l'annotation ; le script le régénère à l'identique.

## Gold standard

Le jugement des couples proposés mesure la précision, mais pas ce que les méthodes oublient. Le plan de projet (phase 5) prévoit donc un **gold standard** : pour chaque offre, l'annotateur lit le texte et relève **toutes** les compétences demandées, sans regarder les résultats des méthodes.

```bash
python src/generatif/preparer_gold_standard.py                       # 25 offres communes
python src/generatif/preparer_gold_standard.py chemin/echantillon.csv   # ex. 100 offres
```

Le fichier `data/annotation/gold_standard.xlsx` suit le schéma d'annotation du plan de projet : une ligne par compétence relevée.

| Colonne | Contenu |
| --- | --- |
| `offre` | identifiant de l'offre (`job_id`) |
| `span` | bout de phrase copié de l'offre |
| `competence` | la compétence en clair |
| `libelle_esco` | libellé du concept ESCO correct (vide si absent d'ESCO) |
| `uri_esco` | URI ESCO, retrouvée automatiquement à partir du libellé |
| `confiance` | forte / moyenne / faible |
| `commentaire` | facultatif, obligatoire si la confiance est faible |

Chaque offre garde l'annotateur de l'annotation commune. On relève les compétences demandées au candidat, y compris celles citées comme « un plus » ; pas ce qui décrit seulement l'employeur, ni le diplôme demandé.

Une fois les fichiers remplis déposés dans `data/annotation/gold_annotes/`, `evaluation_gold.py` compare chaque méthode au gold standard, avec les métriques du plan de projet :

| Niveau | Métriques | Ce qui est comparé |
| --- | --- | --- |
| Extraction | précision, rappel, F1 | compétences repérées dans le texte / lignes du gold (correspondance des mots avec la compétence ou le span) |
| Retrieval ESCO | Recall@1, Recall@5, MRR | rang de la bonne URI parmi les 5 candidats (méthode sémantique seulement) |
| Alignement final | précision, rappel, F1, exactitude du rapprochement | concepts ESCO retenus par offre / URI du gold |

Résultats dans `data/annotation/resultats_gold.csv`. Les erreurs sont listées dans `erreurs_gold.csv`, par type : **oubli** (erreur d'extraction), **mauvais concept** (erreur de rapprochement vers ESCO), **concept en trop**.

## Résultats sur les 25 offres communes

| Indicateur | Résultat |
| --- | --- |
| Compétences extraites par le LLM | 405 |
| Reliées à un concept ESCO, embeddings seuls (score ≥ 0,75) | 163 |
| Reliées à un concept ESCO, embeddings + LLM | 258 |
| Couples offre–concept distincts | 235 |
| Concepts ESCO distincts | 143 |
| Offres avec au moins une correspondance | 25 / 25 |

Comparaison des couples avec la baseline lexicale V2 (210 couples). Les deux méthodes sémantiques (embeddings seuls et embeddings + LLM) trouvent ensemble 288 couples distincts : les 235 d'embeddings + LLM, plus 53 couples proposés par les embeddings seuls mais rejetés par le LLM.

| Couples offre–concept | Nombre |
| --- | --- |
| trouvés par la méthode lexicale et au moins une méthode sémantique | 78 |
| seulement par la méthode lexicale | 132 |
| seulement par les méthodes sémantiques | 210 |
| **total à annoter** | **420** |

Méthode par méthode : embeddings + LLM partage 70 couples avec la méthode lexicale, embeddings seuls 61.

## Évaluation

Chaque membre dépose son fichier annoté (`.xlsx`, onglet `a_annoter` inchangé) dans `data/annotation/annotes/`, puis lance `evaluation.py`. Le script relie chaque jugement aux méthodes qui ont proposé le couple (`cle_methodes.csv`) et calcule :

| Indicateur | Calcul |
| --- | --- |
| précision | oui / (oui + non) : les « incertain » sont mis de côté |
| précision stricte | oui / couples jugés : les « incertain » comptent comme des erreurs |
| rappel relatif | oui de la méthode / oui de toutes les méthodes réunies |

Le rappel est **relatif** : une compétence qu'aucune méthode n'a proposée n'est pas connue. Deux combinaisons hybrides sont aussi évaluées : l'union (lexicale OU embeddings + LLM) et l'intersection (lexicale ET embeddings + LLM).

## Limites à connaître

- **Outils récents absents d'ESCO** (React, Snowflake, Databricks, Power BI…) : ils restent sans correspondance, ou sont rapprochés d'un concept trop général.
- **Erreurs de rapprochement** : ex. « Intégration et déploiement continu Jenkins » → *systèmes embarqués*.
- **Synonymes ESCO surprenants** : « développement logiciel » est un synonyme officiel d'*environnement de développement intégré*, et la règle du score ≥ 0,90 l'accepte.
- **Seuils (0,60 ; 0,75 ; 0,90) fixés à la main**, sur un premier test de 18 offres (échantillon de la baseline lexicale V1), distinct de l'échantillon d'évaluation.
- **Petit modèle (7 milliards de paramètres)** : il oublie parfois des outils quand une offre en cite beaucoup.
