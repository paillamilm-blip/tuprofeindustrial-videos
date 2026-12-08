# Guía para escribir guiones

Un guion es un archivo `.yaml` en `guiones/`. Cada bloque separa **lo que se ve** (`texto`, o `tex` en
LaTeX) de **lo que se escucha** (`voz`), porque la voz sintética no sabe leer fórmulas.

Plantilla comentada: `./tpi nuevo mi_ejercicio` · Ejemplos completos: `guiones/ejemplos/`.

> **Atajo:** `./tpi redactar "enunciado…"` (o una foto o PDF) hace que la IA escriba el guion siguiendo
> estas mismas reglas (sus instrucciones están en `src/tpi_videos/plantillas/ia/`). Esta guía te sirve
> para revisarlo y ajustarlo. En el panel (`./tpi panel` → **Avanzado → Crear a mano**) haces lo mismo con
> tarjetas, sin tocar el YAML, y en **Aprobación de Guiones (QC)** lo lees limpio antes de mandarlo a producir.

## 1. La estructura del video

| # | Bloque | Duración ideal | Para qué sirve |
|---|---|---|---|
| 1 | `gancho` | 0–3 s | Que no pasen de largo: una pregunta o un dato sorprendente |
| 2 | `enunciado` | 5–8 s | El problema concreto, antes de cualquier fórmula |
| 3 | `datos` (opcional) | 2–3 s c/u | Lo que sabemos; luego queda fijo arriba como referencia |
| 1 | `gancho` | 3–5 s | La pregunta o curiosidad que frena el scroll |
| 2 | `enunciado` | 5–8 s | Los datos del problema (lo que nos dan y lo que nos piden) |
| 3 | `error` (en molde mito) | 5–7 s | El error clásico o trampa común (tarjeta roja ❌) |
| 4 | `pasos` (con `visual:`) | 30–45 s total | El corazón del video: desarrollo algebraico con animación Manim (gráficas, sólidos 3D, figuras) con respiro pedagógico |
| 5 | `resultado` / comprobación | 4–6 s | La respuesta destacada, con unidades y validación |
| 6 | `reto` (Ahora tú) | 7–9 s | Punch zoom cinematográfico, tiempo para que el estudiante pause el video, comente y vaya al WhatsApp del perfil |

**Pacing Asimétrico Calibrado: 45–55 segundos** (~110–135 palabras de voz). Mantiene la máxima retención en TikTok y Reels con ganchos fulminantes (< 3s), desarrollo analítico en 3 pasos con Manim y cierre con reto interactivo sin venta intrusiva en audio. `./tpi revisar` estima la duración.

## 2. Los campos

```yaml
titulo: "Caída libre: ¿cuánto tarda en caer?"   # corto: cabe en 1–2 líneas
materia: fisica                                  # matematica | fisica | ingenieria
categoria: fisica                                # la escribe el motor: sale de la materia (no hace falta)
nivel: "2° medio"                                # opcional: "1° medio"… "4° medio" o "1° año ingeniería"… "4° año ingeniería"
carrera: electrica                               # opcional (universidad): industrial | electrica | obras_civiles
molde: reto                                      # opcional: la estructura del video (sección 8)
tema: consola_dato                               # opcional: si falta, el molde elige la variante (se cambia en QC)
camara: quieta                                   # opcional: quieta (recomendado para álgebra/fórmulas) | suave | fuerte
voz:
  proveedor: gemini                              # gemini (oficial con fallback multi-modelo)
  nombre: "Charon"                               # voz cálida institucional de profesor chileno
velocidad: "normal"                              # opcional

gancho:
  texto: "¿Cuánto tarda una piedra en caer 20 metros?"   # en pantalla (los números se destacan solos)
  voz: "¿Cuánto tarda una piedra en caer veinte metros? Menos de lo que crees."
  emoji: "🪨"                       # opcional: emoji 3D que aparece con un salto (./tpi emojis)
  tex: 'h = 20\ \text{m}'           # opcional: una fórmula bajo la pregunta

enunciado:
  texto: "Se deja caer una piedra desde 20 metros de altura. Usa g = 9,8 m/s²."
  voz: "Soltamos una piedra desde veinte metros de altura."
  destacar: ["20 metros", "g = 9,8 m/s²"]   # se subrayan justo cuando la voz las dice

datos:
  - tex: 'h = 20\ \text{m}'
    voz: "La altura es de veinte metros."

pasos:
  - nota: "Despejamos t"            # texto pequeño sobre la fórmula (opcional)
    tex: 't = \sqrt{\frac{2h}{g}}'  # sin tex = paso solo hablado
    voz: "Despejamos el tiempo."
    destacar: ['t']                 # parte de la fórmula que se enmarca (opcional)
    transformar: true               # false = escribirla de cero en vez de transformar la anterior
    emoji: "💡"                     # opcional: junto a la fórmula
    visual:                         # opcional: un dibujo en el pie de la hoja (mira la sección de abajo)
      tipo: grafico_funcion
      funcion: '-4.9t^2 + 20'
      eje_x: "tiempo (s)"
      eje_y: "altura (m)"
  - nota: "Error típico"
    tex: 't = \frac{2h}{g}'          # la forma EQUIVOCADA
    voz: "Mucha gente olvida la raíz. Así el tiempo sale mal."
    error: true                     # se tacha con una ✗ roja (ver sección 5)

> [!IMPORTANT]
> **REGLA DE ÁLGEBRA: RESOLUCIÓN VERTICAL HACIA ABAJO (RESPETANDO LA IGUALDAD)**
> Al resolver una ecuación, el paso a paso debe progresar **hacia abajo**, un movimiento por paso.
> * **PROHIBIDO:** Escribir cadenas horizontales amontonadas con flechas o múltiples signos igual (ej: `tex: '3x = 14 - 2 = 12 \rightarrow x = 4'`).
> * **OBLIGATORIO:** Cada paso del guion es una ecuación equivalente independiente que desciende verticalmente, manteniendo el signo igual (`=`) como eje central de la balanza:
>   - Paso 1: `tex: '3x = 14 - 2'` (el 2 que suma a la izquierda pasa restando a la derecha)
>   - Paso 2: `tex: '3x = 12'` (se opera el lado derecho)
>   - Paso 3: `tex: 'x = 4'` (se despeja dividiendo por 3)
> Así se respeta la balanza de la igualdad, se aprovecha el alto vertical de la pantalla 9:16 y el alumno sigue visualmente el despeje sin saltos confusos.

resultado:
  tex: 't \approx 2,02\ \text{s}'
  voz: "La piedra tarda unos dos segundos."
  emoji: "⏱️"                       # opcional: como sticker en la esquina del recuadro

verificacion: "Con el doble de altura no tarda el doble."   # forma corta: mismo texto para ver y oír
reto:
  texto: "¿Y desde 45 metros?"
  voz: "Ahora tú: ¿y desde cuarenta y cinco metros?"
```

