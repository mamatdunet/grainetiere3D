# 2. Données et formats

## Les scans d'origine

| Caractéristique | Valeur |
| --- | --- |
| Emplacement | Drive privé, dossier « Sauvegarde Scans 3D Lasers AGP » |
| Organisation | 3 sous-dossiers : `Grainetiere E57 part1` (248 fichiers), `Grainetiere E57 part2` (195), `Grainetiere_E57_partie3` (200) |
| Volume | 643 fichiers E57, 389 Gio, 19,22 milliards de points |
| Scanners | Faro Focus S 70 (343 stations), Focus S 150 (300) |
| Logiciel d'export | version 7.5.1.3199 |
| Champs | `cartesianX/Y/Z`, `intensity`, `rowIndex`, `columnIndex`, `cartesianInvalidState` |
| Couleur | Aucune, vérifié sur les 643 fichiers |
| Dates d'acquisition | Absentes des fichiers |
| Recalage | Déjà fait : chaque scan porte sa pose (rotation et translation) |
| Système de coordonnées | EPSG:3947 (CC47), **présumé** d'après les valeurs, sans mention explicite |

La zone d'un scan se déduit de son nom : `Ag_ext_nord_1018.e57` donne `ext_nord` (fonction `zone_of`).

## Le repère du projet

Toutes les données publiées sont exprimées en mètres dans un repère local :

- **origine :** partie entière de la médiane des positions de scan, soit `[1390436, 6189165, 98]` en coordonnées CC47 présumées ;
- **axes :** x vers l'est, y vers le nord, z vers le haut ;
- **cube racine :** 512 m de côté, centré sur l'origine, de −256 à +256 sur chaque axe.

Cette origine n'est stockée dans aucun fichier publié : elle se recalcule à partir de `data/inventory/inventory.jsonl`.

## Le modèle en couleurs

Dans `app/src/color/`, livré avec le site. Il vient du projet « Visite libre de l'abbaye », reconstruit d'après le même relevé, dans le même repère.

