# Cómo se describe una maqueta

La página no sabe nada de ningún lugar: todo lo que muestra sale de dos sitios.

- **Los textos**, en `content/escenas/<lugar>.json`: qué es cada pieza, qué tan segura es, de dónde sale y desde dónde se mira.
- **El modelo**, en `public/scenes/<lugar>/`: formas, luz, recorridos, humo, color del agua. Lo hacen los programas de `blender/`, y [su guía](../blender/README.md) explica cómo.

Para añadir una maqueta a un mundo del globo no hay que tocar el código.

Al lado del modelo va su foto para la lista «Visitar en 3D»: `public/scenes/<lugar>/portada.webp`, de 640 × 400 y sacada de la propia página.

## Los textos

```jsonc
{
  "world": "E10",                 // el mundo del globo al que pertenece
  "title": "Giza en plena construcción",
  "center": [380, -200],          // centro del disco: metros al este y al norte del punto cero
  "radius": 1200,                 // metros
  "versions": {
    "evidencia": {                // la misma versión que tiene el mundo. Las que no estén aquí se quedan en su ficha
      "file": "evidencia",        // nombre de sus archivos en public/scenes/giza/
      "when": "Hacia 2550 a.C.",
      "intro": "Giza en plena obra, durante la crecida del Nilo.",
      "missing": "La Esfinge no sale porque todavía no existía.",
      "view": { "at": [330, -300, 30], "from": [128, 24, 1500] },
      "pieces": [
        {
          "id": "piramide",       // el mismo id que llevan sus objetos en Blender
          "name": "Gran Pirámide",
          "level": "comprobado",  // comprobado, posible, especulativo o relato
          "text": "Su base mide 230 metros de lado.",
          "sources": [{ "name": "Ministerio de Antigüedades de Egipto", "url": "https://…" }],
          "pins": [[-22, -72, 116]],
          "from": [146, 24, 520],
          "main": true
        }
      ]
    }
  }
}
```

Las posiciones son siempre **este, norte, altura**, en metros. `from` es **rumbo, grados y metros**: desde qué lado se mira (0 es el norte, 90 el este), a cuántos grados sobre el horizonte y a qué distancia. Con grados negativos se mira hacia arriba.

Una marca se esconde si algo la tapa desde donde está la cámara, así que va encima de su pieza o por fuera de ella, nunca dentro. También puede ir en el corte del disco o en algo que cuelgue por debajo. Al separar, lo supuesto deja de tapar y se puede atravesar. El suelo no, porque debajo no hay nada: si es supuesto, sigue macizo, pero liso y con algo del color de su nivel.

Lo que puede llevar una pieza, además:

| Campo | Para qué |
| --- | --- |
| `main` | Su nombre se ve desde lejos. Las demás aparecen al acercarse |
| `backdrop` | Terreno o agua: si el dedo cae al lado de algo pequeño, gana lo pequeño |
| `against`, `againstSources` | Lo que tiene en contra y de dónde sale. Obligatorio en las de Alterwelt, que son las únicas que pueden ir sin `sources` |
| `span` | En qué parte del recorrido del mar existe |
| `unseen` | No tiene modelo, solo su marca, porque está enterrada o dentro de otra |
| `compare` | No estaba allí: se pone solo para comparar tamaños, como una persona de hoy o un edificio conocido. No lleva `level`. La página lo dice, no lo cuenta en la leyenda y lo deja sólido al separar |
| `buoy` | Cuando el mar la cubre, su marca se queda flotando encima en vez de esconderse |

## Varias versiones de un lugar

Si dos versiones comparten `center` y `radius`, al pasar de una a otra la cámara no se mueve y se compara el mismo sitio. Si no, vuela a la vista de la nueva. `center` y `radius` pueden ir también dentro de cada versión.

Con `"fly": true` una versión siempre se mira desde su propia vista, aunque el disco sea el mismo. Sirve cuando lo que hay mide algo muy distinto.

## Un mar que sube

```jsonc
"sea": {
  "start": 0,                     // en cuál se empieza
  "stops": [
    { "label": "Hace 20.000 años", "level": -120, "note": "Europa y las islas estaban unidas." },
    { "label": "Hoy", "level": 0, "note": "El mar de ahora." }
  ]
},
"pieces": [
  { "id": "campamento", "span": [0, 0.5], … },   // desaparece a medio camino de la segunda parada
  { "id": "faro", "span": [0.5, 1], … }          // y ahí aparece este
]
```

