# 3. Le pipeline hors ligne

Tous les scripts sont dans [`pipeline/`](../pipeline). Ils s'installent ainsi :

```bash
python3 -m venv .venv
.venv/bin/pip install -r pipeline/requirements.txt
```

Vue d'ensemble :

| Script | Rôle | Où il tourne | Sortie |
| --- | --- | --- | --- |
| `inventory_e57.py` | Lit l'en-tête de chaque E57 | Sandbox | `inventory.jsonl` |
| `check_registration.py` | Mesure le recalage entre quelques scans | Local | Texte |
| `build_octree.py` | Premier prototype, un octree en local | Local | `data/out/` (ancien format) |
| `convert_zone.py` | Convertit une zone du Drive vers le Blob | Sandbox | Blob, `report_<zone>.json` |
| `run_all.py` | Enchaîne toutes les zones, avec plafond de dépense | Sandbox | Journaux, rapports |
| `publish_manifest.py` | Écrit la liste des zones publiées | Local | `manifest.json` |
| `coarse_points.py` | Relit les niveaux grossiers depuis le Blob | Local | Cache `.npz` |
| `air_mask.py` | Masque de ce qui flotte dans l'air | Local | `air-mask.bin` |
| `speck_mask.py` | Masque des points isolés et des boules d'échos | Local | `speck-mask.bin` |
| `plan_tour.py` | Calcule le parcours | Local | `pipeline/tour_plan.json` |
| `aim_tour.py` | Dirige la caméra vers ce que dit la voix, ajoute le vol d'ouverture | Local | `tour.json` |
| `fly_drone.py` | Calcule le vol en drone, sans toucher les murs | Local, Node | `drone.json` |
| `make_flight_sound.py` | Musique du vol en drone | Local | `flight/` |
| `film_drone.mjs`, `edit_film.py` | Filment le vol image par image, puis le montent avec le son | Local, Node, Playwright, ffmpeg | Deux films, hors du dépôt |
| `headset_model.mjs` | Allège les deux abbayes pour le casque, couleurs et lumière calculées d'avance | Local, Node | `color/casque.bin`, `casque-aujourdhui.bin` et leurs `.json` |
| `film_360.mjs` | Filme les deux vols tout autour du drone, pour le casque | Local, Node, Playwright, ffmpeg | Deux vidéos, sur le Blob (`vols/`) |
| `split_church.mjs` | Range l'abbaye reconstituée par bâtiment et ajoute un muret entre le sol des galeries et le terrain actuel, une fois à chaque nouvel export | Local | `color/eglise.bin`, `eglise.json` |
| `add_rebuilt.mjs` | Ajoute à l'abbaye reconstituée ce que bâtit `walls/` : aile ouest, angle des galeries, toit de Saint-Benoît, chambre des cloches, aménagement ancien des deux salles ; après `split_church.mjs` | Local | `color/eglise.bin`, `eglise.json` |
| `whole/`, `add_whole.mjs` | Bâtit l'abbaye reconstruite entière. Voir [plus bas](#labbaye-reconstruite-entière--whole) et [`whole/README.md`](../pipeline/whole/README.md) | Local, Node | `color/abbaye.bin`, `abbaye.json`, places de `gens.bin`, `marche.bin` |
| `projet/`, `add_projet.mjs` | Bâtit le Projet 2030, sa lumière, son vol et sa visite. Voir [`projet/README.md`](../pipeline/projet/README.md) | Local, Node | `color/projet.bin`, `projet.json`, deux trajets de `drone.json` |
| `life/` | Fabrique les habitants de l'abbaye reconstituée. Voir [`life/README.md`](../pipeline/life/README.md) | Local | `color/gens.bin`, `gens.json`, `peaux.webp` |
| `make_dialogues.py` | Enregistre les réponses des habitants (Eleven v4). Sans `--record`, compte seulement les caractères | Local | `dialogues/*.mp3` |
| `make_bell.py` | Tire le coup de cloche d'un enregistrement libre, en plus grave | Local, ffmpeg | `cloche.mp3` |
| `make_lips.py` | Tire de chaque réponse enregistrée les mouvements des lèvres. À relancer quand un enregistrement change | Local | `lips.json` |
| `make_voice.py` | Enregistre la voix off et la cale sur le parcours | Local | `voice/*.mp3` |
| `shoot_cloud.py` | Tire du relevé laser des images fixes, très détaillées, de ce que cite la voix | Réseau | `data/photos/releve/*.jpg` |
| `make_photos.py` | Recadre et réduit les photos | Local | `photos/*.jpg`, `photos.json` |
| `make_maps.py` | Dessine les cartes de situation à partir des contours de l'IGN | Réseau | `maps/*.svg` |
| `make_captions.py` | Date les sous-titres, les chiffres, les photos et les cartes sur la voix. `maps` seul : les cartes, sans les enregistrements bruts | Local | `captions.json` |
| `trees/` | Remplace les arbres et les haies de feuilles isolées par de vrais arbres ; voir [`trees/README.md`](../pipeline/trees/README.md) | Local | `color/arbres*`, `feuilles.webp`, `ecorce.jpg`, `scene.bin`, `scene.json` |
| `clean_color.py` | Nettoie le modèle en couleurs | Local | `color/scene.bin`, `color/scene.json` |
| `minimap_color.mjs` | Dessine les trois plans isométriques à partir du modèle en couleurs du site | Local | Images de travail |
| `minimap_cut.py` | Découpe ces images au bord du terrain | Local | `minimap-today.webp`, `minimap-rebuilt.webp`, `minimap-projet.webp`, `minimap.json` |
| `people_mask.py` | Masque de l'équipe de relevé et des trépieds | Local | `people-mask.bin` |

