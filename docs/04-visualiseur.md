# 4. Le visualiseur

Le code tient dans ces fichiers :

| Fichier | Lignes | Contenu |
| --- | --- | --- |
| [`app/src/main.js`](../app/src/main.js) | 3 813 | Rendu, caméra, visite, ciel, interface |
| [`app/src/cloud.js`](../app/src/cloud.js) | 692 | Octree, sélection, chargement, filtres, mémoire |
| [`app/src/music.js`](../app/src/music.js) | 101 | Lecteur audio |
| [`app/src/voice.js`](../app/src/voice.js) | 67 | Voix off de la visite guidée |
| [`app/src/captions.js`](../app/src/captions.js) | 144 | Sous-titres, chiffres animés, cartes, photos et leurs crédits |
| [`app/src/color.js`](../app/src/color.js), `color-shaders.js`, `color-files.js` | 1 243 | Visite en couleurs |
| [`app/src/lens.js`](../app/src/lens.js) | 206 | « Développement » de l'image de l'abbaye reconstruite |
| [`app/src/church.js`](../app/src/church.js) | 126 | Église, galeries, réfectoire et aile ouest reconstitués |
| [`app/src/projet.js`](../app/src/projet.js), `projet-textes.js` | 115 + 95 | Projet 2030 : modèle, versions, textes |
| [`app/src/people.js`](../app/src/people.js), `people-shaders.js` | 419 | Habitants inventés de l'abbaye reconstituée |
| [`app/src/monk.js`](../app/src/monk.js), `dialogues.json` | 708 | Marche d'un moine dans l'abbaye reconstituée, conversations avec les habitants |
| [`app/src/drone.js`](../app/src/drone.js) | 184 | Vol simulé en drone : position à chaque instant, bruit des moteurs, cloche, musique |
| [`app/src/vr.js`](../app/src/vr.js) | 558 | Dans le casque : la visite guidée, en points |
| [`app/src/vr-walk.js`](../app/src/vr-walk.js), `vr-rides.js`, `vr-monk.js`, `headset-scene.js` | 642 + 405 + 288 + 489 | Dans le casque : exploration, visite guidée, vols, peau d'un moine |
| [`app/src/gpu.js`](../app/src/gpu.js) | 42 | Envoi à la carte graphique, sans copie gardée dans la page |
| [`app/historique.html`](../app/historique.html), `historique.css`, `historique.js` | 362 | Page « Historique », à `/historique` : les versions du site, date par date. Images dans `app/src/history/`, prises dans chaque version reconstruite depuis Git. La section `#atelier` montre les images de travail (`atelier-*.webp`) |
| [`app/index.html`](../app/index.html), [`style.css`](../app/src/style.css) | 240 + 753 | Interface |

## Le cycle d'une image

`frame()` s'exécute à chaque rafraîchissement de l'écran :

```mermaid
flowchart TB
  A[requestAnimationFrame] --> B{skipRefresh :<br>ce rafraîchissement compte ?}
  B -- non --> A
  B -- oui --> C[step : déplacer la caméra]
  C --> D[settle : préparer les nœuds reçus, 4 ms au plus]
  D --> E[watchPlace, drawMap]
  E --> F{Plus de 120 ms depuis<br>la dernière sélection ?}
  F -- oui --> G[cloud.update : choisir les nœuds]
  F -- non --> H
  G --> H{Quelque chose a changé ?}
  H -- non --> A
  H -- oui --> I[draw : points, puis passes de rendu]
  I --> J[watchPace, adaptBudget]
  J --> A
```

Sans mouvement ni donnée nouvelle, `dirty` reste faux et rien n'est redessiné. La page ne consomme alors presque rien.

## Du nuage à l'écran : `cloud.js`

### Démarrage : `loadAbbey`

1. Lecture de `manifest.json`, sans cache.
2. Lecture des `metadata.json.gz` des 28 zones, décompressés avec `DecompressionStream`. Certains hébergeurs le font déjà via `Content-Encoding` : la fonction `gunzipIfNeeded` le détecte aux deux premiers octets.
3. Lecture des masques. S'il en manque un, la vue fonctionne quand même : avec un peu plus de bruit pour les deux premiers, sans le bouton des silhouettes pour `people-mask.bin`.

`PointCloud.buildTree` crée ensuite un arbre par zone, en ajoutant les ancêtres vides : les niveaux hauts peuvent ne rien contenir dans une petite zone.

### Choisir les nœuds : `update`

Chaque sélection est une file de priorité sur tous les arbres :

```text
priorité = espacement à l'écran / √distance
```

Elle favorise les surfaces proches, celles que l'œil lit, et qu'aucun mur ne cache. Un nœud est écarté si :

- il est hors du champ de vision ;
- il est caché (`isOccluded`, voir plus loin) ;
- ses points seraient à moins de 1,2 pixel les uns des autres ;
- le budget de points est atteint.

Pour éviter les à-coups, `MAX_NEW_POINTS` limite à 1,5 million les points nouvellement montrés à chaque sélection. Le reste attend la suivante.

### Occlusion : `isOccluded` et `refreshOcclusion`

Toutes les 400 ms, l'image de distances est réduite 16 fois (2 passes de `reducePass`, `OCCLUSION_STEP` = 4) et relue sans bloquer (`readRenderTargetPixelsAsync`). La carte obtenue donne la plus grande distance visible par bloc de 16 pixels. Un bloc presque vide compte comme une ouverture.

Un nœud est caché si, sur toute sa surface à l'écran, la carte montre quelque chose de plus proche que son point le plus proche, à 3 % près et 50 cm près. Seuls les nœuds de profondeur au moins égale à 5 sont testés (`MIN_OCCLUSION_DEPTH`). C'est ce qui permet de consacrer le budget de points à la pièce où l'on se trouve plutôt qu'aux pièces voisines. L'occlusion n'existe qu'en rendu amélioré, et elle est remise à zéro à chaque saut vers un autre lieu.

### Charger : `pump`, `load`, `settle`, `attach`

```mermaid
flowchart LR
  A[queue : vue actuelle] --> C[pump : 24 requêtes à la fois]
  B[warmQueue : lieu suivant] --> C
  C --> D[readNode : disque, sinon réseau]
  D --> E[received]
  E -->|settle : 4 ms par image au plus| F[attach : filtres, géométrie]
  F --> G[Prêt à afficher]
```

- **`concurrency` = 24 requêtes à la fois.** Avec 6, le chargement plafonnait autour de 90 nœuds/s ; avec 24, on mesure environ 300 nœuds/s.
- **`settle`** étale la préparation des nœuds, pour qu'une rafale de données ne fasse pas manquer une image.
- **La file `warmQueue`** ne passe qu'après ce qui est à l'écran.

### Filtres à la lecture : `attach`

Dans chaque nœud reçu, dans l'ordre :

1. **Masques (`dropAirPoints`).** Écarte les points tombant dans une cellule listée.
2. **Points sans voisins (`keepSurroundedPoints`).** Le nœud est découpé en 32³ cellules ; un point dont la cellule et ses voisines contiennent au plus `ISOLATED` (2) points est écarté.
3. **Amas flottants (`floatingCells`).** Jusqu'à la profondeur 8, un amas de moins de 7 cellules, sans contact avec le bord du nœud, est écarté. Au contact du bord, il peut simplement se prolonger dans le nœud voisin.

4. **Silhouettes et trépieds (`moveTracesLast`).** Ces points ne sont pas retirés : ils sont rangés en fin de nœud, et `cleanCount` retient où ils commencent.

Enfin, le shader de sommets rejette les points trop sombres (`uMinTone`), qui sont des échos sur les arêtes : ils ne sont pas retirés des données, simplement envoyés hors de l'écran.

