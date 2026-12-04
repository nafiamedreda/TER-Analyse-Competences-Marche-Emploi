# Nettoyage des offres France Travail

## Objectif dans le TER

Transformer les offres d'emploi collectées depuis France Travail en une base propre et structurée, conforme au dictionnaire de données (`data/processed/dictionnaire_donnees.md`). Cette base servira à l'analyse des données (phase 3) et à l'extraction des compétences (phase 4).

Le script travaille sur le JSON produit par `collect_offres.py` (collecte du 31/10/2026) : **615 offres lues, 552 offres finales**.

## Fichiers

```text
data/
  raw/
    offres_france_travail_public_2026-10-31_13-43.json   # offres collectées, sans contacts (branche amina-france-travail)
    offres_fictives.csv                           # offres de test, avec cas pièges
    insee/                                        # tables géographiques (à télécharger, voir ci-dessous)
      v_commune_2026.csv
      v_departement_2026.csv
      v_region_2026.csv
  processed/
    dictionnaire_donnees.md                       # schéma de la base et règles de nettoyage
    mcd_mod.md                                    # MCD / MOD et script SQL de la base relationnelle
    offres_propres.csv                            # dataset final (552 offres), généré par le script
    offres_retirees.csv                           # offres retirées + motif, généré par le script
src/
  france_travail/
    nettoyage.py
    README.md
```

Tant que la branche `amina-france-travail` n'est pas intégrée, le JSON n'est pas présent sur cette branche. Pour le récupérer sans le modifier :

```bash
git fetch origin
git show "origin/amina-france-travail:data/raw/offres_france_travail_public_2026-10-31_13-43.json" > data/raw/offres_france_travail_public_2026-10-31_13-43.json
```

## Récupérer les tables INSEE

Le script déduit le département et la région de chaque offre grâce au **Code officiel géographique (COG) 2026** de l'INSEE. Ces fichiers ne sont pas dans le dépôt.

1. Ouvrir la [page de téléchargement du COG 2026](https://www.insee.fr/fr/information/8740222).
2. Télécharger les trois fichiers CSV : `v_commune_2026.csv`, `v_departement_2026.csv`, `v_region_2026.csv`.
3. Les placer dans `data/raw/insee/` en conservant exactement leurs noms.

## Lancer le script

Il faut Python avec **pandas**. Depuis la racine du dépôt :

```bash
python -m pip install pandas
python src/france_travail/nettoyage.py                                # vraies offres
python src/france_travail/nettoyage.py data/raw/offres_fictives.csv   # fichier de test
```

Les deux commandes écrivent dans les mêmes fichiers de sortie : relancer la première après un test.

## Ce que fait le script

Les règles détaillées et leur justification sont dans le dictionnaire de données. Dans l'ordre :

1. **Lecture** : conversion du JSON au format du dictionnaire (partie `offres_uniques`, plus `date_collecte` et `source` lues dans `metadata`). Seules les colonnes du dictionnaire sont gardées : les champs de contact ne sont pas repris.
2. **Typage** des dates (en UTC) et du booléen `alternance`.
3. **Offres incomplètes** : un champ obligatoire manquant → offre retirée. Fait avant le dédoublonnage pour ne jamais garder une version incomplète à la place d'une version complète.
4. **Périmètre contrat** : `type_contrat` devient « alternance » si `alternance` = vrai ; CDI et CDD sont gardés ; le reste est retiré (ex. intérim). Les **stages** sont retirés d'après le titre ou la description (« sujet du stage », « durée du stage »…), car l'API les classe en CDI ou CDD.
5. **Fenêtre d'un an** : seules les offres créées dans l'année précédant la date de référence sont gardées.
6. **Géographie** : département (code) et région (nom) déduits du code commune, sinon du libellé du lieu (ex. « 75 - Paris »). Les **offres à l'étranger** (lieu qui n'est ni une région française ni un code de département, ex. « Luxembourg ») sont retirées : le TER se limite à la France.
7. **Métiers hors périmètre** : code ROME hors du cœur du périmètre **et** titre sans terme Data/IA (ou titre « data center ») → offre retirée. Les offres d'**infirmier** (titre « IDE », « IDEC », « infirmier ») sont aussi retirées : France Travail en a classé 7 par erreur en M1889 (ingénieur IA).
8. **Code ROME incohérent** : les 33 offres au code ROME Data/IA mais au titre sans terme Data/IA ont été relues à la main. Les 14 dont le métier n'a pas de lien avec la donnée (ex. « Business Developer », « Consultant DevOps », « Développeur C#/Angular ») sont listées avec leur justification dans `exclusions_manuelles.csv` et retirées. Les 19 autres sont gardées : ce sont des métiers de la donnée au titre peu explicite (ex. « Expert Snowflake/DBT », « Chargé d'études statistiques »), ou des cas limites (ex. « Ingénieur C embarqué », code M1873). Une offre classée sous un autre code ROME mais dont le titre est Data/IA (ex. « Data Engineer Snowflake ») est gardée.
9. **Doublons exacts** : même `job_id` → on garde la version la plus récente (`date_actualisation`, ou `date_creation` si elle manque, puis `date_collecte`).
10. **Doublons probables** : même titre + entreprise + description → signalés dans `doublon_suspect`, non supprimés.
11. **Écriture** des offres propres, des offres retirées (avec leur motif) et affichage d'un rapport.