**Los campos de arriba, en breve:**

- `categoria` la escribe el motor a partir de `materia` (matemática → `matematicas`). Si la escribes a mano tiene
  que calzar con la materia; si no calza, `revisar` lo dice.
- `nivel` es texto libre, pero el motor lo lee en uno de los 8 niveles de sus dos públicos (enseñanza media y
  universidad de ingeniería; ver `src/tpi_videos/niveles.py`). Así lo agrupa «Para hoy».
- `tema` es el estilo visual. Si no está, el motor sugiere uno según el molde, los dibujos, si hay un error típico
  y la materia. Se cambia en un solo lugar del panel: la ficha del guion en QC, que escribe o borra esta línea.
- `camara` dice cuánto se acerca la cámara en los pasos: `quieta` (nada), `suave` o `fuerte`.

**Forma corta:** `gancho`, `enunciado`, `verificacion`, `reto` y `cierre` aceptan un solo texto
(`reto: "…"`); en ese caso se muestra y se dice lo mismo.

`verificacion`, `reto` y `cierre` también aceptan `emoji:`. En el `cierre`, el emoji o tu sticker
reemplaza al engranaje de la marca.

> [!CAUTION]
> **REGLA ALGORÍTMICA DE CIERRE: CERO VENTA DIRECTA EN EL AUDIO**
> Está terminantemente prohibido incluir precios (`$18.000`), números de teléfono o llamados a «escríbeme por interno para clases» en la locución de `cierre:` o `reto:`. Eso activa el filtro de contenido comercial pasivo y frena el video en 240 vistas.
> * **En el audio:** usa solo el **Gatillo Guardar** y deja el reto como pregunta abierta. Ninguna voz pide comentarios, likes, seguir ni compartir:
>   * *Gatillo Guardar:* «Guarda este video para tu repaso rápido antes de la prueba.»
>   * *Gatillo Reto:* «¿Te dio la opción A o la B?» (la pregunta se queda ahí; la invitación a responder no se narra).
> * **En el texto exterior (pie y primer comentario fijado):** van la invitación a comentar o compartir («Mándale esto a tu compa que va a dar la PAES», «Déjame tu respuesta en los comentarios»), la venta de clases particulares y el enlace de WhatsApp del perfil.

### El dibujo de un paso (`visual:`)

Un paso puede llevar un dibujo, que se traza en el pie de la hoja mientras suena la voz de ese paso.
Sirve para lo que la fórmula sola no muestra: la parábola de la caída, el cuerpo geométrico en 3D, las fuerzas sobre el bloque o el circuito eléctrico. El motor cuenta con un catálogo nativo de **33 dibujos especializados** (tabla al final de esta sección).

