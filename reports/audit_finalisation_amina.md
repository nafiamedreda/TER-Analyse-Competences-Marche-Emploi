# Audit de finalisation — Amina — 6 décembre 2026

## Branche et portée

Après `git fetch origin`, `amina-france-travail` est alignée sur sa branche distante : zéro commit d’avance et zéro de retard, HEAD `026d78bc2849b62b39068c4dc8eb18ea366ad746`. Les modifications décrites ci-dessous restent locales, non indexées et non commitées. Aucun merge ni push n’a été réalisé. Les fichiers d’Ania, Rayid et Reda ne sont pas modifiés.

## Contrôles de données

| Contrôle | Résultat |
| --- | --- |
| Fichiers principaux demandés | Tous présents |
| Corpus nettoyé | 552 lignes, 21 colonnes, 552 ID uniques, aucun titre/description vide |
| Corpus préparé | 552 lignes, 23 colonnes, 552 ID uniques ; 21 colonnes sources conservées à l’identique, textes complets/normalisés non vides et conformes |
| Échantillon final | 100 lignes, 100 ID uniques, zéro répétition exacte de description ou texte normalisé |
| Appartenance au corpus | Les 100 offres sont présentes dans les 552 ; les six identifiants remplacés sont absents |
| Échantillon historique | Les 25 offres et toutes leurs valeurs historiques sont conservées ; fichier inchangé |
| Drapeaux suspects | 25 dans le corpus ; 3 annonces de référence dans l’échantillon, sans répétition textuelle |
| Régénération des textes | Exécutée avec sortie temporaire ; résultat identique au CSV de référence |
| Échantillonnage | Correction du fichier existant sans changement ; création indépendante testée deux fois et reproductible |
| Publication JSON | Suppression récursive contact/agence testée sur un petit JSON temporaire ; aucune réécriture de la collecte publiée |
| Notebook final | 13 cellules de code exécutées dans l’ordre sans exception, backend graphique non interactif ; notebook enregistré et données inchangés |

Les quatre CSV de référence et le notebook ont conservé leurs empreintes SHA-256 pendant les contrôles. La collecte réseau n’a pas été relancée : elle modifierait le stock observé. Les appels API et OAuth ne sont donc pas revalidés en direct.

## Annotation et validation humaine

25 offres Amina, 562 compétences renseignées, preuves textuelles présentes dans les descriptions correspondantes. 332 correspondances ESCO : **43 fortes, 261 moyennes, 28 faibles** ; 230 sans concept. Les cellules de confiance laissées vides correspondent à une absence de concept, pas à une correspondance non qualifiée. Aucun doublon accidentel de même compétence/preuve/concept ni doublon d’URI dans une même offre n’a été trouvé.

Les décisions scientifiques, les formules d’URI, les preuves, les libellés et les niveaux de confiance sont inchangés. Seuls 259 commentaires Amina relatifs au statut de relecture et cinq cellules de suivi ont été actualisés. La comparaison de toutes les cellules des cinq onglets confirme l’absence de changement de valeur ou de formule ailleurs, notamment chez les autres annotateurs.

La mention de validation humaine reprend la confirmation d’Amina, en conservant l’historique d’assistance IA. Les 28 rapprochements faibles restent discutables : l’évaluation pourra utiliser 332 correspondances avec eux et 304 sans eux. Les cas `7557422` (C embarqué) et `8079253` (coordination logistique) restent documentés comme questions de périmètre ; la mention de périmètre à confirmer ne signifie pas que l’annotation finale n’a pas été relue.

## Liste concrète proposée pour le prochain commit

**Fichiers existants modifiés (8)** :

- `data/annotation/gold_standard_amina_regles_harmonisees.xlsx` : statut de validation humaine actualisé, sans changement scientifique.
- `src/france_travail/collect_offres.py` : attribution des fonctions, chargement du `.env` et sortie ancrés à la racine du dépôt.
- `src/france_travail/nettoyer_json_public.py` : attribution, chemins ancrés au dépôt et protection `main` pour éviter une écriture à l’import.
- `src/france_travail/verifier_collecte.py` : attribution, chemin ancré au dépôt, protection `main` et absence de division par zéro sur un corpus vide.
- `src/france_travail/verifier_offres_propres.py` : attribution et attente finale corrigée de 577 à 552 ; provenance et historique actualisés.
- `src/france_travail/preparer_offres_extraction.py` : attribution du script et de ses fonctions uniquement.
- `src/france_travail/preparer_echantillon_100.py` : attribution du script et de ses fonctions uniquement.
- `src/france_travail/test_api.py` : attribution, précision du rôle et chargement du `.env` ancré au dépôt.

