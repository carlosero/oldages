import type { Texts } from './es';

/** Textos de la interfaz en inglés. Los de cada mundo están en content/en/. */
export const en: Texts = {
  title: 'Possible Ages of the Earth',

  time: {
    locale: 'en',
    ago: (years) => `${years} years ago`,
    millionsAgo: (millions) => `${millions} million years ago`,
    beforeChrist: (year) => `${year} BC`,
    afterChrist: (year) => `${year} AD`,
    periods: {
      ediacaran: 'Ediacaran',
      cambrian: 'Cambrian',
      ordovician: 'Ordovician',
      silurian: 'Silurian',
      devonian: 'Devonian',
      carboniferous: 'Carboniferous',
      permian: 'Permian',
      triassic: 'Triassic',
      jurassic: 'Jurassic',
      cretaceous: 'Cretaceous',
      paleogene: 'Paleogene',
      neogene: 'Neogene',
      quaternary: 'Quaternary',
    },
  },

  modes: { eras: 'Dated ages', myths: 'Mythic times', label: 'What to explore' },
  menu: { visit: 'Visit in 3D', worlds: 'The 25 worlds', about: 'How it works', close: 'Close' },

  levels: {
    comprobado: 'Proven',
    posible: 'Possible',
    especulativo: 'Speculative',
    relato: 'Story',
  },

  welcome: {
    title: 'Earth as it may have been',
    what: 'Travel through 540 million years and see what the world may have been like. There are facts, possible ideas and myths, and you are always told which is which.',
    levels: 'The sign on each name says how certain it is',
    meaning: {
      comprobado: 'there is evidence',
      posible: 'it fits what we know',
      especulativo: 'no evidence, but not impossible',
      relato: 'a tale, not a fact',
    },
    start: 'Start',
  },

  how: {
    title: 'How to use it',
    turn: 'Turn and zoom in',
    turnMouse: 'Drag to turn, and use the mouse wheel to zoom in.',
    turnTouch: 'Drag with one finger and zoom in with two.',
    travel: 'Travel in time',
    travelNote: 'On the globe, move the line at the bottom and watch the continents, the ice and the sea change.',
    enter: 'Go into the places',
    enterNote: 'Select a name to find out what it is. If it has a cube, you can go in and see it in 3D.',
  },

  globe: {
    label: 'Globe of the Earth. Drag to turn it, and use the wheel or two fingers to zoom in.',
    loading: 'Loading the shape of the Earth',
    failed: 'This browser could not draw the globe, which needs WebGL 2. The world cards still work.',
    offline: 'The maps could not be loaded. Check your connection and reload the page.',
  },

  timeline: {
    label: 'Date shown on the globe',
    hint: 'Drag the line to travel',
    now: 'In this age',
    seaCurve: 'sea level',
  },

  reading: {
    ago: (text) => text.charAt(0).toUpperCase() + text.slice(1),
    seaLower: (metres) => `The sea was ${metres} m lower`,
    seaHigher: (metres) => `The sea was ${metres} m higher`,
    seaSame: 'The sea was about where it is today',
    coast: 'The pale line is today’s coast',
    noSea: 'There are no maps of the ice or the sea for this date: you are seeing today’s coast',
    deep: (period) => `${period}. The continents were somewhere else`,
    deepNear: (period) => `${period}. The continents were almost where they are today`,
    myth: 'Outside time',
    mythNote: 'These stories have no date. The map is today’s and marks where they are told.',
  },

  card: {
    versions: 'Versions of this world',
    against: 'What speaks against it',
    places: 'Also on the map',
    before: 'Older',
    after: 'More recent',
    previous: 'Previous',
    next: 'Next',
    go: 'See it on the globe',
  },

  maquette: {
    enter: 'Enter the model',
    enterNote: 'Turn it, zoom in and select its pieces',
    back: 'Back to the globe',
    label: 'Three-dimensional model. Drag to turn it, use the wheel or two fingers to zoom in, and select a piece to find out what it is. The arrow keys and the plus and minus keys also work.',
    loading: 'Building the model',
    failed: 'This browser could not draw the model, which needs WebGL 2. You can still read the texts.',
    offline: 'The model could not be loaded. Check your connection and reload the page.',
    stopped: 'The browser stopped the drawing. If it does not come back by itself, reload the page.',
    reload: 'Reload',
    split: 'Fade the unproven',
    solid: 'solid',
    glass: 'see-through',
    pieces: 'What is in the model',
    all: 'All the pieces',
    sources: 'Sources',
    source: 'Source',
    noSource: 'Alterwelt story, summarized in the compendium',
    whole: 'See the whole model',
    sea: 'Sea level',
    compare: 'For comparison',
    notHere: 'it was not here',
  },

  about: {
    title: 'How it works',
    levels: 'How certain each world is',
    levelsIntro: 'Every world, and every version of a world, carries one of these four levels.',
    map: 'Where the map comes from',
    sources: {
      paleodem: {
        name: 'PaleoDEM, by Christopher Scotese and Nicky Wright',
        use: 'Continents and terrain, from 5 to 540 million years ago.',
        licence: 'CC BY 4.0',
      },
      paleomist: {
        name: 'PaleoMIST 1.0, by Evan Gowan and colleagues',
        use: 'Ice and sea level over the last 80,000 years.',
        licence: 'CC BY 4.0',
      },
      etopo: { name: 'ETOPO 2022, by NOAA', use: 'The land and sea floor of today.', licence: 'Free to use' },
    },
    colours: 'What is approximate',
    coloursText:
      'The shape of the land, and the sea and ice of the last 80,000 years, come from published data. The colors do not: the project works out where there would have been rainforest, desert or frozen sea from the terrain and the latitude. For the distant past it works out the ice caps the same way. They are there to give you an idea, not to be measured.',
    gapText:
      'Between 80,000 and 5 million years ago these sources have no maps of the ice or the sea, so the globe shows today’s coast and says so.',
    models: 'How the models were made',
    modelsText:
      'We build them in Blender, with programs that are open too. The measurements come from the studies each piece cites. What nobody knows we fill in ourselves, and the “Fade the unproven” button turns it see-through.',
    credits: 'See the data and materials behind each one (in Spanish)',
    text: 'Where the texts come from',
    textBody:
      'The 25 cards come from a compendium with links to its sources. What the evidence contradicts is shown as a “Story”, with what speaks against it in plain sight.',
    compendium: 'Read the full compendium (in Spanish)',
    code: 'The code is open',
    codeText: 'The whole project is on GitHub, for you to use, correct or take to another language.',
    repository: 'Open the repository',
  },

  list: {
    title: 'The 25 worlds',
    eras: 'Dated ages',
    myths: 'Mythic times, with no date',
  },

  visits: {
    title: 'Worlds you can visit',
    intro: 'They are 3D models made for this site. Turn them, zoom in and select anything to see what it is and how sure we can be of it.',
    mark: 'can be visited in 3D',
    others: 'Other worlds to visit',
  },

  credits: { deep: 'Terrain: PaleoDEM', recent: 'Terrain: ETOPO 2022. Ice and sea: PaleoMIST', colour: 'Approximate color' },
};
