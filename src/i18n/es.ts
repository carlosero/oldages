import type { Level } from '../lib/content';
import type { Period } from '../lib/time';

/** Textos de la interfaz. Los de cada mundo están en content/compendio.md. */
export const es = {
  title: 'Eras posibles de la Tierra',

  /** Cómo se escriben los números y las fechas. */
  time: {
    locale: 'es',
    ago: (years: string) => `hace ${years} años`,
    millionsAgo: (millions: string) => `hace ${millions} ${millions === '1' ? 'millón' : 'millones'} de años`,
    beforeChrist: (year: string) => `${year} a.C.`,
    afterChrist: (year: string) => `${year} d.C.`,
    periods: {
      ediacaran: 'Ediacárico',
      cambrian: 'Cámbrico',
      ordovician: 'Ordovícico',
      silurian: 'Silúrico',
      devonian: 'Devónico',
      carboniferous: 'Carbonífero',
      permian: 'Pérmico',
      triassic: 'Triásico',
      jurassic: 'Jurásico',
      cretaceous: 'Cretácico',
      paleogene: 'Paleógeno',
      neogene: 'Neógeno',
      quaternary: 'Cuaternario',
    } satisfies Record<Period, string>,
  },

  modes: { eras: 'Eras con fecha', myths: 'Tiempos míticos', label: 'Qué recorrer' },
  menu: { visit: 'Visitar en 3D', worlds: 'Los 25 mundos', about: 'Cómo funciona', close: 'Cerrar' },

  levels: {
    comprobado: 'Comprobado',
    posible: 'Posible',
    especulativo: 'Especulativo',
    relato: 'Relato',
  } satisfies Record<Level, string>,

  /** Lo primero que ve quien llega. */
  welcome: {
    title: 'Así pudo ser la Tierra',
    what: 'Viaja por 540 millones de años y mira cómo pudo ser el mundo. Hay hechos, ideas posibles y mitos, y siempre se dice cuál es cuál.',
    levels: 'La señal de cada nombre dice qué tan seguro es',
    meaning: {
      comprobado: 'hay pruebas',
      posible: 'encaja con lo que se sabe',
      especulativo: 'sin pruebas, pero no imposible',
      relato: 'una historia, no un dato',
    } satisfies Record<Level, string>,
    start: 'Empezar',
  },

  /** Valen para el globo y para dentro de una maqueta. */
  how: {
    title: 'Cómo se usa',
    turn: 'Gira y acércate',
    turnMouse: 'Arrastra para girar y usa la rueda del ratón para acercarte.',
    turnTouch: 'Arrastra con un dedo y acércate con dos.',
    travel: 'Viaja en el tiempo',
    travelNote: 'En el globo, mueve la línea de abajo y verás cambiar los continentes, el hielo y el mar.',
    enter: 'Entra en los lugares',
    enterNote: 'Toca un nombre para saber qué es. Si lleva un cubo, puedes entrar y verlo en 3D.',
  },

  globe: {
    label: 'Globo terráqueo. Arrastra para girarlo y usa la rueda o dos dedos para acercarte.',
    loading: 'Cargando el relieve de la Tierra',
    failed: 'Este navegador no pudo dibujar el globo, que necesita WebGL 2. Las fichas de los mundos sí funcionan.',
    offline: 'No se pudieron cargar los mapas. Revisa la conexión y vuelve a cargar la página.',
  },

  timeline: {
    label: 'Fecha que muestra el globo',
    hint: 'Arrastra la línea para viajar',
    now: 'En esta época',
    seaCurve: 'nivel del mar',
  },

  reading: {
    ago: (text: string) => text.charAt(0).toUpperCase() + text.slice(1),
    seaLower: (metres: string) => `El mar estaba ${metres} m más abajo`,
    seaHigher: (metres: string) => `El mar estaba ${metres} m más arriba`,
    seaSame: 'El mar estaba casi donde hoy',
    coast: 'La línea clara es la costa de hoy',
    noSea: 'No hay mapas del hielo ni del mar para esta fecha: se ve la costa de hoy',
    deep: (period: string) => `${period}. Los continentes estaban en otro lugar`,
    deepNear: (period: string) => `${period}. Los continentes ya estaban casi donde hoy`,
    myth: 'Fuera del tiempo',
    mythNote: 'Estos relatos no tienen fecha. El mapa es el de hoy y marca dónde se cuentan.',
  },

  card: {
    versions: 'Versiones de este mundo',
    against: 'Lo que tiene en contra',
    places: 'También en el mapa',
    before: 'Más antiguo',
    after: 'Más reciente',
    previous: 'Anterior',
    next: 'Siguiente',
    go: 'Ver en el globo',
  },

  maquette: {
    enter: 'Entrar a la maqueta',
    enterNote: 'Gírala, acércate y toca sus piezas',
    back: 'Volver al globo',
    label: 'Maqueta en tres dimensiones. Arrastra para girarla, usa la rueda o dos dedos para acercarte y toca una pieza para saber qué es. También puedes usar las flechas y las teclas más y menos.',
    loading: 'Levantando la maqueta',
    failed: 'Este navegador no pudo dibujar la maqueta, que necesita WebGL 2. Los textos sí funcionan.',
    offline: 'No se pudo cargar la maqueta. Revisa la conexión y vuelve a cargar la página.',
    stopped: 'El navegador cerró el dibujo. Si no vuelve solo, vuelve a cargar la página.',
    reload: 'Volver a cargar',
    split: 'Separar lo supuesto',
    solid: 'sólido',
    glass: 'translúcido',
    pieces: 'Qué hay en la maqueta',
    all: 'Todas las piezas',
    sources: 'Fuentes',
    source: 'Fuente',
    noSource: 'Relato Alterwelt, resumido en el compendio',
    whole: 'Ver la maqueta entera',
    sea: 'Nivel del mar',
    compare: 'Para comparar',
    notHere: 'no estaba aquí',
  },

  about: {
    title: 'Cómo funciona',
    levels: 'Qué tan seguro es cada mundo',
    levelsIntro: 'Cada mundo, y cada versión de un mundo, lleva uno de estos cuatro niveles.',
    map: 'De dónde sale el mapa',
    sources: {
      paleodem: {
        name: 'PaleoDEM, de Christopher Scotese y Nicky Wright',
        use: 'Continentes y relieve, de hace 5 a 540 millones de años.',
        licence: 'CC BY 4.0',
      },
      paleomist: {
        name: 'PaleoMIST 1.0, de Evan Gowan y colegas',
        use: 'Hielo y nivel del mar en los últimos 80.000 años.',
        licence: 'CC BY 4.0',
      },
      etopo: { name: 'ETOPO 2022, de NOAA', use: 'Relieve y fondo del mar de hoy.', licence: 'Uso libre' },
    },
    colours: 'Qué es aproximado',
    coloursText:
      'La forma de la tierra, el mar y el hielo de los últimos 80.000 años salen de datos publicados. Los colores no: el proyecto calcula dónde habría selva, desierto o mar congelado a partir del relieve y la latitud. En el pasado remoto también calcula así los casquetes de hielo. Sirven para hacerse una idea, no para medir.',
    gapText:
      'Entre hace 80.000 años y hace 5 millones no hay mapas del hielo ni del mar en estas fuentes, así que el globo muestra la costa de hoy y lo avisa.',
    models: 'Cómo se hicieron las maquetas',
    modelsText:
      'Las levantamos en Blender, con programas que también son libres. Las medidas salen de los estudios que cita cada pieza. Lo que no se sabe lo completamos nosotros, y el botón «Separar lo supuesto» lo vuelve translúcido.',
    credits: 'Ver los datos y materiales de cada una',
    text: 'De dónde salen los textos',
    textBody:
      'Las 25 fichas vienen de un compendio con enlaces a sus fuentes. Lo que la evidencia contradice aparece como «Relato», con lo que tiene en contra a la vista.',
    compendium: 'Leer el compendio completo',
    code: 'El código es libre',
    codeText: 'Todo el proyecto está en GitHub, para usarlo, corregirlo o llevarlo a otro idioma.',
    repository: 'Abrir el repositorio',
  },

  list: {
    title: 'Los 25 mundos',
    eras: 'Eras con fecha',
    myths: 'Tiempos míticos, sin fecha',
  },

  visits: {
    title: 'Mundos que puedes visitar',
    intro: 'Son maquetas en 3D hechas para este sitio. Gíralas, acércate y toca cada cosa para saber qué es y qué tan segura es.',
    mark: 'se puede visitar en 3D',
    others: 'Otros mundos para visitar',
  },

  credits: { deep: 'Relieve: PaleoDEM', recent: 'Relieve: ETOPO 2022. Hielo y mar: PaleoMIST', colour: 'Color aproximado' },
};

/** Lo que tiene que traer cada idioma. */
export type Texts = typeof es;
