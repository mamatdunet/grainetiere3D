# Le Projet 2030

Bâtit ce que le Projet 2030 ajoute à l'abbaye d'aujourd'hui : galeries sud, est et nord du cloître, réfectoire à deux niveaux, nef ; et, pour l'autre version, transept et chœur. Axes de l'abbaye : u vers l'est, v vers le nord, z vers le haut, en mètres.

## Sources

- Étude de faisabilité d'ARCHI TRAV (François Jeanneau, architecte en chef des monuments historiques) et de l'Agence 6.K Architecture, juillet 2021 : plans, coupes, élévations, perspectives.
- Programme de l'Association Immobilière de La Grainetière, 15 janvier 2025 : nef seule, galeries à arcs de bois (proposition B), entrée au sud.

Ces documents ne sont pas dans le dépôt.

- **Suivi :** volumes, hauteurs, rythme des poteaux, matériaux (cuivre pré-oxydé, bois, monolithes de granit, verre), forme des charpentes.
- **Supposé :** mobilier, comptoir, étagères, maquette, escalier, ascenseur, portes, lampes, autel, gradins du parvis, détails des assemblages. Dans l'autre version, la charpente et les vitrages sont simplifiés.
- **Calage :** les plans sont tournés de 2,1° par rapport au relevé, et leur zéro est à 98,0 m NGF, d'après les toits et les sols communs aux deux.

## Étapes

Dans un dossier de travail hors du dépôt, avec `numpy`, `scipy`, `shapely` et `embreex` :

```bash
D=/chemin/du/depot
node $D/pipeline/scene_codec.mjs unpack $D/app/src/color un
python3 $D/pipeline/projet/build.py $D/app/src/color/ground.bin
SUN=0.33912,-0.37338,0.86347 python3 $D/pipeline/projet/light.py $D/app/src/color/ground.bin un .
node $D/pipeline/add_projet.mjs new
python3 $D/pipeline/projet/fly.py $D/app/src/color/ground.bin un .
```

| Fichier | Rôle |
| --- | --- |
| `shape.py` | Toutes les mesures |
| `build.py` | Les volumes : `base.npz` (galeries, réfectoire, nef), `front.npz` (verrière est de la nef seule), `choir.npz` (transept et chœur) |
| `foot.py` | Où le sol et les plantes d'aujourd'hui s'effacent, et les gravats retirés. Répété dans `projet()` et `ote()` de `color-shaders.js` : les changer ensemble |
| `light.py` | Lumière du ciel, et lumière renvoyée, en chaque point du neuf ; puis la part que garde l'ancien sous les nouveaux toits. 5 à 25 minutes sans carte graphique |
| `../add_projet.mjs` | Range le tout dans `projet.bin` et `projet.json` |
| `fly.py` | Le vol et la visite guidée, avec ses textes, dans `drone.json`. Affiche la distance au mur le plus proche : à relire |