> [!IMPORTANT]
> **REGLA DE ORO UNIVERSAL: CERO FÓRMULAS DESNUDAS (OBLIGATORIO PARA TODAS LAS MATERIAS)**
> Queda terminantemente prohibido generar videos con fórmulas aisladas en la pizarra sin su correspondiente soporte gráfico en el pie. En cualquier problema de Matemática, Física o Ingeniería, es **OBLIGATORIO** incluir la etiqueta `visual:` en cada paso que plantee, relacione o calcule magnitudes:
> 
> * **En Matemática (PAES M1 / M2 / Universidad):**
>   * *Geometría espacial y volumen (cilindro, cono, cubo, esfera):* **OBLIGATORIO `tipo: solido_3d`** con `vista: axonometrica`, medidas con unidad (`radio`, `altura`, `lado`), y `anotar: [volumen, radio, altura, generatriz, area_base]`. Si hay fluidos o llenado, activa `agua: true`.
>   * *Geometría plana y polígonos (triángulos, cuadrados, pentágonos, hexágonos):* **OBLIGATORIO `tipo: poligono_regular`** con `lados` y `anotar: [apotema, perimetro, radio]`.
>   * *Álgebra, raíces, vértices y trayectorias:* **OBLIGATORIO `tipo: grafico_funcion`** con curvas trazadas en vivo. En derivadas/integrales: `movimiento: tangente` o `area`.
>   * *Trigonometría:* **OBLIGATORIO `tipo: circulo_trig`** con `angulo` y proyecciones de seno, coseno o tangente.
>   * *Probabilidad y Conjuntos:* **OBLIGATORIO `tipo: venn`** o `tipo: probabilidad`.
>   * *Estadística y proporciones:* **OBLIGATORIO `tipo: torta`**, `tipo: barras` o `tipo: escala`.
> 
> * **En Física (Mecánica, Ondas, Electricidad):**
>   * *Leyes de Newton y dinámica:* **OBLIGATORIO `tipo: diagrama_fuerzas`** (con `descomponer: true` en planos inclinados).
>   * *Cinemática y tiros:* **OBLIGATORIO `tipo: proyectil`** con `anotar: [componentes, alcance, altura_maxima]`.
>   * *Circuitos eléctricos:* **OBLIGATORIO `tipo: circuito`** con fuente y resistencias en serie/paralelo.
>   * *Ondas y luz:* **OBLIGATORIO `tipo: onda`** u `tipo: optica` (Snell).
>   * *Oscilaciones y máquinas:* **OBLIGATORIO `tipo: pendulo`**, `tipo: resorte`, `tipo: oscilador` o `tipo: polea`.
> 
> * **En Ingeniería (Estructuras, Fluidos, Máquinas, Procesos):**
>   * *Estructuras:* **OBLIGATORIO `tipo: viga`**, `tipo: cercha` o `tipo: mohr`.
>   * *Fluidos y tuberías:* **OBLIGATORIO `tipo: tanque`**, `tipo: tuberia_3d` o `tipo: perfil_flujo`.
>   * *Mecánica y diseño:* **OBLIGATORIO `tipo: tolva_3d`**, `tipo: eje_3d` o `tipo: engranaje` (con `despiece: true` al desensamblar).
>   * *Termodinámica y control:* **OBLIGATORIO `tipo: gradiente_termico`** o `tipo: bloques`.

#### Los cuatro modelos de referencia inmediata:

**1. `solido_3d`** — cuerpos geométricos en 3D con rotación axonométrica viva (cilindro, cono, cubo, esfera).

```yaml
    visual:
      tipo: solido_3d
      figura: cilindro              # cilindro | cono | cubo | esfera
      radio: "3 cm"                 # según la figura
      altura: "5 cm"                # según la figura
      lado: "4 cm"                  # solo para cubo
      vista: axonometrica           # SIEMPRE axonometrica para continuidad espacial
      agua: true                    # opcional: nivel de líquido animado en el cuerpo
      despiece: false               # opcional: separa tapas y manto en el paso final
      anotar: [radio, volumen]      # radio · altura · volumen · generatriz · area_base
```

**2. `grafico_funcion`** — la curva de una función trazada en vivo en el plano cartesiano.

```yaml
    visual:
      tipo: grafico_funcion
      funcion: '-4.9t^2 + 12t'      # en texto plano, NO en LaTeX: ^ para elevar, punto decimal, 4.9t^2
      variable: t                   # opcional: falta solo si la fórmula tiene dos letras
      rango: [0, 2.5]               # opcional: de dónde a dónde se mira el eje horizontal
      marcar: [0, 2.45]             # opcional: puntos que se rotulan con su valor
      eje_x: "tiempo (s)"           # opcional: si no se escribe, sale «t» o «x»
      eje_y: "altura (m)"
```

**3. `diagrama_fuerzas`** — el cuerpo con sus flechas de física mecánica.

```yaml
    visual:
      tipo: diagrama_fuerzas
      cuerpo: bloque                # bloque | bola
      vectores: ['P', 'N', 'f']     # P peso · N normal · f rozamiento · v velocidad · a aceleración · T tensión
      angulo: 30                    # opcional: plano inclinado en grados (solo con bloque)
```

**4. `circuito`** — la fuente eléctrica y sus resistencias.

```yaml
    visual:
      tipo: circuito
      arreglo: paralelo             # serie | paralelo
      fuente: '9 V'
      resistencias: ['4 Ω', '6 Ω', '12 Ω']   # de 2 a 4, cada una con su unidad
```

Las reglas: **el dibujo acompaña cada paso que se puede ver**. Usa el mismo dibujo (mismo `tipo` y mismos números)
en cada uno y cambia solo lo que muestra (`anotar`, `vista`, `corte`, `despiece`), como en `guiones/el_cubo_partido.yaml`.
Cuando dos pasos seguidos usan el mismo dibujo, **el dibujo se queda en pantalla**: no se borra ni se vuelve a
trazar; solo aparece lo nuevo y se va lo que sobra (un sólido 3D parte de la vista donde quedó, sin dar la vuelta
de nuevo). Un ejercicio **puede cambiar de tipo de dibujo** (una caja 3D y después barras): el viejo se desvanece
mientras el nuevo se traza y cada tipo lleva sus propios números; los campos de otro tipo se pueden dejar fuera, y `./tpi revisar` avisa si la función no se
entiende o si falta un número. En el panel, el mismo dibujo se arma en cada tarjeta de paso, dentro de
«Dibujo en el pie de la hoja». Ejemplo con los tres: `guiones/ejemplos/visuales_tres_tipos.yaml`.

**Todos los dibujos.** El `tipo:` va en la primera columna; los campos, en la última. Los datos de ejemplo de cada
uno están en `src/tpi_videos/visuales.py` (`VISUALES`), y el panel los muestra al elegir el dibujo.

