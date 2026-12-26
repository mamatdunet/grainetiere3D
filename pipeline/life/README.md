# Les habitants de l'abbaye reconstituée

Des figures entièrement inventées : aucune ne représente une personne réelle, et aucune ne vient d'une photo ni du laser.

Depuis un dossier de travail hors du dépôt, avec le modèle ouvert dans `un/` et la lumière de `walls/lightbake.py` dans `newp/` :

1. `figures.py figs` : modèle les corps, les têtes et les animaux par volumes fondus, puis les maille. Demande `scikit-image`.
2. `cast.py figs un newp eglise.json <ground.bin> gens` : qui est où, son chemin, son métier, la hauteur du sol sous ses pieds et la lumière qu'il reçoit. À relancer après toute modification de la lumière ou des sols.
3. `node pack.mjs gens` : deux finesses par figure, écrites dans `app/src/color/gens.bin` et `gens.json`.

**À vérifier après un changement :** les pieds au sol (écart de 5 cm au plus) et le passage du drone, à 45 cm au moins des marcheurs.