## Où sont appliqués les filtres du périmètre

| Filtre | Où | Détail |
| --- | --- | --- |
| Métiers Data/IA | **Collecte** (mots-clés de la requête API) puis **nettoyage** (étapes 7 et 8) | Liste `CODES_ROME_PERIMETRE` et termes Data/IA du titre (`MOTIF_DATA_IA`) dans `nettoyage.py`, et liste `exclusions_manuelles.csv`. |
| Contrats CDI / CDD / alternance | **Collecte** puis **nettoyage** (étape 4) | Stages retirés d'après le titre. |
| France uniquement | **Nettoyage** (étape 6) | Offres à l'étranger retirées. |
| Fenêtre d'un an | **Collecte** (`minCreationDate`, `maxCreationDate`) puis **nettoyage** (étape 5), sur `date_creation` | **Date de référence** = `date_collecte` la plus récente du fichier, ou une date fixe dans `DATE_REFERENCE`. Fenêtre = [référence − 1 an ; référence]. |

## Résultat sur les vraies offres

Date de référence : 2026-10-31, fenêtre du 2025-10-31 au 2026-10-31.

| Étape | Résultat |
| --- | --- |
| Offres lues | 615 |
| Stages retirés (dont 4 repérés seulement par la description) | 22 |
| Offres à l'étranger retirées (8 Luxembourg, 1 Belgique) | 9 |
| Métiers hors périmètre retirés (ex. « Développeur Web », « Lead HVAC Engineer - Data Centers », 7 offres d'infirmier codées M1889) | 18 |
| Codes ROME incohérents, relus à la main (ex. « Business Developer B2B » en M1811) | 14 |
| Autres offres retirées (champ manquant, contrat, fenêtre, doublon exact) | 0 |
| **Offres finales** | **552** (484 CDI, 37 CDD, 31 alternance) |
| Doublons probables signalés | 25 offres |

Parmi les 552 offres, 91 ont un code ROME hors du cœur du périmètre mais un titre Data/IA : elles sont gardées.

Colonnes facultatives les moins renseignées dans les 552 offres :

| Colonne | Offres renseignées |
| --- | --- |
| `formation` | 53 |
| `competences` | 104 |
| `salaire` | 228 |
| `entreprise` | 378 |
| `commune` | 503 |
| `departement`, `region` | 543 |

## Limites à connaître

- **Période réelle :** les offres vont du 07/05/2026 au 31/10/2026. L'API ne renvoie que les offres encore en ligne : la fenêtre d'un an ne garantit pas une année complète de données.
- **Tri des métiers par mots-clés :** la règle repose sur le titre. Une offre Data/IA au titre vague (ex. « Business Analyst ») peut être retirée, et une offre dont le titre cite « data » sans en être le cœur peut être gardée. Le code ROME donné par France Travail peut lui-même être faux (offres d'infirmier en M1889, offres commerciales en M1811) : les cas repérés sont retirés, mais la relecture à la main n'a porté que sur les offres au titre sans terme Data/IA.
- **Compétences :** le champ structuré est rempli pour seulement 104 offres. La phase 4 devra s'appuyer sur `description`.
- **`experience` :** la valeur vient de l'API et peut contredire le titre (ex. « Consultant Senior » en « débutant »). Elle n'est pas corrigée.
- **9 offres sans département ni région :** 8 n'indiquent qu'une région (« Île-de-France », « Auvergne-Rhône-Alpes ») et 1 est à Nouméa, absente des tables INSEE utilisées.

## Vérification sur le fichier fictif

Le fichier `data/raw/offres_fictives.csv` contient un cas par règle. Résultat attendu : **23 offres lues, 11 offres finales**.

| Motif de retrait | Offres |
| --- | --- |
| Champ obligatoire manquant | FT011 (titre), FT014 (date_collecte) |
| Contrat hors périmètre | FT005 (intérim) |
| Stage hors périmètre | FT016 (titre), FT023 (« Sujet du stage » dans la description) |
| Hors fenêtre d'un an | FT013 |
| Offre à l'étranger | FT019 (Luxembourg) |
| Métier hors périmètre | FT020 (« Data Centers »), FT021 (« Développeur Web »), FT022 (« IDEC », code M1889) |
| Doublon exact | FT002, FT012 (ancienne version sans date d'actualisation) |

Doublons probables signalés : FT009, FT010. Cas de géographie : Corse (`2A004` → 2A), outre-mer (`97411` → 974), département lu dans le libellé (FT004 → 92), région seule, gardée (FT015 → vide). Métier gardé malgré un code ROME hors liste, grâce au titre : FT003 (« Data Analyst », M1403).