| Fichier | Taille | Contenu |
|---|---|---|
| `scene.json` | 8 Ko | Index des morceaux, soleil et réglages |
| `murs.jpg`, `pierre.jpg` | 1,1 Mo | Vraies pierres des façades, et échantillon répété sur les autres murs |
| `scene.bin` | 37,4 Mo | Surfaces, puis feuilles isolées : d’abord celles du sol, ensuite celles qui poussent sur les murs. Compressées par meshoptimizer |
| `arbres.bin`, `arbres.json` | 2,1 Mo | Sept modèles d’arbres et d’arbustes, un de haut et un de demi-largeur : le bois, puis les rameaux dans le désordre |
| `arbres-places.json` | 40 Ko | Où ils se dressent : x, y, z aujourd’hui, puis dans l’abbaye reconstruite (z à −90 : absent), demi-largeur, hauteur, orientation. `grimpe` : le nombre de feuilles sur les murs |
| `feuilles.webp`, `ecorce.jpg` | 0,2 Mo | Images des rameaux et de l’écorce |
| `ground.bin` | 2,3 Mo | Hauteur et nature du sol |
| `eglise.bin`, `eglise.json` | 9,7 Mo | L'église et sa chambre des cloches, trois galeries du cloître, le grand réfectoire, l'aile ouest et ses pièces, l’aménagement ancien de deux salles (`rooms`) reconstitués : surfaces rangées par bâtiment (`parts` : début, longueur, longueur sans les vitraux), puis la hauteur du sol et le masque des ruines qu'ils recouvrent |
| `abbaye.bin`, `abbaye.json` | 6,2 Mo | L'abbaye reconstruite quand tout est debout : aile ouest, tour de l'abbé, galeries, aile est et toits, bâtis par `pipeline/whole/`. Même format qu'`eglise.bin`, plus une tuile par ligne (place, pente, teinte), le plan au sol (`foot`), les pièces et leur exposition (`rooms`), et les morceaux d'`eglise.bin` qu'elle remplace (`gone`) |
| `projet.bin`, `projet.json` | 2,6 Mo | Le Projet 2030, bâti par `pipeline/projet/` : surfaces rangées par version (`parts` : début, longueur, longueur sans les vitres), puis, tous les 50 cm, la part de lumière que garde l'abbaye d'aujourd'hui sous les nouveaux toits (`shade`, une grille par version). `expo` : l'exposition de chaque pièce |
| `peaux.webp` | 0,1 Mo | Peau de 12 visages inventés et des mains, tirée de MakeHuman (CC0). Écrite en part de la teinte moyenne, pour prendre n'importe quel teint |
| `gens.bin`, `gens.json` | 3,1 Mo | Les habitants inventés de l'abbaye reconstituée : corps, têtes et cheveux en deux finesses, puis la place, le chemin, la lumière et les couleurs de chacun. `mouth` : place des lèvres de chaque tête |
| `marche.bin`, `marche.json` | 540 Ko, quatre niveaux de sol | Où un moine peut marcher dans l’abbaye reconstituée : hauteur du sol tous les 10 cm, 0 où l’on ne passe pas ; puis, dans une deuxième carte, ce qu’il a sous les pieds et combien le lieu résonne (1 + matière + 8 × résonance) ; et d’où l’on voit chacun. Chargés seulement avec ce mode |
| `../steps/pas.mp3` | 290 Ko | Bruits de pas : six par matière, puis la coule. Chargé avec ce mode |
| `eglise-enduit.jpg`, `eglise-granit.jpg` | 0,2 et 0,3 Mo | Ses matières |
| `salles.json` | 3 Ko | Index des salles : position, échelle, tailles des morceaux. Pour une salle ouverte, `creux` (les boîtes ou cylindres où le grand modèle s'efface) et `expo` (l'exposition à laquelle elle s'affiche telle quelle). Pour un mobilier, `avec` (la salle qu'il meuble). `aujourdhui` : absent de l’abbaye reconstruite ; `creuxAncien` : ce qui s’y efface alors ; `nu` : boîtes u, v, z du mur et couleur de la pierre qui y recouvre icônes et tableaux |
| `boutique.bin`, `saint-benoit.bin` | 0,8 et 0,9 Mo | Surfaces de chaque salle ; pour la seconde, une carte d'obstacles suit, que le site n'utilise pas |
| `entree-boutique.*` | 1,1 Mo | Le mur d'entrée de la boutique, son escalier et ses meubles, mesurés au laser et habillés avec une vue à 360° de 2019. Chargé après la salle (`avec`) |
| `boutique.jpg`, `saint-benoit.jpg` | 3,7 et 2,3 Mo | Photos de chaque salle, réunies en une planche de 4096 × 4096 |
| `boutique-2048.jpg`, `saint-benoit-2048.jpg` | 1,0 et 0,9 Mo | Les mêmes en 2048 × 2048, pour les écrans tactiles |
| `salle-capitulaire.*` | 5,4 Mo | La salle capitulaire, habillée avec des photos de Georges Vrignaud et une vue à 360° de 2019 |
| `tour-0.*`, `tour-1.*`, `tour-2.*` | 8,7 Mo | Les trois niveaux de la tour de l'abbé. Rez-de-chaussée : matières fabriquées. Étages : vues à 360° de 2019, matières fabriquées là où elles ne voient rien |
| `meubles-1.*`, `meubles-2.*`, `meubles-capitulaire.*` | 2,6 Mo | Le mobilier des deux étages de la tour et de la salle capitulaire : volumes simples, habillés avec les mêmes vues. Chargé après sa salle, qui reste nue s'il manque |

## Sur Vercel Blob

Adresse de base : `https://earmm4k9vwqulmnw.public.blob.vercel-storage.com/abbaye`

```text
abbaye/
├── manifest.json              liste des zones publiées
└── <zone>/
    ├── metadata.json.gz       stations et table des nœuds de la zone
    └── chunks/<N>.bin         nœuds compressés, mis bout à bout
```

### `manifest.json`

```json
{ "grid": 128, "rootSize": 512.0, "zones": [{ "id": "cuisine", "label": "Cuisine" }] }
```

C'est la source de vérité du site : une zone absente du manifeste n'est jamais demandée, même si ses fichiers restent sur le Blob.

### `<zone>/metadata.json.gz`

JSON compressé en gzip :

```json
{
  "zone": "cuisine",
  "grid": 128,
  "rootSize": 512.0,
  "points": 81000000,
  "stations": [{ "name": "Ag_cuisine_1001", "position": [x, y, z] }],
  "nodes": [["0123", 41233, 0, 1048576, 208001]]
}
```

Chaque entrée de `nodes` vaut `[clé, nombre de points, numéro de fichier, position en octets, longueur en octets]`.

### La clé d'un nœud

La clé est une suite de chiffres de 0 à 7, un par niveau ; la racine a pour clé la chaîne vide. Chaque chiffre désigne un octant :

```text
chiffre = (x dans la moitié haute ? 1 : 0)
        + (y dans la moitié haute ? 2 : 0)
        + (z dans la moitié haute ? 4 : 0)
```