La página pone un control para recorrer las paradas y enseña al lado los metros de `level`, así que el cero tiene que significar algo: el mar de hoy, por ejemplo. La orilla, la profundidad y el corte del disco salen del terreno, a cualquier altura del agua. Al elegir una pieza en la lista, el mar va solo a la parada más cercana en la que existe y no está bajo el agua. Por eso el terreno necesita su fondo hasta el borde del disco, y el modelo, una lámina de agua.

## Lo que viaja con el modelo

Lo escribe Blender en `data/<lugar>/<versión>-raw.json` y `scripts/pack-scene.mjs` lo mete en el modelo. Aquí las posiciones se cuentan desde el centro del disco, no desde el punto cero.

```jsonc
{
  "stage": { "side": 2432, "half": 1216, "radius": 1200, "cover": ["selva"] },
  "mood": {
    "azimuth": 226, "height": 47,             // de dónde viene el sol, para lo que se mueve
    "sun": [0.99, 0.89, 0.73], "sky": [0.15, 0.2, 0.3], "spark": [9, 7.6, 5.6],
    "water": { "shallow": [0.1, 0.09, 0.05], "deep": [0.01, 0.03, 0.03], "clear": 0.7, "rough": 0.3, "foam": 0 },
    "air": { "haze": 3000 }                   // cielo y bruma. Sin esto, la página los saca del sol
  },
  "motions": { "tapir": { "TROT": "" } },     // cómo se mueve cada modelo
  "metals": { "bronze": 0.35 },               // piedras que son de metal
  "skins": { "crown": ["follaje", 560] },     // copias quietas con una imagen que se repite
  "zones": { "canal": [[700, -600], [900, -600], [900, -300]] },
  "green": { "piece": "plantas", "bare": [0.36, 0.27, 0.15] },
  "spots": { "emitters": [{ "kind": "smoke", "piece": "hornos", "at": [120, 40, 18], "size": 2, "height": 40 }] }
}
```

- **`stage.cover`**: piezas que tapan el suelo casi por completo, como las copas de una selva. La niebla, la espuma y el humo se apoyan en ellas y no en el terreno que esconden debajo. Se escribe solo si hace falta.
- **`zones`**: trozos del agua que al tocarse son otra pieza. Hasta tres.
- **`green`**: a qué pieza pertenece el verde pintado en el suelo. Si es supuesta, al separar se vuelve de color `bare`.
- **`motions`**: gente, animales, barcos, aves y plantas ya se mueven según empieza su nombre (`man`, `cow`, `boat`, `bird`, `tree`…). Aquí se cambia o se añade: `WALK` y `TROT` (dos y cuatro patas), `CRAWL` (muchas), `WORK`, `FLOAT`, `ROW`, `FLAP`, `SWAY`, `HOVER` y `TILT`. `{}` lo deja quieto. Con cualquiera se puede poner `PACE`, el ritmo: 1 es lo normal, y un gigante que trabaja a 0.3 parece de verdad enorme. La tabla de abajo dice qué número lleva cada uno.
- **`metals`**: piedras que son de metal, por el nombre de su imagen, y su aspereza: de 0.2, casi un espejo, a 0.5, mate.
- **`skins`**: las copias solo tienen el color de cada cara. Con esto, las que no andan (árboles, rocas, tejados) llevan además una imagen que se repite: cuál y cuántos metros cubre. Se elige por cómo empieza su nombre, como en `motions`, y multiplica al color del modelo: para verla tal cual, ese color va en blanco. Está sujeta al sitio, así que miles de copias juntas se funden con una obra que use la misma imagen a la misma medida.
- **`mood.water`**: `clear` son los metros a los que deja de verse el fondo; `rough`, la fuerza de las olas; `foam`, la espuma en la orilla, de 0 a 1, y `surf`, los metros de hondo hasta donde llega (sin él, algo menos de la mitad de `clear`).
- **`mood.air`**: el cielo. De lejos y desde arriba no se ve, y la maqueta flota en la oscuridad; aparece poco a poco al acercarse y bajar, y a ras de suelo está entero. Casi nunca hace falta escribirlo: sale del sol y del cielo de `mood`, y con luz de luna (poca y azulada) es de noche, con estrellas. Si quieres otra cosa, cambia solo lo que necesites: `zenith` y `horizon` son sus colores (lineales, de 0 a 1); `haze`, los metros a los que el terreno se pierde en el horizonte (4,5 veces el radio), y `stars`, cuántas estrellas hay, de 0 a 1. El borde del disco siempre se funde con el horizonte.

