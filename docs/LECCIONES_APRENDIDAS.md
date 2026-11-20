# 🎓 Lecciones Aprendidas y Reglas de Oro — @tuprofeindustrial

Este documento recopila las lecciones técnicas, visuales y de contenido derivadas de la producción, calibración y auditoría de los primeros lotes de videos PAES M1 (Videos 01 al 09). **Son de cumplimiento estricto para cualquier guion, render o agente futuro.**

---

## 1. 🎙️ Voz de Marca Institucional Intocable (Gemini TTS · Charon)
* **Regla:** La voz oficial del canal es **Charon** de Gemini TTS (`voz.proveedor: gemini`, `voz.nombre: "Charon"`). Es la voz cálida, pausada y natural de profesor chileno que define la identidad de la marca.
* **Prohibido:** No utilizar Edge TTS (`es-CL-LorenzoNeural`) para videos de parrilla oficial: su timbre robótico rompe la coherencia del canal.
* **Blindaje multi-modelo:** Ante límites de cuota diaria (429) en el nivel gratuito de `gemini-3.8-flash-tts`, el motor (`voz_gemini.py`) cuenta con fallback automático en cascada:
  1. `gemini-3.8-flash-tts`
  2. `gemini-3.8-flash-lite-tts`
  3. `gemini-3.1-flash-tts-preview`
  4. `gemini-2.5-flash-preview-tts`
  Esto asegura que **siempre se sintetice con Charon**, manteniendo la voz de marca sin degradar.

---

## 2. 🎨 Rotación Visual y los 5 Formatos Oficiales (Regla Anti-Clones)
* **Regla:** Desde el Video 04 en adelante, **ningún video consecutivo puede repetir estilo, color ni estructura narrativa** (a menos que el usuario solicite expresamente una trilogía).
* **Los 5 formatos oficiales y sus temas correspondientes:**
  1. **`PASO A PASO`** → `consola_pasos`: Fondo Azul Marino (`#0B0E14`) / Cian Eléctrico (`#38BDF8`). Chip superior: `PASO A PASO`.
  2. **`ERROR`** → `consola_error`: Fondo Carbón (`#0B0E14`) / Rojo Carmesí Eléctrico (`#EF4444`). Chip superior: `ERROR`.
  3. **`MITO`** → `consola_mito`: Fondo Obsidiana (`#0B0E14`) / Púrpura Cyber (`#A855F7`). Pantalla dividida Mito vs Realidad. Chip superior: `MITO`.
  4. **`RETO`** → `consola_reto`: Fondo Grafito (`#0B0F19`) / Verde Esmeralda Eléctrico (`#22C55E`). Chip superior: `RETO`.
  5. **`DATO`** → `pizarra_acrilica`: Fondo Blanco Hielo (`#F8FAFC`) / Azul Cobalto (`#2563EB`). Trazos tipo plumón de alta visibilidad. Chip superior: `DATO`.
* **Causa raíz evitada:** No aplicar `molde: mito_realidad` a todos los guiones por defecto. El molde y tema deben rotar armónicamente.

---

## 3. 📹 Cámara Quieta en Móvil Vertical (9:16)
* **Regla:** Todo guion de álgebra, aritmética o análisis conceptual debe declarar `camara: quieta`.
* **Motivo:** Los zooms dinámicos en formatos móviles de 9:16 recortan los extremos de ecuaciones largas, tarjetas de enunciados y títulos contra el borde de la pantalla.

---

## 4. 📐 Símbolos Matemáticos: Texto vs LaTeX
* **Regla:** Las tarjetas de texto (`enunciado.texto`, `verificacion.texto`, `reto.texto`) son renderizadas con la tipografía de marca (`c.parrafo`) y **no compilan código LaTeX**.
* **Prohibido:** Escribir cadenas raw como `\sqrt{100}` o `\sqrt{64}` en campos de texto (se leen literalmente como `\sqrt`).
* **Obligatorio:**
  * En campos de texto (`texto:`): Usar caracteres Unicode nativos: **`√`** (ej. `¿Cuánto es √100 - √64?`) y exponentes Unicode (`x²`).
  * En campos matemáticos (`tex:`): Usar LaTeX puro (`\sqrt{100}`, `x^2 = 5x`).

