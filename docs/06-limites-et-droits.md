# 6. Limites, droits et chantiers

Écrit le 5 novembre 2026, complété depuis pour les droits.

## Le dépôt et le site en ligne

Le site est mis en ligne à la main, après accord : une modification du dépôt n’est pas déployée automatiquement. Voir [Déployer](05-exploitation.md#déployer).

## Ce qui n'a pas été vérifié

| Sujet | État |
| --- | --- |
| `/admin` réel, après mot de passe | Vérifié seulement par le code 401 de la page d'accès |
| Téléphone réel | Testé en émulation seulement |
| Images par seconde réelles | Le panneau de test est limité par le navigateur quand il est masqué ; le rythme sur la machine de l'utilisateur n'est pas confirmé |
| Saccades dans les travellings | Correctif en place, non confirmé. Une capture montrait 11,6 M de points à 60 i/s, signe que l'allègement automatique s'était déclenché |
| Visite complète, du début à la fin | Jamais parcourue en entier dans cette version |
| Préchargement | Testé en local avec 60 000 éléments factices et sur un lieu (0,22 Go). Aucun téléchargement complet, et pas sur le navigateur de l'utilisateur |
| Bouton des silhouettes | Vérifié en local, pas en ligne. Qualité estimée à l'œil |
| Réglage final du rendu (2,6 / 7 / 0,08) | Vu sur une image de nuit, incomplètement chargée |
| Éclairage de nuit relevé | Pas de capture de contrôle |
| Mise en page téléphone | Non revue après la dernière retouche CSS |
| Système de coordonnées CC47 | Présumé d'après les valeurs |
| Facture réelle | Non lue |
| Teinte verte près du porche du cloître reconstruit | Elle vient du modèle, et se voit quelques secondes dans le film à 360°, vers 2 min 37 s. Film gardé tel quel, à la demande du responsable du projet |
| Peau d'un moine et nouveaux films (en ligne depuis le 29 décembre 2026) dans un vrai Quest 2 | Pas encore essayés. La peau d'un moine l'a été dans un casque simulé. L'affichage du film par le casque lui-même (WebXR Layers) n'a pu être essayé qu'avec un faux |
| Abbaye reconstruite entière dans un vrai Quest 2 | Essayée dans un casque simulé. Elle dessine jusqu'à 600 000 triangles par vue, plus qu'avant |
| Vidéo du Projet 2030 (Vimeo) | Film non vu : Vimeo le réserve aux visiteurs humains. Seule son image de couverture a été comparée : elle montre la version avec transept et chœur, et ses volumes concordent avec la maquette, qui suit les planches |
| Projet 2030 | Vu dans un navigateur sans carte graphique, avec un nuage de points vide. La voix a été contrôlée par la mesure (niveaux, calage, prononciation de « est »), pas à l'oreille. Ni la fluidité ni un vrai téléphone n'ont été essayés |

## Droits et publication

Rien de ceci n'est un avis juridique. Ce sont des points à régler par les personnes concernées.

| Contenu | Situation | Dans ce dépôt ? |
| --- | --- | --- |
| Relevés laser (AGP) | Fournis et réalisés par Art Graphique & Patrimoine, crédités sur le site. Exclus de la licence du dépôt : réutilisation interdite | Non pour les points. Leur adresse publique, oui |
| Textes de Philippe Gaury (`places.json`) | Crédités sur le site. Accord de l'auteur non vérifié | **Oui** |
| Musique (`app/src/music/`, `app/src/flight/music.mp3`) | Kevin MacLeod, CC BY 4.0, créditée sur le site depuis le 9 novembre 2026. L'ancienne musique, sans droits, reste dans l'historique Git | **Oui** |
| Modèle en couleurs (`app/src/color/`) | Dérivé du relevé d'Art Graphique & Patrimoine : accord à obtenir pour cette version. Couleurs, végétation et une partie des toitures sont interprétées, ce que le site indique. L'abbaye reconstruite est une hypothèse : le plan suit les murs relevés, mais les étages, l'emplacement du dortoir, de la bibliothèque et des appartements de l'abbé, l'escalier, les charpentes et le mobilier sont supposés. Tout cela est annoncé à l'écran et par la voix : la faire relire par un spécialiste serait utile. Boutique et salle Saint-Benoît habillées avec des photos : accords obtenus, d'après le responsable du projet (décembre 2026). Boutique complétée par sa vue à 360° de 2019. Tour de l'abbé : formes du relevé ; rez-de-chaussée sans photo, meubles retirés, matières interprétées ; les deux étages habillés avec les vues à 360° prises en 2019 par le responsable du projet, qui a demandé d'y montrer les meubles. Ce sont des chambres : ni personnes, ni papiers affichés, ni matériel de relevé | **Oui** |
| Projet 2030 (`projet.*`, `projet-textes.js`, deux trajets de `drone.json`) | Maquette faite pour ce site d'après l'étude d'ARCHI TRAV (François Jeanneau) et de l'Agence 6.K Architecture, juillet 2021, et le dossier de l'Association Immobilière de La Grainetière, soumis pour étude à la direction régionale des affaires culturelles début 2025, crédités sur le site. L'étude porte une mention de droits d'auteur (loi du 11 mars 1957) : mis en ligne le 30 décembre 2026 sur feu vert de l'auteur du site ; **accord des architectes et de l'association à confirmer**. Aucune de leurs planches n'est publiée. Mobilier, escalier et détails supposés. Le site dit partout que c'est une interprétation, non soumise à la validation d'ARCHI TRAV. Voix de la visite : ElevenLabs, « Claire Estelle » | **Oui** |
| Salle capitulaire en couleurs (`salle-capitulaire.*`) | Habillée avec des photos de Georges Vrignaud (2009), crédité sur le site, et une vue à 360° de 2019 du responsable du projet. Mobilier de 2019 (`meubles-capitulaire.*`). Accord obtenu, d'après le responsable du projet (décembre 2026) | **Oui** |
| Réfectoire des moines (`refectoire-moines.*`) et porte de la boutique (`porte-boutique.*`) | Formes tirées du relevé, matières reprises de photos de l'abbaye : mêmes accords à vérifier que pour les photos | **Oui** |
| Visages, mains et peaux des habitants (`gens.bin`, `peaux.webp`) | Tirés de MakeHuman, CC0 1.0 : aucune obligation, source citée sur le site. Personnes inventées | **Oui** |
| Bruits de pas (`app/src/steps/`) | Enregistrements de Kenney (kenney.nl) et, pour le gravier, de Nox_Sound ([Freesound 530589](https://freesound.org/s/530589/)), CC0 1.0 : aucune obligation, sources citées sur le site. Herbe et paille complétées par calcul | **Oui** |
| Cloche (`app/src/steps/cloche.mp3`) | [« Friedhof Witikon, Glocke »](https://commons.wikimedia.org/wiki/File:Friedhof_Witikon,_Glocke.ogg), par PT Official, Wikimedia Commons, CC0 1.0 : aucune obligation, source citée sur le site. Ralentie pour sonner plus grave. Ce n'est pas la cloche de l'abbaye, dont le son n'est pas connu | **Oui** |
| Photos (`app/src/photos/`) | Wikimedia Commons, CC BY-SA 3.0 et 4.0, auteurs crédités sous chaque photo et dans les crédits ; elles gardent leur licence, recadrages compris. Deux gravures du dix-neuvième siècle, considérées comme du domaine public. Les autres viennent des fichiers du projet, publiées à la demande de son responsable (décembre 2026) : Georges Vrignaud, Puy Story, plaques et cartes postales anciennes, photos du projet. **Accords non vérifiés** pour Georges Vrignaud, Puy Story (sa signature est hors du cadre, son nom est écrit sous chaque photo) et les documents anciens dont l'auteur n'est pas identifié. Images tirées du relevé laser (`shoot_cloud.py`) : © AGP, droits réservés, comme les points. Deux dessins (`maps/` : veine d'eau, fontaine) sont imaginés pour la visite et le disent | **Oui** |
| Images de la page « Historique » (`app/src/history/`) | Captures du site à différentes dates : mêmes droits et mêmes accords que ce qu'elles montrent | **Oui** |
| Images de travail (`app/src/history/atelier-*`) | Tirées du relevé laser et des photos 360° du responsable du projet, publiées à sa demande. Personnes captées par le laser retirées | **Oui** |
| Voix off (`app/src/voice/`, `pipeline/narration.json`) | Voix de synthèse ElevenLabs, créditée sur le site. Texte adapté de la visite guidée de Philippe Gaury : même accord à obtenir que pour `places.json` | **Oui** |
| Pièces privées : chambres, salles de bain | Magasin Blob privé, servies à `/admin` seulement. Certains scans montrent une personne | Non |
| Code et documentation | CC BY-NC 4.0 ([LICENSE.md](../LICENSE.md)) | Oui |

**Avant de rendre ce dépôt public :**

1. obtenir l'accord de Philippe Gaury pour ses textes, ou les retirer ;
2. accepter que l'adresse du Blob public donne accès aux points de la visite (`DEFAULT_DATA` dans `main.js`, `BASE_URL` dans `coarse_points.py`, et cette documentation). Les chambres n'y sont plus ;
3. repartir d'un historique Git neuf : les commits antérieurs au 9 novembre 2026 contiennent l'ancienne musique, dont les droits ne sont pas réglés.

## Limites de sécurité

- La visite est publique depuis le 9 novembre 2026, mais non indexée (`noindex`). Le mot de passe ne protège que `/admin`, la vue qui montre les chambres des moines.
- Les fichiers des chambres sont dans un magasin Blob privé et ne passent que par `api/prive.js`, avec le cookie de `/admin`. Les autres fichiers de points restent lisibles par qui connaît leur adresse.
- Le code d'accès n'a pas de limite de tentatives.
- Le mot de passe est transmis en clair dans le POST, protégé par HTTPS, et comparé à sa valeur en mémoire.
- Le cookie reste valable tant que le mot de passe ne change pas : on ne peut pas révoquer un seul visiteur.

## Limites techniques

- **Pas de couleur :** les scans n'ont que l'intensité. La pierre, le bois et le ciel se distinguent par le relief et la réflectance, pas par la teinte.
- **Pas d'ombres portées :** la lumière agit sur les normales de l'image, sans géométrie pour projeter une ombre.
- **Écart de recalage :** jusqu'à 2,3 mm d'écart médian sur `ext_ouest`, ce qui reste très faible à l'échelle de la visite.
- **Zones non vues :** le nuage garde les trous laissés derrière les obstacles et là où aucun scanner n'a vu.
- **Sans WebGL 2 :** pas de rendu amélioré, et sans lui pas d'occlusion : le budget est réparti aussi sur ce qui est caché.
- **Préchargement :** sur ordinateur seulement, et lié à un navigateur et à une version du parcours.
- **Tests :** aucun test automatisé.
- **Fichiers hérités :** `build_octree.py` et l'essai `saint_benoit/` sur le Blob, qui ne servent plus. Le commentaire d'en-tête de `convert_zone.py` est à corriger.
- **Fichier volumineux :** `main.js` tient en un seul fichier de plus de 3 000 lignes, et le bundle dépasse 500 Ko (200 Ko compressé), ce qui provoque un avertissement sans conséquence au build.

## Masquer les silhouettes de l'équipe de relevé

### Le besoin

Lors du relevé, l'équipe et les trépieds ont été captés. Le rendu « poétique » doit rester le choix par défaut, avec une option pour les masquer, sans renvoyer les données.

### Où on en est

**En ligne, en option :** le bouton « Masquer silhouettes et trépieds » retire ces points de l'affichage, instantanément, sans aucun envoi de données. Les silhouettes restent visibles par défaut.

**La détection est partielle.** D'après une revue d'images à l'œil, qui donne des estimations et non des mesures :

- la plupart des personnes bien isolées et beaucoup de trépieds disparaissent ;
- environ un quart à un tiers des personnes restent, ainsi que de nombreux trépieds ;
- aucun objet patrimonial touché dans les pièces sensibles examinées, sur un échantillon et non sur toute l'abbaye.

Le masque représente 0,38 % des points grossiers de la zone analysée. La méthode est décrite dans [le pipeline](03-pipeline.md#11-silhouettes-et-trépieds--people_maskpy).

### Pour aller plus loin

Une meilleure couverture demanderait d'assouplir les seuils de `people_mask.py`, au risque de masquer de vrais objets. Toute nouvelle version se contrôle à l'œil sur plusieurs pièces, puis se déploie sans toucher au Blob.
