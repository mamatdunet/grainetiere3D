# 7. Comment l'IA a travaillé

Ce projet a été écrit par un assistant de code, Claude Code (Anthropic), dirigé en langage courant par le responsable du projet. Cette page dit comment : les étapes, les méthodes, les erreurs, et ce qu'un développeur doit savoir avant de reprendre le dépôt. Pour le grand public, le site a une page [« Historique »](../app/historique.html), avec des images de chaque version. Les consignes reçues sont dans [Les demandes faites à l'IA](08-demandes.md).

## Ce que cette page sait, et ne sait pas

- **Du 22 au 29 décembre 2026 :** écrit d'après l'historique Git et les échanges de travail.
- **Avant le 9 novembre 2026 :** l'historique Git a été remis à neuf avant la publication, pour en retirer une musique sans droits. Le premier commit contient déjà un visualiseur complet. Cette période n'est connue que par la documentation écrite à l'époque.

## Qui a fait quoi

| Le responsable du projet | L'IA |
| --- | --- |
| Fournit les scans, les photos, le guide de visite, les plans et les gravures | Lit, mesure et convertit ces sources |
| Dit ce qu'il voit et ce qui le gêne, souvent avec une capture d'écran | Cherche la cause, propose et code |
| Obtient les accords pour les photos | Tient le compte des droits, et laisse un fichier de côté tant que l'accord manque |
| Décide de chaque mise en ligne | Pousse sur une branche, vérifie, demande, puis met en ligne |
| Tranche sur le goût : rythme, lumière, vitres, silence des indicateurs | Prend les décisions techniques |

## La boucle de travail

```mermaid
flowchart LR
  A[Demande en langage courant,<br>souvent une capture] --> B[Lecture du code<br>et des sources]
  B --> C[Modification ou<br>nouveau script]
  C --> D[Construction locale]
  D --> E[Images prises dans un<br>vrai navigateur]
  E -->|défaut visible| C
  E -->|bon| F[Branche et compte rendu]
  F -->|accord explicite| G[Fusion et mise en ligne]
  G --> H[Comparaison du site<br>avec la version locale]
```

Le point décisif est l'étape des images. L'IA ne voit pas la page qu'elle écrit : elle pilote Chromium avec Playwright, place la caméra à des coordonnées précises, prend une image et la regarde. La plupart des défauts de cette liste ont été trouvés ainsi, avant ou après que le responsable les signale. Pour le seul travail du 22 au 24 décembre, cela représente environ 1 100 commandes et 500 lectures de fichiers ou d'images.

`window.__nuage`, exposé par `main.js`, sert à cela : il donne la caméra, la visite, le drone et le modèle en couleurs aux scripts de contrôle.

## Les étapes

