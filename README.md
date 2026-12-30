# Abbaye de la Grainetière en 3D

Visite web de l'abbaye Notre-Dame de la Grainetière (Vendée), à partir de son relevé au scanner laser : une visite guidée de 22 minutes, un vol en drone ou une promenade libre parmi 2 milliards de points, depuis un simple navigateur. L'abbaye reconstruite, une interprétation bâtie aux mesures du relevé, se visite aussi, du jardin aux étages : en drone, librement ou dans la peau d'un moine. Une troisième section montre le Projet 2030, une étude pour redonner des toits aux galeries, au réfectoire et à la nef, intérieurs compris : c'est une interprétation, que l'auteur du site n'a pas soumise à la validation des architectes. Avec un casque Quest 2, on explore les deux abbayes, on suit la visite guidée et on vole en drone en regardant tout autour de soi.

- **En ligne :** <https://grainetiere3d.vercel.app>, en accès libre et non indexé par les moteurs de recherche. Seule `/admin`, qui ajoute les chambres des moines, demande un mot de passe.
- **Source :** 643 stations de scan, 389 Gio de fichiers E57, 19,2 milliards de points, sans couleur.
- **Publié :** 28 zones, 2,0 milliards de points, 11,4 Go compressés sur Vercel Blob.

## Comment ça marche, en bref

```mermaid
flowchart LR
  A[Drive : 643 E57<br>389 Gio] -->|rclone, dans un Vercel Sandbox| B[pipeline/convert_zone.py]
  B -->|octree par zone| C[(Vercel Blob<br>11,4 Go)]
  C -->|niveaux grossiers| D[Analyses locales :<br>masques, parcours, plan]
  D -->|fichiers intégrés au site| E[app/ : visualiseur three.js]
  C -->|requêtes HTTP Range| E
  E --> F[Navigateur du visiteur]
```

Les données lourdes ne passent jamais par le serveur du site : le navigateur lit directement, dans le Blob, les morceaux d'octree dont la vue a besoin. Seules les chambres passent par le serveur, pour `/admin` uniquement. Le site lui-même pèse environ 185 Mo, dont 117 Mo pour les modèles en couleurs (31 Mo ne servent qu'au casque), 19 Mo de musique, 12 Mo de voix off et 9 Mo de dialogues, chargés au fil de la visite.

## Contenu du dépôt

| Chemin | Rôle |
| --- | --- |
| [`app/`](app) | Le visualiseur web (Vite, three.js) et sa page de mot de passe |
| [`app/src/main.js`](app/src/main.js) | Rendu, caméra, visite, ciel, interface |
| [`app/src/cloud.js`](app/src/cloud.js) | Lecture de l'octree : sélection des points, chargement, mémoire |
| [`app/src/tour.json`](app/src/tour.json), [`places.json`](app/src/places.json) | Le parcours calculé et les textes de chaque lieu |
| [`app/src/voice/`](app/src/voice), [`pipeline/narration.json`](pipeline/narration.json) | La voix off de la visite guidée et son texte |
| [`app/src/photos/`](app/src/photos), [`captions.json`](app/src/captions.json) | Les photos, chiffres et sous-titres affichés pendant la visite |
| [`app/src/maps/`](app/src/maps) | Les cartes qui situent l'abbaye au début de la visite, d'après l'IGN |
| [`app/src/monk.js`](app/src/monk.js), [`dialogues.json`](app/src/dialogues.json) | La promenade dans la peau d'un moine et les réponses des habitants |
| [`app/src/drone.js`](app/src/drone.js), [`drone.json`](app/src/drone.json) | Les trois vols en drone et la visite guidée du Projet 2030, calculés d'avance |
| [`app/src/projet.js`](app/src/projet.js), [`projet-textes.js`](app/src/projet-textes.js) | Le Projet 2030 |
| [`app/src/vr-walk.js`](app/src/vr-walk.js), [`vr-rides.js`](app/src/vr-rides.js), [`vr-monk.js`](app/src/vr-monk.js) | La visite dans un casque : exploration, visite guidée, vols filmés à 360°, peau d'un moine |
| [`app/src/color/`](app/src/color) | Le modèle en couleurs, proposé pour les extérieurs et deux salles, et l'église, les galeries, le réfectoire et l'aile ouest reconstitués |
| [`app/middleware.js`](app/middleware.js) | La page de mot de passe |
| [`pipeline/`](pipeline) | Les scripts Python hors ligne : conversion, masques, parcours, plan |
| [`data/inventory/`](data/inventory) | L'inventaire des 643 scans et les rapports de conversion par zone |
| [`docs/`](docs) | La documentation complète |

Ne sont **pas** dans le dépôt : les scans E57 et les points convertis (sur Drive et sur Blob), les secrets (`.env.local`), `node_modules`, `.venv`, les fichiers de build et de configuration locale.

## Lancer le visualiseur en local

```bash
cd app
npm install
npm run dev
```

Par défaut, le serveur de développement lit les points du Blob public. Aucun secret n'est nécessaire, et la page de mot de passe n'existe pas en local : elle ne s'applique que sur Vercel.

## Documentation

1. [Architecture](docs/01-architecture.md) : les briques et leurs choix
2. [Données et formats](docs/02-donnees-et-formats.md) : chaque format de fichier, à l'octet près
3. [Pipeline](docs/03-pipeline.md) : chaque script, ses réglages, comment le relancer
4. [Visualiseur](docs/04-visualiseur.md) : le fonctionnement de la « soute » du navigateur
5. [Exploitation](docs/05-exploitation.md) : déployer, modifier un texte, retirer une zone, changer le mot de passe
6. [Limites, droits et chantiers](docs/06-limites-et-droits.md) : ce qui n'est pas vérifié, pas réglé ou pas fini
7. [Comment l’IA a travaillé](docs/07-journal-de-l-ia.md) : étapes, méthodes, erreurs et contrôles, depuis le début
8. [Les demandes faites à l’IA](docs/08-demandes.md) : les consignes du responsable du projet, mot pour mot

## Licence et crédits

Le code et la documentation sont sous licence [CC BY-NC 4.0](LICENSE.md). Cette licence **ne couvre pas les nuages de points**, fournis et réalisés par Art Graphique & Patrimoine, dont la réutilisation n'est pas autorisée, ni les textes de Philippe Gaury. La musique est de Kevin MacLeod ([incompetech.com](https://incompetech.com)), sous licence CC BY 4.0. Le détail est dans [LICENSE.md](LICENSE.md) et dans la fenêtre « Crédits » du site.

Contact : <matthieuchatry@gmail.com>
