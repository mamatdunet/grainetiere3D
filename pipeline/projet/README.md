# Le Projet 2030

Bâtit ce que le Projet 2030 ajoute à l'abbaye d'aujourd'hui : galeries sud, est et nord du cloître, réfectoire à deux niveaux, nef ; et, pour l'autre version, transept et chœur. Axes de l'abbaye : u vers l'est, v vers le nord, z vers le haut, en mètres.

## Sources

- Étude de faisabilité d'ARCHI TRAV (François Jeanneau, architecte en chef des monuments historiques) et de l'Agence 6.K Architecture, juillet 2021 : plans, coupes, élévations, perspectives.
- Dossier du projet, de l'Association Immobilière de La Grainetière (15 janvier 2025), soumis pour étude à la direction régionale des affaires culturelles début 2025 : nef seule, galeries à arcs de bois (proposition B), entrée au sud souhaitée, mais sans dessin.

Ces documents ne sont pas dans le dépôt.

- **Suivi :** volumes, hauteurs, rythme des poteaux, matériaux (cuivre pré-oxydé, bois, monolithes de granit, verre), forme des charpentes.
- **Entrée :** à l'ouest, par la passerelle et le portique de l'étude de 2021 (page 3). Au sud, le même dessin montre une façade sans porte : l'ancien portail est muré, un contrefort de granit monte en son milieu.
- **Supposé :** tout le mobilier (comptoir, étagères, tables, bancs, chaises, écran, maquette, autel, pupitre), l'escalier et sa place, l'ascenseur, les lampes, les garde-corps, les battants des portes, la porte nord du transept, les marches du parvis, les chemins du jardin, les enduits et doublages intérieurs, la hauteur et les poteaux de la passerelle, les assemblages, les câbles et l'espacement des chevrons, les teintes. Les hauteurs sont lues sur des dessins à l'échelle. La végétation et les gravats sont retirés sous les nouveaux toits ; les trous du relevé dans l'ancien mur sud sont bouchés en maçonnerie. Dans l'autre version, la charpente, les vitrages et les toits plats des chapelles sont simplifiés ; les barres d'acier qui tiennent le verre sont supposées. L'absidiole nord alterne lames et vitres, comme sur le plan de 2021. Ajouté sans dessin, à la demande de l'auteur du site : du verre dans l'épaisseur des vieux murs, partout où la pierre manque (`fill`), et un toit élargi sur l'abside, dont les ruines débordaient.
- **Non soumis à validation :** l'auteur du site n'a pas soumis cette interprétation en 3D au cabinet ARCHI TRAV.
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
python3 $D/pipeline/projet/voice.py join
```

| Fichier | Rôle |
| --- | --- |
| `shape.py` | Toutes les mesures |
| `build.py` | Les volumes : `base.npz` (galeries, réfectoire, nef), `front.npz` (verrière est de la nef seule), `choir.npz` (transept et chœur) |
| `foot.py` | Où le sol et les plantes d'aujourd'hui s'effacent, et les gravats retirés. Répété dans `projet()` et `ote()` de `color-shaders.js` : les changer ensemble |
| `light.py` | Lumière du ciel, et lumière renvoyée, en chaque point du neuf ; puis la part que garde l'ancien sous les nouveaux toits. 5 à 25 minutes sans carte graphique |
| `../add_projet.mjs` | Range le tout dans `projet.bin` et `projet.json` |
| `voice.py`, `spoken.json` | La voix de la visite. `cut` trouve les phrases dans les enregistrements bruts de `data/voice/` (hors de Git) et note leur durée ; `fly.py` leur donne alors leur temps ; `join` les pose dans `app/src/voice/projet-visite.mp3` |
| `fly.py` | Le vol et la visite guidée, avec ses textes, dans `drone.json`. Affiche la distance au mur le plus proche : à relire |