| Date (2026) | Ce qui change | Commits | Ce qui était difficile |
| --- | --- | --- | --- |
| Jusqu'au 5 novembre | 643 scans E57 (389 Gio) convertis en octrees ; visualiseur WebGL ; parcours calculé ; masques | `b787075` | Le volume : la conversion tourne dans une machine temporaire, à côté du stockage, et le navigateur ne lit que les octets utiles |
| 8 et 9 novembre | Casque, gommage à la main, menu mobile, charte graphique, ouverture au public, chambres protégées | `112f0a9` à `b866cad` | Séparer ce qui est public de ce qui est privé, jusqu'au stockage |
| 22 décembre | Voix off ; modèle en couleurs ; premières salles ; vol d'ouverture | `9459b85` à `7a5df33` | Caler un texte sur un parcours déjà minuté, et la caméra sur le texte |
| 23 décembre | Sous-titres, photos, chiffres animés ; église, galeries et réfectoire relevés ; drone ; salle capitulaire et tour de l'abbé | `4d78cf8` à `8221e27` | La mémoire du navigateur, qui fermait la page en pleine visite |
| 24 décembre | Murs, chemins, toits, portes et ruines refaits d'après le laser ; aile ouest ; abbaye reconstruite en entier ; plan cliquable | `41b6ed3` à `566ffd3` | Ne plus inventer : remplacer un relief supposé par le relief mesuré |
| 24 décembre, ensuite | Chambre des cloches, angle des galeries, pièces de l'aile ouest | voir `git log` | Raccorder des bâtiments supposés à des murs mesurés |
| 25 décembre | Tours pointues, aile est plus haute, pignons et croix de l'abbaye reconstruite ; plan au doigt | voir `git log` | Suivre un dessin sans déplacer les murs que le laser a mesurés |
| 26 décembre | Abbaye reconstruite habitée : mobilier, 98 figures animées, puis de vrais visages et de vraies mains ; même pierre partout | voir `git log` | Sculpter des visages à la formule donnait des poupées : partir d'un corps humain libre de droits ; comprendre que le bleu d'un mur venait de sa lumière autant que de sa pierre |
| 26 décembre | Nef meublée, 76 habitants qui répondent, pas différents selon le sol et le lieu | voir `git log` | Faire dire au modèle lui-même la matière sous chaque pas, plutôt que dessiner des zones à la main : une seule carte sert aux pieds et aux oreilles |
| 26 décembre | Promenade d'un moine et conversations à voix haute ; soleil à sa vraie place, relief et ombres de contact ; menu unique ; mémoire des couleurs divisée par deux sur téléphone | `a130f27` à `0b460a6` | Ajouter sans compliquer : une fonction de plus demande souvent de retirer un bouton |
| 27 décembre | Deux abbayes séparées dès l'accueil ; salles anciennes ; portes ouvertes au moine ; vrais arbres ; lèvres animées | `734de35` à `880dfbb` | Séparer deux époques qui partagent les mêmes murs |
| 27 décembre, ensuite | Vol de drone reconstruit plus complet, cloche, noms des pièces, fin en vue d'ensemble ; pas enregistrés ; cartes de situation | `9fd8916` et suivants | Garder un vol calme avec plus de pièces à traverser |
| 27 décembre, le soir | Visite guidée revue lieu par lieu : basse-cour, destructions successives, photos de la ferme et de la restauration, plan agrandi avant chaque lieu, réfectoire des moines en couleurs, portes ajustées aux murs | voir `git log` | Montrer ce qui a disparu sans le faire passer pour attesté |
| 28 décembre | Gros plan à côté de la vue pour chaque détail cité : photo, ou image tirée du relevé laser ; détail entouré dans la vue en couleurs ; « Vue actuelle » dans la tour de l'abbé ; dessin du blason retiré | voir `git log` | Montrer la pierre elle-même, sans charger le nuage de points |
| 28 décembre | Vol en drone : musique d'aventure ; une voix annonçant chaque lieu, essayée puis retirée | voir `git log` | Donner du souffle au vol |
| 28 décembre, le soir | Exploration de l'abbaye reconstruite dans un casque Quest 2, avec un modèle allégé | `28e1fe1` | Passer de 4 millions de triangles à ce qu'un casque dessine deux fois, 72 fois par seconde |
| 29 décembre | Casque : abbaye d'aujourd'hui, visite guidée, rotation continue, aide toujours en vue, menu réduit ; vols en drone filmés tout autour de soi | `c5b7f61` et suivants | Filmer 10 749 images sans carte graphique ni saturer la mémoire ; sons calés sur le film par le calcul |
| 29 décembre, ensuite | Abbaye reconstruite refaite en entier, aux mesures du laser mais sans le relevé : tuiles modélisées, escalier de la tour, étages, pièces privées d'autrefois, 125 habitants | voir `git log` | Une seule lumière et une seule pierre partout ; faire marcher quelqu'un sur quatre niveaux de sol |
| 29 décembre, ensuite | Quatre passages rouverts à pied (bas de l'escalier de la tour, porche des galeries nord et ouest, porte d'entrée, salle commune) et deux fentes fermées dans les murs | voir `git log` | Le contrôle vérifiait que chaque pièce était atteinte, pas par quel chemin : la cuisine et le cabinet l'étaient tous deux, l'escalier entre eux était coupé. `check_walk.py` regarde désormais chaque passage |
| 29 décembre, enfin | « Dans la peau d'un moine » dans le casque ; vols refaits avec le modèle de la page, 5760 points tout autour | voir `git log` | Filmer sans carte graphique : ne dessiner que les triangles qui se voient, et tenir dans la mémoire |
| 30 décembre | Projet 2030 : une troisième abbaye, avec visite guidée, vol et exploration, intérieurs compris | voir `git log` | Lire des planches d'architecte et les caler sur le relevé ; faire de l'ombre sous un toit neuf sans recalculer les murs anciens |

## Les choix qui structurent le code

1. **Tout calculer d'avance.** Parcours, regard, vol du drone, masques, sous-titres et plan sont des fichiers. Le navigateur les lit, il ne cherche rien. Chaque fichier a son script dans `pipeline/`, qu'on peut relancer.
2. **Deux représentations, un repère.** Le nuage de points est la mesure ; le modèle en couleurs est une image de cette mesure. Ils partagent les mêmes coordonnées, ce qui permet de passer de l'un à l'autre sans bouger la caméra.
3. **Géométrie écrite par programme.** Les parties reconstituées ne sortent pas d'un logiciel de modelage : `pipeline/walls/*.py` les écrit en cotes, calées sur les murs relevés. Une correction est donc une ligne modifiée, puis un calcul de lumière.
4. **Dire ce qui est supposé.** Un bâtiment reconstitué porte toujours la mention « interprétation », à l'écran et dans la voix. Les tableaux de [`pipeline/walls/README.md`](../pipeline/walls/README.md) séparent le mesuré, le documenté et le supposé.
5. **Pas de serveur.** Ni base de données, ni compte, ni mesure d'audience. Seules les chambres privées passent par une fonction protégée.

