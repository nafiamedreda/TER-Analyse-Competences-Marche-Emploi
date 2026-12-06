# Partie France Travail — Amina Boudaouine

État vérifié le 6 décembre 2026 sur `amina-france-travail`. Ce document décrit la contribution d’Amina ; le nettoyage approfondi appartient à Ania et la baseline lexicale ESCO à Rayid. Aucun résultat de ces méthodes n’est attribué à Amina.

## 1. Objectif

Constituer un corpus d’offres Data/IA France Travail, le transmettre au nettoyage du groupe, préparer les textes sans les dénaturer, décrire le corpus et fournir un échantillon commun pour l’évaluation de l’extraction de compétences.

## 2. Accès à l’API

La collecte utilise l’API Offres d’emploi v2 et son endpoint de recherche. L’application développeur et ses autorisations doivent être disponibles avant une nouvelle collecte. L’historique atteste la préparation des variables d’environnement le 25 octobre puis une collecte le 31 octobre 2026 ; il ne permet pas de reconstituer les échanges administratifs ayant débloqué l’accès.

## 3. Authentification OAuth2

`collect_offres.py` obtient un jeton par le flux Client Credentials avec les scopes `api_offresdemploiv2 o2dsoffre`. Les identifiants sont lus dans l’environnement, éventuellement depuis un `.env` local à la racine. Aucune valeur d’identifiant ou de secret ne doit être publiée. Les requêtes utilisent un délai maximal de 30 secondes.

## 4. Collecte et déduplication

Les recherches portent sur Data Analyst, Data Scientist, Data Engineer, Machine Learning Engineer et Développeur IA, avec CDI, CDD et alternance. Le script parcourt des pages de 150 résultats. Il s’arrête lorsque la page est incomplète, qu’une réponse HTTP ne relève pas des statuts 200/206 ou que la borne de pagination prévue est dépassée. Il ne comporte pas de reprise automatique des erreurs réseau.

La collecte enregistrée utilise une date minimale au 31 octobre 2025 à 12:43:01 UTC, soit une fenêtre de 365 jours avant le lancement. Il s’agit des offres accessibles et actives lors de la recherche, pas d’un historique exhaustif des offres publiées pendant un an. La déduplication utilise l’identifiant France Travail ; en cas de répétition, la dernière occurrence rencontrée est conservée, sans comparaison de la date d’actualisation.

## 5. Résultat collecté

Le JSON de la collecte du 31 octobre 2026 recense **664 occurrences et 615 offres uniques**. Le fichier public de référence est `data/raw/offres_france_travail_public_2026-10-31_13-43.json`. Ces effectifs décrivent la collecte historique et ne doivent pas être confondus avec les 552 offres finales.

## 6. Publication JSON

`nettoyer_json_public.py` retire récursivement les clés `contact` et `agence`. Cette opération prépare la publication ; elle ne réalise ni le nettoyage métier ni une anonymisation exhaustive du texte libre. L’ancien JSON figure encore dans l’historique Git : une éventuelle action sur cet historique relève d’une décision collective et n’est pas effectuée ici.

## 7. Contrôle qualité initial

`verifier_collecte.py` mesure la présence des champs attendus dans les 615 offres uniques. `formations` est renseigné dans 60 offres (9,8 %) et `competences` dans 114 (18,5 %). La présence d’un objet parent tel que `entreprise` ne garantit pas que tous ses sous-champs soient remplis. Ces lacunes justifient l’exploitation des descriptions, sans considérer les compétences structurées de l’API comme une vérité exhaustive.

## 8. Réception du nettoyage réalisé par Ania

La copie finale `data/processed/offres_propres.csv` provient de `feature/nettoyage-offres`, commit `82137f1a3eb25aea08f13b6bdc2a71260d01aad6`. Le nettoyage approfondi, les exclusions manuelles et leurs règles sont le travail d’Ania.

| Étape | Effectif | Retraits par rapport à l’étape précédente |
| --- | ---: | --- |
| Collecte dédoublonnée | 615 | — |
| Première exclusion des stages | 597 | 18 stages |
| Version intermédiaire | 577 | 9 offres à l’étranger et 11 hors périmètre |
| Corpus final | 552 | 7 offres d’infirmiers mal classées, 14 hors Data/IA et 4 stages repérés dans les descriptions |

Les 63 retraits cumulés sont tracés par Ania dans `offres_retirees.csv` et `exclusions_manuelles.csv` sur sa branche. Les 552 identifiants sont uniques et tous les titres et descriptions sont renseignés. Les 25 drapeaux `doublon_suspect` sont conservés ; la copie du corpus ne réinterprète pas les décisions d’Ania.

## 9. Préparation des textes