## 1. Inventaire : `inventory_e57.py`

```bash
python3 inventory_e57.py grainetiere: inventory.jsonl
```

Un fichier E57 commence par un en-tête de 48 octets qui indique où se trouve sa description XML, près de la fin du fichier. Deux lectures partielles par fichier suffisent donc (`rclone cat --offset --count`), sans lire aucun point. Le script retire au passage le CRC de 4 octets présent à la fin de chaque page E57. Il n'utilise que la bibliothèque standard, avec 8 lectures en parallèle.

## 2. Vérification du recalage : `check_registration.py`

```bash
python check_registration.py scan1.e57 scan2.e57 …
```

Il garde les points à moins de 12 m de chaque scanner, en tire 400 000 au hasard, et affiche la distance médiane entre scans qui se recouvrent. C'est un outil de contrôle ponctuel.

## 3. Conversion : `convert_zone.py`

```bash
PATH=$PWD:$PATH BLOB_HEADERS=$PWD/blob_headers.txt \
  python convert_zone.py cuisine --inventory inventory.jsonl
```

### Étapes

**a. Répartition en tuiles (`bin_scan`).** Pour chaque scan de la zone :

1. copie du Drive vers le disque avec `rclone copyto` ;
2. lecture par tranches de 8 millions de points, car les plus gros scans en ont 170 millions ;
3. retrait des points invalides, application de la pose, retrait de ce qui sort du cube ;
4. dédoublonnage à `MIN_SPACING` (5 mm), d'abord dans chaque tranche puis sur tout le scan ;
5. écriture en tuiles de 16 m (`RECORD` : 3 × u16 + u8, soit 7 octets par point), en ajout de fichier ;
6. suppression du scan.

**b. Construction de chaque tuile (`build_tile`), de la plus petite à la plus grosse.**

1. fusion des scans (`merged_tile`) : un point par cellule de 3,9 mm, quel que soit le scan ;
2. mélange aléatoire reproductible, pour que chaque niveau soit un échantillon uniforme ;
3. mise de côté des points des 5 niveaux au-dessus de la tuile, partagés avec les tuiles voisines ;
4. descente de l'arbre : chaque nœud garde le premier point de chaque cellule de sa grille 128³ et passe le reste à ses 8 enfants ;
5. écriture de chaque nœud par `Writer`, qui compresse et envoie sur Blob à chaque tranche de 90 Mio.

**c. Fin de zone.** Les niveaux hauts sont écrits en dernier, puis `metadata.json.gz` et `report_<zone>.json`.

### Tenir en mémoire

| Risque | Parade |
| --- | --- |
| Tuile énorme, centaines de millions de points empilés | Au-delà de `BIG_TILE_BYTES` (200 Mo), découpage sur disque en 512 parties, traitées l'une après l'autre (`merged_tile`) |
| Plusieurs grosses tuiles en même temps | `HeavyLock` : un seul processus à la fois, verrou `flock` sur `heavy.lock` |
| Disque plein | Suppression immédiate de chaque scan, tuile et morceau traité |

### Mesure du recalage (`plane_gaps`)

