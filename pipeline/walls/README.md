# Murs, chemins, passage aux champs et aile ouest

Scripts de travail de décembre 2026, gardés tels quels : réglages écrits dans le code, peu de contrôles. À lancer depuis un dossier de travail vide, hors du dépôt, où `../depot` mène au dépôt. Mêmes modules que [`../rooms`](../rooms/README.md). Axes de l'abbaye : u vers l'est, v vers le nord, z vers le haut.

## Vides et chemins du grand modèle

`s3/` contient le modèle ouvert (`node pipeline/scene_codec.mjs unpack app/src/color s3`), `s4/` le modèle corrigé.

1. `gap1b.py`, `gap2.py` : là où le laser a vu de la matière et où le modèle n'a rien.
2. `runs.sh`, avec `patch.py` et les boîtes de `slabs.txt` : surfaces tirées des points. `clean.py`, `wall.py` : ne gardent que les murs. Sol, plantes, personnes, trépieds et mobilier d'été sont écartés.
3. `court.py`, `sol.py` : dallages et allées repeints dans `ground.bin`, d'après le laser et les photos.
4. `bake.py` : pièces ajoutées (`ajout0` à `ajout2`), pierres rendues à la pierre, lumière brune recalculée. `eastfix.py` : façade est, puis retrait de ce qui gênerait la visite ou le vol.
5. `fac.py s4 <préfixe>` : cartes de contrôle, vides en rouge. `node pipeline/scene_codec.mjs pack app/src/color s4`.

## Passage aux champs

`pas.py` fait la pièce à partir des seuls points : relief des murs, dallage, tableaux et panneaux lus dans l'intensité du laser, en sépia faute de photos. La porte du sud est fermée par des planches supposées. Puis `../rooms/pack.py`.

## Aile ouest

`west.py` la bâtit, avec les outils de `kit.py`. `lightbake.py` calcule sa lumière, `../add_rebuilt.mjs` l'ajoute à `eglise.bin`.

- **Mesuré au laser :** le mur du cloître, les arrachements, la cheminée de l'hôtellerie, le mur du passe-plat.
- **Repris du plan de François Jeanneau (1978) :** l'ordre des salles, les contreforts, la place des fenêtres du rez-de-chaussée.
- **Pièces du rez-de-chaussée :** cellier, hôtellerie, entrée, cuisine, dans l'ordre et aux dimensions du plan des parties détruites. L'étage reste fermé : aucun document ne le montre.
- **Repris de la gravure de 1843 :** le pignon nord et ses fenêtres.
- **Supposé :** le reste, dont l'étage, le toit, le petit ouvrage au-dessus de la porte, les plafonds et tous les meubles.

## Jonctions et chambre des cloches

`links.py` les bâtit, avec la même suite d'étapes.

- **Angle nord-ouest du cloître :** les deux galeries se rejoignent à la place de la cuisine actuelle, moderne d'après le plan. Les arcades reprennent les mesures des travées encore debout.
- **Salle Saint-Benoît :** son toit prolonge celui du réfectoire, à la même hauteur, jusqu'aux noues de l'aile est. Supposé.
- **Chambre des cloches :** plancher, charpente et cloche, supposés. Sa fenêtre sud-ouest donne sur le cloître.
- **Tourelle du transept nord :** déjà dans l'église. Sa place est attestée par un escalier en vis trouvé en fouille et par une gravure des années 1830 ; son plan carré, sa hauteur et son toit sont supposés.

## Tours pointues et aile est haute

`heights.py` les bâtit, avec la même suite d'étapes. Tout y est supposé : ces formes viennent d'un dessin de restitution fait par un proche du projet, qui n'est pas publié ici. Elles ne se voient qu'avec l'abbaye entière.

- **Deux tours rondes :** les murs mesurés restent. Au-dessus, un couronnement sur corbeaux et un toit conique avec son épi. Hauteurs estimées à l'œil sur le dessin : 19 m et 15 m au-dessus du zéro du modèle.
- **Aile est :** un étage de plus, avec une rangée de petites fenêtres de chaque côté, et une cheminée au pignon sud. Les murs du bas sont ceux d'aujourd'hui.
- **Aile ouest** (`west.py`) : murs et faîtage plus hauts, pignon et cheminée au sud à la place de la croupe.
- **Croix et arceau du puits :** sur le clocher et le pignon de l'église (`links.py`), au-dessus du puits du cloître.
- **Ce qui disparaît sous ces toits :** `haut`, dans `app/src/color-shaders.js`, et la même règle dans `pipeline/fly_drone.py`. Les grands arbres devant le réfectoire sont aussi masqués.

## Mobilier et objets d'une abbaye en activité

`life.py` les pose, avec la même suite d'étapes : `python3 life.py <ground.bin>`, puis `life` à la fin des arguments de `lightbake.py`. Tables mises, autel, livres, réserves, feu et chaudron, écritoires, potager, ruches, bergerie, poulailler. Tout est inventé, d'après l'usage courant des abbayes. Rien n'est posé sur un chemin. Le cloître est une simple pelouse avec son puits : aucune source trouvée n'y atteste de plantations. Dans la nef : dix-huit bancs, deux autels, une cuve baptismale, un tombeau à deux gisants, des tentures et des lustres. Un gisant et une cuve existent dans les galeries d'aujourd'hui, et les textes du site les disent venus de l'église ; leur forme et leur place ici sont supposées. L'allée centrale reste libre. Le potager est à l'est, vers l'étang, où les textes du site placent le jardin. Le sentier et les massifs d'aujourd'hui y sont masqués par `preau` et `recule`, dans `app/src/color-shaders.js`. Le drone passe à 50 cm au moins de chaque objet. Les habitants viennent de [`../life`](../life/README.md).

