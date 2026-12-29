# L'abbaye reconstruite entière

Un modèle complet, aux mesures du relevé laser mais sans ses surfaces. Axes de l'abbaye : u vers l'est, v vers le nord, en mètres. **C'est une interprétation :** le plan suit les murs relevés ; les étages, l'usage des pièces, l'escalier, les charpentes et le mobilier sont supposés.

| Script | Ce qu'il bâtit |
| --- | --- |
| `plan.py` | Les mesures communes : murs, niveaux, tours, pentes des toits |
| `tools.py` | Murs percés, voûtes, meubles, écriture d'un morceau |
| `west.py` | L'aile ouest : cuisine, entrée, hôtellerie, cellier ; à l'étage, chambre de l'abbé, grande salle, chambre des hôtes, grenier |
| `tower.py` | La tour de l'abbé et son escalier en colimaçon |
| `gallery.py` | Les galeries, l'étage de celle de l'ouest, le puits |
| `east.py` | L'aile est : sacristie, salle capitulaire, parloir, salle de jour ; à l'étage, dortoir et bibliothèque |
| `rooms.py` | Les meubles |
| `roofs.py` | Les toits, et la place de chaque tuile |
| `rooms_of.py` | Où est chaque pièce, pour l'exposition et le terrain à retirer. **À compléter avec toute pièce ajoutée**, sinon elle paraît noire |
| `light.py` | La lumière : soleil, ciel, rebonds, flammes |
| `walk.py` | Où l'on marche, sur quatre niveaux ; signale les pièces où l'on n'entre pas et un escalier de la tour coupé (`<<<`). Il faut 1,70 m sous plafond. Le sol actuel du cloître, plus haut que le dallage par endroits, n'y compte pas |
| `people.py` | Les habitants reposés sur les nouveaux sols, 19 de plus dans les étages |
| `check_walk.py` | Les passages qui semblent ouverts mais où l'on ne peut pas marcher, et les trous dans les sols et les murs |
| `check_flight.py` | Ce que le drone ou la visite guidée heurterait |

## Ordre

Depuis un dossier de travail hors du dépôt. `../un` contient `eglise.bin` ouvert ; `oldwalk.bin` et `.json`, la carte de marche d'avant.

1. `sh build.sh ground.bin ../un` : les morceaux, puis la lumière, dans `new/`.
2. `node pipeline/add_whole.mjs new` : écrit `abbaye.bin` et allège `eglise.bin`. **Repartir de l'`eglise.bin` d'origine** (commit `db1b2dd`), jamais de celui déjà allégé.
3. `python walk.py ground.bin ../un oldwalk.bin new`, puis `python people.py ../un new floors.npy`, puis `node pipeline/life/pack_walk.mjs walk.bin`.
4. `node --max-old-space-size=8000 pipeline/headset_model.mjs` : le modèle du casque.
5. `python check_walk.py ground.bin ../un new`, `python check_flight.py ../un new`, la petite carte, et le film à 360° si l'on veut que le casque suive.

Compter environ trois minutes, sans la carte ni le film.
