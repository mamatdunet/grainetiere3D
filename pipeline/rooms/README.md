# Modèles des salles ouvertes

Les scripts qui ont fabriqué la salle capitulaire et les trois niveaux de la tour de l'abbé (décembre 2026). Ce sont des scripts de travail, gardés tels quels pour pouvoir refaire ou corriger un modèle : réglages écrits dans le code, peu de contrôles.

À lancer depuis un dossier de travail vide, hors du dépôt : ils y écrivent `pts/`, `cap/`, `tour_n0/`, etc. (plusieurs Go). Il faut `numpy`, `scipy`, `opencv-python`, `open3d`, `xatlas`, Node avec les dépendances de `app/`, et environ 8 Go de mémoire. Open3D réclame `dash` au chargement : un module vide `stub/dash/__init__.py` suffit.

## La tour de l'abbé

Forme mesurée. Rez-de-chaussée sans photo ; étages habillés avec une vue à 360° chacun (voir plus bas). Pour chaque zone `tour_n0`, `tour_n1`, `tour_n2` :

1. `getzone.py <zone>` : télécharge les points. `cyl.py <zone> <z bas>,<z haut>` : garde ceux qui entourent l'axe.
2. `tgeo.py` : les réglages. `OUT` donne le contour des murs, lu à l'œil sur le plan puis calé au centimètre sur les points ; `CFG`, les ouvertures ; `BEAM`, les grosses poutres.
3. `tmesh.py <zone> <triangles>` : garde la surface la plus lointaine dans chaque direction. Ce qui est devant les murs (meubles, objets, personnes) est retiré, et le mur caché derrière est prolongé.
4. `tunfold.py <zone>`, `tbake.py <zone>`, `tcolor.py <zone>` : dépliage, lumière des fenêtres, puis matières. Enduit, granite, bois, brique et tomettes sont fabriqués ; les teintes sont choisies d'après des photos du premier étage. L'appareil de pierre autour des ouvertures et le carrelage sont supposés.
   Salle des gardes : les ouvertures sont mesurées dans les points, et rien d'autre ne laisse passer le jour. `SLIT` place les trois meurtrières (fente de 4 cm, petite croix, trou rond de 20 cm), `DAY` le petit jour vitré en haut du conduit de la troisième niche. Le bas de la première niche, caché par une table lors du relevé, est prolongé tout droit.
5. `packt.sh` : écrit les fichiers du site, avec `pack.py` et `../encode_room.mjs`.

## La salle capitulaire

1. `getzone.py`, puis `arch.py` : ne garde que l'architecture. `poisson3.py`, `simp.py`, `holes.py` : la surface.
2. `unfold.py`, `pk.sh` : dépliage.
3. `pose.py`, `masks.py` : place de chaque photo, et ce qu'il faut y ignorer. Les photos ne sont pas dans le dépôt.
4. `bake1.py`, `bake2.py`, `bake360.py`, `bake3.py 1.2` : grain du laser, projection des photos, puis raccords. Ce que les photos ne montrent pas reçoit le grain du laser et la couleur des pierres voisines.
5. `pack.py` : fichiers du site.

## Les vues à 360°

Une vue par salle, prise en 2019, hors du dépôt (`gm/<nom>.jpg`).

1. `pano.py`, `psplat.py`, `ppose.py`, `prefine.py` : retrouvent d'où la vue a été prise, en la comparant aux points du laser. `pbend.py` corrige ses petites déformations.
2. `pmask.py` : ce qu'on n'en garde pas sur les murs (meubles, personnes, papiers affichés, trépieds). `psee.py` : la couleur d'un point de la salle, si la vue le voit vraiment.
3. `tcolor.py` et `bake360.py` s'en servent.

## La boutique

Le modèle d'origine vient d'un autre projet et n'avait rien sur le mur d'entrée. `getzone.py magasin`, puis `shop1.py` (relief du mur, d'après le laser), `furs.py` (escalier, armoire, comptoir), `shop2.py wall` et `shop2.py room` (couleurs de la vue à 360°, celles d'origine ailleurs, ramenées à la même lumière), `packs.py`. `lookshop.py` : vues de contrôle.

## Le mobilier

Chaque meuble est un volume simple placé à la main, d'après les points du laser (`plan.py`, `band.py`) et la vue (`ground.py`).

1. `kit.py` : les formes (caisse, lit, chaise, banc, lampe, tapis) et leur habillage. Une face que la vue montre prend sa photo, sauf couleur invraisemblable ; les autres prennent la teinte et le grain du meuble.
2. `fur1.py`, `fur2.py`, `furc.py` : les meubles du premier étage, du dernier et de la salle capitulaire. Les relancer avant `tcolor.py` ou `bake3.py`, qui posent leur ombre au sol et aux murs.
3. `back.py tour1 tour2 cap` : vues de contrôle. `clear.py` : distance entre les meubles et les trajets de la visite et du drone.
4. `packm.sh` : fichiers du site.

## Le réfectoire des moines

`refectoire.py <dépôt>` : murs, ouvertures et place des meubles d'après le laser, matières d'après des photos de 2009, lumière calculée. Les meubles sont des volumes simples et la vaisselle est inventée. Écrit `repas/`, à passer dans `../encode_room.mjs` (`refectoire-moines`).