Pour les 3 paires de scans les plus proches de la zone, le script prélève les points à moins de 4 m de leur milieu, ajuste un plan local sur un scan et mesure la distance de l'autre scan à ce plan. C'est l'origine de `gapsMm` dans les rapports.

### Réglages

| Constante | Valeur | Effet |
| --- | --- | --- |
| `GRID` | 128 | Cellules par côté de nœud |
| `ROOT_SIZE` | 512 m | Côté du cube racine |
| `TILE_DEPTH` | 5 | Profondeur des tuiles, soit 16 m |
| `MIN_SPACING` | 5 mm | Finesse maximale |
| `MIN_NODE` | 2 000 | En dessous, un nœud garde tout et l'arbre s'arrête |
| `READ_POINTS` | 8 M | Taille des tranches de lecture |
| `CHUNK_BYTES` | 90 Mio | Taille des fichiers sur Blob |
| `BIG_TILE_BYTES` | 200 Mo | Seuil du découpage sur disque |

> **Écart entre le code et son commentaire :** l'en-tête de `convert_zone.py` mentionne `BLOB_READ_WRITE_TOKEN`, mais le script lit en réalité `BLOB_HEADERS`, le chemin d'un fichier d'en-têtes HTTP. Ce fichier contient deux lignes, `authorization: Bearer <jeton>` et `x-vercel-blob-access: public`, et ne doit jamais être publié.

## 4. Orchestration : `run_all.py`

```bash
PATH=$PWD:$PATH BLOB_HEADERS=$PWD/blob_headers.txt \
  nohup python run_all.py --workers 3 --budget 30 > run_all.log 2>&1 &
```

- Il traite les zones de la plus légère à la plus lourde, 3 à la fois.
- Il saute les zones qui ont déjà un `report_<zone>.json`, donc on peut le relancer sans perte.
- Une zone en échec est nettoyée puis retentée seule, une fois les autres finies.
- Il estime la dépense à partir de `/proc/stat` et n'ouvre plus de zone au-delà de `--budget`.

| Poste de l'estimation | Tarif retenu |
| --- | --- |
| CPU actif | 0,128 $ par vCPU-heure |
| Mémoire | 0,0212 $ par Go-heure, sur 16 Go |
| Envoi de données | 0,15 $ par Go |
| Marge | × 1,3 |

Ces tarifs sont ceux relevés au moment de la conversion, à revérifier avant de relancer.

### Préparer un Sandbox

Aucun script ne prépare le Sandbox : voici la marche suivie.

```bash
cd app
vercel sandbox create --project grainetiere-nuage --runtime python3.13 --vcpus 8 --timeout 3h
```

Puis, dans le Sandbox (`vercel sandbox exec <id> -- sh -c '…'`, et `vercel sandbox cp` pour les fichiers) :

1. installer le binaire `rclone` dans `~/work` ;
2. créer un environnement Python avec `numpy`, `scipy`, `pye57` ;
3. copier `rclone.conf`, `convert_zone.py`, `run_all.py`, `inventory.jsonl`, `blob_headers.txt` ;
4. passer `rclone.conf` et `blob_headers.txt` en droits 600 ;
5. lancer `run_all.py`.

L'accès au Drive a été révoqué et le remote `rclone` supprimé après la conversion : toute nouvelle lecture demande une nouvelle autorisation. L'identifiant Google partagé de `rclone` doit de plus être retiré courant 2026, il faudra sans doute créer un identifiant propre.

## 5. Manifeste : `publish_manifest.py`

```bash
python publish_manifest.py manifest.json buanderie cuisine …
```

Il écrit la liste des zones nommées en ligne de commande avec leur libellé français (`LABELS`). Une zone absente de `LABELS` fait échouer le script : rien n'est publié par accident. Les chambres (`PRIVATE`) partent dans un second fichier, `manifest-prive.json`, destiné au magasin privé : `vercel blob put manifest-prive.json --pathname abbaye/manifest.json --access private --rw-token …` avec `PRIVE_READ_WRITE_TOKEN`. Leurs fichiers ne sont plus lisibles par `coarse_points.py`, qui lit le Blob public : pour régénérer un masque qui les couvre, il faudrait les lire par ce jeton. L'envoi du manifeste public se fait ensuite à part :

```bash
curl -sS -X PUT --upload-file manifest.json -H "@blob_headers.txt" \
  -H "x-add-random-suffix: 0" -H "x-allow-overwrite: 1" \
  -H "x-content-type: application/json" -H "x-cache-control-max-age: 60" \
  "https://vercel.com/api/blob/?pathname=abbaye/manifest.json"
```