### Masquer les silhouettes : `hideTraces`

Le bouton change la plage dessinée de chaque géométrie (`setDrawRange`), de `keptCount` à `cleanCount` ou l'inverse. Le changement est immédiat, sans rechargement ni transfert. Les nœuds qui arrivent ensuite reçoivent la même plage. Le bouton reste caché si le masque n'a pas pu être lu, et les silhouettes sont visibles par défaut.

### Mémoire : `evict`

Quand les points en mémoire dépassent le double du budget (une fois et demie sur écran tactile), les nœuds invisibles et sans enfant chargé sont libérés, les plus anciens d'abord.

**Ne pas dépasser la mémoire.** Un téléphone ferme sans prévenir une page qui en prend trop, puis la rouvre sur l'accueil. D'où ces règles :
- Rien de ce qui est envoyé à la carte graphique n'est gardé en double dans la page (`gpu.js`). Exception : l'outil de nettoyage, qui relit les points.
- Les sommets du modèle en couleurs sont envoyés une seule fois, et non une fois par type de nombre.
- Quand les couleurs s'affichent, `cloud.rest` libère presque tous les points (`POINTS_AT_REST`) et les images de travail du relevé.
- Si la carte graphique perd son contexte, tout est rechargé.
- La visite note sa position toutes les 2 secondes dans `sessionStorage` (`noteTour`). La note est effacée quand on quitte la page volontairement. Si elle est encore là à l'ouverture, la page a été coupée : l'accueil propose de reprendre au même endroit, avec moins de détail (`cutShort`).
- sur téléphone, seules les deux salles les plus proches sont chargées (`follow` dans `color.js`) : celles où l'on est, à moins de 9 m, ou où la visite va. Elles sont libérées à plus de 14 m, ou quand une autre prend leur place ;
- sur téléphone, l'abbaye reconstruite n'est chargée que si elle va être montrée, et ses habitants que si elle est debout tout entière (`wantChurch`) ;
- `scene.bin` est décodé morceau par morceau pendant le téléchargement, chaque fois au même endroit de la mémoire (`readPieces`, `unpackVertices`) ;
- les 271 000 blocs du nuage de points calculent leur boîte et leur centre à la demande (`Node` dans `cloud.js`) ;
- pendant le chargement des couleurs, un téléphone se contente de 1,5 million de points, puis de 3 millions au plus ;
- si la page est tout de même fermée, une note dans `localStorage` (`colourOpen`) le dit à l'ouverture suivante, qui s'allège pendant sept jours : une seule salle, ombres deux fois moins fines, habitants à la demande. Après trois fermetures, les couleurs attendent qu'on les demande.

Mesuré le 26 décembre 2026 sur un iPhone simulé (page et carte graphique, au plus fort) : 938 Mo avant, environ 600 Mo après ; au repos dans une salle, 460 Mo au lieu de 775

### Taille d'un point

```glsl
gl_PointSize = uSize * clamp(1.5 * uSpacing * uScale / distance, uMinSize, uMaxSize);
```

`uSpacing` vient de `drawSpacing`, l'espacement du descendant visible le plus fin : un parent dont les enfants sont affichés peut garder de petits points.

## Le rendu

Les points sont d'abord dessinés dans une cible hors écran (`target`), avec une texture de profondeur. La suite dépend du mode.

### Mode « Points bruts » : EDL

Une passe (`edl`) assombrit chaque pixel selon l'écart de profondeur avec ses 8 voisins : c'est l'*eye-dome lighting*, sans lequel des points sans couleur restent illisibles.

### Mode « Amélioré », par défaut

Il demande WebGL 2 et `EXT_color_buffer_float`, sinon le bouton est désactivé.

| Passe | Rôle |
| --- | --- |
| `seedPass` | Réunit couleur et distance dans une même texture flottante |
| `fillPass` × 3 (rayons 1, 2, 4) | Comble les trous et cache ce qui transparaît |
| `shadePass` | Calcule normales, éclairage, ombrage de contact, brume et ciel |