## Ce qui a mal tourné

| Symptôme | Cause | Correction | Leçon |
| --- | --- | --- | --- |
| La visite revenait seule à l'accueil | Le navigateur fermait la page, faute de mémoire : modèle envoyé trois fois à la carte graphique, points jamais libérés | `gpu.js` n'en garde aucune copie, et la page sait reprendre où elle s'est arrêtée | Mesurer la mémoire, pas seulement la fluidité |
| La voix se coupait au milieu des phrases | Les coupes suivaient le texte, pas le son | Coupe dans les vrais silences de l'enregistrement | Se fier au signal |
| Des murs « boursouflés » en couleurs, lisses dans les points | Le maillage lissait le relevé, et un faux relief de pierres était dessiné par-dessus | Façades refaites en plans, avec les vraies pierres lues dans l'intensité du laser | Comparer à la source avant d'embellir |
| L'image clignotait à la frontière de deux salles | La page changeait de modèle à chaque pas | Un seuil différent pour entrer et pour sortir | Compter les changements dans un contrôle |
| Des barres aux fenêtres, une galerie en briques | Détails inventés | Retirés ou repris d'après les photos | Ce qui n'est pas documenté doit être signalé, ou absent |
| De grandes fenêtres dans la salle des gardes | Des niches prises pour des fenêtres, sans vérifier où le laser traversait le mur | Trois meurtrières et un petit jour vitré, à leurs mesures | Une ouverture se mesure dans les points avant de se dessiner |
| Plusieurs bâtiments se relevaient ensemble pendant la visite | Un seul interrupteur pour tout | Chaque partie se relève seule, quand la voix en parle | Le récit commande l'image |
| Le drone donnait le mal de mer | Inclinaison réaliste | Au plus 9° dans les virages, regard tenu sur l'abbaye | Le réalisme n'est pas toujours le but |
| Image dédoublée dans l'abbaye reconstruite | Le bouchage des jours entre les pierres lisait l'image de travail avec les coordonnées de l'écran, faux dès que leurs finesses diffèrent | Coordonnées ramenées à l'image de travail | Tester à plusieurs finesses d'image |
| Plus aucun nom de pièce pendant le vol | Les noms vivaient dans l'affichage « Indicateurs », supprimé à la demande | Noms rétablis, toujours visibles | Avant de retirer un bouton, lister tout ce qu'il commande |
| Le mur d’entrée de la boutique disparaissait | Une salle ne pouvait avoir qu’un modèle associé : la nouvelle porte chassait l’ancien | Une liste au lieu d’une seule place | Une structure qui remplace en silence cache la perte |
| Portes de travers, avec du vide autour | Vantaux dessinés à l’angle du relevé, sans les raccorder au mur | Vantaux posés à plat contre leur embrasure (`portes.py`) | Regarder les raccords, pas seulement les pièces |
| Trous noirs dans les murs, vus dans le casque | Les morceaux proches et lointains du modèle n’étaient pas coupés aux mêmes endroits | Chaque morceau allégé seul, bords fixes | Chercher la cause avant de changer les réglages : trois essais au hasard n’ont rien donné |
| Fissure noire dans un pilier du cloître, au casque | Le relevé est livré en dalles : l’allègement déplaçait leurs bords de quelques centimètres, chacune de son côté | Bords mitoyens figés | Regarder de près avant de lancer des heures de calcul |
| Pièces disparates et trous entre les toits de l'abbaye reconstruite | Du neuf ajouté sur le relevé, morceau par morceau | Un modèle entier, indépendant, bâti sur les mêmes mesures | Quand les raccords se multiplient, repartir d'un plan |
| Vol en drone saccadé dans le casque | Trop de choses à dessiner en direct | Vidéo tout autour, calculée d’avance, comme le demandait le responsable du projet | Suivre la solution demandée avant d’en essayer une autre |
| Vols flous dans le casque | Filmés avec le modèle allégé, à 11 points par degré, très comprimés | Refaits avec le modèle de la page, à 16 points par degré | Un film calculé d'avance n'a pas à économiser : prendre le meilleur modèle |
| Morceaux du nouveau film sans murs ni sol | Mémoire pleine : le système tue le processus de dessin, que le navigateur relance sans les murs et sans le dire | Chaque morceau est contrôlé avant d'être gardé | Regarder les premières images avant de laisser tourner des heures |
| Carrés clairs et sombres sur les tentures, sur le site comme dans le casque | L'endroit et l'envers de chaque tissu occupaient exactement la même place | Les deux faces écartées de 3 mm au dessin | Un film rend visible ce qu'une image fixe cache |
| Meubles d'aujourd'hui dans le film de l'abbaye reconstruite | Le programme du film chargeait le modèle deux fois, et l'exemplaire en trop restait affiché | Un seul chargement, ce qui libère aussi de la mémoire | Survoler tout le trajet en petites images avant un long calcul |
| Images du film coupées au calcul sur un Mac (« Truncating packet ») | ffmpeg y lisait mal les images reçues par `-` | Lecture par `pipe:0` ; les 359 morceaux des deux films sont complets | Essayer quelques morceaux sur une nouvelle machine avant de tout lancer |
| L'ancien film passe encore dans le Quest 2, alors que le nouveau est en ligne | Cause probable : le site demandait au navigateur s'il lisait le format (`canPlayType`) et, sur un non, gardait l'ancien film sans le dire. À confirmer dans le casque | Chaque film est réellement essayé, une version de secours tirée des nouvelles images est en ligne depuis le 30 décembre, et l'aide dit quel film passe | Une solution de repli doit se voir, sinon personne ne sait qu'elle a servi |