## 6. Base des analyses : `coarse_points.py`

Ce module relit depuis le Blob, zone par zone, les niveaux jusqu'à `COARSE_DEPTH` (6, soit 6,25 cm entre points), et les garde en cache dans un dossier `.npz`. Un point isolé se retrouve toujours dans les niveaux grossiers, puisqu'une cellule vide garde le premier point qui s'y présente : ces niveaux suffisent donc pour repérer tout point isolé.

```bash
python pipeline/coarse_points.py /chemin/du/cache
```

Tous les scripts suivants prennent ce dossier de cache comme premier argument. Il n'y a besoin d'aucun secret : les fichiers sont publics.

## 7. Masque de l'air : `air_mask.py`

```bash
python pipeline/air_mask.py cache app/src/air-mask.bin [prefixe_images]
```

Sur une grille de 40 cm (`VOXEL`) :

1. les cellules d'au moins 6 points (`SOLID_POINTS`) forment des pièces, réelles à partir de 12 cellules (`MIN_PIECE`) ;
2. les cellules directement voisines restent (brindilles, arêtes) ;
3. une cellule clairsemée entourée d'au moins 10 cellules occupées (`CROWD_CELLS`) reste aussi, comme dans un feuillage ;
4. ce qui est à moins de 80 cm du sol reste (`GROUND_MARGIN`) ;
5. les petits groupes en hauteur, de moins de 60 cellules (`SMALL_PIECE`), partent.

Le troisième argument, facultatif, produit des vues de contrôle en PNG. Les seuils ont été réglés à l'œil sur ces images.

## 8. Masque des points isolés : `speck_mask.py`

```bash
python pipeline/speck_mask.py cache app/src/speck-mask.bin
```

Sur une grille de 12,5 cm (`FINE_VOXEL`), une surface montre plusieurs voisins dans une fenêtre de 5 cellules, contre 3 au plus (`MAX_NEIGHBOURS`) pour un point isolé. Le calcul avance par blocs de 256 cellules pour tenir en mémoire.

S'y ajoutent les cellules à moins de 30 cm de chaque position de scanner (`SCANNER_BALL`) : un scanner enregistre une petite boule de faux échos autour de lui, à une distance où il ne peut pas mesurer de vraie surface.

## 9. Parcours : `plan_tour.py`

```bash
python pipeline/plan_tour.py cache app/src/air-mask.bin,app/src/speck-mask.bin pipeline/tour_plan.json [controle.png]
python pipeline/aim_tour.py
```

### Le regard : `aim_tour.py`

`plan_tour.py` trouve où marcher et balaie les espaces ouverts, sans connaître le texte. `aim_tour.py` reprend ce plan et tourne la caméra vers ce dont parle la voix. Il ne demande ni cache de points ni secret.

- **`CUES`** : pour chaque lieu, les premiers mots d'une phrase et le point à regarder à partir de là. `None` rend le regard au plan. Le mouvement commence 1,6 s avant la phrase (`EARLY`) et ne dépasse pas 21° par seconde.
- **`PACES`** : où la marche attend, ou prend de l'avance, pour rester devant ce qui est décrit.
- **`FLIGHT`, `FLIGHT_LOOKS`** : le vol d'ouverture, position et point regardé, seconde par seconde.
- **`VIEWS`** : des plans de coupe, quand la voix parle d'autre chose que du lieu. Chacun donne la phrase qui l'amène, la position et le point regardé au début et à la fin. `None` revient à la marche. `CHURCH`, `GALLERIES` et `REFECTORY` relèvent chacun un bâtiment reconstitué, et lui seul, avec la mention qui correspond. La voix dit alors que c'est une interprétation. La coupe tombe 0,5 s avant la phrase (`CUT_EARLY`).
- **`LAST_LOOK`** : un lieu suivi d'un fondu se termine 3 s après le dernier mot.
- **`voice_times.json`** : la date de chaque phrase, tirée des enregistrements bruts. Il est réécrit quand `data/voice/` est présent. Après une modification du texte, relancer le script.

### Le vol en drone : `fly_drone.py`

```bash
python pipeline/fly_drone.py [dossier du modèle ouvert] [today|rebuilt]
```

