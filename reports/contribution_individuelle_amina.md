# Contribution individuelle — Amina Boudaouine

**Périmètre :** collecte France Travail, contrôle des données reçues, préparation légère des textes, analyse exploratoire, échantillonnage et annotation de 25 offres. Les dates correspondent aux traces Git de 2026 ; le nettoyage approfondi appartient à Ania et la baseline lexicale à Rayid.

| Date | Objectif, action et résultat |
| --- | --- |
| 25/10 | Préparer l’accès : lecture des variables d’environnement et contrôle local de leur présence. Cette trace ne prouve pas une requête API réussie ce jour-là. |
| 31/10 | Collecter les offres de cinq métiers Data/IA : API v2, pagination et filtres de contrats/date ; 664 occurrences ramenées à 615 identifiants uniques. |
| 03/11 | Préparer le partage : suppression récursive des champs contact/agence et contrôle du JSON public ; 615 offres conservées. |
| 12/11 | Documenter la collecte et son contrôle dans un notebook ; explicitation du périmètre et des limites des champs API. |
| 28/11 | Récupérer le dataset nettoyé par Ania : copie de 577 offres et script de vérification, sans reprise de ses règles de nettoyage. |
| 28/11 | Préparer les textes et l’EDA : colonnes texte_complet/texte_normalise ajoutées sans altérer la description ; constitution des 25 offres communes. |
| 30/11 | Intégrer la nouvelle copie d’Ania à 552 offres ; régénération des textes et mise à jour du notebook, en conservant l’échantillon de 25. |
| 01/12 | Construire le support du gold : extension diversifiée et reproductible (graine 42) à 100 offres, dont les 25 historiques. |
| 01/12 | Corriger les répétitions : six lignes remplacées et nouvelles candidates suspectes exclues ; 100 identifiants sans duplication exacte de texte. |
| 02/12 | Préparer et harmoniser l’annotation des 25 offres attribuées à Amina : 562 compétences, 332 correspondances ESCO, dont 28 faibles documentées, et 230 sans concept. |
| Ensuite | Relire et valider humainement l’ensemble des annotations. Confirmation reçue le 06/12 ; date effective de relecture non précisée. Les propositions initiales ont pu bénéficier d’une assistance IA, puis ont été vérifiées et validées manuellement par Amina Boudaouine. |

**Livrables finaux :** corpus préparé de 552 offres, notebook exploratoire, échantillon commun de 100 offres et classeur d’annotation Amina. Les 304 correspondances fortes/moyennes et les 28 faibles permettent une future évaluation avec et sans les rapprochements discutables. Aucun résultat de performance n’est revendiqué ici.
