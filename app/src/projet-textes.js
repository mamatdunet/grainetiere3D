// What is told of the Projet 2030. Volumes, materials and uses come from the study of ARCHI TRAV (July 2021) and from the programme of the
// owners' association (January 2025); what this site adds to them is said each time.
export const VIDEO = 'https://vimeo.com/1016750549';
export const isProject = (part) => part === 'projet' || part === 'projet2';

const CREDIT = 'D’après l’étude d’ARCHI TRAV (François Jeanneau) et de l’Agence 6.K Architecture, juillet 2021, et le dossier du projet (Association Immobilière de La Grainetière), soumis pour étude à la direction régionale des affaires culturelles début 2025.';
export const PROJECT_TEXT = {
  credit: CREDIT,
  title: 'Le Projet 2030',
  short: 'Fondée en 1130, l’abbaye aura neuf cents ans en 2030. Un projet propose de rendre un toit et des murs à trois parties disparues : les galeries du cloître, le réfectoire et la nef de l’église.',
  detail: [
    'Ce que vous voyez ici est une interprétation, faite pour ce site d’après les esquisses. Le cabinet ARCHI TRAV ne l’a pas validée.',
    'Rien d’ancien n’est démoli. Le neuf reprend les volumes d’autrefois sans les imiter : toits de cuivre rouge-brun, charpentes et arcs de bois, piliers de granit, grands vitrages. On distingue toujours le neuf de l’ancien.',
    'Le chantier se ferait en trois étapes : les galeries est et nord, puis la galerie sud et le réfectoire, enfin la nef.',
    'C’est une étude, pas un chantier : en janvier 2025, l’avis des services de l’État était encore attendu.',
    'Les volumes et les matériaux suivent les esquisses. Le mobilier, l’escalier, l’ascenseur, les lampes et les détails de l’intérieur sont supposés.',
  ],
  links: [{ text: 'Voir la vidéo du projet (Vimeo)', url: VIDEO }],
};
export const PROJECT_PLACES = {
  entree: {
    title: 'L’entrée',
    short: 'On entrerait par l’ouest, là où se trouvait l’entrée autrefois : une passerelle de bois mène à la vieille porte, sous un portique.',
    detail: ['C’est le dessin de l’étude de 2021. Le dossier du projet, soumis pour étude à la direction régionale des affaires culturelles début 2025, préférerait garder l’entrée au sud, mais il ne la dessine pas. La hauteur de la passerelle, ses poteaux et le détail du portique sont supposés.'],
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
  detail: ['Le toit plus haut, l’abside ronde et les toits plats des chapelles suivent les esquisses. La charpente et les vitrages sont simplifiés, et la porte du nord, l’autel et le sol sont supposés.', 'C’est une interprétation, que le cabinet ARCHI TRAV n’a pas validée.'],
};