**`fillPass`** applique un opérateur de visibilité en espace écran (d'après Pintus et al. 2011, Bouchiba et al. 2017). Un pixel entouré de plus proche que lui sur au moins 3 axes opposés est dans un trou de la surface : il prend la moyenne des voisins les plus proches. Inversement, un point isolé devant tout le reste est considéré comme du bruit. Au plus grand rayon, un point seul dans le vide est effacé.

**`shadePass`** fait tout le reste :

- **Normales :** déduites de l'image de distances, sur 5 pixels d'écart pour ne pas prendre le bruit de mesure pour du relief.
- **Lumière :** `(0,62 + 0,2 nz) × ambiante + 0,4 × max(n·soleil, 0) × soleil`. Il n'y a pas d'ombres portées : il faudrait des surfaces pour les calculer.
- **Ombrage :** arêtes à 1,5 pixel, ombrage de contact à 8 pixels.
- **Grain :** moyenne avec les voisins de la même surface, contre le grain de l'intensité laser.
- **Brume :** `1 − exp(−z / 600)`.
- **Ciel :** dégradé, halo, disque solaire et étoiles, sur les pixels vides.

## Le ciel

- **`sunDirection`** calcule la position réelle du soleil à l'abbaye (46,8303° N, 1,0592° O). Hauteur contrôlée : 66,6° au solstice. Le relevé n'est pas calé sur le vrai nord : ses murs en sont à 19°, contre 13,5° sur le plan des bâtiments (BD TOPO) et sur la photo aérienne de l'IGN. `SURVEY_NORTH` tourne donc le soleil de 5,5° dans le sens des aiguilles d'une montre.
- **`SKY_STAGES`** donne les couleurs selon la hauteur du soleil, à −18°, −6°, 0°, 8°, 25° et 60°, avec interpolation entre deux paliers. La nuit, l'ambiante reste assez forte pour lire le bâtiment.
- **`abbeyHour`** utilise le fuseau `Europe/Paris`, quel que soit celui du visiteur.
- **Par défaut,** un jour d'été, le 21 juin à 12 h 30 (`summerDay`, `SUMMER_HOUR`). Le soleil y est assez haut pour entrer dans le cloître et éclaire à la fois les arcades et le mur nord. Le curseur choisit une autre heure du même jour. Le bouton « Heure réelle » suit le ciel de l'abbaye, rafraîchi chaque minute (`SKY_REFRESH`).

## La visite guidée

### Machine à états : `stepTour`

```mermaid
stateDiagram-v2
  [*] --> next: startTour
  next --> darkening: sans préchargement
  next --> loading: avec préchargement (fondu enchaîné)
  darkening --> loading: fondu au noir, 0,9 s
  loading --> walking: nœuds prêts ou délai dépassé
  walking --> walking: lieu suivant dans la même chaîne
  walking --> next: fin de chaîne, saut ou recherche
```

| Phase | Ce qui se passe |
| --- | --- |
| `next` | Sans préchargement, le fondu au noir commence. Avec, `holdLastPicture` fige la dernière image et le saut a lieu |
| `darkening` | Fondu de `TOUR_FADE` (0,9 s), puis `arriveAtNextPlace` |
| `loading` | Attente des nœuds : au plus `TOUR_MAX_WAIT` (6 s), ou `DISSOLVE_MAX_WAIT` (1,2 s) avec préchargement |
| `walking` | Avance dans les clés, sauf si `held` (pause) ou `reading` (texte détaillé ouvert) |

### Lecture des clés : `placeOnTour`

La position et le regard sont interpolés par une spline de Catmull-Rom entre les clés, une par seconde. La vitesse de défilement s'applique au temps : `tour.time += dt × vitesse / TOUR_SPEED`.

Dans un lieu qui a des plans de coupe (`views`), `viewAt` choisit entre la marche et le plan du moment. Le passage de l'un à l'autre se fait en fondu enchaîné, sans arrêter la voix. `warmNextView` prépare le plan suivant quand la visite montre les points.

### Préparer le lieu suivant : `warmNextPlace`

`WARM_LEAD` (15 s) avant la fin d'une chaîne, le visualiseur calcule les nœuds de la première vue du lieu suivant et les confie à la file `warmQueue`. Le fondu trouve ainsi la pièce suivante en grande partie chargée.

### Situer le lieu : `situate`

Avant chaque lieu, le plan s'affiche en grand pendant `SITUATE_TIME` (3,6 s), avec le point du visiteur et la pièce éclairée. La voix ne commence qu'ensuite (`leaveSituate`). Un saut dans la barre ne le montre pas.

### Montrer ce qui a disparu : `lossAt`, `showNames`

`losses` et `blows`, dans `tour.json`, disent quand l'abbaye reconstruite perd ses parties : basse-cour (1372), toits et voûtes après les trois attaques et vers 1620, nef et galeries après 1790. `colorScene.lose()` les transmet aux shaders (`etape`, `perdu`, `braise`). Seule la pierre rougeoie, jamais le sol. Les noms des bâtiments (`names`) suivent la voix.

### Reprendre à l'instant près

- **Pause :** `tour.held`, rien d'autre ne change.
- **Glisser dans l'image, zoomer ou se déplacer :** le visiteur prend la caméra et la voix continue, voir [Prendre la main](#prendre-la-main--takeover-resumetour). Choisir un lieu quitte la visite : `stopTour` mémorise alors `tourLeftAt` (lieu, instant, position, regard, allure), et le bouton « Reprendre la visite » y ramène.
- **Choix dans « Se rendre à » :** oublie ce point de reprise (`forgetTour`).

### Recherche dans l'étape : `seekTour`, `setupSeek`

La barre fonctionne comme celle d'une vidéo, avec une bulle indiquant l'instant. Elle couvre le lieu en cours, pas toute la visite : `tourClock` donne l'instant dans ce lieu, `stopLength` sa durée.

- À moins de `SEEK_KEEP_PLACE` (6 s) : saut direct.
- Plus loin, en couleurs : fondu enchaîné.
- Sinon : passage par le fondu.
- Au clavier : flèches gauche et droite, ±10 s (`SEEK_KEY_STEP`).

Les boutons de part et d'autre mènent aux lieux précédent et suivant (`jumpTour`). Plusieurs appuis s'additionnent.

### Champ de vision

Pendant la visite, le champ s'élargit jusqu'à 115° horizontaux (`TOUR_WIDTH`), plafonnés à 100° verticaux (`TOUR_MAX_FOV`), avec une transition douce. En visite libre, il revient à 70° (`NORMAL_FOV`).

## Le préchargement

`?precharger=1`, sur ordinateur uniquement, propose de télécharger la visite à l'avance.

1. **`tourNodes`** rejoue la visite sans rien charger : toutes les 2 clés (`PRELOAD_KEY_STEP`), il liste les nœuds qu'il faudrait, avec une marge de budget de 1,5 (`PRELOAD_MARGIN`), puisque les murs laissent de la place pour du détail supplémentaire.
2. **`offer`** compare à ce qui est déjà conservé, et annonce le volume et la place disponible. La vérification se fait nœud par nœud, 64 à la fois (`PRELOAD_CHECKS`) : Chromium refuse de lister d'un coup un cache de cette taille (`Operation too large`).
3. **`download`** télécharge à 12 requêtes simultanées (`PRELOAD_PARALLEL`), avec 4 essais par nœud, dans le Cache Storage `grainetiere-points-1`, et demande un stockage persistant.
4. Pendant la visite, `readNode` regarde d'abord dans ce cache. Le fondu au noir devient un fondu enchaîné.

Le préchargement se relance sans perte : seuls les nœuds manquants sont demandés. Après un changement de parcours, le volume annoncé change. Le volume dépend aussi de la taille de la fenêtre : 4,04 Go en 1512 × 860, calculés sans téléchargement complet.

Si le navigateur refuse son espace de stockage (navigation privée, cache abîmé), `showStoreFailure` l'explique et propose d'effacer la visite gardée. La visite reste possible par le réseau.

## La fluidité

**Rythme régulier (`skipRefresh`).** Sur un écran rapide (rafraîchissement sous 12 ms), une image sur deux seulement est calculée. Une image régulière à 60 i/s paraît plus fluide qu'un rythme variable autour de 100.

**Allègement automatique (`watchPace`, `lightenLoad`), sur ordinateur et en marche seulement.** Toutes les 180 images (`LATE_WINDOW`), si plus de 4 % sont en retard (`LATE_SHARE`), le budget baisse de 15 % jusqu'à 12 millions (`DESKTOP_MIN_BUDGET`), puis la résolution baisse jusqu'à un ratio de 1 (`MIN_PIXEL_RATIO`). Choisir le détail à la main, par le curseur, `?detail=` ou le profil Détaillé, désactive cet allègement.

**Mobile (`adaptBudget`).** De 2 à 8 millions de points (`TOUCH_BUDGET`, départ à 5) : le budget baisse de 20 % sous 22 i/s et monte de 15 % au-dessus de 40 i/s.

**Interface.** `setText` ne touche la page que si le texte a changé, et le plan n'est redessiné que toutes les 100 ms (`MAP_EVERY`).

> **Mesures en navigateur :** une fenêtre masquée ou hors de vue limite la page à 1 image/s. Les mesures de fluidité n'ont de sens qu'avec la fenêtre visible.

## L'interface

### Accueil

Trois colonnes, une par abbaye : « L’abbaye d’aujourd’hui » (visite guidée, vol en drone, exploration libre), en bleu « L’abbaye reconstruite » (dans la peau d’un moine, vol en drone, exploration libre) et, en rouge cuivre, « Le Projet 2030 » (visite guidée, vol en drone, exploration libre). Un clic suffit. La visite guidée démarre en couleurs, avec la voix et sans musique. Le reste se règle ensuite dans le menu. Ce clic sert aussi à autoriser le son, ce que les navigateurs exigent. Avec un casque, chaque colonne a aussi ses boutons « Dans le casque » (voir plus bas).

La visite guidée attend les couleurs 10 s au plus (`COLOR_HEAD_START`), pour que le vol d'ouverture se fasse en couleurs. Un visiteur qui se déplace entre-temps n'est pas interrompu.

« Accueil », en bas du menu, ramène à cet écran (`openWelcome`) : le vol, la visite et l'abbaye reconstruite s'arrêtent. La visite guidée retient l'étape où elle en était et propose de reprendre là ou au début.

### Prendre la main : `takeOver`, `resumeTour`

Glisser dans l'image, se déplacer ou zoomer donne la caméra au visiteur (`tour.free`). Un simple clic ne fait rien. La voix continue, et la visite garde le compte de l'endroit où en est le guide. À la fin du lieu, le récit attend.

« Reprendre la visite » ramène au guide : en glissant s'il est à moins de 3 m (`GLIDE_REACH`), sinon par le fondu, et au lieu suivant si le récit était fini. Choisir un lieu dans « Se rendre à » quitte la visite (`stopTour`).

### Rester avec la voix : `catchUpWithVoice`

Sur un appareil qui rame, le son avance plus vite que l'image. La caméra rattrape alors son retard, pour montrer ce qui est dit.

### La barre et le menu : `showMenu`, `setupVisits`

Deux règles, les mêmes sur ordinateur et sur téléphone :

- **La barre (`#bar`)** ne montre que ce qui sert à la visite en cours. Pendant la visite guidée : pause, avancement, lieu précédent et suivant. En exploration libre : « Aujourd'hui » ou « Reconstruite », et « Se rendre à ». La classe `touring` de la page choisit.
- **Vitesse** : 10 m/s par défaut en exploration libre (`FREE_SPEED`), 1,6 m/s dans le casque (`WALKING_SPEED`), 0,6 m/s en visite guidée (`TOUR_SPEED`).
- **Le menu (`#menu`)** contient tout le reste, en trois groupes : changer de visite, son et textes, image et vitesse. C'est un panneau au-dessus de son bouton sur ordinateur, une feuille en bas de l'écran sur téléphone. Il se ferme par la croix, Échap ou un clic dans l'image.

Les visites y sont rangées comme à l’accueil, en deux sections, une par abbaye. « Se rendre à » ne liste que les lieux de l’abbaye affichée (`listPlaces`).

Le même bouton « Menu » ouvre le même menu pendant le vol en drone et dans la peau du moine. Il n'y propose que les visites, car ces modes ont leurs propres boutons ; « Explications » y est masqué pendant le vol. La visite en cours est marquée (`aria-current`).

Les réglages en oui ou non sont des interrupteurs (`.switch`) : leur nom ne change jamais, seul leur état change (`aria-pressed`).

| Dans la barre | Fonction |
| --- | --- |
| `#tour-pause`, `#tour-progress` | Pause et reprise, barre de recherche, lieux précédent et suivant |
| `#tour-resume` | Revenir au guide après avoir pris la main ou quitté la visite |
| `#whole-off`, `#whole`, `#whole-projet` | L'abbaye d'aujourd'hui, reconstruite ou du Projet 2030, sans bouger si l'on est déjà en couleurs |
| `#project-version` | Dans le Projet 2030 seulement : nef seule, ou avec le transept et le chœur |
| `#goto` | Se rendre à : vue d'ensemble, lieu de visite, partie reconstruite ou zone du relevé |
| `#map-open` | Plan en grand, quand le petit n'a pas la place d'être affiché |
| `#stations` | Au-dessus de la barre : positions de scanner de la zone, nommées selon leur place (`viewpointsOf`) |

| Dans le menu | Fonction |
| --- | --- |
| `#visits` | Aujourd’hui : visite guidée, drone, exploration libre, casque. Reconstruite (`#visits-rebuilt`) : moine, drone, exploration libre, casque. Projet 2030 (`#visits-projet`) : visite guidée, drone, exploration libre |
| `#voice`, `#subtitles-toggle` | Voix off et sous-titres |
| `#mute`, `#music-tools` | Musique. Le morceau et le volume apparaissent quand elle joue, sauf sur un écran tactile |
| `#story-toggle` | Explications : texte court, texte détaillé à la demande. Le texte détaillé suspend la visite |
| `#color`, `#color-quality` | Couleurs, et leur qualité sur ordinateur |
| `#people` | Habitants, dans l'abbaye reconstruite seulement |
| `.speed` | Vitesse, aussi à la molette ou avec + et − |
| `#sky-box`, `#hide-traces`, `#fine-settings` | Dans le relevé laser seulement : lumière du ciel, silhouettes et trépieds, réglages fins repliés (profils, rendu, points, `#stats`) |
| `#guide-open`, `#menu-open`, `#credits-open` | Aide, accueil, crédits |

Sur un écran étroit, tablette droite comprise, l'avancement ou « Se rendre à » occupe sa propre ligne, au-dessus des boutons.

### La fin de chaque visite : `showEnding`

À la fin de la visite guidée ou d'un vol, et quand on quitte le moine, la carte `#ending` propose d'abord la visite équivalente de l'autre abbaye, puis les autres choix (`endTour`, `endFlight`, `endWalk`). Si les couleurs manquent, rien de l'abbaye reconstruite n'est proposé.

### Profils (`PROFILES`)

| Profil | Millions de points | Taille des points | Relief |
| --- | --- | --- | --- |
| Fluide | 8 | 1,1 | 0,9 |
| Équilibré, par défaut | 16 | 1 | 1 |
| Détaillé | 28 | 0,9 | 1,2 |

Bouger un curseur à la main désélectionne le profil.

### Titre du lieu : `showPlaceTitle`

Centré à l'écran pendant 5 s (`PLACE_TITLE_CENTERED`), puis décalé en haut à droite pendant 5 s (`PLACE_TITLE_ASIDE`), puis effacé.

### Aide : `GUIDE_STEPS`, `setupGuide`

Six fenêtres au plus pointent les commandes toujours visibles, et celles qui ne sont pas à l'écran sont sautées. Le menu, lui, se passe d'explication. L'aide met la visite en pause et la relance en sortant.

### Où est-on : `placeAt`, `watchPlace`

Le lieu courant est celui du point de parcours le plus proche, ou de la station la plus proche pour les pièces hors parcours (`OFF_TOUR_ZONES`). La hauteur compte double, car les étages sont proches. Le changement n'est retenu qu'après deux relevés identiques, pour éviter le clignotement le long d'un mur.

### Déplacements

| Action | Commande |
| --- | --- |
| Regarder | Glisser dans l'image |
| Avancer, reculer, décaler | Touches Z, Q, S, D sur clavier AZERTY (W, A, S, D en QWERTY), ou flèches |
| Monter, descendre | E et A (Q en QWERTY), ou Page précédente et Page suivante |
| Accélérer | Maj, ×4 |
| Sur écran tactile | Un doigt pour regarder, deux doigts pour avancer (pincer) et se déplacer (glisser) |

`event.code` désigne la touche physique, quel que soit le clavier.

### Mémorisé dans le navigateur (`localStorage`)

`musicVolume`, `voiceOff`, `colorOff`, `colorQuality`, `storyOpen`, `subtitles` et `guideSeen`.

### Le plan : `map-places.js`, `setupMap`, `goToOnMap`

- **Lieux :** `MAP_PLACES` donne, pour l'abbaye d'aujourd'hui et pour la reconstituée, l'emprise de chaque lieu dans l'axe des bâtiments, d'après le plan du laser. Son contour sur le plan est l'enveloppe de ce bloc (`drawPlaces`) ; les plus proches passent devant.
- **Choisir :** au survol, le lieu s'éclaire et son nom s'affiche ; un clic y mène. Au doigt, un premier appui montre le nom et « Y aller » confirme. Pendant la visite guidée, le plan ne mène nulle part, pour qu'un clic égaré ne l'interrompe pas.
- **Aujourd'hui, Reconstruite, Projet 2030 :** trois boutons, sur le plan en grand seulement. Ils ne changent que le plan ; le monde affiché change au clic sur un lieu. Le petit plan montre toujours l'abbaye affichée, que l'on change dans la barre.
- **Arrivée :** `view` quand il est donné, sinon le début de l'étape de la visite. Chaque pièce de l'abbaye reconstruite est un lieu (`THEN`), avec son texte dans `main.js`.
- **En grand :** le même plan, déplacé dans une fenêtre (`#map-dialog`).

### Musique : `music.js`

Lecture dans un ordre aléatoire, à la suite. Le volume passe par un `GainNode` car iOS ignore `audio.volume`. La musique se coupe quand l'onglet est masqué et reprend ensuite. Les quatre morceaux ont le même volume perçu et donc le même gain, 0,6.

### Visite en couleurs : `color.js`

Un second modèle, en triangles, remplace les points par défaut. Le bouton « En couleurs », dans la barre et dans le menu, ramène aux points, et ce choix est retenu. Il partage le repère du relevé : le parcours, la voix et le plan ne changent pas.

- **Où :** les 15 lieux de `COLOR_PLACES` ([`color-files.js`](../app/src/color-files.js)), la vue d'ensemble et les salles de `COLOR_ROOMS` : la boutique, la salle Saint-Benoît, la salle capitulaire, le réfectoire des moines et les trois niveaux de la tour de l'abbé. Ailleurs, le modèle est sombre et troué, et la visite revient aux points. L'outil de nettoyage et l'ancienne visite en points du casque gardent toujours les points.
- **Salles ouvertes** (salle Saint-Benoît, boutique, salle capitulaire, passage aux champs, tour) : leur modèle, habillé avec des photos, prend place dans le grand (`openRoom`), qui s'efface dans les `creux` donnés par `salles.json` (seize au plus, `MAX_HOLES`). On les voit donc aussi depuis le cloître, par les portes ouvertes, et en drone. Leur mobilier, comme l'entrée de la boutique, est un modèle à part (`avec` dans `salles.json`), ajouté juste après la salle. Leurs couleurs sont remises à la lumière de l'instant par `ROOM_FRAGMENT`. La boutique s'efface quand le grand réfectoire reconstitué, qui occupe la même place, est debout. Une salle ouverte dont les fichiers manquent reste en points. Ce qui porte `aujourdhui` dans `salles.json` (la salle Saint-Benoît et le mobilier de la salle capitulaire) s’efface dans l’abbaye reconstruite (`isOfToday`), où un aménagement ancien le remplace ; `creuxAncien` dit alors ce que le grand modèle doit y perdre, et `nu`, les endroits des murs où la pierre recouvre icônes et tableaux.
- **Salles fermées** : une salle sans `creux` s'affiche seule, sans éclairage calculé. Il n'y en a plus, mais le code le permet encore.
- **Murs droits :** les façades sont des plans calés sur le laser, habillés d'une image de leurs vraies pierres, `murs.jpg` (une vignette par mur, `murs` dans `scene.json`, réduite de moitié sur écran tactile). Les autres pierres prennent `pierre.jpg`, un échantillon répété. Matières : à partir de 10, le numéro du mur ; 8 et 9, le bois et la pierre taillée des portes, qui restent dans les `creux`.
- **Verre :** les parties `verre*` de `scene.json`, transparentes et sans ombre (`GLASS_FRAGMENT`) : une teinte légère, un reflet pâle en biais et le ciel vu de côté. Pas de barres dans les vitres de la salle capitulaire, de la salle Saint-Benoît et de la boutique : il n'y en a pas sur place.
- **Passage :** `watchColor`, dans `main.js`, décide à chaque image. Le changement tombe sous le fondu de la visite guidée quand il y en a un, sinon il a son propre fondu.
- **Chargement :** environ 40 Mo, téléchargés après le clic d'accueil, sauf si le visiteur était revenu aux points. Si le modèle tarde, la visite commence dans les points et passe aux couleurs quand le modèle est prêt. En cas d'échec, elle continue dans les points avec un message. Les parties reconstituées suivent, puis les salles ; tant que l'une manque, elle reste en points.
- **Abbaye reconstruite :** `lens.js` reprend l'image une fois dessinée : ombre douce là où les choses se touchent, rayons de soleil dans la nef, le chœur et le réfectoire, halo autour des clartés, contraste, et rebouchage des fentes entre deux morceaux. Sur téléphone et en qualité « Fluide », ni ombre douce ni rayons. Le relief des pierres, des carreaux et du bois est calculé dans `color-shaders.js` (`RELIEF`).
- **Soleil de l'abbaye reconstruite :** celui du 28 septembre à 15 h (`AUTUMN_LIGHT`), 39° de hauteur, qui entre par les grandes fenêtres du sud. La lumière intérieure enregistrée par `lightbake.py` garde le soleil d'été.
- **Soleil fixe de l'abbaye d'aujourd'hui :** celui du jour d'été par défaut, dont les ombres sont calculées une fois au chargement. La lumière du ciel est enregistrée dans le modèle ; `CIEL` et `FOND`, dans `color-shaders.js`, règlent la clarté des ombres. Le panneau de réglages, qui n'agit que sur les points, est masqué en couleurs.
- **Qualité (`DETAILS`, `setDetail`) :** « Fluide » dessine moins de pixels. « Auto » en retire quand l'image saccade et en rend quand elle est à l'aise, sans remonter au-dessus de ce que la machine n'a pas tenu. « Haute » suit la finesse de l'écran et dessine 1,5 fois plus de pixels dans chaque sens, au plus 9 millions, remplace chaque feuille par trois plus petites et épaissit l'herbe ; rien n'est retiré, sauf si l'image devient inutilisable, auquel cas retour à « Auto » avec un message. Le choix n'est pas proposé sur écran tactile.
- **Arbres et haies :** de vrais arbres, avec tronc et branches, faits avec EZ-Tree (`addTrees`, `pipeline/trees`). Chaque modèle est répété à la place et à la taille mesurées par le laser. Il ne reste de feuilles isolées qu’au ras du sol et sur les murs, et celles des murs disparaissent dans l’abbaye reconstruite (`clearWalls`). Un téléphone n’en dessine que 55 % (`PHONE_LEAVES`).
- **Fichiers absents :** sans les trois fichiers de `app/src/color/`, le bouton n'apparaît pas.

### Ses habitants : `people.js`

125 figures, visibles seulement avec l'abbaye reconstituée entière : moines, convers, voyageurs, villageois, moutons, âne et poules. Elles prient, chantent, lisent, écrivent, cuisinent, jardinent, marchent ou se reposent.

- **Visages et mains :** 12 visages tirés au hasard dans les formes du corps humain MakeHuman (CC0), avec leur peau. Les yeux ont un iris, une pupille et un reflet.
- **Cheveux et barbes :** la même surface dessinée plusieurs fois, un peu plus loin à chaque fois et avec moins de mèches (`COATS`, 16 couches de près, 9 sur téléphone).
- **Mouvement :** calculé dans le shader (`people-shaders.js`), d'après l'heure et le métier de chacun. Un marcheur suit un chemin échantillonné tous les 35 cm.
- **Bouche :** la mâchoire tourne sous les oreilles, d'après la part que chaque point du visage en suit (`mouths.mjs`). Les dents et la langue sont peintes sur une petite pièce derrière les lèvres. Seules les têtes les plus fines ont une bouche qui s'ouvre : celui à qui on parle garde la sienne à toute distance.
- **Lumière :** six valeurs par lieu, calculées d'avance, une ombre portée autour de l'œil et une tache sombre sous les pieds.
- **Cadence :** la page se redessine jusqu'à 30 fois par seconde tant qu'une figure est en vue. Sinon, elle reste au repos comme avant. La mesure de fluidité en tient compte (`QUALITY.idle`).
- **« Habitants » :** cet interrupteur apparaît dans le menu, dans l'abbaye reconstruite. Si l'appareil demande moins d'animations, les figures restent immobiles.

### Dans la peau d'un moine : `monk.js`

Une marche à hauteur d'homme (1,60 m) dans l'abbaye reconstituée. Le module et sa carte (`marche.bin`, 540 Ko) ne se chargent qu'avec ce mode.

- **Marcher :** Z, Q, S, D ou ↑ ↓, Maj pour presser le pas, ← → pour tourner. Les commandes restent affichées 40 secondes, hors conversations (`MONK_HINT`). Après 10 secondes de marche sans parler à personne ni utiliser Maj, un rappel la montre, deux fois au plus (`REMINDER`). Un clic dans l'image capture la souris pour tourner la tête, Échap la libère. Sur écran tactile, un rond à gauche pour marcher et un doigt pour regarder.
- **Obstacles :** `Floor` donne la hauteur du sol tous les 10 cm, et rien là où se dresse un mur, une table ou une haie. Le moine glisse le long des obstacles et contourne les gens. S’il bute contre un poteau ou manque une porte de peu, il cherche seul le court détour qui mène devant lui (`findDetour`). On sort par le portail ouest, l’église, le passage aux champs et la salle commune. Les marcheurs s'arrêtent devant lui. La carte a quatre niveaux de sol : `Floor.level` garde celui qui est à moins de 75 cm sous les pieds. On monte ainsi l'escalier de la tour, le long de l'église et du dortoir, sans saut d'un étage à l'autre.
- **Bruit des pas (`steps.js`) :** sept sols, chacun avec six bruits qui ne se répètent jamais deux fois de suite : dalles, carreaux, bois, gravier, herbe, terre du potager, paille. S'y ajoute le frottement de la coule. Le lieu répond : rien dehors, un peu dans les pièces, davantage sous les galeries et au réfectoire, longuement dans l'église. La carte donne la matière et la résonance sous chaque pas (`Floor.underfoot`). L'écho est calculé, pas mesuré sur place.
- **Parler :** à moins de 2,70 m d'une personne en vue, un bouton « Parler à… » apparaît (touche E). 76 personnages répondent à deux ou trois questions ou affirmations écrites, au choix (touches 1 à 4). Tous parlent de vive voix. Au réfectoire, on chuchote. On quitte la conversation en marchant, d'un clic dans l'image, par la croix ou par Échap ; « Prendre congé » (`farewell`) ajoute un mot d'adieu. Les autres se taisent et répondent d'un signe, décrit par une phrase : le chœur pendant l'office, le lecteur et quatre moines à table, celui qui prie devant l'autel.
- **« Qui rencontrer ? » :** la liste des 76 personnages, rangée par lieu, ouverte au lieu où l'on est. Un clic mène auprès d'eux.
- **Corps :** en baissant les yeux, on voit la coule du moine et son ombre (`people.embody`).
- **Textes :** `dialogues.json`. Ce qui est entre parenthèses au début d'une réplique est un geste, écrit mais jamais enregistré. `voice` est la voix prévue. `who` est le rang du personnage dans `cast.py` ; `from`, l'endroit où se placer quand un objet le cacherait. Les personnages et leurs paroles sont inventés. Les faits viennent des textes des lieux et de la Règle de saint Benoît.
- **Lèvres :** `lips.json` donne 25 fois par seconde l'ouverture de la bouche et l'arrondi des lèvres, tirés du son de chaque réponse (`make_lips.py`). `moveLips` suit l'heure de l'enregistrement ; son coupé, les lèvres bougent quand même le temps de la lecture.

**Attention :** ajouter ou retirer quelqu'un au milieu de `cast.py` décale les rangs `who`. Changer une réplique demande un nouvel enregistrement, facturé. `make_dialogues.py` compte les caractères sans rien enregistrer. Un geste comme « (Tout bas.) » dans le salut d'un personnage fait chuchoter toutes ses réponses.

### L'abbaye reconstituée : `church.js`

**Entière ou par parties.** La visite guidée relève un bâtiment à la fois, sur le relevé d'aujourd'hui (`eglise.bin`). Le vol, la promenade et l'exploration montrent l'abbaye entière : un modèle à part (`abbaye.bin`, `pipeline/whole`), aux mesures du laser.

- **Ce qui s'efface alors :** tout le relevé, dans la zone `dans` des shaders. Il ne reste que le terrain et les plantes, et le terrain s'arrête sous les bâtiments (texture `emprise`).
- **Quand la voix raconte les destructions :** chaque partie perdue laisse réapparaître le relevé au même endroit (`perte`, `perdu`).
- **Tuiles (`tiles.js`) :** 69 511 tuiles creuses, posées une à une d'après `abbaye.bin`. Les proches sont en volume, les lointaines sont peintes dans la même disposition. Dans le casque, seules celles à moins de 17 m sont en volume.
- **Lumière :** `oeil()`, dans les shaders, répète `eye()` de `light.py` : les changer ensemble. Chaque pièce a son exposition (`rooms`, lue par `roomAt`). Une pièce oubliée dans `rooms_of.py` paraît noire.

Ce qui suit décrit les parties relevées une à une.

Sa pierre a la teinte médiane des murs relevés et reprend leur vraie maçonnerie (`pierre.jpg`). La galerie ouest et la façade est, qui sont les vraies, prennent alors le même dessin de pierre et la même clarté (`STONES`, partagé par les deux shaders). Sous les galeries, la lumière du ciel est ramenée au même gris sur les quatre côtés.


L'église, les galeries sud, est et nord du cloître, le grand réfectoire et l'aile ouest (cellier, hôtellerie, entrée, cuisine). S’y ajoutent la salle capitulaire vide de son mobilier actuel et la salle Saint-Benoît en salle commune chauffée. Une hypothèse, tirée du même projet que le modèle en couleurs et dans le même repère, sauf l'aile ouest, bâtie ici (`pipeline/walls`). Ce qui a été bâti ici : l'aile ouest et ses pièces, l'angle des galeries nord et ouest, le toit de la salle Saint-Benoît, la chambre des cloches, et, d'après un dessin de restitution de 2026, les toits pointus des deux tours rondes et l'étage de l'aile est. Le plan suit les murs relevés, les hauteurs de l'église viennent de gravures anciennes, les arcades de la galerie ouest, le reste est supposé. Une seule partie se relève à la fois, celle dont parle la voix (`choose`), sauf en drone et avec le bouton « Abbaye reconstruite » (`#whole`, et `#enter-whole` à l'accueil), qui relève tout (`all`) et laisse le visiteur s'y promener librement ; le même bouton rend les ruines.

