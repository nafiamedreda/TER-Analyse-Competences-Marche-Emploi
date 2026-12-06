# Chaîne France Travail — contribution d’Amina

Cette notice complète la documentation du groupe. Le `README.md` du même dossier existe sur la branche de nettoyage d’Ania ; il n’est pas remplacé ici. Les chemins ci-dessous sont relatifs à la racine du dépôt. Les scripts d’Amina utilisent la bibliothèque standard, sauf la collecte (`requests`, `python-dotenv`) ; le notebook d’analyse utilise aussi `matplotlib`.

| Ordre | Étape | Entrée | Sortie / rôle | Responsable |
| --- | --- | --- | --- | --- |
| 1 | `collect_offres.py` | Accès API autorisé et variables d’environnement locales | JSON brut horodaté dans `data/raw/` ; collecte des cinq métiers, pagination et déduplication par ID | Amina Boudaouine |
| 2 | `nettoyer_json_public.py` | JSON brut du 31/10 à 13:43 | JSON public correspondant sans clés contact/agence ; publication, pas nettoyage métier | Amina Boudaouine |
| 3 | `verifier_collecte.py` | JSON public de 615 offres | Effectifs et complétude affichés ; aucun fichier modifié | Amina Boudaouine |
| 4 | `nettoyage.py` sur la branche d’Ania | Collecte publique et exclusions documentées | `data/processed/offres_propres.csv` (552) et traces des retraits ; nettoyage approfondi | Ania |
| 5 | `verifier_offres_propres.py` | Copie locale du CSV nettoyé | Vérification du schéma, des identifiants, des champs essentiels et des drapeaux ; sans modification | Amina Boudaouine |
| 6 | `preparer_offres_extraction.py` | CSV nettoyé et échantillon historique de 25 | `data/processed/offres_pour_extraction.csv` (552), 21 colonnes d’origine + deux textes ; échantillon historique seulement lu | Amina Boudaouine |
| 7 | `preparer_echantillon_100.py` | Corpus préparé, 25 offres historiques, éventuellement échantillon de 100 existant | `data/processed/echantillon_100_offres.csv` ; création équilibrée ou correction ciblée des six doublons autorisés | Amina Boudaouine |
| 8 | `notebooks/analyse_france_travail_final.ipynb` | Corpus final de 552 offres | Statistiques, graphiques et interprétations descriptives ; aucun matching ESCO | Amina Boudaouine |

Les identifiants OAuth restent dans l’environnement ou un `.env` local non suivi. `test_api.py` vérifie uniquement leur chargement : ce n’est pas un test de recherche d’offres. Une nouvelle exécution de la collecte interroge un stock actif différent ; elle ne reproduira donc pas nécessairement les 615 offres historiques. Le script de publication vise une entrée brute historique qui peut ne pas être présente dans la copie locale ; ne pas recréer le corpus de référence par un nouvel appel API.

Les scripts de préparation n’effectuent ni nettoyage approfondi, ni matching ESCO. La ponctuation technique et la description originale sont préservées. Les candidates ajoutées à l’échantillon ne doivent pas être suspectes ou partager exactement une description/un texte normalisé déjà sélectionné. Les trois drapeaux suspects encore présents concernent des annonces de référence uniques dans l’échantillon.

Pour les chiffres, la provenance, la validation humaine et les limites, voir `reports/amina_partie_france_travail.md`. L’annotation finale est dans `data/annotation/gold_standard_amina_regles_harmonisees.xlsx` ; son intégration collective relève de l’organisation du groupe. La baseline lexicale est la contribution de Rayid, et le nettoyage ainsi que les méthodes embeddings/LLM restent attribués à Ania.
