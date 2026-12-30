// What is told of the Projet 2030. Volumes, materials and uses come from the study of ARCHI TRAV (July 2021) and from the file of the
// owners' association (January 2025); what this site adds to them is said each time.
export const PROJECT_LINKS = [
  { text: 'Reconstruction de l’abbaye de la Grainetière : le projet est encore réalisable d’ici 2030', from: 'Article d’Ouest-France, 7 mai 2024', url: 'https://www.ouest-france.fr/pays-de-la-loire/les-herbiers-85500/reconstruction-de-labbaye-de-la-grainetiere-le-projet-est-encore-realisable-dici-2030-f5b37334-03dd-11ef-b06d-1aa5699c630f' },
  { text: 'Le projet 2030 en 3D', from: 'Vidéo, sur Vimeo', url: 'https://vimeo.com/1016750549' },
  { text: 'Un court podcast à propos du projet 2030', from: 'À écouter sur YouTube', url: 'https://www.youtube.com/watch?v=Mk92sez9vHE' },
];
// What is not in the sketches nor in the files of the project. The same list, for who builds the model, is in pipeline/projet/README.md.
export const PROJECT_INVENTED = [
  ['Mobilier', 'Tout est inventé : comptoir, étagères, tables, bancs, chaises, écran, maquette, autel et pupitre.'],
  ['Équipements', 'L’escalier du réfectoire et sa place, l’ascenseur, les lampes, les garde-corps et les battants des portes.'],
  ['Entrée ouest', 'La hauteur de la passerelle, ses poteaux et les détails du portique. Son tracé suit l’étude de 2021.'],
  ['Façade sud', 'L’appareil des pierres du contrefort et les reprises de maçonnerie, dont deux bouchent des trous du relevé laser.'],
  ['Intérieurs', 'Les enduits, les doublages et les sols.'],
  ['Charpentes', 'Les assemblages, les câbles et l’espacement des chevrons. Leur forme suit les esquisses.'],
  ['Extérieurs', 'Les marches devant la nef et le détail des chemins du jardin. La végétation et les gravats sont retirés sous les nouveaux toits.'],
  ['Transept et chœur', 'La charpente, les vitrages et les toits plats sont simplifiés. Les barres d’acier qui tiennent le verre, la porte nord et le sol sont supposés. Des vitres ferment aussi les trous et le haut des murs en ruine : elles ne sont pas sur les dessins, tout comme l’abside un peu plus couverte.'],
  ['Mesures et couleurs', 'Les hauteurs sont lues sur des dessins à l’échelle. Les teintes sont interprétées.'],
  ['Toit du réfectoire', 'Environ 14 mètres de long ici, alors qu’une élévation en suggère 17 : les planches ne concordent pas entre elles.'],
  ['Choix entre les variantes', 'Les galeries à arcs et la nef seule, que préfère le dossier soumis pour étude à la direction régionale des affaires culturelles début 2025. Ce dossier souhaite garder l’entrée au sud, mais elle n’est pas illustrée ici : l’entrée est à l’ouest, comme en 2021.'],
];
export const isProject = (part) => part === 'projet' || part === 'projet2';