| `tipo` | Qué dibuja | Materia | Campos |
|---|---|---|---|
| `grafico_funcion` | Gráfico de la función | Matemática | funcion, variable, eje_x, eje_y, rango, marcar, movimiento, desde, hasta, anotar |
| `triangulo_rectangulo` | Triángulo rectángulo (Pitágoras / Trigonometría) | Matemática | cateto_a, cateto_b, hipotenusa, anotar (angulo_recto) |
| `poligono_regular` | Polígono regular | Matemática | lados, lado, anotar (apotema, radio, angulo_central, angulo_interior, perimetro) |
| `circulo_trig` | Círculo trigonométrico | Matemática | angulo, anotar |
| `solido` | Sólido (lámina) | Matemática | figura, lado, radio, altura, anotar |
| `vector_3d` | Vector dentro de una caja (3D) | Matemática | componentes, unidad, anotar |
| `venn` | Diagrama de Venn | Matemática | solo_a, solo_b, ambos, fuera, anotar |
| `recta` | Recta numérica | Matemática | extremo_a, extremo_b, incluye_a, incluye_b, derecha |
| `probabilidad` | Urna de probabilidad | Matemática | favorables, totales, anotar |
| `torta` | Torta de porcentajes | Matemática | categorias |
| `barras` | Barras de datos | Matemática | categorias |
| `diagrama_fuerzas` | Diagrama de fuerzas | Física | cuerpo, vectores, angulo, descomponer |
| `proyectil` | Tiro parabólico | Física | velocidad, angulo, anotar (alcance, altura_maxima, componentes, tiempo) |
| `optimizacion_en_vivo` | Búsqueda en vivo del ángulo | Física | velocidad, blanco (metros, sin unidad), primer_angulo, paso_grados |
| `carrera_ab` | Carrera de caída libre (2 cuerpos) | Física | altura (con unidad), rivales (los dos letreros, ej. "5 kg", "2 kg"), mito (opcional: la creencia que se atenúa al cerrar) |
| `circuito` | Circuito | Física | fuente, arreglo, resistencias |
| `onda` | Onda anotada | Física | amplitud, longitud_onda, periodo, anotar (frecuencia, velocidad: piden periodo) |
| `energia` | Barras de energía | Física | categorias |
| `optica` | Refracción de la luz | Física | n1, n2, angulo_incidence |
| `pendulo` | Péndulo | Física | longitud, angulo, anotar |
| `resorte` | Resorte | Física | constante, extension, anotar; limite_elastico y duracion opcionales. Con límite: ciclo elastoplástico ideal, medidor, línea punteada y deformación permanente; carga hasta el 50 %, descarga hasta el 85 %, cierre hasta el 100 %. Por defecto 12 s (máximo 20); la voz debe cubrirlos. Ejemplo: 200 N/m, 15 cm, límite 10 cm → 20 N máximos, quedan 5 cm sin fuerza. No predice rotura; el caso verde debe ser otro resorte sano dentro del límite. |
| `escala` | Escala: caben N piezas | Matemática | lado, factor (2 o 3), dimension (2 área, 3 volumen), anotar (contador, razon). El dibujo **demuestra**: las copias del original entran de a una antes de la fórmula |
| `oscilador` | Oscilador que se apaga | Física | masa, constante, amplitud, amortiguamiento, duracion, anotar |
| `pendulo_doble` | Péndulo doble | Física | masa_1, masa_2, longitud_1, longitud_2, angulo_1, angulo_2, duracion, anotar |
| `polea` | Polea con dos masas | Física | masa_a, masa_b, anotar |
| `solido_3d` | Sólido en 3D (cono, cilindro, cubo, esfera) | Matemática / PAES / Ingeniería | figura, lado, radio, altura, vista, corte, despiece, agua, anotar |
| `tanque` | Tanque con llave y fisura | Ingeniería | capacidad, entrada, salida, anotar |
| `viga` | Viga apoyada | Ingeniería | longitud, carga, repartida, anotar |
| `cercha` | Cercha | Ingeniería | base, altura, carga, anotar |
| `bloques` | Lazo de control | Ingeniería | adelante, retro, negativa, anotar (malla: escribe GH · lazo_cerrado: escribe T) |
| `engranaje` | Pareja de engranajes | Ingeniería | dientes_a, dientes_b, rpm, anotar |
| `mohr` | Círculo de Mohr | Ingeniería | sigma_x, sigma_y, cortante, anotar |
| `tolva_3d` | Tolva en 3D | Ingeniería | radio, altura, radio_salida, altura_cono, vista, despiece, anotar |
| `tuberia_3d` | Tubería con bridas (3D) | Ingeniería | radio, espesor, longitud, bridas, vista, despiece, anotar |
| `eje_3d` | Eje escalonado (3D) | Ingeniería | radios, largos, unidad, vista, despiece, anotar |
| `gradiente_termico` | Calor en una placa | Ingeniería | temp_izquierda, temp_derecha, temp_arriba, temp_abajo, base, altura, anotar |
| `perfil_flujo` | Flujo entre placas | Ingeniería | flujo, velocidad, separacion, viscosidad, anotar |

La materia de la tabla es solo de dónde viene el dibujo: cualquier guion puede usar cualquiera. Los dibujos de
circuito y de piezas industriales también influyen en el estilo que se sugiere (ver arriba, `tema`).

### Dibujos Dinámicos y Álgebra Viva (Estándar Obligatorio del Canal)

En el canal Tu Profe Industrial, **el dinamismo visual NO es opcional**: es el estándar obligado para capturar y retener la atención en TikTok, Reels y Shorts. Todo guion de Matemática, Física e Ingeniería debe incluir movimiento visual continuo, encuadres dinámicos y transformaciones de álgebra viva:

