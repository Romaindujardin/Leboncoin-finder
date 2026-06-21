# Leboncoin-finder

Outil Python pour lancer plusieurs recherches LeBonCoin (mots-clés × villes) et récupérer les annonces au format **JSON**, avec mode surveillance continue.

S’appuie sur la bibliothèque non officielle [`lbc`](https://github.com/etienne-hd/lbc) (API LeBonCoin, sans navigateur).

## Prérequis

- Python **3.10+**

## Installation

```bash
git clone https://github.com/Romaindujardin/Leboncoin-finder.git
cd Leboncoin-finder
python3 -m venv .venv
source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

## Configuration

Éditez `config.yaml` :

- **`locations`** : villes avec latitude / longitude (rayon autour du centre)
- **`searches`** : liste de recherches (`name`, `text`, `locations`)
- **`defaults`** : paramètres globaux (rayon, tri, pagination, filtres…)

Exemple :

```yaml
defaults:
  radius_km: 30
  livraison: true          # annonces avec livraison possible
  watch_interval_seconds: 300

locations:
  bordeaux:
    city: Bordeaux
    lat: 44.837789
    lng: -0.57918
  lille:
    city: Lille
    lat: 50.62925
    lng: 3.057256

searches:
  - name: shimano-105-r7100
    text: Shimano 105 R7100
    locations: [bordeaux, lille]
```

### Filtres utiles

| Champ | Exemple | Description |
|--------|---------|-------------|
| `price` | `[500, 2500]` | Tranche de prix (API) |
| `livraison` / `shippable` | `true` | Livraison possible uniquement |
| `category` | `LOISIRS_VELOS` | Catégorie API (optionnel) |
| `category_name` | `Vélos` | Vérification locale après récupération |
| `ban_words` | `["enfant"]` | Exclut si mot dans titre ou description |
| `gold_words` | `["50/34"]` | Met en avant (`is_gold: true`, tri en tête) |
| `search_in_title_only` | `true` | Recherche dans le titre seulement |
| `max_pages` | `10` | Pagination (35 annonces/page par défaut) |

Sans `category`, la recherche couvre **toutes les catégories** LeBonCoin.

## Lancement

### Mode classique (un seul run)

```bash
python search.py
```

Met à jour les fichiers stables dans `output/` :

| Fichier | Contenu |
|---------|---------|
| `{recherche}_{ville}.json` | Résultats par recherche et ville |
| `recap.json` | Annonces uniques dédoublonnées |
| `recap_simple.json` | Version minimaliste (url, titre, description, prix, status) |

Au redémarrage, la comparaison repart des fichiers existants pour détecter les **nouvelles annonces** (affichées dans le terminal avec la description complète).

### Mode continu (surveillance)

```bash
python search.py --watch
python search.py --watch --interval 120   # cycle toutes les 2 minutes
```

À chaque cycle :

- `Boucle N — rien` si aucune nouveauté
- `Boucle N — X nouvelle(s) annonce(s)` + détail des annonces si nouveauté
- Mise à jour des JSON **uniquement** s'il y a du nouveau (ou à la première exécution pour établir la baseline)

Ctrl+C pour arrêter.

### Options CLI

```bash
python search.py -c config.yaml -o output/
```

## Structure du projet

```
├── search.py              # Point d'entrée CLI
├── config.yaml            # Configuration des recherches
├── requirements.txt
└── src/
    ├── runner.py          # Exécution des recherches
    ├── watch.py           # Boucle mode continu
    ├── config_loader.py   # Lecture YAML → paramètres API
    ├── filters.py         # ban_words, gold_words, catégorie
    ├── history.py         # Détection des nouvelles annonces
    ├── dedup.py           # Dédoublonnage récap (titre + description)
    ├── serializer.py      # Export JSON
    └── paths.py           # Chemins des fichiers de sortie
```

## Structure JSON

**Fichier individuel** : `meta` + liste `ads` (id, url, subject, body, price, is_gold, …).

**Récap** (`recap.json`) : annonces uniques avec `found_in` (recherches/villes où l'annonce est apparue).

**Récap simple** (`recap_simple.json`) : tableau minimal pour lecture rapide.

## Limitations

- Client **non officiel** : LeBonCoin peut bloquer les requêtes (403). Augmentez `delay_seconds` ou utilisez un proxy (voir doc `lbc`).
- Usage personnel recommandé ; respectez les conditions d'utilisation du site.

## Projets similaires

| Projet | Rôle |
|--------|------|
| [etienne-hd/lbc](https://github.com/etienne-hd/lbc) | Client Python (utilisé ici) |
| [etienne-hd/lbc-finder](https://github.com/etienne-hd/lbc-finder) | Surveillance + notifications |

## Licence

MIT — voir la licence du package `lbc` pour l'usage de l'API.