Moins d'une minute, sans secret. Avec le nom d'un tour, l'autre est gardé tel quel. Le modèle en couleurs devient une grille d'obstacles de 20 cm, une fois tel quel, une fois avec les parties reconstituées. `ROUTES` nomme les points de passage de chaque tour, en mètres dans les axes de l'abbaye. Le script cherche le chemin libre entre eux, l'arrondit en s'écartant des murs, puis règle la vitesse selon les virages et la place. Il affiche la durée et la plus petite distance à un obstacle, et prévient en dessous de 20 cm.

- **`OPENINGS`** : de vraies ouvertures que la grille de 20 cm bouche, ou que le relevé laisse à moitié fermées (porte de la boutique, fenêtre de la tour, porte est du passage, une arche). Le drone y frôle les bords.
- **`CALM`** : ce qui se traverse lentement, avec la vitesse. Reconstruite : le chœur, les absidioles, la salle capitulaire, la salle commune, la cuisine, l'hôtellerie, le cellier et la chambre des cloches.
- **`LOOKS`** : ce que la caméra garde en vue pendant que le drone tourne autour (l'encensoir suspendu, la cheminée, le chaudron, la cloche), ou la direction qu'elle tient (l'est, devant les quatre absidioles). Seul le plus long passage dans chaque zone compte.
- **Limite :** pour le vol reconstruit, ce script ne connaît que le relevé et `eglise.bin`, pas `abbaye.bin`. `whole/check_flight.py` contrôle ensuite le trajet, et les plans de la visite guidée, contre l'abbaye entière.
- **`BELL`** : où la cloche sonne.
- **`SHOP`, `NAMES`** : où changer de modèle, et quel nom afficher.
- **`LEAN`, `MOST_LEAN`** : de combien le drone penche dans les virages, au plus 9°. Un vrai drone penche bien plus, mais c'est désagréable à regarder.

À relancer si le modèle en couleurs change.

### La musique du vol : `make_flight_sound.py`

```bash
python pipeline/make_flight_sound.py fichier-original.mp3
```

Refait `app/src/flight/music.mp3` et relève les passages doux de la musique, sinon couverts par les moteurs. Une voix a annoncé les lieux pendant quelques heures, le 28 décembre 2026 ; elle a été retirée à la demande du responsable du projet et reste dans l'historique Git.

### Le film du vol : `film_drone.mjs` et `edit_film.py`

```bash
cd app && npx vite build && npx vite preview --port 4180
node pipeline/film_drone.mjs http://localhost:4180 <dossier> today 0/3
python pipeline/edit_film.py <dossier> today film.mp4
```

`film_drone.mjs` ouvre le site construit et refait chaque image du vol en 1080p, 25 par seconde. C'est le modèle et la lumière du site, avec ce qu'une page n'a pas le temps de calculer : quatre fois plus de feuilles, plus d'herbe, le flou de mouvement, l'ombre au creux des murs, la lumière dans la poussière, l'éblouissement des fenêtres, l'objectif et le grain. Compter plusieurs heures sans carte graphique : `0/3`, `1/3` et `2/3` se partagent le travail, et une reprise saute les morceaux déjà faits. Avec des secondes à la fin (`today 0/1 3,14`), il ne fait que ces images, pour voir. Il retouche les shaders du site au passage, et s'arrête s'il ne les reconnaît plus.

`edit_film.py` assemble les morceaux, ajoute le titre et fabrique le son. Le film de l'abbaye reconstituée porte tout du long la mention « Reconstitution : interprétation ». `ECHOES` dit quand le drone est sous un toit : à revoir si le trajet change. Les films ne sont pas dans le dépôt.

### Le modèle du casque : `headset_model.mjs`

```bash
node --max-old-space-size=8000 pipeline/headset_model.mjs
node --max-old-space-size=8000 pipeline/headset_model.mjs aujourdhui
```

Environ une minute chacun. Le relevé d'aujourd'hui est livré en dalles posées bord à bord : leurs bords mitoyens (`seams`) ne bougent pas, sinon des fissures noires s'ouvrent dans les murs.

### Les vols du casque, tout autour : `film_360.mjs`

```bash
cd app && npx vite --port 5199
node pipeline/film_360.mjs http://localhost:5199 <dossier> rebuilt 0/3
node pipeline/film_360.mjs join <dossier> rebuilt reconstruite-2.mp4
```

Filme le modèle de la page (`ColorScene`, qualité haute), pas celui, allégé, du casque : 5760 × 2880, 30 images par seconde, par morceaux d'une seconde. Le centre de l'image est le cap du drone, adouci, et l'horizon reste droit. 5760 points, c'est 16 par degré : le Quest 2 en montre une vingtaine, et ne lit une image aussi large qu'en H.265.

- **Sans carte graphique**, chaque processus calcule une image en 12 à 15 secondes. Pour l'abbaye reconstruite (7 380 images), compter une quinzaine d'heures à trois processus (`0/3` à `2/3`).
- **Sur un Mac récent**, bien plus vite : `ANGLE=metal PLAYWRIGHT=<dossier node_modules/>` devant la commande, et un seul processus (`0/1`), car la mémoire manque à plusieurs. Sur un Mac mini, le 29 décembre 2026 : environ 5 secondes par morceau pour l'abbaye reconstruite, 12 pour celle d'aujourd'hui, soit 1 h 20 pour les deux films, assemblage compris. Prévoir 25 Go de disque : les morceaux en occupent 23, les films 1,27 Go et 0,58 Go.
- **Mémoire :** environ 3,5 Go par processus. À trois sur une machine de 16 Go, ne rien lancer d'autre de lourd. Si la mémoire manque, le système tue le processus de dessin, le navigateur le relance sans les murs, et le script refuse le morceau et s'arrête. Le relancer reprend où il en était.
- **Ce qui ne se voit pas n'est pas dessiné :** toutes les cinq images, un premier regard en petit note les triangles visibles, et seuls ceux-là sont gardés. Comparé au modèle entier sur trois images, l'écart touche moins de 0,01 % des points (`ALL=1` refait la comparaison).
- **Quelques images seulement :** donner leurs numéros à la fin.
- **`join`** assemble les morceaux en H.265, 40 Mbit/s au plus, par tronçons de dix secondes ; une reprise garde ceux déjà faits.
- **À refaire** si le trajet, le modèle en couleurs ou l'allure du vol (`vr-rides.js`) change : les sons suivent l'image par le calcul, pas par le film.

Pour essayer en local, ranger les films dans `data/out/vols/`, puis relancer Vite. En ligne : `abbaye/vols/aujourdhui-2.mp4` et `abbaye/vols/reconstruite-2.mp4`, sur le Blob public.

### Gros plans du relevé : `shoot_cloud.py`

```bash
python pipeline/shoot_cloud.py arc
python pipeline/make_photos.py arc
```

Sans nom, le script refait toutes les images de `SHOTS`. Chacune y a sa position et son point visé, le long des murs. Il lit les points publics (jusqu'à 3 Go gardés dans `data/out/nodes`, à effacer ensuite). `near` et `far` écartent ce qui gêne devant et derrière : personnes, trépieds, buissons.

Le détail montré est aussi entouré dans la vue : voir `MARKS` dans `aim_tour.py`, un anneau (`ring`) ou une ligne (`line`, `slopes`), avec ses secondes de début et de fin. Elles sont écrites à la main : à revoir si la voix change.

### Sous-titres, chiffres et photos : `make_captions.py`

```bash
python pipeline/make_photos.py
python pipeline/make_captions.py
```

Tout est daté au caractère près à partir des enregistrements bruts (`data/voice/`). `FIGURES` et `PHOTOS` nomment les mots sur lesquels un chiffre ou une photo apparaît ; le script s'arrête si ces mots ont disparu du texte. Les sous-titres sont coupés à la ponctuation, 84 caractères au plus.

`make_photos.py` liste les images : Wikimedia Commons, avec auteur et licence, gravures du domaine public, et les images du projet (voir [les droits](06-limites-et-droits.md#droits-et-publication)). Il télécharge les originaux manquants de Commons ; les autres sont à placer dans `data/photos/`.

### Les arrêts : `ROUTE`

La visite est écrite à la main dans `ROUTE` : une liste ordonnée de lieux, chacun avec ses arrêts.

```python
("refectoire_moines", [stop(14, -14.5, look=(11, -22), sweep=130)]),
```

| Paramètre | Sens |
| --- | --- |
| `x, y` | Position en mètres dans le repère du projet |
| `z` | Hauteur des yeux. Par défaut, celle de la station de rez-de-chaussée la plus proche |
| `look` | Point à regarder. Par défaut, le côté le plus ouvert |
| `sweep` | Amplitude du balayage du regard, en degrés |
| `via` | Passage sans arrêt |

### Le calcul

1. **Grille (`Grid`).** Cellules de 20 cm sur toute l'abbaye. Une cellule est pleine si elle contient un point d'intensité d'au moins 8 (`MIN_TONE`), hors masques. Pour chaque cellule : distance à l'obstacle le plus proche, et hauteur au-dessus de ce qu'il y a dessous.
2. **Où l'on peut marcher (`walkable_cells`).** À au moins 30 cm de tout (`CLEARANCE`) et à hauteur d'yeux au-dessus d'un sol (`EYE` 1,5 m, à 45 cm près). Les petits trous du sol sont comblés, et une zone autour de chaque arrêt reste toujours permise.
3. **Graphe (`walk_graph`).** Chaque cellule est reliée à ses 26 voisines, avec un coût qui pénalise la proximité des murs.
4. **Chemins.** Dijkstra de chaque arrêt au suivant. Deux lieux sont reliés à pied si le chemin existe, fait moins de 45 m (`LINK_MAX`) et monte de moins de 1,5 m (`LINK_MAX_RISE`). Sinon, une nouvelle chaîne commence et le visiteur passe par un fondu : porte fermée, escalier à vis.
5. **Regard et allure (`timeline`).** À chaque arrêt, le regard balaie à 9°/s (`SWEEP_SPEED`). En marche, à 0,6 m/s (`WALK_SPEED`), il se tourne vers le côté le plus ouvert. Il est lissé pour ne pas dépasser 15°/s (`MAX_TURN`). Le tangage se relève sous les hauts plafonds.
6. **Écriture.** Une clé par seconde. Un lieu commence à 70 % de la marche qui y mène (`TITLE_AT`), pour que le titre apparaisse à l'approche.

Le script affiche pour chaque chaîne l'écart minimal aux obstacles et la rotation maximale. Ce sont les deux chiffres à contrôler après une modification.

### Modifier le parcours

1. Modifier `ROUTE`. Chaque lieu doit avoir son entrée dans `places.json`.
2. Relancer le script ; les niveaux grossiers en cache évitent de tout retélécharger.
3. Réenregistrer la voix off des lieux dont la durée a changé (voir [Modifier la voix off](05-exploitation.md#modifier-la-voix-off)).
4. Regarder le résultat dans le visualiseur. Tant que l'arrêt fait face à un mur proche, c'est en général `look` et `sweep` qu'il faut changer.

**Le parcours influe sur le préchargement :** les visiteurs qui ont déjà préchargé la visite ne disposeront pas des nouveaux nœuds, qui seront chargés par le réseau ou signalés comme manquants.

## 10. Plan : `minimap_color.mjs`, `minimap_cut.py`

```bash
(cd app && npm run build && npx vite preview --port 4181) &
node pipeline/minimap_color.mjs http://localhost:4181 plan
python pipeline/minimap_cut.py plan app/src
```

Le premier dessine, avec le modèle en couleurs du site construit, une vue isométrique depuis le sud-ouest, alignée sur l'axe des bâtiments (−19°) : l'abbaye d'aujourd'hui, reconstituée, puis avec le Projet 2030. Les arbres sont retirés, sinon ils cacheraient les bâtiments. Le second découpe l'image au bord du terrain (`SITE`, tracé à la main), garde ce qui dépasse des bâtiments et ajoute la tranche du sol.

Ce qui dépasse du terrain sans être l'abbaye (ferme, route) est coupé d'après `ABBEY`. À refaire quand le modèle en couleurs change. Les lieux cliquables sont dans [`map-places.js`](../app/src/map-places.js).

## 11. Silhouettes et trépieds : `people_mask.py`

```bash
python pipeline/people_mask.py cache app/src/people-mask.bin app/src/air-mask.bin app/src/speck-mask.bin
```

Le calcul prend environ 2 minutes, sur une grille de 10 cm (`VOXEL`).

1. **Séparer le bâti.** Les grands plans horizontaux et les colonnes verticales d'au moins 2,1 m (`WALL_RUN`) sont retirés. Ce qui reste forme les pièces candidates.
2. **Trépieds (`tripods`, `legs_of`).** Sous une position de scanner, le script cherche au moins 2 jambes droites qui descendent en s'écartant, avec un vrai sol dessous et du vide autour. Seules les cellules des jambes sont masquées.
3. **Personnes (`analyse`, `one_sided`).** Une pièce doit reposer sur un sol, culminer entre 1 et 2,1 m, rester petite et à l'écart des murs. Surtout, au moins 85 % de la pièce (`MIN_SINGLE`) doit former une coque vue d'une seule station, sans dos, alors qu'une autre station avait une vue dégagée. Un objet réel a été vu de plusieurs côtés et échoue à ce test. Le seuil passe à 93 % pour une pièce large (`WIDE_SINGLE`) et à 65 % en plein air (`OPEN_SINGLE`).
4. **Masque final.** Les petits restes voisins d'une personne s'y ajoutent, puis une cellule de plus autour, sans jamais toucher le bâti.

La grille du fichier couvre tous les points, pour qu'un point lointain ne puisse pas tomber sur un numéro de cellule masquée. Le résultat et ses limites sont décrits dans [les chantiers](06-limites-et-droits.md#masquer-les-silhouettes-de-léquipe-de-relevé).

### Morceaux pour le nettoyage à la main : `pieces_mask.py`

```bash
python pipeline/pieces_mask.py cache app/src/people-mask.bin app/src/pieces-mask.bin app/src/air-mask.bin app/src/speck-mask.bin
```

Le script reprend la séparation du bâti de `people_mask.py`, avec deux retouches :

- **Murs rugueux.** La pierre irrégulière passe d'une colonne de cases à l'autre et cassait les longues verticales. Les murs sont donc aussi cherchés sur une grille élargie d'une case de côté, sans jamais prendre les cases du masque des silhouettes. Seules les étendues d'au moins 300 cases comptent (`ROUGH_CELLS`) : les meubles d'une chambre font eux aussi de longues verticales sur cette grille.
- **Échos.** Un court morceau de mur suspendu en l'air, loin de tout sol ou voûte (moins de 2 000 cases, `ECHO_CELLS`), redevient un morceau.

Le script garde ensuite tous les morceaux, note ceux qui touchent le bâti et ceux qui n'ont rien autour d'eux (`LOOSE_REACH`). Il lit la grille dans `people-mask.bin` pour que les numéros de cases restent les mêmes.

Le fichier ne sert que sur `?nettoyage=1`. Un clic prend la partie du morceau visé à portée du pointeur (réglable, 1,5 m par défaut), et les miettes de 30 cases au plus qui ne touchent rien dans la même boule. Un curseur retire d'un coup les morceaux isolés, et le pinceau ne touche plus au bâti sans `Alt`.

## Ordre de reconstruction

```mermaid
flowchart LR
  A[inventory_e57] --> B[run_all / convert_zone] --> C[publish_manifest]
  C --> D[coarse_points] --> E[air_mask] --> F[speck_mask]
  F --> G[plan_tour] --> I[Déploiement]
  J[modèle en couleurs] --> H[minimap] --> I
  F --> P[people_mask] --> I
```

Pour toute modification postérieure à la conversion, seules les étapes à partir du changement sont à refaire, et le Blob ne bouge pas.

## Modèle en couleurs : `clean_color.py`

```bash
python pipeline/clean_color.py
```

Le modèle en couleurs a été reconstruit depuis le relevé brut : il ignorait le nettoyage fait à la main sur les points. Le script télécharge `nettoyage.json` et retire ce qui tombe dans les cellules nettoyées ou masquées, les petits morceaux qui flottent et les feuilles isolées. Il ne touche ni aux tuiles ni aux grands morceaux du bâti qui sont hors de ces cellules. Il faut `numpy`, `scipy` et Node, avec les dépendances de `app/` installées.

À relancer après chaque nouveau nettoyage à la main, puis déployer : le bouton du site n'agit que sur les points.

## Salles ouvertes : `rooms/`

La salle capitulaire, la tour de l'abbé et le réfectoire des moines ont leur propre modèle, posé dans le grand. Les étapes sont dans [`pipeline/rooms/README.md`](../pipeline/rooms/README.md). `encode_room.mjs` écrit les fichiers d'une salle et son entrée dans `salles.json`.

Le passage aux champs, l'aile ouest, l'angle des galeries, la chambre des cloches, les murs complétés, les toits, les façades droites, les portes et les vitres du grand modèle ont leurs scripts dans [`pipeline/walls/`](../pipeline/walls/README.md).

## L'abbaye reconstruite entière : `whole/`

Quand toute l'abbaye est debout, plus rien ne vient du relevé, sauf le terrain et les plantes. Les murs suivent les mesures du laser ([`plan.py`](../pipeline/whole/plan.py)) ; l'église, le grand réfectoire et la ferme restent ceux d'`eglise.bin`. Étapes et ordre dans [`whole/README.md`](../pipeline/whole/README.md).

Trois minutes environ pour tout refaire, casque compris. Le film à 360° demande ensuite environ une heure sur un Mac récent, une quinzaine d'heures sans carte graphique.