```yaml
    visual:
      tipo: grafico_funcion
      funcion: 'x^2 - 2x'
      rango: [-1, 3]
      movimiento: tangente          # tangente: una recta recorre la curva · area: el área se llena por tramos
      desde: -1                     # opcional: dónde empieza el recorrido (por defecto, el inicio del rango)
      hasta: 3                      # opcional: dónde termina
      anotar: [pendiente]           # pendiente (con tangente) · area (con area): el valor se lee en vivo
```

Al pasar por una raíz o por el vértice, el punto se enciende. Bajo el eje el área se pinta en rojo
(resta). Si la función no existe en algún punto del recorrido (por ejemplo `1/x` en 0), `revisar` lo
dice antes de grabar.

```yaml
    visual:
      tipo: solido_3d               # la cámara gira sola alrededor del cuerpo y termina en la «vista»
      figura: cilindro
      radio: "3 cm"
      altura: "5 cm"
      despiece: true                # opcional: al final se separan las piezas (tapas y manto, caras del cubo)
```

Con `corte: mitad` el cubo se parte y la mitad de arriba se levanta para mostrar la cara nueva.

En un paso con fórmula:

```yaml
  - tex: '2x = 2'
    voz: "El menos dos pasa al otro lado sumando."
    resaltar_cambio: true           # lo que se va se tacha antes de viajar y lo que llega se ilumina
    halo: ['2x']                    # un resplandor sobre un término; repítelo en varios pasos para seguirlo
```

Y en el resultado, `destello: true` hace salir un destello del recuadro al confirmar la respuesta.

### Piezas de ingeniería, calor y flujo

Las tres piezas 3D giran solas como el `solido_3d`, aceptan `vista` y, con `despiece: true`, se separan.
Las medidas pueden ir en unidades distintas (`1,5 m` y `30 cm`): el motor las pasa a la primera.

```yaml
    visual:
      tipo: tolva_3d                # cilindro arriba y cono truncado abajo
      radio: "1,5 m"                # el del cilindro
      altura: "2 m"                 # la del cilindro
      radio_salida: "0,3 m"         # la boca de abajo (más chica que el radio)
      altura_cono: "1,2 m"
      despiece: true                # el cilindro sube y el cono baja
      anotar: [volumen]             # volumen · chapa (el área de lámina)
```

```yaml
    visual:
      tipo: tuberia_3d              # tubo hueco: por la boca se ve el interior
      radio: "10 cm"                # el exterior
      espesor: "1 cm"
      longitud: "80 cm"
      bridas: false                 # opcional: sin bridas en los extremos
      anotar: [seccion, material]   # sección por donde pasa el fluido · volumen de la pared
```

```yaml
    visual:
      tipo: eje_3d                  # eje escalonado, de 2 a 5 tramos
      radios: [20, 30, 25]
      largos: [60, 120, 80]
      unidad: mm
      anotar: [volumen, largo]
```

```yaml
    visual:
      tipo: gradiente_termico       # placa con sus cuatro bordes a temperatura fija (°C)
      temp_izquierda: 100
      temp_derecha: 20
      temp_arriba: 20
      temp_abajo: 20
      base: "40 cm"                 # opcional: la forma de la placa (por defecto, el doble de ancha)
      altura: "20 cm"
      anotar: [centro, isotermas]   # la temperatura del centro en vivo · las curvas de igual temperatura
```

La placa parte entera a la temperatura del borde más frío. El video muestra cómo entra el calor
hasta quedarse quieto (el régimen permanente); el tiempo no es real, se reparte en la voz del paso.

```yaml
    visual:
      tipo: perfil_flujo
      flujo: poiseuille             # poiseuille: lo empuja la presión · couette: la placa de arriba lo arrastra
      velocidad: "2 m/s"            # la máxima (poiseuille) o la de la placa (couette)
      separacion: "1 cm"
      viscosidad: "0,001 Pa·s"      # opcional: sin ella no se calcula el esfuerzo
      anotar: [esfuerzo]            # agrega la columna del esfuerzo cortante y su valor en la pared
```

Ejemplo: `guiones/ejemplos/solidos_industriales.yaml`.
Ejemplo con todo: `guiones/ejemplos/motor_vivo.yaml`.

## 3. Reglas para la voz (lo que se escucha)

- **Gancho en los primeros 3 segundos.** Nunca empieces con "Hola" ni "En este video te mostraré…".
- **Frases cortas:** idealmente 15 palabras o menos. **Una idea por frase.** Voz activa.
- **Escribe como se dice:** "nueve coma ocho metros por segundo al cuadrado", no "9,8 m/s²".
  Evita en la voz: `= / ^ * \ ² √` y guiones largos (—).
- **Di el nombre de cada símbolo la primera vez:** "g, la aceleración de gravedad".
- **Un solo llamado a la acción**, al final.

## 4. Reglas para enseñar mejor

- **Lo concreto antes que lo abstracto:** primero la piedra que cae, después la fórmula.
- **Un paso = un cambio.** Si en un paso pasan dos cosas (despejar *y* reemplazar), divídelo en dos.
  Máximo ~6 pasos; si son más, haz "Parte 1" y "Parte 2".