---

## 5. 🏷️ Jerarquía de Cabecera y Chip Superior (`rotulo`)
* **Chip superior derecho (`rotulo`):**
  * Debe indicar **exclusivamente uno de los 5 tipos/formatos de video**: `PASO A PASO`, `ERROR`, `MITO`, `RETO` o `DATO`.
  * **Prohibido terminantemente:** Mostrar nombres de materias escolares (como `GEOMETRÍA` o `ÁLGEBRA`) ni nombres técnicos de temas/materiales (como `ACRÍLICO`).
  * Cada tema define su rótulo por defecto en su YAML (ej. `pizarra_acrilica.yaml` define `rotulo: DATO`).
* **Quiebre de líneas en el título:**
  * Si el título lleva prefijo de examen (`PAES M1:`), la pregunta debe comenzar en una línea independiente debajo, para evitar cortes antiestéticos como `PAES M1: ¿SUMAS O` en la primera línea.
  * Formato estándar en YAML:
    ```yaml
    titulo: |-
      PAES M1:
      ¿Sumas o restas en Pitágoras?
    ```

---

## 6. 🎬 Animaciones Contextuales Obligatorias ("Cero Fórmulas Desnudas")
* **Regla de Contexto:** La animación dinámica (`visual:`) **depende 100% de la materia y el contexto del problema**. Jamás usar gráficos estadísticos de barras para problemas de geometría donde se describe una figura real:
  * **Geometría plana y Pitágoras:** **OBLIGATORIO `tipo: triangulo_rectangulo`**. Dibuja la figura geométrica real con su ángulo recto ($\llcorner$), catetos ($a$ y $b$) e hipotenusa ($c$). La incógnita entra destacada (ej. `b = ¿?` en rojo) y al resolverse transiciona al valor exacto (`b = 8`).
  * **Álgebra y funciones cuadráticas:** **OBLIGATORIO `tipo: grafico_funcion`**. Traza la parábola viva con sus raíces marcadas en el eje ($x_1=0$, $x_2=5$), demostrando visualmente que cancelar una variable elimina un punto de corte real en el plano cartesiano.
  * **Aritmética y raíces numéricas:** `tipo: barras` para comparar magnitudes abstractas (ej. $\sqrt{9} + \sqrt{16} = 7$ vs la trampa errónea $5$).
  * **Cero fórmulas desnudas:** Queda terminantemente prohibido dejar un paso algebraico sin su correspondiente representación gráfica en la parte inferior.

---

## 7. 💼 Estrategia de Embudo y Reglas Comerciales (Anti-Shadowban Estricto)
* **Prohibido terminantemente en audio y subtítulos:** No decir precios en pesos (`$18.000`), ni números de teléfono, ni pronunciar o escribir nombres de apps externas como **`WhatsApp`** o **`link`**. Los algoritmos de TikTok e Instagram penalizan severamente y mandan a shadowban las cuentas que intentan sacar al usuario de la plataforma.
* **Llamado a la acción oficial (Opción 3 · Conversación en Directo):**
  * Audio oficial de cierre: *«Si quieres preparar la PAES M1 y asegurar tu puntaje, escríbeme un mensaje por interno y coordinamos tus clases.»*
  * Texto en pantalla: `Clases particulares PAES M1 · Escríbeme un mensaje por interno 📩`.
  * Copy escrito (`publicacion.md`): Información detallada de clases particulares y llamado a mandar mensaje directo (DM).
  * En Instagram/TikTok: La conversión a WhatsApp se hace dentro del chat privado (DM), donde el algoritmo no interfiere.
* **Historias de soporte (20:35 y 21:15):** Story Quiz interactivo con encuesta A vs B y story directa invitando a responder por mensaje privado.

---