| Movimiento | Qué hace | Número |
| --- | --- | --- |
| `CRAWL` | Una onda recorre las patas | ondas por metro. `BODY`, aparte: medio ancho del cuerpo, que no se mueve (un tercio del ancho con patas) |
| `WORK` | Golpes de cintura para arriba | ninguno. `WAIST`, aparte: desde qué altura se mueve (0.9). Para quien trabaja de rodillas, 0.45 |
| `SWAY` | Plantas con viento | cuánto se doblan: 0.004 un árbol |
| `FLAP` | Aleteo | medio ancho del cuerpo |
| `HOVER` | Sube y baja | metros |
| `ROW` | Remos, mientras el barco avanza. Va junto a `FLOAT` | a cuántos metros del eje empieza el remo. Lo que está más alto que esa medida no rema: es la vela |
| `SHORE` | Solo existe con cierta agua encima del pie | `"desde, hasta"`, en metros: `"-1.5, 0.3"` está siempre en la orilla y `"-1000.0, 0.4"` se va al mojarse |
| `METAL` | No es un movimiento: brilla como el metal | su aspereza, como en `metals` |

Los números van como texto y con punto decimal. Donde cabe uno se puede dejar vacío (`"SWAY": ""`) y sale del tamaño del modelo.

### Humo, fuego, nubes y cascadas

Todos llevan `kind`, `at` y `size`. Lo demás es opcional: `height`, `amount` (1 es lo normal), `wind` (metros hacia el este y el norte por cada metro de alto), `color` y `piece`. Se iluminan con el sol de la maqueta y, si su pieza es supuesta, se vuelven translúcidos con ella.

| `kind` | Qué es | `size` | `height` | Más |
| --- | --- | --- | --- | --- |
| `smoke` | Humo de hornos y hogueras | ancho al salir | hasta dónde sube | |
| `steam` | Vapor: más claro, se abre más | ancho al salir | hasta dónde sube | |
| `ash` | Columna de un volcán, de cientos de metros a decenas de kilómetros | ancho de la boca | altura | `spread`: cuánto se abre arriba (0.5). `bolts`: rayos por minuto (0). `boltsPiece`: de qué pieza son los rayos, si no son de la columna. Vista desde arriba, deja ver el disco |
| `surge` | Nube ardiente que corre pegada al suelo desde `at` | hasta dónde llega | alto del frente | `every`: segundos entre una y otra (25). `arc`: entre qué rumbos corre, en el sentido del reloj (`[0, 360]`). Sigue el terreno y el mar, y lo que tapa no se puede tocar. Si la cámara se mete en ella, deja de verse |
| `rain` | Lluvia o piedra pómez que cae dentro de un cilindro, inclinado por `wind`. `at` es el centro de donde cae, a ras de suelo | radio | desde dónde cae | De lejos se ve como una cortina; de cerca, los granos, a 9 metros por segundo (para nieve es demasiado deprisa). Pon el radio con margen: hacia el borde llueve menos. No se puede tocar: su pieza se abre por la marca |
| `fire` | Fuego | ancho | alto de la llama | `light`: metros que alumbra. Con 0 no alumbra, para cuando su luz ya va calculada |
| `mist` | Niebla baja, o un anillo de nubes | radio | grosor | `hole`: radio sin niebla, para no cortar una torre |
| `fall` | Cascada. `at` es donde empieza a caer | ancho | cuánto cae | |
| `spray` | Espuma y agua pulverizada | radio | hasta dónde salta | |

La sombra de una columna de ceniza no la hace la página: se pone en Blender un bulto que solo dé sombra.

## Límites

- De 40 metros a 15 kilómetros de radio. La cámara y la barra de escala salen de ahí y de lo más alto que haya.
- Cada versión: 5 MB de descarga y 1,2 millones de triángulos dibujados.
- Un solo sitio con lluvia por versión. Dibujar cada imagen cuesta allí una quinta parte más.
- Tres zonas de agua por versión. Alumbran a la vez los ocho fuegos más cercanos a quien mira.
- Como mucho un rayo cada tres segundos, para no dañar a personas con epilepsia. Con «menos movimiento» no parpadean.

## Comprobarla

```bash
npm run content
```

Avisa de lo que falte. Mientras trabajas, una maqueta con errores se queda fuera y las demás siguen; `npm test` y `npm run build` sí fallan. Las pruebas miran que cada pieza tenga texto, fuente y modelo, que las marcas caigan dentro del disco y que no se pase de peso.