La taille d'un nœud vaut `512 / 2^longueur` m, et son coin bas se calcule en descendant la clé depuis (−256, −256, −256). Son espacement vaut `taille / 128`.

| Profondeur | Taille du nœud | Espacement des points |
| --- | --- | --- |
| 0 | 512 m | 4 m |
| 5 (tuile) | 16 m | 12,5 cm |
| 6 | 8 m | 6,25 cm |
| 10 (la plus fine) | 0,5 m | 3,9 mm |

### Le contenu d'un nœud

Une plage de `chunks/N.bin` est un bloc gzip qui, une fois décompressé, contient pour `n` points :

| Position | Type | Contenu |
| --- | --- | --- |
| `0` | `n` × u16 petit-boutiste | x |
| `2n` | `n` × u16 | y |
| `4n` | `n` × u16 | z |
| `6n` | `n` × u8 | intensité |

Les valeurs sont stockées par colonne, ce qui se compresse mieux. Pour retrouver un point : `coin du nœud + valeur / 65535 × taille du nœud`.

L'intensité est ramenée sur 0–255 par `clip((i − 0,2) / 0,8, 0, 1) × 255`.

Un nœud contient au plus un point par cellule de sa grille 128³, sauf dans les feuilles fusionnées : quand il reste moins de `MIN_NODE` (2 000) points à descendre, le nœud les garde tous et l'arbre s'arrête là.

## Dans le site : `app/src/`

### Masques `air-mask.bin`, `speck-mask.bin` et `people-mask.bin`

| Position | Type | Contenu |
| --- | --- | --- |
| `0` | u32 | Longueur `L` de l'en-tête |
| `4` | `L` octets, complétés à un multiple de 4 | JSON `{ "voxel", "low": [x,y,z], "shape": [w,d,h] }` |
| après | u32 × … | Numéros de cellules à écarter, triés |

Une cellule porte le numéro `cx + cy × w + cz × w × d`, avec `c = floor((position − low) / voxel)`.

| Fichier | Cellule | Taille | Contenu |
| --- | --- | --- | --- |
| `air-mask.bin` | 40 cm | 22 Ko | Oiseaux, bruit, échos flottant dans l'air |
| `speck-mask.bin` | 12,5 cm | 314 Ko | Points isolés près des surfaces, boule d'échos autour de chaque scanner |
| `people-mask.bin` | 10 cm | 486 Ko | Silhouettes et trépieds de l'équipe de relevé : 121 373 cellules. Ces points restent chargés et ne disparaissent qu'à la demande |


### `pieces-mask.bin`

Fichier de 4,8 Mo chargé seulement par l'outil de nettoyage (`?nettoyage=1`), sur la grille de `people-mask.bin`. Tout le fichier forme un seul flux gzip :

| Ordre | Type | Contenu |
| --- | --- | --- |
| 1 | u32 + JSON complété à un multiple de 4 | En-tête `{ "voxel", "low", "shape", "pieces", "cells", "solid" }` |
| 2 | u32 × `cells` | Cases des morceaux, triées, en écarts avec la précédente |
| 3 | u32 × `cells` | Numéro du morceau de chaque case |
| 4 | u8 × `pieces`, complété à un multiple de 4 | Drapeaux du morceau : 1 s'il est isolé, 2 s'il touche le bâti |
| 5 | u32 × `solid` | Cases du bâti, triées, en écarts avec la précédente |

### `tour.json`

```json
{
  "chains": [[[x, y, z, yaw, pitch], "…une clé par seconde de marche…"]],
  "places": [{ "id": "abords", "chain": 18, "ground": 0, "from": 0, "to": 90 }]
}
```

- **Une chaîne** est une suite de positions reliées à pied. Entre deux chaînes, la visite passe par un fondu. Il y a 19 chaînes, dont la dernière est le vol d'ouverture.
- **Une clé** vaut une seconde à la vitesse nominale de 0,6 m/s. Le lacet (`yaw`) et le tangage (`pitch`) sont en radians, avec un lacet nul vers l'est.
- **`ground`** est la chaîne à pied d'un lieu montré en vol. Elle a la même durée, et sert dans le casque, sur le plan et pour « Se rendre à ».
- **Un lieu** désigne un intervalle de clés dans une chaîne. Il y a 24 lieux, soit 21 min 54.
- **`views`** (facultatif : cloître, salle capitulaire, grand réfectoire, nef et croisée) liste des plans de coupe : `from`, en secondes depuis le début du lieu, et `keys`, une clé par seconde. Sans `keys`, l'image revient à la marche. `church` relève l'abbaye reconstituée, dans ce plan ou autour de la marche ; sa valeur (`church`, `galleries`, `refectory`) choisit la mention affichée. Le casque les ignore.
- **`losses`** et **`blows`** (facultatifs : cloître) : à quelles secondes l’abbaye reconstruite perd ses parties (de 0, entière, à 5, comme aujourd’hui), et à quelles secondes ce qui est frappé rougeoie. **`names`** : les noms affichés sur les bâtiments quand la voix les dit. **`marks`** : ce qui est entouré dans la vue, `[début, fin, points]` ; un nombre pair de points se referme en anneau, un nombre impair reste une ligne.

