# Modèles des salles ouvertes

Les scripts qui ont fabriqué la salle capitulaire et les trois niveaux de la tour de l'abbé (décembre 2026). Ce sont des scripts de travail, gardés tels quels pour pouvoir refaire ou corriger un modèle : réglages écrits dans le code, peu de contrôles.

À lancer depuis un dossier de travail vide, hors du dépôt : ils y écrivent `pts/`, `cap/`, `tour_n0/`, etc. (plusieurs Go). Il faut `numpy`, `scipy`, `opencv-python`, `open3d`, `xatlas`, Node avec les dépendances de `app/`, et environ 8 Go de mémoire. Open3D réclame `dash` au chargement : un module vide `stub/dash/__init__.py` suffit.

## La tour de l'abbé

Forme mesurée, sans photo. Pour chaque zone `tour_n0`, `tour_n1`, `tour_n2` :

1. `getzone.py <zone>` : télécharge les points. `cyl.py <zone> <z bas>,<z haut>` : garde ceux qui entourent l'axe.
2. `tgeo.py` : les réglages. `OUT` donne le contour des murs, lu à l'œil sur le plan puis calé au centimètre sur les points ; `CFG`, les ouvertures ; `BEAM`, les grosses poutres.
3. `tmesh.py <zone> <triangles>` : garde la surface la plus lointaine dans chaque direction. Ce qui est devant les murs (meubles, objets, personnes) est retiré, et le mur caché derrière est prolongé.
4. `tunfold.py <zone>`, `tbake.py <zone>`, `tcolor.py <zone>` : dépliage, lumière des fenêtres, puis matières. Enduit, granite, bois, brique et tomettes sont fabriqués ; les teintes sont choisies d'après des photos du premier étage. L'appareil de pierre autour des ouvertures, le carrelage et les vitrages sont supposés.
5. `packt.sh` : écrit les fichiers du site, avec `pack.py` et `../encode_room.mjs`.

## La salle capitulaire

1. `getzone.py`, puis `arch.py` : ne garde que l'architecture. `poisson3.py`, `simp.py`, `holes.py` : la surface.
2. `unfold.py`, `pk.sh` : dépliage.
3. `pose.py`, `masks.py` : place de chaque photo, et ce qu'il faut y ignorer. Les photos ne sont pas dans le dépôt.
4. `bake1.py`, `bake2.py`, `bake3.py 1.4` : grain du laser, projection des photos, puis raccords. Ce que les photos ne montrent pas reçoit le grain du laser et la couleur des pierres voisines.
5. `pack.py` : fichiers du site.