`preparer_offres_extraction.py` conserve les 21 colonnes originales, sans changer leur contenu, puis ajoute `texte_complet` (titre, espace, description) et `texte_normalise` (minuscules, espaces blancs regroupés, espaces périphériques retirés). Les 552 offres sont conservées et les textes préparés sont non vides. La ponctuation de C++, C#, .NET et scikit-learn reste intacte ; la casse est modifiée par la normalisation. Il n’y a ni stemming, ni lemmatisation, ni extraction automatique de compétences dans cette étape. L’échantillon historique de 25 offres est contrôlé, jamais réécrit.

## 10. Analyse exploratoire

`notebooks/analyse_france_travail_final.ipynb` décrit les 552 offres finales : 484 CDI, 37 CDD et 31 alternances ; 42 codes ROME distincts et 15 régions renseignées. Les créations s’étendent du 7 mai au 31 octobre 2026, avec 447 offres créées en octobre. Cela reflète le stock accessible au moment de la collecte, pas l’évolution générale du marché.

Les descriptions ont une longueur médiane de 3 244,5 caractères, avec un maximum de 5 000. Le nom d’entreprise manque dans 174 lignes, le département dans 9 et la région dans 9. Les analyses de valeurs manquantes, de géographie, de métiers et de longueur des textes servent à caractériser les biais du corpus ; elles ne mesurent pas la performance d’une méthode d’extraction.

## 11. Échantillon d’évaluation

Les 25 offres communes de `echantillon_offres_extraction.csv` sont conservées exactement. `preparer_echantillon_100.py` étend cette base de 75 offres avec `RANDOM_STATE = 42`. L’équilibrage progressif tient compte des catégories ROME, intitulé ROME, contrat, région, mois et titre ; les égalités sont départagées par une permutation fixe. Ce n’est ni un tirage proportionnel ni un échantillon représentatif du marché national. Les petites catégories ne sont pas dupliquées pour atteindre un quota.

Six lignes à texte redondant ont été remplacées, sans refaire les autres sélections : `6900265 → 7378609`, `215PDJS → 8209309`, `7734970 → 8107585`, `7734872 → 8312488`, `7734873 → 8017522`, `8158457 → 7883886`. Les annonces de référence et les 25 offres historiques sont conservées.

Les nouvelles candidates excluent les drapeaux suspects et les textes déjà présents. Le mode correction d’un fichier existant ne remplace que les six identifiants autorisés. Le résultat contient **100 offres et 100 identifiants uniques**, sans duplication exacte de description ni de texte normalisé : 73 CDI, 14 CDD et 13 alternances ; 42 codes ROME et 14 régions renseignées. Trois annonces de référence restent marquées suspectes, sans répétition textuelle au sein de l’échantillon.

## 12. Gold standard d’Amina

Le fichier final est `data/annotation/gold_standard_amina_regles_harmonisees.xlsx`. La partie Amina comprend 25 offres et 562 compétences annotées : 332 correspondances ESCO et 230 compétences sans concept. Les correspondances se répartissent en 43 fortes, 261 moyennes et 28 faibles ; 304 restent si l’on exclut les faibles. Les compétences sans concept n’ont pas de confiance ESCO renseignée, puisque cette confiance qualifierait une correspondance inexistante.

Les propositions initiales ont pu être préparées avec assistance IA. L’ensemble des annotations de cette partie a ensuite été relu, vérifié et validé manuellement par Amina Boudaouine. Cette confirmation a été reçue le 6 décembre 2026 ; la date effective de la relecture n’a pas été précisée.

La validation humaine ne transforme pas les 28 rapprochements discutables en correspondances fortes. Les raisons d’absence de concept restent distinguées : 148 absences de concept spécifique dans le référentiel fourni et 82 cas sans concept assez pertinent ou distinct. Les preuves textuelles, compétences, URI et niveaux de confiance sont conservés. Les cas de périmètre `7557422` (C embarqué) et `8079253` (coordination logistique malgré le titre Data Analyst) restent explicitement documentés. Les autres annotateurs et le fichier collectif original ne sont pas modifiés.

## 13. Limites et intégration

L’API et les requêtes ne sont pas exhaustives ; le stock actif, les mots-clés, les contrats et la date de collecte influencent la sélection. Les codes ROME peuvent être incohérents avec le texte. Les champs structurés sont incomplets et les descriptions parfois standardisées. Les drapeaux suspects du corpus ne constituent pas une déduplication textuelle intégrale ; seule l’unicité textuelle de l’échantillon d’évaluation est garantie ici.

Rayid doit intégrer les entrées préparées à sa baseline lexicale et produire les résultats d’évaluation, notamment avec et sans confiance faible. Ania doit organiser l’assemblage du gold collectif et l’intégration de sa branche de nettoyage. Les conventions communes d’évaluation et la destination finale des fichiers d’annotation doivent être confirmées en groupe. Aucun matching, score de performance, merge, suppression d’historique, commit ou push n’est réalisé pendant cette finalisation.