## Ce qui est contrôlé avant une mise en ligne

Le dépôt n'a pas de tests automatiques. Les contrôles sont des scripts écrits au fil du travail, hors du dépôt :

- images aux mêmes points de vue, aujourd'hui et reconstruit, partie par partie ;
- distance du drone aux obstacles, vitesse de rotation, durée du tour (affichées par `fly_drone.py`) ;
- plan, menus, pause, reprise et sous-titres, sur ordinateur et téléphone simulé ;
- nombre de changements de modèle à l'arrêt, erreurs de la page ;
- après la mise en ligne : chaque fichier du site comparé à celui construit localement, et `/admin` toujours fermé.

**Limites :** ces images viennent d'un navigateur sans carte graphique. Elles prouvent ce qui est dessiné, pas la fluidité. Aucun téléphone réel ni casque n'a été utilisé par l'IA : le casque est essayé dans un Quest 2 simulé, puis par le responsable du projet dans un vrai.

## D'une photo à une pièce en 3D

La page « Historique » montre ces étapes en images, dans sa section [« Dans l'atelier de l'IA »](https://grainetiere3d.vercel.app/historique#atelier). En termes techniques, pour une photo 360° :

1. **Repères.** L'IA regarde le modèle dessiné en projection équirectangulaire et la photo, et note les pixels de points communs (17 pour le premier étage de la tour de l'abbé).
2. **Pose.** Les points du modèle ont une position 3D connue. Un moindre carré robuste (`least_squares`, perte `soft_l1`) en tire la position et l'orientation de l'appareil, soit 6 inconnues, avec plusieurs départs pour éviter un minimum local.
3. **Contrôle.** Arêtes du modèle dessinées sur la photo, puis image d'intensité du laser calculée depuis la même pose. L'écart se voit à l'œil. Un photographe qui assemble un 360° à la main ne reste pas immobile : le calage est ensuite affiné localement.
4. **Masques.** Les meubles et les objets sont entourés par des polygones écrits à la main par l'IA, en regardant la photo. Ils sont exclus de la projection sur les murs, et les trous sont complétés à partir du voisinage : ces zones sont inventées.
5. **Meubles.** Un plan des points entre 6 cm et 2,30 m du sol donne l'emprise et la hauteur de chacun. Ils sont modélisés un par un, avec les couleurs de la photo.
6. **Cuisson.** Couleurs et ombres sont écrites dans l'atlas de la pièce. Voir [`pipeline/rooms/README.md`](../pipeline/rooms/README.md).

Sans photo, il reste le relief : une façade aplatie en image de profondeur suffit à relever ses ouvertures. C'est aussi là que l'IA se trompe le plus, faute de couleur pour trancher (voir la salle des gardes, dans les erreurs).

## Reprendre le projet

1. Lire [l'architecture](01-architecture.md), puis [le visualiseur](04-visualiseur.md).
2. Lancer `npm install` puis `npm run dev` dans `app/` : aucun secret n'est nécessaire.
3. Pour une correction de géométrie, partir de [`pipeline/walls/README.md`](../pipeline/walls/README.md). Les étapes lourdes demandent les nuages de points, qui ne sont pas dans le dépôt.
4. Avant de publier une photo ou un texte, lire [les droits](06-limites-et-droits.md#droits-et-publication).

Trois dettes à connaître : `main.js` dépasse 3 800 lignes ; plusieurs scripts de `pipeline/walls/` ont été écrits pour servir une fois et sont très compacts ; les contrôles ci-dessus gagneraient à entrer dans le dépôt.