## Deux salles telles qu'elles ont pu être

`rooms_then.py <ground.bin>`, puis `lightbake.py <pipeline> rooms`, puis `node ../add_rebuilt.mjs newr`. Il faut le modèle ouvert dans `un/` et les salles ouvertes dans `rm/` (`rooms_un.mjs`).

- **Salle capitulaire :** les vrais murs, colonnes et voûtes. Ajoutés : carrelage, banc de pierre sur trois côtés, siège de l'abbé, lutrin, cierges. C'est la disposition habituelle de ces salles ; aucun document ne montre celle-ci. `nu.py` choisit la pierre qui recouvre icônes, tableaux et ombres.
- **Salle Saint-Benoît :** redessinée entière, à ses mesures et avec ses vraies ouvertures, en salle commune chauffée. Son usage ancien n'est pas connu : tout y est supposé.

## Toits, façades, portes et vitres

Les murs en couleurs paraissaient boursouflés : le maillage lissait le relevé, et des pierres inventées étaient dessinées dessus avec un faux relief. Les façades sont maintenant des plans, avec leurs vraies pierres, prises dans l'intensité du laser. Dans l'ordre, depuis un dossier de travail qui contient les nuages `all/` et le modèle ouvert :

- `rp.py`, `ro3.py`, `roofs.py` : points proches des toits, plans et contours des pans, puis tuiles, faîtages, rives et cheminées (`r0` vers `s5`).
- `pan.py` : la liste des façades. `pa1.py`, `pa2.py` : leurs points, puis profondeur et pierres vues de face, à 2 cm près.
- `ouv.py`, `pa3.py` : les ouvertures de chaque façade, puis leur contour calé sur le laser.
- `walls.py` : façades, embrasures, remplages, portes ouvertes, vitres et portail, à la place de l'ancien maillage (`s5` vers `s6`).
- `rooms_un.mjs`, `rooms.py`, `rooms_pk.mjs` : ouvre les modèles des salles, retire ce qui bouche les portes, écrit les `creux`, met un sol sous les bâtiments, et referme. `ground_head.bin` est le `ground.bin` de départ.
- `relight.py`, en dernier, après les ruines : la lumière du ciel sur ces façades, recalculée depuis chaque point. Elles gardaient celle de l'ancien maillage, prise au plus près, d'où des nuages sombres au-dessus de la salle capitulaire.

## Ruines sans trous

L'ancien maillage de l'église et des murs en ruine était troué là où il y a du lierre, et percé au pied des murs. Il est refait depuis le relevé complet (`s6` vers `s7`), après les étapes précédentes :

- `sel.py <a|b|c|d>` : le relevé à 1,5 cm près, un fichier `thin-<groupe>.npy` par groupe, à réunir dans `thin.npy`. `occ.py` : les cases de 10 cm occupées.
- `ru1.py <bloc> u0 u1 v0 v1 z0 z1 maille` : une surface continue par bloc (`blocks.txt`), dans `ru/`. Les points rugueux sont du feuillage, mis à part ; la pierre passe derrière, d'après les points les plus profonds. Le côté visible vient de ce que chaque station voyait.
- `ruins.sh`, avec `ruins.py` : allège les blocs, les raccorde aux façades et aux toits, prolonge les murs sous le sol, retire les vieilles pierres et les branches qui flottent, puis recalcule la lumière, la couleur et les feuilles. `ruins.sh merge` reprend sans refaire les blocs.
- `rv.py`, `ruc.py` : aperçu rapide d'un bloc, avec en orange ce que le laser n'a pas vu. `miss.py <dossier> <image>` : ce que le laser a vu et qui manque encore au modèle.

`C1` et `C2` sont la colonnade ouest du cloître, refaite à 2 cm près. Le bloc `L1` (autel) et `tur` ne sont pas repris : le relevé y montre des personnes, ou le toit y est déjà meilleur. Le dessus des murs, que personne n'a vu d'en bas, est fermé au plus simple.

La forme des vantaux ouverts et l'intérieur de la petite pièce au nord de la galerie est sont supposés.

## Basse-cour, chaire et passe-plat

`farground.py` (hauteur du sol à l'ouest), puis `farm.py` : grange, écurie, pressoir, forge, atelier, lavoir et glacière. Les textes les nomment ; leur place et leur forme sont **supposées**. `hatch.py` ouvre le passe-plat dans le mur ouest du réfectoire, `chaire.py` le finit et ferme la chaire du lecteur par un parapet et une porte. La niche, l'escalier et le passe-plat sont attestés ; le parapet, la porte et les volets sont supposés. Ensuite `lightbake.py` et `../add_rebuilt.mjs`, comme pour l'aile ouest.

## Portes

Dans un dossier où `sc/` contient le modèle ouvert :

1. `top.py <dépôt>` (avec `sec.py`) : le dallage de la boutique vu du dessus, `top.npz`.
2. `porche.py <dépôt>` : la porte de la boutique, son encadrement mouluré relevé au laser et son vantail vert. Écrit `porte/`, à passer dans `../encode_room.mjs` (`porte-boutique`).
3. `portes.py <dépôt>` : chaque vantail ouvert à plat contre son embrasure, trois angles de murs fermés, plus d'herbe au pied des murs du cloître.
4. `node pipeline/scene_codec.mjs pack app/src/color sc`.

Toujours repartir du modèle d'origine : `portes.py` déplace vantaux et vitres, et les déplacerait deux fois.
