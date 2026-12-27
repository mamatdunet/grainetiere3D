# Les habitants de l'abbaye reconstituée

Des figures entièrement inventées : aucune ne représente une personne réelle. Les visages sont tirés au hasard dans les formes génériques de MakeHuman.

**Sources à télécharger, toutes deux CC0 1.0 (domaine public) :**

| Contenu | Où | Variable |
| --- | --- | --- |
| Corps humain MakeHuman, ses formes et ses os (`data/mpfb2`) | paquet Python `anny` 0.6.2 | `MAKEHUMAN` |
| Peaux MakeHuman (`assets/textures`) | paquet npm `ara3d-data` 1.4.0 | `MAKEHUMAN_SKINS` |

On n'en lit que les données. Le corps nu n'est jamais publié : seuls la tête, le cou et les mains servent, et leur peau est la seule gardée dans `peaux.webp`.

Depuis un dossier de travail hors du dépôt, avec le modèle ouvert dans `un/` et la lumière de `walls/lightbake.py` dans `newp/` :

1. `heads.py figs` : 12 visages, leurs yeux, leurs cheveux, leur barbe et leurs coiffes (23 têtes), et la planche des peaux `peaux.webp`. Demande `open3d`, `scikit-image` et `scipy`.
2. `figures.py figs` : modèle les vêtements, les outils et les animaux par volumes fondus, puis pose les mains (`hands.py`), doigt par doigt.
3. `cast.py figs un newp eglise.json <ground.bin> gens` : qui est où, son visage, son chemin, son métier, la hauteur du sol sous ses pieds et la lumière qu'il reçoit. À relancer après toute modification de la lumière ou des sols. Copier ensuite `figs/peaux.webp` dans `gens/`.
4. `node pack.mjs gens` : deux finesses par figure, écrites dans `app/src/color/` (`gens.bin`, `gens.json`, `peaux.webp`).
5. `node mouths.mjs` : les bouches qui s'ouvrent, ajoutées à `gens.bin` et `gens.json`. À relancer après chaque `pack.mjs`.
6. `node rooms.mjs rooms.f32`, puis `walk.py un eglise.json <ground.bin> leaf.bin rooms.f32 gens/cast.json walk.bin [image.png]` : où un moine peut marcher, et d'où l'on voit chacun. `un/` contient aussi `church.v` et `church.i`, tirés de l’`eglise.bin` actuel. `leaf.bin` est `un/leaves.kept`, écrit par `trees/plant.py`. `WAYS_THROUGH` garde ouvertes les portes, et le script s’arrête si l’une est coupée du reste. Si personne n’a bougé, l’ancien `marche.json` peut remplacer `cast.json`. À relancer après tout changement de murs, de meubles ou de personnes.
7. `node pack_walk.mjs walk.bin` : écrit `app/src/color/marche.bin` et `marche.json`, avec la matière et la résonance sous chaque pas.
8. `steps.py <sounds>` : les bruits de pas, `app/src/steps/pas.mp3`. `sounds` est `public/sounds` du paquet npm `game-sound-effects` 0.2.6, qui contient les sons de Kenney (CC0 1.0). Y ajouter `gravier-530589.mp3`, dix vrais pas sur du gravier de Nox_Sound ([Freesound 530589](https://freesound.org/s/530589/), CC0 1.0) : le gravier ne vient que de là, car des grains calculés sonnaient électronique. Ne dépend pas des étapes précédentes.

**À vérifier après un changement :** les pieds au sol (écart de 5 cm au plus) et le passage du drone, à 45 cm au moins des marcheurs.
