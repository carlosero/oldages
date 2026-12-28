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

Lo que puede llevar una pieza, además:

| Campo | Para qué |
| --- | --- |
| `main` | Su nombre se ve desde lejos. Las demás aparecen al acercarse |
| `backdrop` | Terreno o agua: si el dedo cae al lado de algo pequeño, gana lo pequeño |
| `against`, `againstSources` | Lo que tiene en contra y de dónde sale. Obligatorio en las de Alterwelt, que son las únicas que pueden ir sin `sources` |
| `span` | En qué parte del recorrido del mar existe |
| `unseen` | No tiene modelo, solo su marca, porque está enterrada o dentro de otra |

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

La página pone un control para recorrer las paradas. La orilla, la profundidad y el corte del disco salen del terreno, a cualquier altura del agua. Por eso el terreno necesita su fondo hasta el borde del disco, y el modelo, una lámina de agua.

## Lo que viaja con el modelo

Lo escribe Blender en `data/<lugar>/<versión>-raw.json` y `scripts/pack-scene.mjs` lo mete en el modelo. Aquí las posiciones se cuentan desde el centro del disco, no desde el punto cero.

```jsonc
{
  "stage": { "side": 2432, "half": 1216, "radius": 1200 },
  "mood": {
    "azimuth": 226, "height": 47,             // de dónde viene el sol, para lo que se mueve
    "sun": [0.99, 0.89, 0.73], "sky": [0.15, 0.2, 0.3], "spark": [9, 7.6, 5.6],
    "water": { "shallow": [0.1, 0.09, 0.05], "deep": [0.01, 0.03, 0.03], "clear": 0.7, "rough": 0.3, "foam": 0 }
  },
  "motions": { "tapir": { "TROT": "" } },     // cómo se mueve cada modelo
  "zones": { "canal": [[700, -600], [900, -600], [900, -300]] },
  "green": { "piece": "plantas", "bare": [0.36, 0.27, 0.15] },
  "spots": { "emitters": [{ "kind": "smoke", "piece": "hornos", "at": [120, 40, 18], "size": 2, "height": 40 }] }
}
```

- **`zones`**: trozos del agua que al tocarse son otra pieza. Hasta tres.
- **`green`**: a qué pieza pertenece el verde pintado en el suelo. Si es supuesta, al separar se vuelve de color `bare`.
- **`motions`**: gente, animales, barcos, aves y plantas ya se mueven según empieza su nombre (`man`, `cow`, `boat`, `bird`, `tree`…). Aquí se cambia o se añade: `WALK` y `TROT` (dos y cuatro patas), `CRAWL` (muchas), `WORK`, `FLOAT`, `FLAP`, `SWAY`, `HOVER` con `PACE` y `TILT`. `{}` lo deja quieto.
- **`mood.water`**: `clear` son los metros a los que deja de verse el fondo; `rough`, la fuerza de las olas; `foam`, la espuma en la orilla.

### Humo, fuego, nubes y cascadas

Todos llevan `kind`, `at` y `size`. Lo demás es opcional: `height`, `amount` (1 es lo normal), `wind` (metros hacia el este y el norte por cada metro de alto), `color` y `piece`. Se iluminan con el sol de la maqueta y, si su pieza es supuesta, se vuelven translúcidos con ella.

| `kind` | Qué es | `size` | `height` | Más |
| --- | --- | --- | --- | --- |
| `smoke` | Humo de hornos y hogueras | ancho al salir | hasta dónde sube | |
| `steam` | Vapor: más claro, se abre más | ancho al salir | hasta dónde sube | |
| `ash` | Columna de un volcán, de cientos de metros a decenas de kilómetros | ancho de la boca | altura | `spread`: cuánto se abre arriba (0.5). `bolts`: rayos por minuto (0) |
| `fire` | Fuego | ancho | alto de la llama | `light`: metros que alumbra. Con 0 no alumbra, para cuando su luz ya va calculada |
| `mist` | Niebla baja, o un anillo de nubes | radio | grosor | `hole`: radio sin niebla, para no cortar una torre |
| `fall` | Cascada. `at` es donde empieza a caer | ancho | cuánto cae | |
| `spray` | Espuma y agua pulverizada | radio | hasta dónde salta | |

La sombra de una columna de ceniza no la hace la página: se pone en Blender un bulto que solo dé sombra.

## Límites

- De 40 metros a 15 kilómetros de radio. La cámara y la barra de escala salen de ahí y de lo más alto que haya.
- Cada versión: 5 MB de descarga y 1,2 millones de triángulos dibujados.
- Tres zonas de agua por versión. Alumbran a la vez los ocho fuegos más cercanos a quien mira.
- Como mucho un rayo cada tres segundos, para no dañar a personas con epilepsia. Con «menos movimiento» no parpadean.

## Comprobarla

```bash
npm run content
```

Avisa de lo que falte. Mientras trabajas, una maqueta con errores se queda fuera y las demás siguen; `npm test` y `npm run build` sí fallan. Las pruebas miran que cada pieza tenga texto, fuente y modelo, que las marcas caigan dentro del disco y que no se pase de peso.
