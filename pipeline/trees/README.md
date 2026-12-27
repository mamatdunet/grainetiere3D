# Arbres et haies

Le modèle en couleurs ne contenait que des feuilles isolées, sans tronc ni branche. Elles laissent la place à de vrais arbres, faits avec [EZ-Tree](https://github.com/dgreenheck/ez-tree) (Daniel Greenheck, licence MIT), paquet npm `@dgreenheck/ez-tree` 1.1.0. L'écorce vient de [Poly Haven](https://polyhaven.com/a/bark_brown_02) (CC0).

Depuis un dossier de travail hors du dépôt, avec le modèle d'origine ouvert dans `un/` (`node pipeline/scene_codec.mjs unpack app/src/color un`) :

1. `node grow.mjs <paquet ez-tree>` : sept modèles, dans `arbres.bin` et `arbres.json`.
2. `pictures.py <paquet ez-tree>` : `feuilles.webp` et `ecorce.jpg`.
3. `plant.py un` : retire les feuilles des arbres et des haies, écrit `un/leaves.kept` et `arbres-places.json`. Les arbres sont listés dans le code, à leur place mesurée. Les haies sont plantées d'après les feuilles relevées. Le script signale tout arbre sur le trajet du drone.
4. `node leaves.mjs un` : remet les feuilles gardées dans `scene.bin`.
5. Puis `life/walk.py` : les haies arrêtent le moine.

**À savoir :** `un/leaves` doit venir du modèle d'avant (592 676 feuilles, commit `a57f17c`). Celui du site n'a plus les feuilles des arbres. Les espèces sont supposées.