**Nouveaux documents proposés (4)** :

- `reports/amina_partie_france_travail.md` : description factuelle de la chaîne et de ses limites.
- `reports/contribution_individuelle_amina.md` : chronologie individuelle compacte.
- `src/france_travail/README_collecte_amina.md` : notice séparée pour préserver le README présent sur la branche d’Ania.
- `reports/audit_finalisation_amina.md` : présent bilan et liste d’approbation.

Les quatre anciens fichiers d’annotation non suivis, déjà présents avant cette tâche, ne sont pas proposés pour ce commit.

## Fichiers historiques ou potentiellement obsolètes — aucune suppression

| Fichier | Constat | Recommandation |
| --- | --- | --- |
| `src/france_travail/collecte_france_travail.ipynb` | Notebook de la collecte initiale à 615, distinct de l’EDA finale | Garder comme historique, utiliser le notebook final pour l’analyse actuelle |
| `reports/weekly/collecte_france_travail.md` | Les 615 offres décrivent la collecte historique | Garder ; ne pas remplacer un résultat historique par 552 |
| `data/processed/echantillon_offres_extraction.csv` | Ancien échantillon de 25, toujours base commune requise | Garder impérativement |
| `data/annotation/gold_standard_amina.xlsx` | Extraction initiale non suivie | Garder localement ou déplacer dans une archive après accord |
| `data/annotation/gold_standard_amina_rempli.xlsx` | Version intermédiaire non suivie | Archiver après accord, ne pas intégrer comme finale |
| `data/annotation/gold_standard_amina_esco_enrichi.xlsx` | Version intermédiaire non suivie, statut antérieur à la finalisation | Archiver après accord, retenir le classeur harmonisé final |
| `data/annotation/offres_amina_a_annoter.csv` | Support local des 25 descriptions, non suivi | Garder s’il sert à la relecture ; pas d’ajout automatique |
| `src/france_travail/test_api.py` | Contrôle d’environnement, pas requête API | Garder avec son rôle explicite |

Aucun CSV de 577 offres n’est utilisé par la chaîne finale. Les mentions 577 conservées dans le notebook et la documentation expliquent l’évolution historique. L’attente obsolète du vérificateur a été corrigée. Les copies intermédiaires ne sont pas supprimées automatiquement.

## Sécurité et reproductibilité

Aucun `.env` n’est suivi par Git. Les scripts lisent les identifiants dans l’environnement ; aucune valeur littérale d’identifiant/secret ni chemin absolu Windows/Mac n’y a été trouvé. Les sorties et entrées d’Amina sont désormais ancrées à la racine du dépôt par `__file__`. La syntaxe des sept scripts est valide. L’historique de leurs modifications n’a pas révélé un autre auteur nécessitant une attribution distincte.

Les contrôles et préparations hors API ont été exécutés. `requests` est disponible dans le Python utilisé pour l’audit ; `python-dotenv` n’y est pas installé. Il reste donc à disposer de cette dépendance et des autorisations API pour une future collecte. Le notebook a été exécuté cellule par cellule, sans session Jupyter ; les avertissements d’affichage du backend non interactif ne sont pas des erreurs de calcul. Aucune valeur de secret n’a été affichée pendant l’audit.

La suppression des clés contact/agence n’anonymise pas les textes libres et n’efface pas l’ancien JSON de l’historique Git. Une revue de confidentialité du dépôt et toute éventuelle réécriture d’historique doivent être traitées collectivement, sans action automatique ici.

## Points ouverts et intégration

- **Amina** : approuver la liste exacte des 12 fichiers proposés avant tout commit. Les deux questions de périmètre sont signalées sans nouvelle exclusion.
- **Rayid** : brancher la baseline sur le corpus préparé et appliquer l’évaluation commune, avec et sans les rapprochements faibles. Aucun score n’est fabriqué dans cette partie.
- **Ania** : assembler le gold collectif, confirmer sa destination finale et intégrer le nettoyage avec ses traces d’exclusion. Son fichier source et ses scripts restent intacts.
- **Groupe** : harmoniser les conventions d’évaluation et vérifier la confidentialité des données historiques avant diffusion.

La partie France Travail est **prête techniquement pour l’intégration de ses livrables** après approbation de cette liste. Cela ne vaut pas validation des performances des autres méthodes ni assemblage déjà réalisé du gold collectif.