### `drone.json`

Les vols en drone et la visite guidée du Projet 2030. `rate` : positions par seconde. `today`, `rebuilt`, `projet` et `projet-visite` : les quatre trajets, une ligne par position, `[x, y, z, lacet, tangage, roulis]`, en mètres et en radians. Le roulis est positif vers la gauche. `rooms`, `names` et `bell` : pour chaque tour, les salles à modèle propre, les noms à afficher, et quand le drone est près de la cloche, `[nom, début, fin]` en secondes. `said` et `part`, pour le projet : le texte affiché, et quand l'autre version se montre.

### `captions.json` et `photos.json`

Ce que la page affiche pendant que la voix parle, écrit par `make_captions.py`. Pour chaque lieu, en secondes depuis son début :

- `lines` : les sous-titres, `[début, fin, texte]` ;
- `figures` : les chiffres animés, avec le texte au-dessus (`above`), en dessous (`below`) et la liste éventuelle (`items`, chacun daté) ;
- `photos` : les photos, désignées par leur nom ;
- `maps` : les cartes de situation (`app/src/maps/`), avec leur légende (`caption`) et les lieux qui s'allument quand la voix les nomme (`items`).

`photos.json`, écrit par `make_photos.py`, donne pour chaque image de `app/src/photos/` sa légende, son auteur, sa licence et sa page d'origine.

### `places.json`

```json
{
  "credit": "Textes extraits et légèrement adaptés de …",
  "places": {
    "abords": { "title": "…", "role": "…", "short": "…", "detail": ["…", "…"] }
  }
}
```

| Champ | Affichage |
| --- | --- |
| `title` | Titre du lieu au centre de l'écran, menu « Se rendre à », boutons de la visite |
| `role` | Une phrase sous le titre |
| `short` | Texte court du panneau d'explications |
| `detail` | Paragraphes du texte détaillé, à la demande |
| `links` | Facultatif : liens affichés sous le texte détaillé (`text`, `url`) |

Le fichier compte 27 entrées : les 24 lieux de `tour.json`, plus `sacristie`, `chambres` et `buanderie`, pièces hors parcours qui gardent un texte pendant la visite libre. Chaque `id` de `tour.json` doit y figurer.

### `minimap-today.webp`, `minimap-rebuilt.webp`, `minimap-projet.webp` et `minimap.json`

Les trois images isométriques du plan (abbaye d'aujourd'hui, reconstituée, Projet 2030), au double de la taille du plan, et les paramètres pour y placer un point :

```json
{ "width": 880, "height": 640, "scale": 6.9152, "left": -72.865, "high": -55.4, "pad": 18, "axis": -0.3316 }
```

La projection se calcule ainsi (fonction `onMap` de [`map-places.js`](../app/src/map-places.js)) :

```text
u = x cos(axis) + y sin(axis)
v = −x sin(axis) + y cos(axis)
écran x = ((u − v) cos 30° − left) × scale + pad
écran y = (−(u + v) / 2 − z − high) × scale + pad
```

### `music/`