## 8. 📐 Sincronía Estricta entre Dibujo y Locución (Continuidad y Rótulos Explícitos)
* **Regla de Coherencia 1:1:** Cada término o lado mencionado en la locución y en la fórmula debe estar **explícitamente rotulado en el dibujo**.
  * Si la fórmula dice $a^2 + b^2 = c^2$ y la voz menciona "cateto a", "cateto b" e "hipotenusa c", el triángulo **no puede mostrar números huérfanos** (como `6` o `10`). Debe rotular con precisión:
    * Base: `a = 6 m`
    * Altura: `b = ¿?` (incógnita en rojo `col.error`)
    * Hipotenusa: `c = 10 m`
* **Continuidad del dibujo (Cero Parpadeos ni Vacíos):**
  * El dibujo que entra en el enunciado como ancla **se hereda de forma continua al paso 1** (`escena.py`), evitando que se desvanezca y vuelva a trazarse desde cero mientras la voz ya habla.
  * **Prohibido bloques intermedios redundantes de `datos:`** que repitan el enunciado y borren el dibujo dejando la mitad de la pantalla vacía.
* **Identidad matemática en transiciones (`acompanar.py`):**
  * La función `_identidad` para figuras geométricas debe calcular la identidad por dimensiones matemáticas resueltas y no por textos temporales de incógnitas.
  * Cuando el paso 4 calcula $b = 8\text{ m}$, el triángulo no se destruye ni parpadea: el rótulo de la incógnita `b = ¿?` muta suavemente a **`b = 8 m` en verde esmeralda (`col.exito`)**, confirmando visualmente la resolución del ejercicio.

---

## 9. 🎥 Indicación Sincronizada de Partes y Cámara Dinámica en Dibujos (Universal)
* **El dibujo debe "escuchar" lo que se habla:**
  * No basta con que el dibujo esté quieto mientras la voz explica. Cada dibujo debe registrar sus piezas y rótulos semánticos (`dibujo.partes`).
  * En `triangulo_rectangulo`: se registran "hipotenusa", "cateto a", "cateto b", "ángulo recto", así como números escritos y hablados ("diez", "seis", "ocho").
  * Universalmente en `dibujar_visual`: se auto-registran todas las palabras y etiquetas de cualquier figura (`dibujo.mobs.get_family()`).
* **Sincronización milimétrica con la voz (`_indicar_partes_del_dibujo`):**
  * El motor detecta en tiempo real con `self.momento(tr, clave)` el segundo exacto en que la voz pronuncia cada término.
  * En ese instante preciso se ejecuta `Indicate` destacando la pieza activa con `col.acento` (escala 1.22x).
* **Protección de parches de texto (Cero cuadros ciegos):**
  * Al indicar rótulos que tienen un parche blanco detrás (`medida`), se debe indicar el texto interno (`target = mob[1]`), evitando que el fondo blanco se rellene de color sólido y tape las letras.
* **Cámara dinámica:**
  * Si el guion no está en `camara: quieta`, la cámara realiza micro-encuadres suaves hacia la pieza que se está explicando (`_animaciones_camara`), creando una sensación pedagógica y cinematográfica inmersiva para TikTok / Reels / Shorts.

---

## 10. 🎯 Matriz de Sinergia Total para los 5 Formatos Oficiales

Cada estilo debe contar con **sinergia 360°** entre su paleta, música, tipo de animación, gancho y quiz para provocar una emoción pedagógica específica:

### 1. 🚨 Consola · Error (`consola_error`) — Sensación: *Tensión, Alerta y Rescate de Puntaje*
* **Paleta:** Carbón Grafito (`#0B0E14`) con **Rojo Carmesí Eléctrico (`#EF4444`)** y rescate en **Verde Neón (`#22C55E`)**.
* **Música (`--musica`):** `motivado` (sintetizador continuo y enérgico de TikTok para mantener la tensión) o `suave` con silencios tensos.
* **Efecto visual clave:** Cruz gigante que tacha el error + temblor sísmico simultáneo (`Wiggle`) + subtítulo rojo gritando (*«¡COMPLETAMENTE MAL!»*) + corrección destacada en verde neón + tarjeta de conclusión final ($14 = 14$ ✓).
* **Cámara:** `camara: quieta` obligatoria para que las fórmulas y términos no se corten en los bordes de la pantalla vertical 9:16.
* **Estructura del guion:** Gancho de trampa DEMRE (*«¡El 80% cae en esta ecuación... NO HAGAS ESTO!»*) $\rightarrow$ la trampa tachada al centro $\rightarrow$ despeje correcto express $\rightarrow$ comprobación que asegura los puntos.
* **Duración óptima:** 45 a 50 segundos (ritmo ágil de alto impacto para retención).
* **Story & Quiz:** Encuesta A/B donde una de las opciones es exactamente la trampa del error demostrada en el video.