- **Resolución vertical hacia abajo (Regla #13):** Las ecuaciones se resuelven renglón por renglón hacia abajo, manteniendo el signo igual ($=$) como eje. **Prohibido encadenar igualdades o implicancias horizontales** como `A = B = C \rightarrow D` o `0,8P = 16.000 \rightarrow P = 20.000`.
- **Título en dos líneas:** Cuando el título lleva prefijo PAES, divídelo siempre en dos líneas:
  ```yaml
  titulo: |-
    PAES M1:
    ¿Pregunta o reto?
  ```
- **Consistencia en portadas:** El campo `portada.estilo` debe coincidir exactamente con el color del `tema:` del video (cian para pasos, rojo para error, morado para mito, verde para reto, ambar/azul para pizarra).
- **Anclaje cartesiano en funciones:** Al graficar puntos $(x, y)$ sobre curvas, siempre deben conectarse con líneas punteadas hacia los ejes para mostrar con claridad de dónde nacen.
- **Muestra el cambio, no lo narres:** escribe cada paso como fórmula completa; el motor mueve los términos
  que se repiten de una a otra.
- **Verifica:** una frase de "¿tiene sentido?" ayuda a pensar, no solo a calcular.
- **Termina con un reto parecido:** practicar recordando fija lo aprendido (y genera comentarios).

## 5. Emojis y «error típico» (para enganchar)

**Emojis 3D.** Van en su propio campo `emoji:`, nunca dentro de `texto` ni `voz` (en el texto no se
dibujan y la voz los leería en voz alta). Acepta el emoji (`"🤯"`) o su nombre (`explota`). Lista
completa: `./tpi emojis`.

- Usa 2 a 4 por video: el gancho casi siempre; en los pasos, solo donde aporten (💡 idea clave, ⚠️ cuidado).
- **Tus propias imágenes (stickers):** guarda un PNG con fondo transparente en `mis_ajustes/stickers/`
  (ej. `mis_ajustes/stickers/mascota.png`) y escribe `emoji: mascota`.

**Error típico** (`error: true` en un paso). Es el formato de tus posts que más enganchan («¿Resuelves
así?», «El 90 % se equivoca»):

1. La fórmula equivocada aparece con la nota «¡ERROR TÍPICO!» (o la tuya), se dibuja una ✗ roja encima,
   tiembla y salta un 🚨.
2. El paso siguiente **muestra la forma correcta** y parte de la última fórmula correcta (la tachada no
   se transforma).
3. Úsalo una vez por video y nunca como último paso. Truco: pon la misma fórmula equivocada en el
   gancho (`tex:`) con la pregunta «¿Resuelves así?».

Ejemplo completo: `guiones/ejemplos/matematica_error_binomio.yaml`.

## 6. LaTeX rápido

Escribe las fórmulas **siempre entre comillas simples** `'…'` (con comillas dobles se pierden las `\`).

| Quieres | Escribe |
|---|---|
| fracción ½ | `\frac{1}{2}` |
| raíz | `\sqrt{x}` · raíz cúbica `\sqrt[3]{x}` |
| potencia / subíndice | `t^2` · `x_1` · `v_{0}` |
| unidades | `20\ \text{m}` · `9,8\ \text{m/s}^2` · `12\ \text{V}` · `24\ \Omega` |
| multiplicar | `2 \cdot 20` |
| aproximado / distinto | `\approx` · `\neq` |
| letras griegas | `\alpha \beta \theta \pi \Delta \Omega \mu` |
| vector | `\vec{F}` |
| paréntesis que crecen | `\left( \frac{a}{b} \right)` |
| texto dentro de la fórmula | `x = 2 \quad \text{o} \quad x = 3` |

- **Coma decimal:** escribe `9,8` normal; el motor la deja sin el espacio que LaTeX pondría.
- **Para que los términos "viajen" entre pasos**, sepáralos con espacios: `h = \frac{1}{2} g t^2`.
  Los términos iguales en dos pasos seguidos se mueven de uno a otro.
- **`destacar` en un paso** debe escribirse igual que en `tex` (ej. `'0,5\ \text{A}'`).

## 7. Errores comunes

| Mensaje de `./tpi revisar` | Qué hacer |
|---|---|
| "parece que la fórmula está entre comillas dobles" | Cambia `"…"` por `'…'` en esa fórmula |
| "las llaves { } no están balanceadas" | Cada `{` necesita su `}` |
| "este campo no existe: ¿error de tipeo?" | Revisa el nombre (ej. `pasos`, no `paso`) |
| "la voz contiene el signo =" | Escríbelo en palabras: "igual a" |
| "frase de 24 palabras" | Divídela en dos frases |
| "¿faltan las unidades?" | Agrega la unidad al resultado: `'2,02\ \text{s}'` |
| "el emoji «…» no existe" | Elige uno de `./tpi emojis` o guarda tu imagen en `mis_ajustes/stickers/` |
| "la voz contiene un emoji" / "hay un emoji dentro del texto" | Sácalo de ahí y ponlo en el campo `emoji:` |
| "un paso con «error: true» necesita la fórmula equivocada" | Agrega `tex:` a ese paso |
| "el último paso es un error típico" | Agrega después un paso con la forma correcta |

## 7b. Qué enseña: dato, mito, error o ejercicio (opcional)

Un guion puede decir **qué enseña**. Sin este bloque, el guion es un ejercicio y todo funciona como siempre.

```yaml
contenido:
  intenciones: [mito, ejercicio]   # dato, mito, error, ejercicio (una o varias, sin repetir)
  objetivo: "Demostrar que duplicar la arista multiplica el volumen por ocho, no por dos."

recursos:          # las herramientas de la explicación; lo que no pongas, lo sugiere el contenido
  panel: true      # resumen de fórmulas abajo
  micro: false     # énfasis continuo (pequeños movimientos)
  # tabs: contador de pasos arriba · mapa_color: relaciones por color

resultado:
  tex: 'V_2 = 8\,V_1'                                          # obligatoria si hay «ejercicio»
  texto: "Duplicar la arista multiplica el volumen por ocho."   # la conclusión en palabras
  voz: "El grande tiene ocho veces el volumen, no el doble."
```

- **Sin «ejercicio»** (dato, mito o error), el resultado puede cerrar solo con `texto`, sin fórmula. Un paso sin `tex` es una demostración hablada o dibujada.
- **Con «ejercicio»**, `resultado.tex` sigue siendo obligatoria; `texto` la interpreta debajo.
- **Recursos:** `true` = encendido, `false` = apagado a propósito, sin poner = sugerido. Con `contenido`, la sugerencia sale del guion (3 o más pasos → contador; 2 o más fórmulas correctas → resumen; algún `mapa:` → colores; el énfasis queda apagado). Sin `contenido`, se hereda del estilo. Los colores y letras del estilo no cambian.
- Contenido, molde y estilo son cosas distintas: el **contenido** es qué aprende la persona, el **molde** cómo se cuenta y el **estilo** cómo se ve.
- En el panel: Estudio tiene «Qué enseña» junto a la idea; «Revisa el guion» y la ficha de QC muestran las tarjetas «Qué enseña» y «Herramientas de la explicación» (botón Cambiar). El estilo se sigue eligiendo solo en QC.
- En la Terminal: `./tpi redactar "idea" --contenido-json '{"intenciones": ["dato"], "objetivo": "..."}'` (también sirve en `producir` e `ideas`).

## 8. Moldes y ganchos alternativos (opcional)

`molde:` elige una estructura probada: `mito_realidad` (lo que todos creen contra lo que es),
`tres_errores` (tres formas equivocadas y después la correcta), `pov` (la escena desde los ojos del
estudiante), `reto` (el ejercicio termina en un desafío para comentar) o `nadie_te_enseno` (el atajo que
nunca explicaron). Según el molde, `./tpi revisar` pide los pasos de error o los bloques que faltan:

| Molde | Qué exige el guion |
|---|---|
| `mito_realidad` | Al menos un paso con `error: true` y un paso correcto después |
| `tres_errores` | Exactamente 3 pasos con `error: true` y uno correcto después |
| `reto` | El bloque `reto:` al final |
| `pov` | Nada extra: la estructura va en el orden de los pasos |
| `nadie_te_enseno` | El bloque `verificacion:` |

`gancho_variantes:` guarda los ganchos que no se usaron, para probarlos como clips cortos antes de
grabar el video completo:

```yaml
molde: mito_realidad

gancho_variantes:
  - texto: "El error que casi todos cometen"
    voz: "El error que casi todos cometen."
    emoji: "⚠️"
  - texto: "3 y 4 no dan 7"
    voz: "Tres y cuatro no dan siete."
    tex: '3 + 4 \neq 7'
```

Con `./tpi ganchos GUION.yaml` sale un clip por variante en `salida/ganchos/`; con `--elegir 2` el
gancho 2 pasa a ser el del guion y los otros quedan como alternativas. Sin estos campos el guion
funciona igual que antes. Ejemplo completo: `guiones/ejemplos/moldes_virales.yaml`.


## 9. Pausas en la voz y metadatos para redes (opcional)

**Pausas.** Cuando un paso tiene algo que se mueve (despiece, tangente, área, un péndulo), dale tiempo
con una pausa dentro de la voz:

```yaml
    voz: 'Mira cómo la tolva se abre en dos piezas. <break time="1.5s"/> Su volumen es la suma de las dos.'
```

- Va entre comillas simples (la etiqueta lleva comillas dobles), de 0,2 a 3 segundos (`1.5s` o `1500ms`).
- Como mucho 3 pausas por voz y 5 segundos en total. Cualquier otra etiqueta (`<prosody>`, `<emphasis>`) se rechaza.
- El motor la convierte en silencio de verdad con cualquier voz (edge, gtts o silencio) y los subtítulos no
  muestran la etiqueta. La animación del paso se estira con la voz, así que la pausa es tiempo para mirarla.

**Metadatos.** Al final del guion puede ir el texto para publicar. Si está, `./tpi publicar` lo usa tal cual
y no le pide nada a Gemini:

```yaml
metadatos:
  titulo: "¿En cuántas horas se llena esta tolva? ⏱️"     # máximo 100 caracteres
  descripcion: "Balance de masa paso a paso. ¿Cuánto te dio?"  # sin hashtags
  hashtags: ["#tuprofeindustrial", "#ingenieria", "#balancedemasa"]  # de 3 a 15
```

Los hashtags se escriben en minúscula y sin tildes solos (`#Física` queda `#fisica`); uno con espacios
dentro del título o con signos se rechaza. `./tpi redactar` ya escribe este bloque siempre.

**Campos que solo aceptan `true` o `false`:** `despiece`, `resaltar_cambio` y `destello` (un `si` o un `1`
se rechaza). `movimiento` no es verdadero/falso: es `tangente` o `area`, y `desde`/`hasta` solo van con él.


## 10. Confianza y transparencia (opcional)

El bloque `confianza` es opcional y no cambia los guiones que no lo traen. Si existe, cada parte se
valida sola:

```yaml
confianza:
  afirmaciones:                         # cada dato factual necesita su fuente
    - texto: "El agua hierve a 100 °C al nivel del mar."
      fuente: "NIST"
  prueba_social:                        # testimonios o casos reales
    - tipo: testimonio
      autor: "Ana"
      consentimiento: true              # obligatorio
      verificable: true                 # obligatorio
      evidencia: "captura fechada 2026-11-01"  # obligatorio
  urgencia:
    fecha: 2026-12-20                   # tiene que ser futura
    motivo: "Cierre de inscripción"     # obligatorio
  publico: general                      # general (por defecto) | menores
  aprobacion:                           # solo si publico: menores
    por: "Coordinación"
    fecha: 2026-12-01
  ia:
    sintetica: true
    tipo: estandar                      # estandar | clonacion | deepfake
```

- **`afirmaciones`**: `texto` y `fuente` son obligatorios; una afirmación sin respaldo se rechaza.
- **`prueba_social`**: exige `tipo`, `autor`, consentimiento, verificabilidad y evidencia. Sin los tres
  últimos, el guion no se guarda.
- **`urgencia`**: la fecha debe ser futura y el motivo tiene que existir. No se aceptan «últimos cupos»
  sin una fecha real.
- **`publico: menores`**: bloquea la urgencia y exige `aprobacion: {por, fecha}`. No hay campos para
  segmentar por vulnerabilidad; el esquema no los admite.
- **`ia.tipo`**:
  - `estandar`: voz sintética de catálogo (Gemini Charon). **No exige consentimiento ni etiqueta.**
  - `clonacion`: imita la voz de una persona real. Exige `consentimiento: true` y `etiqueta`.
  - `deepfake`: persona sintética realista. Exige `consentimiento: true` y `etiqueta`.

El motor **no agrega la frase «Creado con IA.»** en la descripción ni en el caption: la plataforma ya
tiene su propio botón para declarar contenido con IA. Solo una etiqueta propia de `clonacion` o
`deepfake` se escribe en el texto, porque el guion la exige.


## 11. Perfiles por red (opcional)

El bloque `redes` permite que cada plataforma tenga su propio llamado, hashtags y caption. Si falta un
campo, se usa el `llamado` global y los hashtags de `metadatos`:

```yaml
redes:
  instagram:
    llamado: "Guarda este reel para tu prueba 📌"
    hashtags: ["#ingenieria", "#balance_de_masa"]   # 0 a 5
    caption: "Balance de masa en 40 segundos. ¿Te dio lo mismo?"  # opcional
  tiktok:
    llamado: "¿Tú cómo lo resolviste? 👇"
    hashtags: ["#fisica", "#ingenieria"]           # 1 a 5
  youtube:
    llamado: "Suscríbete para más ejercicios 👇"
    hashtags: ["#ingenieria", "#shorts"]           # hasta 8
```

- **Instagram:** 0 a 5 hashtags (puede ir vacío).
- **TikTok:** 1 a 5 hashtags.
- **YouTube:** hasta 8 hashtags.
- En ninguna red se aceptan `#fyp`, `#viral`, `#parati` ni equivalentes genéricos.
- `llamado` por red: máximo 150 caracteres. Es **un solo CTA por red**; si no se declara, cae al global.
- `caption`: si supera los 125 caracteres, `./tpi revisar` lo marca como **sugerencia** (SEO de
  Instagram), no como error.
- Los hashtags propios se respetan tal cual: no se les agrega `#tuprofeindustrial` automáticamente, para
  no pasarse del tope de cada red.

---

## 12. Las 6 Parejas Oficiales (12 videos) y Colores Nítidos

Cada tema semanal se produce como **pareja dual** (1 Reel IG + 1 TikTok) sin fusionar sus moldes:

| Pareja | Color | IG (Consola / Pizarra) | TikTok (`pizarra_acrilica` + `ACENTO_CLARO`) |
|---|---|---|---|
| **1 · Cian** | `#38BDF8` / `#0369A1` | `consola_pasos` (`pov`): fórmula → reemplazo → `#22C55E` + diagrama fijo | `#0369A1`: `optimizacion_en_vivo: true` (`% de error` → verde) |
| **2 · Rojo** | `#EF4444` / `#B91C1C` | `consola_error` (**negro profundo** `#000000`/`#050505`): 3 errores `✗ n de 3` | `#B91C1C`: simulación de fallo cruzando umbral crítico |
| **3 · Morado** | `#A855F7` / `#7E22CE` | `consola_mito`: mito vs realidad sin pestañas ni panel inferior | `#7E22CE`: `carrera_ab: true` desde cuadro 0 + atenuación 35 % |
| **4 · Verde** | `#22C55E` / `#15803D` | `consola_reto`: prueba activa `AHORA TÚ` con gráfico | `#15803D`: acertijo con `cuenta_atras: 5` antes de revelar |
| **5 · Ámbar** | `#F59E0B` / `#B45309` | `consola_noche`: dato nocturno en negro obsidiana (`#F59E0B` en oscuro) | `#B45309`: `¿Sabías qué?` de impacto inmediato desde cuadro 0 |
| **6 · Azul** | `#2563EB` | `pizarra_acrilica` (`nadie_te_enseno` + carrusel 9 láminas) | `#2563EB`: `zoom_continuo: true` (única excepción a `camara: quieta` P1–P5) |

- **Regla de colores nítidos:** prohibido usar gris carbón lavado o tonos pastel en `consola_error` (`#000000`/`#050505`) y fondos oscuros; textos y fórmulas principales siempre en blanco puro `#FFFFFF` (oscuro) u `#0F172A` (pizarra).
- **Subtítulos y cámara:** TikTok usa `cuaderno_del_profe` (hoja cuadriculada `#FBF6EA` modernizada para desarrollo, `tres_errores`, `mito_realidad` y `reto`) o `pizarra_acrilica` (datos/atajos), subtítulos en `0,82` y `camara: quieta` en P1–P5 (`zoom_continuo: true` aislado en Pareja 6 TikTok).