Quatre morceaux de Kevin MacLeod ([incompetech.com](https://incompetech.com)), sous licence CC BY 4.0, en MP3 à 160 kbit/s (20 Mo) : « Meditation Impromptu 01 », « Clean Soul », « Meditation Impromptu 03 » et « Bittersweet ». Ils ont été ramenés au même volume perçu (-20 LUFS). La licence impose de les créditer : c'est fait dans la fenêtre « Crédits » du site. Ils remplacent, depuis le 9 novembre 2026, une musique dont les droits n'étaient pas réglés.

### `flight/`

La musique du vol en drone, écrite par `make_flight_sound.py`. `music.mp3` : « Call to Adventure », de Kevin MacLeod, même licence, passages doux relevés.

## Dans le dépôt : `data/inventory/`

### `inventory.jsonl`

Une ligne par scan, produite par `inventory_e57.py` :

```json
{"path": "Grainetiere E57 part2/Ag_ext_nord_1018.e57", "bytes": 364533760, "scans": 1, "images": 0,
 "fields": ["cartesianX", "…"], "points": 16780473, "colour": false, "sensor": "Focus S 70",
 "software": "7.5.1.3199", "acquired": null, "position": [1390466.9, 6189192.5, 99.3]}
```

`convert_zone.py` et `run_all.py` en ont besoin pour savoir quoi convertir.

### `reports.jsonl`

Une ligne par zone convertie :

| Champ | Sens |
| --- | --- |
| `scans`, `sourcePoints` | Scans lus et points valides |
| `binnedPoints` | Points après dédoublonnage à 5 mm dans chaque scan |
| `keptPoints` | Points publiés, après fusion des scans à 3,9 mm |
| `nodes`, `chunks`, `gzipGB` | Taille de l'octree publié |
| `gapsMm`, `gapMedianMm` | Écart entre surfaces de scans voisins, mesure de la qualité du recalage |
| `peakTilesGB`, `secondsScans`, `secondsBuild`, `peakMemoryGB` | Consommation de la conversion |

### Bilan par zone

| Zone | Scans | Points publiés (M) | Nœuds | Go gzip | Écart médian (mm) |
| --- | --- | --- | --- | --- | --- |
| `buanderie` | 37 | 57,5 | 6 518 | 0,324 | 0,72 |
| `buanderie_jc` | 7 | 19,2 | 3 322 | 0,108 | 1,04 |
| `buanderie_n1` | 20 | 56,9 | 9 552 | 0,324 | 0,55 |
| `chambres` | 33 | 40,6 | 3 720 | 0,228 | 0,54 |
| `chambres_n1` | 69 | 107,4 | 9 859 | 0,605 | 0,82 |
| `chambres_n1_esc` | 9 | 17,9 | 3 036 | 0,103 | 0,75 |
| `chambres_n1_sdb` | 12 | 19,5 | 3 262 | 0,112 | 0,75 |
| `cloitre_est` | 18 | 90,6 | 12 138 | 0,515 | 1,14 |
| `cloitre_ouest` | 14 | 122,2 | 16 943 | 0,697 | 1,24 |
| `cloitre_sud` | 18 | 104,9 | 15 217 | 0,600 | 1,04 |
| `coursive_n0` | 26 | 83,8 | 10 609 | 0,472 | 0,55 |
| `coursive_n1` | 58 | 121,4 | 15 402 | 0,688 | 0,58 |
| `cuisine` | 52 | 81,0 | 7 709 | 0,456 | 0,58 |
| `ext_est` | 23 | 132,2 | 24 121 | 0,764 | 1,13 |
| `ext_nord` | 53 | 277,0 | 37 244 | 1,580 | 1,20 |
| `ext_ouest` | 24 | 169,7 | 37 007 | 0,997 | 2,30 |
| `ext_sud` | 14 | 109,6 | 22 502 | 0,637 | 2,14 |
| `ext_sud_2` | 11 | 70,8 | 13 229 | 0,410 | 1,90 |
| `gps` | 3 | 11,2 | 3 313 | 0,067 | – |
| `magasin` | 18 | 61,5 | 6 403 | 0,349 | 0,79 |
| `sacristie` | 15 | 23,0 | 3 085 | 0,132 | 0,86 |
| `salle_capitulaire` | 19 | 61,1 | 5 557 | 0,346 | 0,97 |
| `salle_saint_benoit` | 9 | 27,3 | 3 930 | 0,154 | 1,92 |
| `tour_n0` | 16 | 34,8 | 5 195 | 0,199 | 1,02 |
| `tour_n0_esc` | 13 | 7,3 | 1 176 | 0,042 | 0,93 |
| `tour_n1` | 19 | 45,2 | 6 950 | 0,258 | 1,96 |
| `tour_n2` | 26 | 38,5 | 4 000 | 0,219 | 1,31 |
| `tour_n2_esc` | 7 | 2,3 | 370 | 0,013 | 0,96 |
| **Total** | **643** | **1 994,4** | **291 369** | **11,399** | |

Le passage de 19,2 milliards à 2,0 milliards de points vient du dédoublonnage : un point par cellule de 5 mm dans chaque scan, puis un point par cellule de 3,9 mm entre scans.

## Les données locales, hors dépôt

`data/out/` contient le tout premier essai (`saint_benoit`), au format de `build_octree.py`. Ce format diffère de celui des zones publiées et n'a pas de manifeste : le visualiseur actuel ne le lit plus. Le préfixe `saint_benoit/` du même essai est d'ailleurs toujours présent sur le Blob, sans être utilisé.