### 2. ⚡ Consola · Pasos (`consola_pasos`) — Sensación: *Orden, Eficiencia y Maestría*
* **Paleta:** Azul Marino (`#0B0E14`) con **Cian Eléctrico (`#38BDF8`)**.
* **Música (`--musica`):** `motivado` (sintetizador tecnológico continuo de ritmo ágil).
* **Efecto visual clave:** Pestañas superiores `(1) (2) (3)` numeradas + `camara: suave` con zooms dinámicos al paso activo + desglose de términos en viaje.
* **Estructura del guion:** Gancho de método (*«Cómo resolver X en 3 pasos infalibles»*) $\rightarrow$ paso 1, paso 2 y paso 3 encadenados.
* **Story & Quiz:** Ejercicio análogo para que el alumno aplique el método de 3 pasos en 10 segundos.

### 3. 📐 Pizarra Acrílica (`pizarra_acrilica`) — Sensación: *Comprensión Visual y Calma*
* **Paleta:** Blanco Hielo / Papel Técnico (`#F8FAFC`) con **Azul Cobalto (`#2563EB`)**.
* **Música (`--musica`):** `lofi` (música de estudio relajante y limpia).
* **Efecto visual clave:** Trazos tipo plumón de alta visibilidad (`Write`) + dibujo geométrico / gráfico 3D como protagonista absoluto antes de los números.
* **Estructura del guion:** Gancho visual (*«Si te cuesta el álgebra abstracta, míralo así...»*) $\rightarrow$ la figura demuestra la verdad geométrica.
* **Story & Quiz:** Pregunta visual sobre la figura o gráfico.

### 4. 🔮 Consola · Mito (`consola_mito`) — Sensación: *Curiosidad y Giro Mental*
* **Paleta:** Obsidiana Violeta (`#0B0E14`) con **Púrpura Cyber (`#A855F7`)**.
* **Música (`--musica`):** `lofi` misterioso que desemboca en la revelación.
* **Efecto visual clave:** Pantalla partida en casilleros (arriba rótulo **MITO**, abajo entra **REALIDAD**) + resplandores `halo` en púrpura.
* **Estructura del guion:** Gancho de creencia común falsa (*«¿Crees que si baja 20% y sube 20% queda igual? MITO»*) $\rightarrow$ demostración con números reales.
* **Story & Quiz:** Encuesta trampa que desafía el sentido común.

### 5. 🏆 Consola · Reto (`consola_reto`) — Sensación: *Competitividad y Desafío*
* **Paleta:** Grafito Puro (`#0B0F19`) con **Verde Esmeralda Neón (`#22C55E`)**.
* **Música (`--musica`):** `motivado` enérgico con sensación de cronómetro.
* **Efecto visual clave:** Tarjeta central gigante de pregunta + pausa interactiva de 3 segundos + trofeo `🏆` o cerebro `🧠`.
* **Estructura del guion:** Gancho directo (*«Pregunta filtro PAES M1: Tienes 3 segundos para responder esto...»*) $\rightarrow$ llamado a pausar o comentar $\rightarrow$ solución express.
* **Story & Quiz:** El mismo reto con sticker interactivo para votar.

---

## 11. 🏹 Despejes con Flechas y Salto de Términos (Efecto Pizarra en Vivo)
* **Regla pedagógica:** Los números no deben simplemente "desvanecerse a la izquierda y aparecer a la derecha". Cuando la locución indica que un término pasa al otro lado, debe haber continuidad visual de viaje:
  * Desglose con `resaltar_cambio: true`.
  * La ecuación base debe permanecer como referencia viva.
  * Los números se escriben con ritmo de plumón al compás de la explicación, no en bloques impresos estáticos.