- **Quand :** pendant les plans marqués `church` du cloître, du grand réfectoire, de la nef et de la croisée, que le visiteur ait pris la main ou non. Elle disparaît quand la voix raconte les démolitions. Hors de la visite, on y va par « Se rendre à », groupe bleu : elle reste debout jusqu'au choix suivant ou au départ de la visite. La mention `#church-note` (`REBUILT_NOTES`) reste affichée tant qu'elle est debout, et la voix le dit aussi.
- **Ce qui s'efface d'aujourd'hui :** au-delà du masque, des zones écrites dans les shaders : `ouest` (l'aile ouest), `angle` (la cuisine et buanderie moderne, avec les galeries), `combles` (le toit bas de Saint-Benoît) et `haut` (les toits des deux tours et de l'aile est), seulement quand tout est debout. `recule` y décale de 38 m les arbres qui cachent la façade ouest, et retire ceux qui cachent le réfectoire quand tout est debout. `gone`, `corner`, `roofs` et `heights`, dans `fly_drone.py`, répètent ces zones : les changer ensemble.
- **Comment :** `watchChurch`, dans `main.js`, appelle `raiseChurch`. Un masque retire les ruines, les feuillages et l'herbe qu'elle recouvre, et les ombres sont recalculées.
- **Où elle manque :** dans le relevé laser, un message la signale. Dans la visite guidée au casque, qui montre l'abbaye d'aujourd'hui, la voix en parle sans la montrer.
- **Lumière :** `roomAt` dit dans quelle pièce est la caméra, et `CHURCH_EXPOSURE` règle l'exposition.
- **Chargement :** 9,7 Mo après les salles, puis 3,2 Mo pour les habitants. Sur téléphone, seulement quand on va les voir.

### Dans le casque : `vr-walk.js`, `vr-rides.js`, `vr-monk.js`, `headset-scene.js`

Fait pour un Oculus Quest 2, depuis le navigateur du casque. Quatre façons de visiter :

| Bouton | Abbaye | Ce que c'est |
| --- | --- | --- |
| Visite guidée | Aujourd'hui | La voix emmène de lieu en lieu, environ 22 minutes (`Guided`) |
| Dans la peau d'un moine | Reconstruite | On marche, sans voler, et on parle avec les habitants (`HeadsetMonk`) |
| Vol en drone | Les deux | Une vidéo tout autour de soi, calculée d'avance (`Flight`, `Film`) : 1 min 52 et 4 min 06 |
| Exploration libre | Les deux | On marche à hauteur d'yeux ou on vole ; les murs arrêtent le marcheur, les habitants aussi |

| Manette | En exploration | En visite guidée et en vol |
| --- | --- | --- |
| Stick gauche | Marcher vers où l'on regarde ; avec la gâchette, plus vite | |
| Stick droit, à gauche ou à droite | Tourner en continu, d'autant plus vite qu'on pousse (`TURNING`, 90° par seconde au plus) | Pareil |
| Stick droit, vers le haut puis vers le bas | S'envoler, redescendre | |
| Gâchette | Aller plus vite | Pause, reprise |
| A, B | Lieu suivant, lieu précédent (`ROUND`) | Lieu suivant ou précédent ; en vol, 10 secondes plus loin ou en arrière |
| X | Où suis-je ? | Pareil |
| Y | Ouvrir ou fermer l'aide des boutons | Pareil |
| Clic du stick droit | Musique | Son |

Dans la peau d'un moine, le stick gauche marche et la gâchette gauche presse le pas. A ou la gâchette droite : parler à la personne devant soi. Pour répondre, viser une phrase avec la manette droite puis presser la gâchette, ou la choisir au stick droit puis presser A. B : prendre congé ; hors conversation, aller trouver la personne suivante. X, Y et le clic du stick droit ne changent pas.

- **Le moine :** `HeadsetMonk` prolonge `Monk` (`monk.js`) : mêmes voix, mêmes lèvres, mêmes gestes, mêmes phrases. Il lit les textes écrits dans la page et les dessine sur un panneau posé sous le visage de l'habitant. En baissant les yeux, on voit son propre habit. S'éloigner met fin à la conversation.
- **L'aide :** une pastille « Y aide » reste en bas à droite du regard (`Badge`). La fenêtre qu'elle ouvre reste jusqu'au prochain appui.
- **Le menu :** dans le navigateur d'un casque (`WORN_BROWSER`), l'accueil et le menu ne montrent que ces boutons. « Menu complet : non prévu pour le casque, peut ralentir » rend le reste, dont l'ancienne visite en points (`vr.js`).
- **Deux modèles à part :** celui de la page est trop lourd pour un casque qui dessine deux images 72 fois par seconde. `casque.bin` (abbaye reconstruite) et `casque-aujourdhui.bin` ont les couleurs et la lumière déjà calculées. Un seul est chargé à la fois, en entrant dans le casque.
- **Les refaire :** voir [Le pipeline](03-pipeline.md), après tout changement des fichiers de `app/src/color/` ou des masques de `color-shaders.js`.
- **De près, de loin :** le modèle est coupé en carrés de 13 m. Chacun est allégé seul, sans toucher à ses bords : sinon des trous s'ouvrent entre un carré proche et un carré lointain.
- **Les étages :** aujourd'hui, le plan des sols a trois niveaux (`STOREYS`), pour monter dans les tours et à l'étage de la galerie.
- **Si le casque peine :** sous 80 % des images attendues pendant 5 secondes, `spare` retire dans l'ordre l'herbe, des feuilles, des arbres, des détails, puis des habitants.
- **Les vols :** les dessiner en direct ralentissait trop le casque. Les films ne sont pas dans le dépôt : ils sont sur le Blob, à côté des points, dans `vols/`. Leurs boutons n'apparaissent que si le film y est. Musique, moteurs et cloche viennent de la page et suivent l'heure du film. Le film n'est pas en relief : les deux yeux voient la même image.
- **La netteté des vols :** 5760 points tout autour, en H.265. Le casque essaie vraiment chaque film, du plus fin au plus ancien, et passe au suivant s'il ne peut pas le lire (`Film.next`) : `-2.mp4`, puis `-2.webm`, les mêmes images en 4096 points et en VP9, puis les premiers films. La dernière ligne de l'aide (bouton Y) dit lequel passe. Si le casque sait le faire (WebXR Layers), il affiche le film lui-même, derrière les panneaux (`Film.lay`) : plus net, et rien à recopier à chaque image. Sinon, le film est peint sur une sphère.
- **Dit clairement :** un panneau rappelle à l'entrée de l'abbaye reconstruite, et sur le bouton X, que c'est une interprétation.
- **Vérifié sur un vrai Quest 2 :** l'exploration de l'abbaye reconstruite, par le responsable du projet. Le reste n'a été essayé que dans un casque simulé.

### Le vol en drone : `drone.js`

Trois vols simulés, vus par la caméra d'un drone de course : dans l'abbaye d'aujourd'hui, dans l'abbaye reconstruite et dans le Projet 2030. Chacun se lance à part. Le trajet est calculé d'avance par [`fly_drone.py`](03-pipeline.md#le-vol-en-drone--fly_dronepy).

- **`startDrone`, `leaveDrone`** : entrent en vol et en sortent. La visite guidée s'arrête, les panneaux s'effacent (classe `flying`), les couleurs sont activées. En quittant, on reste où est le drone, l'horizon à plat.
- **`stepDrone`** : avance dans le tour en cours, place et penche la caméra. Le drone attend sur place tant que les couleurs ou les parties reconstituées ne sont pas chargées.
- **Tout est debout dans le vol reconstruit**, contrairement au reste de la visite : `watchChurch` demande `all`. La mention « interprétation » reste affichée, réduite à son titre.
- **`roomAt`** dit à quelles secondes le drone est dans la boutique. Il ne sert que si elle redevient une salle fermée.
- **`DIM_PLACES`**, dans `color.js` : l'exposition sous les voûtes du passage aux champs et de la salle capitulaire, et en haut de la tour de l'abbé.
- **`nameAt`** : le nom de la pièce traversée, toujours affiché au-dessus de la barre (`#drone-place`). Rien au-dehors.
- **`climbAt`** : le tour fini, le drone monte en 7 s à 46 m, face à toute l’abbaye, et y reste. Trois secondes plus tard, les choix de fin s’affichent en bas de l’image.
- **`Motors`** : le bruit des moteurs est fabriqué par le navigateur, sans fichier son.
- **`Score`** : la musique du vol, calée pour que son final accompagne la montée, quel que soit le vol. Elle suit le curseur, et « Son » la coupe avec les moteurs. La musique du site s'arrête pendant le vol et reprend ensuite.
- **`bellAt`, `ringBell`** : la cloche se balance (`cloche`, dans `CHURCH_VERTEX`) à l'heure du vol, et `cloche.mp3` part à chaque bout du balancement, plus fort de près. Pause et « Son » la font taire.
- **`seekFlight`** : le curseur couvre le vol en cours. On peut le glisser en vol, en pause ou après la fin ; le vol attend tant que le doigt est posé.
- **Clavier** : Espace met en pause, les flèches gauche et droite reculent et avancent de 5 secondes, Échap quitte. Si le système demande moins d'animations, le drone ne penche pas.

### Le Projet 2030 : `projet.js`, `projet-textes.js`

Une troisième abbaye : celle d'aujourd'hui, plus ce que ses architectes proposent d'y ajouter. Le modèle est bâti par [`pipeline/projet/`](../pipeline/projet/README.md).

- **Trois états :** `stateOf`, dans `main.js`, dit dans quelle abbaye on est. Le projet est une entrée de `REBUILT`, avec deux versions : `projet` (nef seule, le choix du dossier du projet, soumis pour étude à la direction régionale des affaires culturelles début 2025) et `projet2` (transept et chœur aussi).
- **Dans les shaders :** `restit` est négatif (−1, −2). Les murs d'aujourd'hui restent donc tels quels. `projet()` retire le sol et les plantes sous les nouveaux sols, `ote()` les gravats, `baisse()` assombrit l'ancien là où un toit le couvre (texture 3D `ombrage`).
- **Chargement :** 2,6 Mo, à la première demande (`wantProject`), sur téléphone comme sur ordinateur.
- **Exposition :** `exposureAt`, d'après la lumière calculée de chaque pièce (`expo` dans `projet.json`).
- **Vol et visite guidée :** le moteur du drone, avec deux trajets de plus (`projet`, `projet-visite`, voir `LAPS_HERE`). La visite avance au pas, sans moteurs ni musique propre, avec son texte au bas de l'image (`saidAt`). Une seule piste, `voice/projet-visite.mp3`, est calée sur toute la visite : `followGuide` accorde les deux, et lui seul lance ou arrête cette voix. `followVoice`, qui mène l'autre visite, s'en écarte : quand les deux commandaient, le son était coupé et relancé à chaque image, et grésillait. Le bouton « Voix » la coupe. `partAt` montre l'autre version, visitée de l'intérieur puis vue du ciel.
- **Variante du projet :** `#project-version`, une pastille claire et arrondie, à part des trois boutons d'époque : « Nef seule » ou « Avec le chœur ».
- **Verre :** `PROJECT_GLASS` teinte un peu les vitres et y pose des reflets en biais. Sans cela, on ne les voyait pas devant le ciel, et le chœur semblait ouvert.
- **D'une version à l'autre :** `Color.draw` dessine les deux pendant deux secondes, l'une sur l'autre (`leaving`, `blendAlpha`), chacune avec ses ombres et son exposition. Le vol continue pendant ce temps. Les ombres de la version qui part sont rendues à la mémoire juste après.
- **Fenêtres :** « Pour en savoir plus » (`#project-more`, liens de `PROJECT_LINKS`) et « Ce qui est inventé ou choisi » (`#project-invented`, liste de `PROJECT_INVENTED`), dans `projet-textes.js`. On les ouvre du menu ; les liens et le bouton de la liste sont aussi dans le panneau de fin de la visite. Échap ferme la fenêtre, sans quitter la visite.
- **Dit clairement :** la mention « Projet 2030 : une interprétation, non soumise à ARCHI TRAV » reste affichée. L'accueil, le menu, les crédits, le texte du projet et la visite guidée, au début et à la fin, le disent aussi, et les textes séparent ce qui vient des esquisses de ce qui est supposé.
- **Pas dans le casque.**

### Sous-titres, chiffres, cartes et photos : `captions.js`

`showCaptions`, dans `main.js`, donne à chaque image le lieu et la seconde : celle du son quand la voix parle, sinon celle du parcours. Les sous-titres marchent donc aussi voix coupée. Ils sont éteints par défaut et leur choix est retenu. Les nombres défilent jusqu'à leur valeur, sauf si le visiteur demande moins d'animations (`prefers-reduced-motion`). Les cartes de situation (`#tour-map`) sont des SVG chargés à l'arrivée dans le lieu, dont les noms prennent les polices de la page. Une photo marquée `large` occupe l'essentiel de l'écran, là où le modèle est moins bon qu'elle ; le chiffre passe alors dans l'angle libre. `showMarks` entoure en même temps, dans la vue, ce que la photo montre de près (`#tour-marks`, un SVG redessiné à chaque image). `showToday` affiche « Vue actuelle » dans les trois salles de la tour de l'abbé, meublées comme aujourd'hui. Rien de tout cela n'apparaît dans le casque. `--foot`, mesuré à chaque changement de taille, place le tout juste au-dessus des commandes.

### Pause : `pauseTour`

Un bouton toujours visible, à gauche de la barre d'avancement, sur ordinateur comme sur téléphone, et la barre d'espace. Il arrête le récit même quand le visiteur a pris la main.

### Voix off : `voice.js`

Un enregistrement par lieu, fait pour durer autant que l'étape : une seconde de son vaut une seconde de parcours. `cueVoice` place la voix à l'arrivée dans un lieu ou après un saut dans la barre, `followVoice` la lance ou la met en pause avec la visite, à chaque image.

- **Vitesse :** la voix accélère avec la visite jusqu'à ×1,4 (`MAX_RATE`). Au-delà, elle est coupée à la fin du lieu. Elle ne ralentit jamais.
- **Voix en retard**, sur un réseau lent : la visite l'attend à la fin du lieu, 12 s au plus (`VOICE_MAX_WAIT`).
- **Musique :** elle descend à 30 % (`DUCKED`) tant que la voix parle.
- **En visite libre**, il n'y a pas de voix.

## Paramètres d'adresse

| Paramètre | Effet |
| --- | --- |
| `precharger=1` | Propose le préchargement. Budget porté à 16 M, curseur limité à 16. Ignoré sur écran tactile |
| `lieu=<id>` | Ouvre l'accueil, puis la visite à ce lieu. L'adresse suit le lieu en cours (`showPlaceInAddress`) : il suffit de la copier pour le partager |
| `drone=1` | Met le vol en drone en tête de l'accueil (`drone=reconstruite`, `drone=projet` : les deux autres). Présent dans l'adresse pendant le vol |
| `visite=projet` | Met la visite guidée du Projet 2030 en tête de l'accueil |
| `moine=1` | Met « Dans la peau d'un moine » en tête de l'accueil. Présent dans l'adresse pendant la marche |
| `reconstitution=<id>` | Ouvre une partie reconstituée : par exemple `eglise`, `clocher`, `galeries`, `cellier` ou `refectoire` (liste `REBUILT`). Mène droit au lieu, sans passer par l'accueil. Avec `tout`, `lieu` précise l'endroit : `reconstitution=tout&lieu=cellier` (noms : `linkOf` dans `map-places.js`). Le Projet 2030 : `projet-2030`, avec `lieu` aussi, et `projet-2030-choeur` |
| `visite=libre` | Avec `lieu`, mène droit au lieu, en exploration libre. Ajouté à l'adresse quand on explore librement |
| `detail=<millions>` | Fixe le budget de points, jusqu'à 40. Ignoré sur écran tactile. Désactive l'allègement |
| `lieux=<id,id>` | Limite la visite à ces lieux |
| `zone=<id>` | Démarre dans cette zone |
| `station=<suffixe>` | Démarre à cette station de la zone |
| `yaw=`, `pitch=` | Direction initiale du regard, en radians |
| `data=<url>` | Lit les points depuis une autre adresse |

Exemple : `?precharger=1&lieux=cloitre,nef&detail=12`.

## Pour le débogage

`window.__nuage` donne accès, depuis la console, à `camera`, `look`, `applyLook`, `draw`, `step`, `renderer`, `music`, `cloud`, `tour`, `tourPlan`, `showPlaceTitle` et `sunDirection`.

```js
__nuage.cloud.pointBudget        // budget de points
__nuage.cloud.networkReads       // nœuds lus sur le réseau
__nuage.cloud.storeReads         // nœuds lus dans le préchargement
__nuage.cloud.droppedPoints      // points écartés par les filtres
```