const CREDIT = 'D’après l’étude d’ARCHI TRAV (François Jeanneau) et de l’Agence 6.K Architecture, juillet 2021, et le dossier du projet (Association Immobilière de La Grainetière), soumis pour étude à la direction régionale des affaires culturelles début 2025.';
export const PROJECT_TEXT = {
  credit: CREDIT,
  title: 'Le Projet 2030',
  short: 'Fondée en 1130, l’abbaye aura neuf cents ans en 2030. Un projet propose de rendre un toit et des murs à trois parties disparues : les galeries du cloître, le réfectoire et la nef de l’église.',
  detail: [
    'Ce que vous voyez ici est une interprétation, faite pour ce site d’après les esquisses. Elle n’a pas été soumise à validation au cabinet ARCHI TRAV par l’auteur de ce site.',
    'Rien d’ancien n’est démoli. Le neuf reprend les volumes d’autrefois sans les imiter : toits de cuivre rouge-brun, charpentes et arcs de bois, piliers de granit, grands vitrages. On distingue toujours le neuf de l’ancien.',
    'Le chantier se ferait en trois étapes : les galeries est et nord, puis la galerie sud et le réfectoire, enfin la nef.',
    'C’est une étude, pas un chantier : en janvier 2025, l’avis des services de l’État était encore attendu.',
    'Les volumes et les matériaux suivent les esquisses. Le mobilier, l’escalier, l’ascenseur, les lampes et les détails de l’intérieur sont supposés.',
  ],
  links: PROJECT_LINKS,
};
export const PROJECT_PLACES = {
  entree: {
    title: 'L’entrée',
    short: 'On entrerait par l’ouest, là où se trouvait l’entrée autrefois : une passerelle de bois mène à la vieille porte, sous un portique.',
    detail: ['C’est le dessin de l’étude de 2021. Le dossier du projet, soumis pour étude à la direction régionale des affaires culturelles début 2025, préférerait garder l’entrée au sud, mais elle n’est pas illustrée ici. La hauteur de la passerelle, ses poteaux et le détail du portique sont supposés.'],
  },
  accueil: {
    title: 'Le réfectoire, rez-de-chaussée',
    short: 'L’accueil, la boutique du monastère et le départ des visites.',
    detail: ['Avec l’étage, le bâtiment offrirait environ 280 m². La boutique actuelle deviendrait un musée des pierres sculptées. Le comptoir, les étagères, la maquette et l’escalier sont supposés.'],
  },
  etage: {
    title: 'Le réfectoire, étage',
    short: 'Une salle pour des réunions, des conférences et des séminaires, sous la charpente de bois.',
    detail: ['La charpente tendue par des câbles et les panneaux de bois suivent les esquisses. L’escalier, l’ascenseur, les chaises, l’écran et les lampes sont supposés.'],
  },
  'galerie-sud': {
    title: 'La galerie sud',
    short: 'Des poteaux et de petits arcs de bois, entre des piliers de granit. Ils répondent aux arcades de la galerie ouest.',
    detail: ['L’étude donne deux dessins de galerie. Celui-ci, avec des arcs, a la préférence du dossier soumis pour étude à la direction régionale des affaires culturelles début 2025. La galerie serait construite avec le réfectoire, à la deuxième étape.'],
  },
  'galerie-est': {
    title: 'La galerie est',
    short: 'Elle abriterait la façade de la salle capitulaire. Elle serait construite en premier, avec la galerie nord.',
    detail: ['La hauteur du sol suit les portes anciennes. Les bancs sont supposés.'],
  },
  'galerie-nord': {
    title: 'La galerie nord',
    short: 'Adossée au mur de l’église, elle est un peu plus haute que les autres : quelques marches y mènent.',
    detail: ['Les marches, les piliers et les ouvertures vers le jardin suivent le plan de 2021.'],
  },
  jardin: {
    title: 'Le jardin du cloître',
    short: 'Le jardin retrouverait une galerie sur ses quatre côtés.',
    detail: ['La galerie ouest est ancienne, les trois autres seraient neuves. Les chemins suivent le plan.'],
  },
  nef: {
    title: 'La nef',
    short: 'Elle servirait au festival, aux concerts, et à la messe du dimanche en été.',
    detail: ['Le mur sud est l’ancien, encore debout. Une bande de verre le sépare du toit. Les chaises, l’autel, les lampes et le pupitre sont supposés.'],
  },
  parvis: {
    title: 'La façade de la nef',
    short: 'Une façade de bois et de verre, à la place de celle qui a disparu.',
    detail: ['Le rythme des bois suit l’élévation ouest de 2021. Les marches et les battants de la porte sont supposés.'],
  },
  choeur: {
    title: 'Les ruines du chœur',
    short: 'Dans la version choisie, elles restent à ciel ouvert. La nef se termine par un grand mur de verre qui les regarde.',
    detail: ['Une autre version de l’étude couvre aussi le transept et le chœur. Le bouton « Avec le chœur » la montre.'],
  },
};
export const PROJECT_WIDE_TEXT = {
  title: 'Le transept et le chœur, autre version',
  short: 'L’étude de 2021 propose aussi de couvrir le transept et le chœur, jusqu’à l’abside. Le dossier du projet, soumis pour étude à la direction régionale des affaires culturelles début 2025, préfère la nef seule.',
  detail: ['Le toit plus haut, l’abside ronde et les toits plats des chapelles suivent les esquisses. La charpente et les vitrages sont simplifiés, et la porte du nord, l’autel, le sol et le verre qui bouche les trous des vieux murs sont supposés.', 'Cette interprétation en 3D n’a pas été soumise à validation au cabinet ARCHI TRAV par l’auteur de ce site.'],
};
