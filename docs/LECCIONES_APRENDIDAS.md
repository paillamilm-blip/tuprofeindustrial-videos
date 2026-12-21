# 🎓 Lecciones Aprendidas y Reglas de Oro — @tuprofeindustrial

Este documento recopila las lecciones técnicas, visuales y de contenido derivadas de la producción, calibración y auditoría de los primeros lotes de videos PAES M1 (Videos 01 al 09) y el fin de semana intensivo. **Son de cumplimiento estricto para cualquier guion, render o agente futuro.**

---

## ⚡ CHECKLIST RÁPIDO DE PRE-VUELO ("CERO ERRORES EN 60 SEGUNDOS")

Antes de dar por bueno un guion, renderizar o publicar, valida estos 10 puntos de control:

1. **[ ] 🎙️ Voz Charon Oficial:** `voz.proveedor: gemini`, `voz.nombre: "Charon"`. Prohibido Edge TTS robótico en parrilla oficial.
2. **[ ] 🔇 Prueba del Mudo Superada:** Si ves el video en silencio, ¿se entiende el 100% de la explicación? ¿Cada fórmula tiene su modelo visual completo?
3. **[ ] 📐 Componentes Visuales Completos (Regla de los 6 Componentes):**
   - Ejes con escala y límites (`−∞` / `+∞`).
   - Dato vs Incógnita diferenciados en color.
   - Zona activa con sombreado o rayado (*hatching*).
   - Flechas vectoriales de sentido y flujo.
   - Puntos críticos con halo concéntrico y etiqueta explícita (`cerrado [`, `vértice`).
   - Rótulo formal flotante vivo (`x ≤ -3`, `V = 8 m³`).
4. **[ ] 🔄 Giro Físico en Transformaciones:** Todo cambio de regla/signo (ej. dividir por negativo) tiene rotación 3D $360^\circ$ sobre `axis=UP`, escala $140\%$ en cian y destello `Flash`.
5. **[ ] 🎯 Sincronización `registrar_parte`:** Cada término clave está en `dib.registrar_parte(...)` para iluminarse en el segundo exacto que se pronuncia.
6. **[ ] 🛑 Glifos Tipográficos Limpios (Cero LaTeX crudo en texto):** Textos con `√`, `≤`, `≥`, `−∞`, `+∞` nativos; LaTeX solo en campos `tex:`.
7. **[ ] 🚀 Admisión PAES 2027 Oficial:** Historias, carruseles y copys dicen estrictamente **`ADMISIÓN PAES 2027`** (nunca 2026).
8. **[ ] 📱 Zonas Seguras Respetadas:**
   - Historias: 35% inferior libre (~670 px), 14% superior libre (~270 px), interactivos entre $Y=825$ y $1090$ px.
   - Carruseles 4:5: 8 láminas en $1080 \times 1350$, márgenes de 95 px laterales para recorte 3:4 de feed.
9. **[ ] 💼 Embudo en 2 Capas (Cero Venta en Audio):** Audio 100% valor y retención; la venta de clases a $18.000/hr va en Comentario Fijado e Historias.
10. **[ ] 📂 Entrega Oficial Limpia:** Todos los entregables depositados en `Publicar/<DIA>/<HORA_TEMA>/`. Escritorio (`Desktop`) 100% limpio. `scan.cjs listar` en `LISTO`.

---

## 🛠️ MATRIZ DE PREVENCIÓN DE ERRORES FRECUENTES (TROUBLESHOOTING)

| Error Típico Detectado | Causa Raíz | Solución Inmediata Obligatoria | Lección Asociada |
| :--- | :--- | :--- | :--- |
| **Video congelado 10-15s con audio corriendo** | Manim reutilizó caché huérfana de audios anteriores en `voiceovers` | Borrar `salida/<slug>/manim/voiceovers/*` antes de renderizar | Lección 24 |
| **Símbolo raw de LaTeX en pantalla (`\leq`, `\sqrt`, `\infty`)** | Usar LaTeX dentro de `c.texto` o `enunciado.texto` | Usar glifos Unicode nativos (`≤`, `√`, `−∞`, `+∞`) o `MathTex` | Lecciones 4 y 29 |
| **Video estancado en ~240 vistas en TikTok/Reels** | Venta directa o precios en audio/subtítulos («clases a $18.000») | Embudo en 2 capas: audio 100% valor/reto; venta por DM e Historias | Lección 7 |
| **Botones de Instagram Stories tapan el texto de la encuesta** | No respetar la zona de seguridad inferior de Meta | Dejar libre el 35% inferior (~670 px); stickers en $Y=825-1090$ px | Lección 27 |
| **La ecuación larga se corta contra el borde en el video** | Uso de zoom dinámico en formato móvil 9:16 | Declarar siempre `camara: quieta` en guiones algebraicos | Lección 3 |
| **Cuadro 0 en negro al compartir video en WhatsApp** | Ausencia de portada horneada en el primer frame | Hornear portada en cuadro `00:00:00` con `c.portada_frame_cero` | Lección 25 |
| **Lámina 2 de Carrusel no engancha al re-mostrar en feed** | Portada repetida o inicio lento | Diseñar Lámina 2 como segundo gancho autónomo cazabobos | Lección 26 |
| **Signo de desigualdad o polaridad cambia sin animación** | Transición estática entre fórmulas | Activar giro 3D $360^\circ$ en `axis=UP` + escala + `Flash` | Lección 29 |
| **Año de admisión desfasado (`Admisión 2026`)** | Hardcode de año calendario | Usar siempre ciclo universitario formal: **Admisión PAES 2027** | Lección 30 |

---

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
  5. **`EXAMEN`** → `consola_examen` (alias `pizarra_acrilica`): Fondo Blanco Hielo (`#F8FAFC`) / Azul Cobalto (`#2563EB`). Simulador universal de preguntas de prueba real (Media, PAES M1/M2, Certámenes universitarios e ingeniería). Rótulo: `EXAMEN`.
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

## 6. 🎬 Animaciones Contextuales Obligatorias ("Cero Fórmulas Desnudas" y "Prueba del Mudo")
* **Regla de Contexto:** La animación dinámica (`visual:`) **depende 100% de la materia y el contexto del problema**. Jamás usar gráficos estadísticos de barras para problemas de geometría donde se describe una figura real:
  * **Geometría plana y Pitágoras:** **OBLIGATORIO `tipo: triangulo_rectangulo`**. Dibuja la figura geométrica real con su ángulo recto ($\llcorner$), catetos ($a$ y $b$) e hipotenusa ($c$). La incógnita entra destacada (ej. `b = ¿?` en rojo) y al resolverse transiciona al valor exacto (`b = 8`).
  * **Álgebra y funciones cuadráticas:** **OBLIGATORIO `tipo: grafico_funcion`**. Traza la parábola viva con sus raíces marcadas en el eje ($x_1=0$, $x_2=5$), demostrando visualmente que cancelar una variable elimina un punto de corte real en el plano cartesiano.
  * **Inecuaciones e intervalos:** **OBLIGATORIO `tipo: recta` completa**. Con flechas de infinito, graduación, zona sombreada con rayado diagonal, punto crítico con halo y rótulo formal (ver Lección 29).
  * **Aritmética y raíces numéricas:** `tipo: barras` para comparar magnitudes abstractas (ej. $\sqrt{9} + \sqrt{16} = 7$ vs la trampa errónea $5$).
  * **Cero fórmulas desnudas y Prueba del Mudo:** Queda terminantemente prohibido dejar un paso algebraico sin su correspondiente representación gráfica en la parte inferior. Si el estudiante mira el video en silencio, debe poder seguir y entender el paso a paso visualmente.
* **Blindaje en Código (tpi revisar):** `src/tpi_videos/revision.py` emite automáticamente una advertencia (`Aviso("advertencia", "visual", ...)`) si un guion carece de bloque `visual:` en sus pasos. Está estrictamente prohibido aprobar o renderizar un guion con esta advertencia activa.

---

## 7. 💼 Estrategia de Embudo en Dos Capas (Ruptura del Techo de 250 Views y Captación de Clases)
* **Causa Raíz del Estancamiento en ~240 Reproducciones (Videos 01 al 03):**
  * En TikTok e Instagram Reels, cada video entra a una *cohorte de prueba* inicial de 200–300 usuarios.
  * Si el guion hablado o texto de cierre pide venta directa (*«escríbeme un mensaje por interno y coordinamos tus clases»*), los alumnos perciben el video como publicidad, la retención cae bruscamente antes del final y el algoritmo clasifica el video como «consumo pasivo comercial», **congelando el alcance en ~240 vistas**.
* **La Nueva Regla de Oro: Embudo en Dos Capas (Viralidad en Video + Venta Fuera del Video):**

  ### Capa 1: Dentro del Video y Audio (100% Viralidad, Retención y Algoritmo)
  * **Prohibido terminantemente en audio y subtítulos:**
    * No vender directamente ni pedir que te escriban por clases particulares en la locución.
    * No pronunciar precios en pesos (`$18.000`), ni números de teléfono, ni mencionar apps externas como **`WhatsApp`** o **`link`** (regla anti-shadowban estricto).
  * **En la voz (`cierre:` / `reto:`):** activar solo estos gatillos:
    1. **🔖 Gatillo de Guardar (Save Trigger):** Incitar a guardar en favoritos (*«Guarda este video para tu repaso rápido antes de la prueba»*).
    2. **💬 Reto con pregunta abierta:** Opciones binarias o trampas evidentes que dejan la pregunta en el aire (*«¿Te dio 3 o 12 días?»*), sin pedir que respondan en la voz.
    3. **Pausa Activa / Retención > 100%:** Tarjeta tapada o cuenta regresiva de 3 s que obliga a pausar el video.
  * **En el texto del pie y el primer comentario fijado:** va el **Gatillo de Compartir** (*«Mándale este video a tu compa que va a dar la PAES»*) y la invitación a responder (*«comenta tu resultado abajo»*). Nunca se narran.

  ### Capa 2: Fuera del Video (Conversión Comercial y Venta de Clases a $18.000/h)
  * **📌 El Comentario Fijado Oficial (Lead Magnet):**
    En cada video publicado en TikTok, Reels y Shorts, se copia y fija como **primer comentario** (pin):
    > *«📌 ¿Quieres asegurar 800+ puntos en la PAES M1? Estoy tomando los últimos alumnos para clases intensivas personalizadas de última semana (online para todo Chile). Escríbeme por mensaje interno (DM) o al enlace de mi perfil 📩»*
    *Beneficio:* El video rankea y se viraliza porque no es un anuncio, pero cada persona que abre los comentarios para responder el reto ve de inmediato la oferta comercial de clases.
  * **📱 Coreografía de Historias Diarias (Conversión Activa):**
    * **13:35 / 20:35:** Reel compartido con texto gancho (*«El 80% cae en esta trampa del DEMRE... mira cómo comprobar en 5 segundos 👇»*).
    * **21:15:** Historia con el gráfico `_quiz.png` (Encuesta A/B interactiva). A cada estudiante que vota por la opción errónea (la trampa), se le envía un mensaje privado (DM): *«¡Hola! Vi que votaste en la historia. Esa es la trampa típica del DEMRE. Si quieres reforzar este y otros temas clave, tengo cupos abiertos para clases particulares...»*
  * **📲 Enlace Seguro en Perfil (Bio):**
    * Enlace directo a WhatsApp: `https://wa.me/56957936649?text=Hola%20profe,%20vi%20tu%20video%20y%20quiero%20consultar%20por%20clases%20PAES`
    * En TikTok e Instagram: La conversación inicial se hace en DM y desde ahí se deriva al WhatsApp oficial sin penalización algorítmica.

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

---

## 12. ⚡ Explotación del Motor al 100% por Profesionalismo
* **Principio Rector:** La calidad cinematográfica y el rigor pedagógico del motor son la principal credencial de autoridad para justificar el valor de **$18.000/h** por clase particular. Ningún video puede parecer un PowerPoint estático o una plantilla genérica de Canva.
* **El Estándar Técnico Intocable:**
  1. **Animación Contextual Obligatoria en Cada Paso:** Cero fórmulas desnudas. Toda igualdad o despeje algebraico debe tener en la parte inferior su representación gráfica viva (Manim `Write`, `TransformMatchingTex`, `Indicate`, `Wiggle`).
  2. **Coherencia y Continuidad Semántica (Cero Parpadeos):** Las figuras geométricas (`triangulo_rectangulo`, etc.) y gráficos de funciones (`grafico_funcion`) deben conservarse entre pasos, actualizando sus incógnitas a valores finales resueltos en color verde esmeralda (`col.exito`).
  3. **Voz Institucional Charon con Fallback Automático:** Locución pausada, cálida y chilena; nunca usar voces genéricas robóticas.
  4. **Subtítulos de Alto Contraste estilo CapCut:** Renderizados con libass/Bangers con resaltado dinámico de la palabra hablada en amarillo neón.
  5. **Rotación Rítmica de los 5 Formatos Oficiales:** Rotar diariamente entre *Consola Pasos*, *Consola Error*, *Pizarra Acrílica*, *Consola Mito* y *Consola Reto* para mantener el feed fresco, adictivo y pedagógicamente variado.

---

## 13. ⚖️ Resolución Vertical de Ecuaciones: Hacia Abajo Respetando la Igualdad
* **Principio Pedagógico y Matemático Sagrado:**
  * Una ecuación es una **balanza en equilibrio**, no una cuenta aritmética continua.
  * Escribir cadenas horizontales amontonadas como `$3x = 14 - 2 = 12 \rightarrow x = 4$` o `$3x = 14 + 2 \rightarrow x = 16/3$` es una **mala práctica didáctica**:
    * Mezcla proposiciones con incógnitas ($3x = 14 - 2$), operaciones aritméticas ($14 - 2 = 12$) e implicancias lógicas ($\rightarrow x = 4$) en un solo renglón forzado.
    * Desorienta al estudiante de enseñanza media / PAES, quien está entrenado para resolver renglón por renglón en su cuaderno y en el facsímil DEMRE.
    * Provoca que las fórmulas queden apretadas y con letras pequeñas contra los bordes laterales de la pantalla móvil vertical 9:16, desaprovechando la altura de la pantalla.
* **El Estándar Oficial de Resolución de Ecuaciones:**
  1. **Cada paso es un descenso vertical (Hacia Abajo):**
     * Línea 1 (Original): $3x + 2 = 14$
     * Línea 2 (Transposición): $3x = 14 - 2$
     * Línea 3 (Operación): $3x = 12$
     * Línea 4 (Despeje): $x = 4$
  2. **El Signo Igual ($=$) como Eje de Simetría:**
     * El signo igual debe mantenerse en la misma columna o alineación vertical, de modo que el estudiante vea con total nitidez el cruce de términos de izquierda a derecha (lo que suma a la izquierda pasa restando a la derecha).
  3. **Comprobaciones Verticales:**
     * Sustitución: $3(4) + 2 = 14$
     * Operación: $12 + 2 = 14$
     * Verificación de la identidad: $14 = 14 \quad \checkmark$
  4. **Prohibición Terminante en Guiones:** Queda prohibido escribir cadenas horizontales con `\rightarrow` o encadenar múltiples signos igual en un solo campo `tex:`. Cada cambio algebraico debe ser su propio paso en el guion.

---

## 14. 📍 Anclaje Cartesiano y Líneas de Proyección de Puntos («Saber de Dónde Nace»)
* **Principio Didáctico Visual:**
  * Al graficar puntos en planos cartesianos o sobre curvas de funciones (e.g. hipérbolas $y = k/x$, parábolas, rectas o dispersión), **un punto flotando aislado en el plano carece de anclaje pedagógico**.
  * El estudiante necesita entender visualmente la relación causa-efecto entre las magnitudes de los ejes $X$ e $Y$.
* **El Estándar Oficial en el Motor (`dibujos.py`):**
  * Para cada punto $(x, y)$ graficado sobre una función o curva, es **obligatorio trazar líneas segmentadas de proyección (`DashedLine`)**:
    * Una línea vertical punteada desde el eje horizontal ($X$) hasta el punto.
    * Una línea horizontal punteada desde el eje vertical ($Y$) hasta el punto.
  * Ambas líneas deben usar el color de acento del tema (`col.acento`) con grosor visible y transparencia armónica.
  * *Ejemplo pedagógico concreto:* En proporcionalidad inversa de obreros y días ($y = 24/x$), el punto $(4, 6)$ muestra claramente su línea saliendo desde $x = 4\text{ obreros}$ y desde $y = 6\text{ días}$, y el punto $(8, 3)$ desde $x = 8$ e $y = 3$. El alumno comprende de inmediato *de dónde nace* cada coordenada.

---

## 15. 📱 Jerarquía de Títulos Móviles y Salto de Línea en Preguntas (`PAES M1: \n ¿...?`)
* **Regla de Formato:**
  * En pantallas verticales de 9:16 (TikTok, Reels, Shorts), los títulos largos de una sola línea provocan que el motor achique la fuente o corte palabras en posiciones desprolijas (ej. `PAES M1: ¿CUÁNTOS`).
  * Todo guion con prefijo de examen debe estructurar el título **obligatoriamente en dos líneas**:
    ```yaml
    titulo: |-
      PAES M1:
      ¿Cuánto tardan 8 obreros?
    ```
  * La primera línea establece el contexto académico institucional (`PAES M1:`) y la segunda línea presenta el desafío o pregunta con tipografía grande, legible e impactante.

---

## 16. 🎨 Consistencia Cromática y Blindaje Anti-Copy-Paste en Portadas (`portada.estilo`)
* **Regla de Coherencia 360°:**
  * Al rotar el tema visual de un guion para cumplir con la Regla Anti-Clones, el bloque `portada:` debe actualizarse en completa sinergia con el `tema:` del video.
  * **Mapeo estricto de estilos de portada:**
    * `consola_pasos` $\rightarrow$ `portada.estilo: cian`
    * `consola_error` $\rightarrow$ `portada.estilo: rojo`
    * `consola_mito` $\rightarrow$ `portada.estilo: morado`
    * `consola_reto` $\rightarrow$ `portada.estilo: verde`
    * `pizarra_acrilica` $\rightarrow$ `portada.estilo: ambar` o blanco
  * **Prohibido:** Dejar estilos residuales por copiar y pegar guiones anteriores (por ejemplo, tener un video con `tema: consola_mito` y dejar `portada.estilo: cian`). Todo el paquete (video, portada, historias y miniatura) debe hablar el mismo idioma cromático.

---

## 17. 📈 Coherencia de Modelado Matemático: Curvas Continuas vs. Barras Categóricas
* **Principio de Representación Fiel:**
  * Cada concepto matemático debe representarse con la herramienta gráfica idónea para su naturaleza:
    * **Proporcionalidad inversa y leyes continuas ($x \cdot y = k$):** Es obligatorio usar la **hipérbola cartesiana decreciente** (`tipo: grafico_funcion` con $f(x) = k/x$). Queda prohibido usar gráficos de barras categóricas para magnitudes continuas, ya que las barras sugieren variables discretas no correlacionadas.
    * **Geometría euclidiana:** `tipo: triangulo_rectangulo` o polígonos explícitos con ángulos y catetos rotulados.
    * **Álgebra cuadrática:** Parábola cartesiana viva mostrando las raíces como intersecciones reales con el eje X.
    * **Comparaciones aritméticas / Magnitudes puras:** Diagramas de barras comparativas o balanzas.

---

## 18. 📐 Formato y Tema «Consola · Blackprint» (`consola_noche` / `molde: dato_nocturno`)
* **Psicología y Franja Horaria:** 
  * Turno nocturno oficial (21:15 a 23:00 hrs). El estudiante y universitario está en cama con luz tenue y receptividad a la curiosidad profunda, la fascinación conceptual y los secretos matemáticos/físicos explicados con rigor técnico.
* **Atmósfera y Paleta Blackprint Oficial (Cero Emojis / Full Ingeniería):**
  * **Cero stickers:** Se suprimen los emojis 3D (`emojis: false`) para lograr una sobriedad y seriedad técnica impecable.
  * **Lienzo CAD:** Fondo Negro Obsidiana mate profundo (`#05070B` a `#020305`) que apaga los píxeles en pantallas OLED.
  * **Trazos Vectoriales:** Blanco Titanio Puro (`#FFFFFF`) para fórmulas y texto de alta nitidez.
  * **Acento de Telemetría:** Oro Industrial (`#F59E0B`) para cotas, puntos críticos y palabras activas.
  * **Proyecciones Cartesianas:** Cian Láser (`#38BDF8`) en líneas segmentadas (`DashedLine`) hacia los ejes.
  * **Rótulo Oficial:** Chip `DATO NOCTURNO` 🌙 en la cabecera (comunicación inmediata con la audiencia).
  * **Portada Oficial:** `portada.estilo: noche` (caja obsidiana mate, resplandor oro industrial y badge con `escuadra.png`).
* **Mapeo de Conversión y Negocio:**
  * Atrae directamente al segmento de alta exigencia (postulantes a Medicina, Ingeniería y alumnos de primer año universitario).
  * Posiciona la oferta de tutorías particulares de Nivelación Universitaria (Cálculo Diferencial e Integral, Álgebra Lineal, Mecánica Clásica) a tarifas premium ($20.000 a $25.000/h).

---

## 19. 🔬 Estándar de Nitidez Óptica Titanio (>20:1) y Despeje de Cuadro
* **Principio de Claridad Láser:**
  * El estándar visual descubierto en Blackprint se convierte en la norma de nitidez para todas las plantillas del motor:
    * **Fórmulas en Blanco Titanio Puro (`#FFFFFF`):** Cero tonos grises o desgastados en las ecuaciones principales.
    * **Contraste de Fondo:** Relación de contraste mayor a 20:1 respecto al fondo para eliminar halos borrosos y compresión sucia de códec.
    * **Supresión de Ruido Visual:** Prohibido saturar el encuadre vertical 9:16 con stickers decorativos cuando el ejercicio involucre gráficos continuos (`grafico_funcion`, funciones o geometría). El 100% de la atención y del bitrate de video debe invertirse en los trazos matemáticos, los ejes cartesianos y las líneas de cota.
    * **Subtítulos de Alta Definición:** Contorno sólido negro (`borde: 6`, sombra `2`) y palabra activa en color de acento de alta luminancia, garantizando legibilidad instantánea incluso en pantallas móviles pequeñas.

---

## 20. 🎨 Diferenciación Atmosférica de Fondos, Grilla 3x Diaria y Blindaje Algorítmico (Chile 2026)
* **Principio Anti-Ceguera de Feed (Creative Fatigue):**
  * Queda estrictamente prohibido usar un fondo gris neutro idéntico en múltiples formatos. Al publicar 3 videos diarios (21 a la semana), la repetición del fondo induce abandono temprano en los primeros 0.5 segundos.
  * **Ecosistema Oficial de 6 Atmósferas Calibradas:**
    1. **Consola Examen (`consola_examen` / `pizarra_acrilica`):** Gradiente blanco hielo satinado (`#FFFFFF → #E2E8F0`) con trazos azul noche `#0F172A` y acento azul Klein `#2563EB`. Simulador universal de preguntas reales (PAES M1/M2, Certámenes universitarios y preguntas de la audiencia) en formato facsímil oficial de alto contraste. Faro luminoso diurno (12:30 CLT).
    2. **Consola Pasos (`consola_pasos`):** Atmósfera azul abisal profundo (`#070D18 → #020408`) con acento cian tecnológico `#38BDF8`.
    3. **Consola Error (`consola_error`):** Atmósfera carbón volcánico (`#16080A → #050102`) con acento coral alerta `#EF4444`. Psicológicamente activa la atención ante trampas DEMRE.
    4. **Consola Mito (`consola_mito`):** Atmósfera amatista noche (`#0F0618 → #030106`) con acento púrpura cibernético `#A855F7`.
    5. **Consola Reto (`consola_reto`):** Atmósfera grafito esmeralda (`#05120B → #010503`) con acento verde radar `#22C55E`.
    6. **Consola Blackprint (`consola_noche`):** Negro obsidiana mate puro (`#05070B → #010203`) con acento oro telemétrico `#F59E0B`. Exclusivo para el bloque nocturno (21:15 CLT).
* **Sincronización con Normativa y Rutinas Chilenas (2026):**
  * **12:30 (Diurno 1):** Captura ventanas de almuerzo universitario y colación de apoderados en Instagram. Formato recomendado: Pizarra Acrílica o Consola Pasos.
  * **17:30 (Diurno 2):** Captura la salida de colegios de 1° a 4° Medio (desbloqueo de celulares post Ley N° 21.801 «Modo Aula») y salida laboral anticipada por Ley de 42 horas (Ley N° 21.561). Formato recomendado: Consola Error (cazabobos PAES) o Consola Reto.
  * **21:15 (Nocturno):** Captura el pico de estudio nocturno y retraso de melatonina juvenil en cama, junto a la ventana de decisión familiar de apoderados. Formato exclusivo: Consola Blackprint (Dato Nocturno).
* **Blindaje contra Penalizaciones de TikTok y Meta:**
  * **Cero Fricción en Audio y Subtítulos:** Prohibido mencionar números de teléfono, tarifas o «escríbeme a WhatsApp» dentro del video. Las plataformas detectan desvío de tráfico y restringen la pestaña «Para ti» / Reels.
  * **Llamados Nativos de Alto Rendimiento:** En la voz va solo *«Guarda este ejercicio»* (Saves). *«Compártelo con quien rinda la PAES este año»* (Sends per reach) y la invitación a comentar van en el texto del pie y en el primer comentario fijado, nunca narrados.
  * **Conversión Segura (Inbound):** La conversión vive exclusivamente en el enlace oficial de la Biografía hacia WhatsApp Business y en respuestas automatizadas a comentarios autorizados (API oficial de Meta).

---

## 21. 📐 Didáctica Integral y Componentes Visuales Obligatorios ("Si hablas de una figura, muestra todos sus componentes")
* **Regla:** Ningún objeto geométrico o gráfico puede aparecer como un simple trazo hueco o incompleto. Debe desglosar visualmente los componentes exactos de los que habla la locución:
  * **Si se habla de área / conversión de unidades (ej. $1\text{ m}^2 = 10.000\text{ cm}^2$):** La figura (el cuadrado) debe mostrar **todos sus componentes**: la base horizontal ($100\text{ cm}$), la altura vertical ($100\text{ cm}$) y el área interna calculada ($A = 10.000\text{ cm}^2$).
  * **Si se habla de triángulos (Pitágoras):** Debe mostrar cateto $a$, cateto $b$, hipotenusa $c$ y el ángulo recto ($\llcorner$).
  * **Si se habla de funciones (cuadráticas/exponenciales):** Debe mostrar la curva viva, sus ejes rotulados y los puntos de corte/raíces que interactúan con el problema.
* **Causa raíz evitada:** Figuras ambiguas o fórmulas desconectadas del dibujo. El estudiante debe ver en pantalla la relación matemática física exacta de lo que el profesor está explicando.

---

## 22. 📱 Estrategia Dual TikTok vs Instagram (Guía Estratégica 2026)
* **Principio de Diferenciación de Ecosistemas:**
  * Publicar exactamente el mismo copy y estructura en ambas redes reduce el alcance. Cada algoritmo premia señales opuestas en 2026.
* **Normas Estrictas de Hashtags:**
  * **Instagram:** Máximo **3 a 5 hashtags hiperespecíficos** (ej: `#paesm1 #matematicas #geometria #demre #tuprofeindustrial`). *Evidencia Metricool 2026:* Posts con exceso de hashtags sufrieron -31% de vistas y -33% de interacciones. Meta eliminó el seguimiento de hashtags y fijó límite oficial de 5.
  * **TikTok:** **1 a 5 hashtags descriptivos del tema real**. *Evidencia:* Tráfico por hashtags creció +114% interanual.
  * **PROHIBICIÓN TOTAL:** Jamás incluir `#fyp`, `#parati`, `#viral`, `#foryou`, `#lentejas`. Diluyen la categorización algorítmica y restringen la distribución hacia audiencias cualificadas.
* **Llamados a la Acción (CTA) Diferenciados:**
  * **Instagram (Métrica Rey = Sends per Reach):** El algoritmo de Reels (confirmado por Adam Mosseri) prioriza los **envíos por DM** por sobre los comentarios y likes para llegar a no-seguidores. CTA obligatorio en el texto del pie y el primer comentario fijado (nunca narrado): *«Envíaselo a tu compañero que rinde la PAES este año»* o *«Compártelo con quien necesite salvar Geometría»*.
  * **TikTok (Métrica Rey = Retención + Conversación):** La retención de los primeros 3 segundos (Skip Rate < 60%) y la tasa de finalización son la llave. Al cierre, **formular una pregunta abierta** eleva comentarios un +26%.
  * **PROHIBIDO TERMINANTEMENTE:** Pedir *"dale like"* o *"deja tu me gusta"*. Los datos demuestran que pedir likes **reduce las interacciones un -60%** en TikTok.
* **SEO Social e Indexación en Buscadores (Google y Bing):**
  * Desde julio de 2025, el contenido público de cuentas profesionales de Instagram es indexado por Google y Bing.
  * Los primeros **125 caracteres del caption** deben contener la frase exacta que un alumno o apoderado buscaría (ej. *"Cómo resolver ecuaciones cuadráticas PAES M1"*).
  * Multimodalidad obligatoria: la palabra clave debe ser **pronunciada en el audio** (subtítulos Whisper / transcripción algorítmica) y **aparecer en pantalla** en los primeros 3 segundos.

---

## 23. 🇨🇱 Realismo de Monetización en Chile y Embudos Operativos (2026)
* **Estado de Plataformas en Chile (a Noviembre 2026):**
  * **TikTok Shop & Creator Rewards:** NO disponibles en Chile. No basar ingresos en vistas pagadas de TikTok.
  * **Instagram Gifts (Regalos en Reels):** Reportado disponible para Chile (cuentas profesionales +18, >500 seguidores). Activar en Panel Profesional.
  * **Instagram Suscripciones:** Activo (>10K seguidores).
* **Los 3 Embudos que Sí Convierten en Chile hoy:**
  1. **Reel/TikTok → Comentario/Palabra Clave → Cierre por DM o WhatsApp Business:** Gran parte de las compras de clases particulares ($15k-$25k/hr) se cierran por chat 1-a-1.
  2. **Reel → Enlace en Bio → Contacto Directo:** Enlace limpio hacia WhatsApp de clases (+56 9 5793 6649).
  3. **Canal de Difusión de Instagram:** Espacio sin algoritmo para primicias, ejercicios diarios y alertas de cupos disponibles.

---

## 24. 🛑 Diagnóstico y Prevención de Congelamiento en Video (Manim & TTS Cache)
* **Causa Raíz Descubierta:** Cuando se re-renderiza un video tras editar un guion, Manim puede reutilizar segmentos de audio huérfanos o desalineados en `salida/**/manim/voiceovers`. Esto provocaba que el video se quedara congelado en un frame estático durante 10 a 16 segundos mientras el audio seguía corriendo o se desfasaba.
* **Protocolo Obligatorio:**
  1. Ante cualquier cambio de texto o pasos en un guion, vaciar la caché de audios de ese video (`rm -rf salida/<slug>/manim/voiceovers/*`).
  2. Verificar siempre con `ffprobe` que la diferencia entre la duración total del stream de video y el stream de audio sea inferior a 0.5 segundos.
  3. Comprobar que no existan pausas artificiales mayores a 1.2 segundos sin animación, salvo la espera de lectura: cada fórmula puede quedarse quieta hasta su piso (2,5 s o el adaptativo) y esa pausa es deliberada; el render la informa aparte como `lectura`.

---

## 25. 🖼️ Horneado de Portada en Cuadro 0 (Anti-Pantallazo Negro)
* **Causa Raíz Evitada:** Las plataformas (WhatsApp al enviar enlaces, previsualizaciones de Instagram y TikTok al cargar) toman con frecuencia el cuadro `00:00:00` del video. Si el video arranca con un fundido en negro o un lienzo vacío, la miniatura luce descuidada y pierde clics.
* **Regla Estricta:** El cuadro 0 debe llevar la portada de alto impacto ya compuesta y horneada (renderizada en el primer frame) antes de la primera transición, asegurando presencia de marca instantánea.

---

## 26. 🎠 Calibración Algorítmica de Carruseles (8 Láminas y Zona Segura 3:4)
* **Investigación Empírica 2026 (Socialinsider 35M posts, Metricool 24M posts, Buffer 52M posts):**
  1. **Arquitectura Modular de 8 Láminas:** Maximiza el *dwell time* (tiempo de permanencia). Los carruseles obtienen un 6.90% de interacción sobre alcance (vs 3.31% en Reels) y **9x más guardados** que las imágenes estáticas.
  2. **La Mecánica Re-serve en Lámina 2:** Si el usuario pasa de largo la portada en el feed, Instagram le re-muestra la publicación comenzando en la **Lámina 2**. Esta lámina debe ser un *segundo gancho autónomo* atacando el cazabobos clásico del DEMRE (*«¿Dónde cae el 85%?»*).
  3. **Zona Segura para la Cuadrícula 3:4 de Perfil:** En el perfil, Instagram recorta la portada (4:5) a 3:4 (1080×1440 px), eliminando ~34 px laterales. Márgenes mínimos obligatorios: **95 px a cada lado**.
  4. **Tipografía y Glifos:** Reemplazar cualquier flecha Unicode (`➔`) por caracteres ASCII compatibles (`>>`, `=>`, `->`) para evitar cajas de texto rotas (*tofu boxes* `[]`).

---

## 27. 📱 Zonas Seguras en Historias Verticales (Meta System Card 2026)
* **Regla del 35% Inferior:** La documentación oficial vigente de Meta exige dejar libre el **35% inferior (~670 px)** en Historias para que la barra nativa de «Enviar mensaje», el botón de compartir y las reacciones flotantes no tapen botones ni textos.
* **Regla del 14% Superior:** Dejar libre el **14% superior (~270 px)** para el avatar, nombre de perfil y barra de progreso.
* **Ergonomía del Pulgar:** Toda caja de votación interactiva y el botón de acción para clases por DM deben concentrarse en la franja activa **$Y = 825\text{ px}$ a $1.090\text{ px}$**.
* **Indicador de Secuencia:** Incorporar etiquetas `1 / 2` y `2 / 2` para mitigar la tasa de abandono frontal (23.8% en marco 1 según Socialinsider).

---

## 28. 📂 Directorio Oficial de Entrega: `Publicar/` y Política de Escritorio Limpio
* **Destino Único:** El destino final de producción para los bots de publicación (`scan.cjs`) es exclusivamente:
  `/Users/documentos/Documents/tuprofeindustrial/Publicar/`
* **Prohibición:** Ningún render, video, carrusel, historia o copy debe depositarse en el Escritorio (`Desktop`). El Escritorio del usuario debe mantenerse limpio y libre de archivos temporales.
* **Verificación:** Ejecutar `node herramientas/scan.cjs listar` tras cada lote para asegurar que los videos figuren en estado `LISTO` (con su `.txt` homónimo).

---

## 29. 🧠 Doctrina Universal de Animación Autosuficiente: Toda Animación Debe Explicar Visualmente Paso a Paso con sus Componentes Completos (La Prueba del Mudo en Todo Contenido)

* **El Principio Universal: La Animación es el Profesor Visual (Superar la «Prueba del Mudo»):**
  * La animación **NO es una ilustración pasiva ni un decorado de fondo**. Es el medio didáctico protagónico del video.
  * **Regla Inquebrantable:** Si un estudiante reproduce el video en **silencio absoluto**, debe ser capaz de entender el 100% de la explicación: qué problema se plantea, qué regla o trampa se aplica, cómo se transforma cada paso y cuál es el conjunto solución o resultado final.
  * Si una animación requiere que el espectador escuche el audio para entender qué está pasando, la animación está incompleta y se considera defectuosa.

* **La Anatomía Obligatoria de los 6 Componentes Explicativos (Aplica a TODA materia y figura):**
  Sin importar si la animación es de álgebra, geometría, cálculo, física, ingeniería o estadística, debe integrar obligatoriamente sus 6 componentes explicativos:
  1. **Marco de Referencia y Escala Real:** Todo fenómeno debe situarse en su espacio de coordenadas: ejes graduados con nombres de variables y unidades ($X-Y$, tiempo, altura), referencias de límites (`−∞` y `+∞`), planos inclinados o sistemas de referencia claros.
  2. **Diferenciación Dato vs Incógnita:** Lo conocido se muestra en color neutro/fórmula; lo que se busca (la incógnita) se resalta en color de alerta o con etiqueta explícita (`¿?`); el resultado obtenido se confirma en color de éxito (`col.exito`).
  3. **Zona o Estado Activo Delimitado:** La región matemática de interés debe estar físicamente sombreada o rayada:
     - En intervalos: franja semitransparente con **rayado diagonal (*hatching*)** en color de acento.
     - En áreas de funciones: sombreado progresivo bajo la curva.
     - En geometría y sólidos: caras activas, cortes o secciones transversales resaltadas.
  4. **Guías Direccionales y de Sentido:** Todo flujo, rayo o movimiento debe tener indicadores vectoriales explícitos (flechas gruesas sobre el eje, vectores de velocidad/fuerza rotulados, flechas de recorrido) que guíen intuitivamente la mirada del estudiante.
  5. **Puntos Críticos y Nodos con Tratamiento Especial:** Todo punto de interés pedagógico (raíces, vértices, máximos/mínimos, puntos cerrados `[` vs abiertos `]`, singularidades, apoyos) debe estar sobrediseñado con **aros o halos concéntricos y etiquetas semánticas claras** (ej: `cerrado [`, `vértice (h, k)`, `raíz x = 0`).
  6. **Rótulo Dinámico Flotante (Ecuación Viva):** Toda figura debe portar una cartela matemática limpia con el valor o expresión formal de lo que se está mostrando (ej: `x ≤ -3`, `V = 8 cm³`, `m = -2.5`). Este rótulo debe mutar visualmente conforme avanzan los pasos.

* **Física del Movimiento en Toda Transformación (Giro 3D, Destello y Tacha):**
  Los cambios de reglas, signos o estados nunca deben ocurrir como un corte seco de texto, sino mediante **movimientos cinemáticos explícitos**:
  - **Inversiones de signo o polaridad (ej: dividir por negativo en inecuaciones):** El símbolo ejecuta una **rotación física 3D de $360^\circ$ sobre su eje vertical (`Rotate(mob, angle=2*PI, axis=UP)`)**, escala al **$140\%$ en color cian** y culmina con un **destello radial brillante (`Flash`)**.
  - **Errores y cazabobos:** Cruz gigante roja + temblor sísmico coordinado (`Wiggle`) de la fórmula errónea.
  - **Derivadas e integrales:** Recta tangente que se desliza físicamente sobre la curva marcando la pendiente en vivo; área que se llena paso a paso.
  - **Cuerpos 3D e Ingeniería:** Rotación suave de cámara axonométrica, cotas de ingeniería y despiece rotativo (*exploded view*) de tapas, mantos y caras.
  - **Física Mecánica:** Descomposición de vectores ($P \to P_x + P_y$) trazada en vivo como triángulos rectángulos proyectados sobre el plano.

* **Sincronización Léxica Dinámica Universal (`registrar_parte`):**
  - Toda función de dibujo debe asociar sus piezas a palabras clave del lenguaje mediante `dib.registrar_parte("palabra", mob)`.
  - El motor (`_indicar_partes_del_dibujo`) sincroniza los *timestamps* de audio reales de la locución para iluminar (`Indicate` + encuadre de cámara) la pieza visual exacta en el milisegundo en que la voz la menciona.
  - **Resultado:** La narración auditiva y la evolución visual forman una sola coreografía pedagógica perfecta.

---

## 30. 🎓 Vigencia del Ciclo Académico Universitario: Admisión PAES 2027
* **Diferencia entre Año Calendario y Año de Admisión:**
  * La prueba rendida a fines de 2026 rige formalmente para el **Proceso de Admisión Universitaria 2027** en Chile.
  * Los postulantes, apoderados y el DEMRE buscan contenidos bajo la etiqueta oficial de su proceso de ingreso a la educación superior.
* **Regla Estricta:**
  * En todas las piezas gráficas (historias, carruseles, infografías), copys de redes sociales y guiones, debe utilizarse exclusivamente la nomenclatura: **`ADMISIÓN PAES 2027`** o **`PAES 2027`**.
  * Queda prohibido titular piezas con «PAES 2026» para evitar desactualización prematura y alinearse con la búsqueda activa del estudiante chileno.

---

## 31. ❄️ Fidelidad Geométrica Estricta y Geometría Fractal Viva
* **Prohibición de Marcadores de Posición Genéricos:**
  * Queda terminantemente prohibido utilizar animaciones sustitutas o genéricas (como `escala` con cuadrículas de cuadrados) para representar conceptos geométricos específicos como fractales o curvas analíticas complejas.
  * Si el tema es el **Copo de Nieve de Koch**, el motor debe trazar rigurosamente la geometría fractal iterativa ($n=0$ triángulo equilátero, $n=1$ estrella de 12 lados, $n=2$ de 48 lados, $n=3$ copo completo de 192 lados) con el círculo envolvente acotado que prueba la paradoja ($P \to \infty$ dentro de $A < \frac{8}{5}A_0$).
* **Gráficos de Optimización y Parábolas (`grafico_funcion`):**
  * Todo gráfico de función cuadrática o de modelamiento económico en PAES M1 debe declarar explícitamente `eje_x` (ej. `Precio x`) y `eje_y` (ej. `Ganancia G(x)`), etiquetar el vértice con la coordenada formal $V(h;\,k)$, trazar líneas de simetría discontinuas e incluir halo de resplandor para superar la Prueba del Mudo.

---

## 32. ⏳ Regla Inquebrantable de Construcción Progresiva Sincronizada con la Voz (Prohibición Absoluta del Volcado Monolítico)

* **El Principio Universal: Prohibición Absoluta del «Volcado Monolítico» (`Todo de Una`):**
  * Ninguna figura geométrica, gráfica de función, diagrama analítico o fractal debe aparecer completamente armado al segundo 0 del paso.
  * **Regla Inquebrantable:** Queda terminantemente prohibido volcar todos los componentes (contorno, cotas, alturas, ángulos rectos, vértices, líneas punteadas, etiquetas, halos) en un solo `LaggedStart` inicial antes de que la voz del profesor comience a explicarlos.
  * Presentar la figura completa de golpe satura cognitivamente al estudiante, dispersa su atención y destruye el impacto pedagógico de la explicación.

* **Doctrina del Nacimiento Progresivo al Ser Nombrado (*Progressive Disclosure*):**
  * Cada parte del dibujo debe nacer (`Create`, `FadeIn`, `GrowFromPoint`) exactamente en el milisegundo en que la voz pronuncia el concepto clave:
    1. **Geometría Plana (Ej. Triángulo Equilátero y Pitágoras):**
       - Cuando la voz dice *"triángulo equilátero"*, se traza el contorno exterior de los tres lados (`Create(contorno)`).
       - Cuando a los 3 segundos dice *"trazamos su altura"*, nace la línea vertical descendiendo desde el vértice superior (`Create(altura)`).
       - Cuando dice *"formamos un ángulo recto"*, aparece el recuadro del ángulo de $90^\circ$ (`FadeIn(angulo_recto)`).
       - Cuando dice *"la hipotenusa mide $a$"*, nace la cota y el rótulo de la hipotenusa.
    2. **Geometría Fractal (Ej. Copo de Koch):**
       - Al decir *"partimos de un triángulo equilátero"*, nace el triángulo base ($n=0$).
       - Al decir *"en el tercio medio levantamos un pico"*, los tres triángulos equiláteros exteriores emergen formando la estrella de 12 puntas ($n=1$).
       - Al mencionar la recursión o el crecimiento de lados, evolucionan los 48 y 192 lados de las siguientes iteraciones ($n=2, 3$).
    3. **Álgebra y Gráficos de Funciones (Ej. Parábolas y Optimización):**
       - Al decir *"veamos la parábola de ganancia"*, se despliegan los ejes cartesianos rotulados (`Precio x`, `Ganancia G(x)`) y la curva cóncava.
       - Al decir *"el punto más alto es el vértice"*, aparece el punto del vértice con su halo pulsante y su coordenada $V(h;\,k)$.
       - Al decir *"a un precio de 10 mil"*, descienden las líneas punteadas de proyección hacia el eje horizontal.

* **Arquitectura de Implementación en el Motor:**
  * **Separación Base vs Piezas Progresivas en `dibujos.py`:**
    - `dibujo.trazo` y `dibujo.aparece` contienen exclusivamente el **armazón mínimo inicial** (ej. ejes limpios o contorno inicial básico).
    - Todos los elementos secundarios (alturas, cotas, proyecciones, halos, etiquetas dinámicas, ángulos) se registran en `dibujo.partes` y se marcan como componentes progresivos diferidos.
  * **Coreografía Dinámica en `escena.py`:**
    - En `_indicar_partes_del_dibujo`, los elementos diferidos que aún no están en pantalla se introducen con animación de nacimiento (`Create` o `FadeIn`) al detectar el *timestamp* de su palabra clave vía `self.momento(tr, clave)`.
    - Si un elemento ya fue introducido previamente, la mención posterior ejecuta un destello o resalte (`Indicate` con `col.acento`), garantizando que la voz y la vista marchen en perfecta sincronía cinematográfica.

---

## 33. 🎨 Correspondencia Cromática Estricta entre Portada y Diseño del Contenido

* **El Principio Universal: La Portada es el Espejo Cromático del Video:**
  * La portada vertical (9:16 y miniaturas del feed) no es un afiche con colores arbitrarios; es la **extensión visual directa e indivisible de la identidad del video**.
  * **Regla Inquebrantable:** Si un video tiene un molde o tema con un diseño de color específico, la portada DEBE utilizar con rigurosidad absoluta esa misma paleta cromática:
    1. **RETO (`consola_reto` / molde `reto`):** El diseño del video es **VERDE** (`#10B981`, verde esmeralda neón). La portada DEBE ser **VERDE** (`estilo: verde`), con badge verde, resplandor esmeralda y acentos en verde menta. Queda prohibido asociar portadas naranja o moradas a un reto.
    2. **ERROR / TRAMPA (`consola_error` / molde `tres_errores`):** El diseño del video es **ROJO** (`#EF4444`, rojo alerta eléctrica). La portada DEBE ser **ROJO** (`estilo: rojo`), comunicando peligro y cazabobos DEMRE.
    3. **PASO A PASO / MÉTODO (`consola_pasos` / molde `pov`):** El diseño del video es **CIAN** (`#06B6D4`, azul cian de precisión). La portada DEBE ser **CIAN** (`estilo: cian`).
    4. **MITO VS REALIDAD (`consola_mito` / molde `mito_realidad`):** El diseño del video es **MORADO / PÚRPURA** (`#A855F7`, púrpura ciber). La portada DEBE ser **MORADO** (`estilo: morado`).
    5. **DATO NOCTURNO (`consola_noche` / molde `dato_nocturno`):** El diseño del video es **NOCHE / BLACKPRINT** (fondo oscuro técnico, acento ámbar/dorado estelar `#F59E0B` y luz índigo lunar). La portada DEBE ser **NOCHE** (`estilo: noche`).
    6. **PIZARRA ACRÍLICA / EXAMEN (`pizarra_acrilica` / `consola_examen`):** El diseño del video es **TURQUESA / PETRÓLEO OFICIAL** (`#087675`). La portada DEBE ser **consola_examen**.

* **Blindaje en el Motor (`portada.py`):**
  * `inferir_paleta(guion)` deduce la paleta a partir del tema resuelto (`estilo_del_guion(guion).clave`).
  * Si un archivo YAML declara manualmente un `portada.estilo` discordante con la familia del tema (ej. `estilo: naranja` en un guion `consola_reto`), el motor rectifica automáticamente hacia el color del contenido (`verde`), garantizando 100% de coherencia visual en el feed y en la grilla.













---

## 34. 📱 Doctrina de Historias de Instagram Dinámicas, Sincronizadas y Contextualizadas por Eje Temático

* **El Principio Universal: Prohibición de Historias Monolíticas o Estáticas Idénticas:**
  * Las historias de Instagram (`historia_01_encuesta.png` e `historia_02_clases.png`) son la prolongación del embudo de conversión diario del canal y no afiches genéricos repetidos mecánicamente.
  * **Regla Inquebrantable:** Queda terminantemente prohibido generar o publicar historias idénticas entre distintos días o slots de la semana. Cada historia debe ser única, vibrante y contextualmente alineada con el video emitido en ese horario.

* **Arquitectura de las Dos Historias del Embudo:**
  1. **Historia 1 — La Encuesta Interactiva (`historia_01_encuesta.png`):**
     - **Paleta Dinámica:** Adopta estrictamente el color y estilo visual del video (Verde para Retos, Rojo para Errores/Trampas, Cian para Pasos/Métodos, Morado para Mitos, Noche/Dorado para Curiosidades Nocturnas M2).
     - **Pregunta y Opciones Específicas:** Formula el dilema matemático del video con espacio delimitado para el sticker de encuesta nativo de Instagram (Opción A vs Opción B).
     - **Diferenciación Visual:** En errores/trampas, la Opción A se perfila como advertencia y la Opción B como acierto; en retos, ambas opciones portan acento esmeralda de desafío.
     - **Guía de Interacción:** Incluye indicador superior de pregunta rápida y recordatorio inferior de deslizar o ver el Reel para ver la resolución paso a paso.
  2. **Historia 2 — Conversión y Mentoría Contextualizada (`historia_02_clases.png`):**
     - **Contextualización por Eje Temático (`_contexto_clases`):** El titular y los 4 pilares de valor se adaptan en tiempo real al contenido del video emitido:
       - *Álgebra y Funciones:* Titular enfocado en dominio/recorrido, cuadráticas, inecuaciones y modelamiento algebraico.
       - *Geometría y Medición:* Titular enfocado en semejanza, Pitágoras 3D, volúmenes de cuerpos geométricos y vectores.
       - *Números y Operatoria:* Titular enfocado en potencias, raíces, logaritmos y porcentajes sin calculadora.
       - *Nocturno / M2 Avanzada:* Titular enfocado en números complejos, sumatorias, probabilidades compuestas y fractales para postulantes a Ingeniería.
       - *Estrategia y Gestión de Tiempos:* Titular enfocado en técnica de descarte rápido, 120 segundos por pregunta y control del estrés DEMRE.
     - **Paleta Cromática Armonizada:** El contenedor principal, los badges de cupos, los iconos de verificación y el botón CTA (`RESPONDE «PAES» A ESTA HISTORIA`) reflejan la misma paleta del video.
     - **Admisión 2027 Oficial:** Mantiene la vigencia institucional permanente hacia Admisión PAES 2027.

* **Blindaje en el Motor (`historias.py`):**
  * Integración con `inferir_paleta(guion)` y `PALETAS` de `portada.py`.
  * Función `_fondo_base(paleta)` para componer fondos texturizados (tiza verde, plano noche, cómic azul, neón uva) con viñeta cromática.
  * Extracción automática del eje temático y generación de copys pedagógicos segmentados para evitar cualquier duplicación de hash en la grilla semanal.

---

## 35. 📋 Protocolo Estándar de Ficha Técnica para Control de Calidad (QC) del Usuario

* **El Principio Universal: Transparencia Total y Entrega Estructurada para Aprobación:**
  * Cada vez que se termine de producir un video (o cuando el usuario solicite «muéstrame el video»), la presentación DEBE seguir obligatoriamente la siguiente estructura de Ficha Técnica de Control de Calidad:
    1. **Nombre del Contenido:** Título oficial, materia, nivel PAES y horario de publicación.
    2. **Tipo de Diseño:** Molde narrativo (`tres_errores`, `pov`, `reto`, `dato_nocturno`), tema Manim (`consola_error`, `consola_pasos`, `consola_noche`, etc.) y paleta cromática exacta.
    3. **El Por Qué de la Elección:** Justificación pedagógica y de audiencia para ese horario (ej. 12:30 alerta de error para atención rápida en recreo/almuerzo; 17:30 método sistemático post-colegio; 21:15 asombro matemático y preparación M2 para descanso mental), estrategia de retención y gancho algorítmico.
    4. **Hoja de Control:** Muestra visual directa (hoja de contactos de 9 fotogramas clave demostrando el nacimiento paso a paso de cada elemento, portada vertical e historias del embudo).
    5. **Certificación de Reglas y Pruebas Superadas:**
       - [x] Construcción Progresiva Sincronizada (Lección 32 - Sin volcado monolítico).
       - [x] Voz Institucional Intocable (Lección 1 - Gemini TTS · Charon).
       - [x] Correspondencia Cromática Estricta (Lección 33 - Portada e historias con color idéntico al contenido).
       - [x] Historias Dinámicas Segmentadas (Lección 34 - Encuesta A/B interactiva y conversión por tema).
       - [x] Zonas Seguras y Encuadre 9:16 (Lecciones 3 y 27).
       - [x] Vigencia Académica Admisión PAES 2027 (Lección 30).
       - [x] Directorio Limpio en `Publicar/` (Lección 28).
    6. **Enlaces Directos del Producto y Subproductos:** Enlaces con esquema `file://` directos y clicables al video MP4, portada JPG, historias PNG, carrusel, copy TXT y la carpeta contenedora en el Mac.

---

## 36. 🎥 Doctrina de Foco Numérico y Encuadre Panorámico (Prohibición Universal del Zoom de Ahogo)

* **El Principio Universal: Prohibición Absoluta del Zoom de Ahogo en Móvil Vertical (9:16):**
  * Queda terminantemente prohibido ejecutar zooms de acercamiento total agresivos (escalas inferiores a 0.85 o primeros planos de 0.40) que ahoguen la pantalla o recorten el contexto visual de la pizarra.
  * En una pantalla móvil de 6 a 6.7 pulgadas, un zoom extremo agranda dos o tres símbolos al tamaño de toda la pantalla, desorienta al estudiante y destruye la relación espacial entre la fórmula y la geometría.

* **Los 4 Pilares del Enfoque Numérico sin Zoom Invasivo:**
  1. **Encuadre Panorámico Protegido por Tipo de Contenido:**
     - **Videos con Dibujo o Gráfica (Geometría, Funciones, Física, 3D):** La cámara tiene una **escala mínima blindada de 0.95** (vista amplia y equilibrada). La fórmula ocupa el tercio superior y el dibujo los dos tercios inferiores, manteniéndose ambos permanentemente a la vista.
     - **Videos de Álgebra Pura (sin figuras, solo ecuaciones):** La cámara puede acompañar suavemente el desarrollo vertical, con un **piso absoluto de escala en 0.86** (eliminando para siempre los acercamientos asfixiantes a 0.62).
  2. **El Paneo Puente (Fórmula $\leftrightarrow$ Plano):**
     - Al conectar un número de la ecuación con un punto de la gráfica (ej. (0) = -6 \implies (0, -6)$), la cámara no hace zoom hacia adelante; realiza un **paneo vertical suave de corto recorrido ($\le 10\%$)** guiando la mirada de arriba hacia abajo sin perder la vista de conjunto.
     - Líneas de proyección punteadas conectan visualmente el cálculo con su anclaje en el eje cartesiano.
  3. **Resalte Magnético de Números (Luz en vez de Zoom):**
     - Para saber con exactitud de qué número se está hablando en cada milisegundo sin necesidad de acercar la cámara:
       - El número activo recibe un recuadro de acento con **micro-pulso (+15\%) y destello (Flash)** sincronizado con la voz.
       - La mirada del alumno es capturada de inmediato por el contraste y la luz, manteniendo el plano general estable.
  4. **Sincronía Estricta de Rótulos y Prueba del Mudo:**
     - Todo número pronunciado en la locución (*«menos seis»*, *«tres»*, *«nueve de área»*) debe estar explícitamente etiquetado e iluminado en su color temático (Cian en pasos, Rojo en errores, Noche en curiosidades M2).
     - Quien mire el video sin sonido comprende exactamente qué número se calcula, de dónde proviene y a qué elemento geométrico corresponde.

---

## 37. Reglas vigentes para próximas generaciones (fracciones, duración ±20 %, zoom al hueco y voz única)

* **Fracciones completas en todo el guion (`\frac{a}{b}`, nunca `/` inclinado):**
  * Toda fracción matemática en `gancho`, `enunciado`, `pasos` y `resultado` debe escribirse con `\frac{a}{b}` dentro de `tex` (incluido `enunciado.tex` en la tarjeta de problema) para que la barra horizontal se dibuje completa.
  * El revisor (`revision.py`) advierte si alguna fórmula `tex` fuera de unidades (`\mathrm{...}` o `\text{...}`) usa `/` inclinado.
* **Ventanas de duración según red (`revision.py` e `ideas.md`):**
  * **TikTok / Shorts:** **`18–36 s`** (`18–25 s` en trucos mentales y `24–36 s` estándar).
  * **Instagram / FB Reels:** **`40–108 s`** (`40–55 s` en piezas ágiles y `72–108 s` en desarrollos profundos).
* **Zoom al hueco en gráficas (`hueco: [x, y]` en `grafico_funcion`):**
  * Cuando un ejercicio trata una discontinuidad evitable o hueco, se declara `hueco: [x, y]` en `visual` para dibujar un círculo abierto visible sobre la curva con líneas de proyección a los ejes.
  * Al pronunciarse `"hueco"` o `"discontinuidad"`, el motor ejecuta un zoom suave centrado en ese punto dentro del margen de la hoja (sin tapar el texto del gancho ni los subtítulos), evitando depender de fórmulas grandes en el gancho que oculten el gráfico.
  * Para portadas en `cuaderno_del_profe`, la auditoría post-render calibra `umbral_diff=64.0` en `revisar_bordes_imagen` para no confundir las líneas grises de cuadrícula del papel con contenido desbordado.
  * **Dónde vive el soporte:** `guion.py` declara la clave `hueco` dentro de `visual`, `dibujos.py` (en `grafico_funcion`) dibuja el círculo abierto —aro relleno con el color del papel para que la curva se lea cortada, con cerco de acento y halo— más sus dos guías punteadas a los ejes, y `escena.py` (en `_indicar_partes_del_dibujo`) lo resalta cuando la voz nombra la parte registrada como `hueco` o `discontinuidad`.
  * **Es zoom sobre el dibujo, no de cámara:** `Indicate` y `Circumscribe` con un escalado del gráfico alrededor del propio hueco, con tope `1,38` y solo cuando el dibujo deja ancho libre frente a `ANCHO_UTIL`. El gráfico no desborda la hoja y sigue cumpliéndose `camara: quieta` (Lección 3).
  * **Banda central libre:** el recorrido ocurre solo en la zona de trabajo. Arriba quedan despejados el chip y el título (la app cubre ≈15 % del cuadro) y abajo los subtítulos y la barra de la red (≈25 %). El motor lo resuelve con los topes del marco, no con la cifra: `4,15` y `−3,55` sobre un cuadro de 16 unidades en el marco `hoja` (≈24 % arriba y ≈28 % abajo) y `4,75` y `−2,2` en Consola (`componentes.py` y `plantillas/temas/consola_*.yaml`).
  * **El enunciado como ancla visual:** el texto va por encima del gráfico —`CAPA_TEXTO = 10` en `componentes.py`, mientras el cerco del hueco queda en `z_index = 2`—, así que el enunciado se sigue leyendo durante el zoom y la mirada tiene un punto de retorno.
  * **Márgenes en los cuatro lados del 9:16:** `auditoria.py` (función `revisar_bordes_imagen`, avisos de Lección 71) revisa el costado izquierdo, el derecho y las franjas superior e inferior de cada cuadro, y reporta el porcentaje de la franja ocupada. Corre al terminar el render y con `./tpi auditar`.
  * **Revisión del margen de portada en `cuaderno_del_profe`:** la portada limpia dibuja la hoja cuadriculada a sangre (`portada.py`, función `_fondo_base`) y el titular grande ocupa casi todo el ancho, así que el margen se revisa a ojo antes de entregar aunque el aviso venga como observación. Medido en el TikTok de monotonía: las cuatro franjas marcadas (11,2 % izquierdo, 10,9 % derecho, 7,7 % superior y 7,5 % inferior) contra 0 hallazgos de la IG en Consola.
* **Voz única `Charon` con matiz por molde y red (`voces.py` y `voz_gemini.py`):**
  * Todos los videos oficiales usan exclusivamente la voz **`Charon`** de Gemini TTS (`respaldo=None` en `crear_servicio`, sin degradación silenciosa a Edge TTS), sumando una indicación actoral breve según el molde y la red.

---

## 38. Monotonía con tangente por tramos, lupa de objeto y avisos sin falsos positivos

* **El signo de la pendiente no es el signo de `f(x)`:** en crecimiento y decrecimiento el dibujo correcto es `movimiento: tangente` acotado con `desde:` y `hasta:` al tramo que narra la voz, más `anotar: ["pendiente"]` para leer `m` en vivo con su color (acento subiendo, rojo bajando). `movimiento: area` pinta el signo de `f(x)`: en monotonía mostraría colores contradictorios con la voz. Con un solo `marcar:` por paso se evita la pila de rótulos sobre los ejes.
* **Lupa de objeto `enfocar: [x, y]` (`dibujos.py`, `escena.py`):** punto con halo que entra con la voz que lo nombra —también cuando el gráfico tiene `movimiento`— y se resalta con pulso y cerco sin mover la cámara, compatible con `camara: quieta`. Claves registradas: `enfocar`, `foco` y `punto clave`.
* **Avisos preventivos sin falsos positivos (`revision.py`):** Lección 73 (áreas marcadas) también vigila `movimiento: tangente` y `horizontal`, pero se calla cuando la voz habla de `pendiente`, `tangente` o `derivada` (el signo es de `m`, no de `f`). El aviso de gancho saturado aplica solo a `grafico_funcion`: una tarjeta ancha y baja convive con pregunta larga y fórmula, como se ve en la pareja 1 entregada.
* **Mecánicas por red, no defectos:** la barra de `cuenta_atras` es de TikTok (`_reto_tiktok`); en Instagram el reto no la usa y el campo se ignora. Cinco guiones TikTok quedan sin barra a propósito porque sumar 5 s los saca del techo de 36 s (monotonía: 33,2 s entregados); lo vigila `pruebas/test_cuenta_atras_perilla.py`. La mitad TikTok de monotonía recibe el mismo pulido de tramos que la IG (`desde:`/`hasta:` y `anotar: ["pendiente"]`) y conserva sus dos `marcar:` porque el resultado nombra los dos extremos.
* **Límites conocidos del motor (quedan pendientes):** el gráfico del gancho se traza al final de su bloque y puede no alcanzar a verse; el rótulo CONCLUSIÓN puede pisar un título de dos líneas. El reto de monotonía IG queda en ~45–48 s, por debajo del mínimo de 72 s de la Lección 37: decisión explícita de pulir el dibujo conservando la voz y los textos. (La tangente que no barría y el «37,4 s por el matiz actoral» ya no son límites: se arregló el barrido y la medida era otra, todo en la Lección 39.)

---

## 39. La tangente barre: el recorrido es del dibujo, no de su identidad

* **El síntoma:** en las dos mitades de monotonía el `m = …` en vivo solo mostraba los extremos del tramo y la recta quedaba plantada en el borde. La queja del video («no se entiende la animación, se ve todo junto») era esto: la voz hablaba de la pendiente mientras el dibujo no se movía.
* **Causa 1 — el ancla mentía con su `pose_final` (`escena.py:ancla_en_arranque`):** el planteo solo devolvía al cero los relojes `fisico`; un recorrido sin reloj físico (la tangente que barre, el área que se pinta) se estira a la voz del paso y también es un recorrido que acá no corrió. Con `pose_final` en 1.0, el paso 1 —que recibe el dibujo del enunciado como anterior— lo daba por terminado y entraba por la rama de reemplazo: fundido de la pose inicial a la final en ~0,5–0,9 s y nunca un barrido.
* **Causa 2 — heredar un barrido que es de otro tramo (`escena.py:hereda_el_recorrido`):** la identidad del dibujo ignora `desde`/`hasta`/`movimiento` porque describen *lo que se muestra*, no *lo que el dibujo es* (y está bien: la curva no se retraza). Pero el tramo narrado sí cambia, así que los pasos 2 y 3 heredaban el barrido del paso 1 y quedaban planos. El arreglo no toca la identidad: `Dibujo` ahora guarda `recorrido = (movimiento, desde, hasta)` y heredar exige que ese recorrido coincida.
* **Cómo se midió (no se dedujo):** dos renders de borrador y cuadros exactos (`select` + `drawtext` de la hora real; nunca `-ss` antes de `-i`, que devuelve el mismo fotograma y hace creer que hay movimiento). IG barre los tres tramos: `m = −11,52 → 0` (paso 1), `0 → 2,93 → 0` con el rótulo `(1; 2)` (paso 2), `0 → −10,67` (paso 3). TikTok barre `0 → 2,93 → 0` en su paso y queda en **35,3 s**, dentro del techo de 36 s.
* **Efecto en la duración y cómo medirla bien:** la voz se cachea **dentro de la carpeta de salida** (`<salida>/<video>/manim/voiceovers`), así que cambiar de carpeta vuelve a grabar cada bloque con Gemini: mismo texto y misma voz, tomas distintas. El mismo guion TikTok marcó 35,3 s en una carpeta y 42,4 s en otra. Comparar duraciones solo tiene sentido en la carpeta que ya tiene esas tomas (allí el quite del `marcar` del gancho dio delta **+0,00 s** en los ocho bloques). Con esa regla, IG quedó en **48,5 s** y TikTok en **35,3 s**; lo que los barridos suman de animación no está aislado —los 43,3 s que anoté antes eran otras tomas, no el mismo audio—, y el TikTok no subió del techo. La cuenta anterior de «37,4 s por el matiz actoral de `a564fe1`» era falsa: lo que alargaba era el estirado del piso de lectura, no la actuación.
* **Lo que queda igual a propósito:** un dibujo sin recorrido (`recorrido=None`: sólidos, circuitos, barras) sigue heredando como siempre, y el mismo tramo repetido no se vuelve a barrer. Lo vigilan `pruebas/test_barrido_desde_el_ancla.py` (7 casos) y `test_un_dibujo_sin_reloj_fisico_tambien_se_planta` en `pruebas/test_capas_y_zonas.py`, que estaba fijando la regla vieja y se reescribió con su motivo.
* **Límite nuevo que esto destapó:** `movimiento` en el `visual` del **reto** no hace nada. La traza muestra que `_trazar_dibujo` solo corre para el gancho (`inmediato=True`) y los pasos; el bloque del reto dibuja con un `FadeIn(dibujo.mobs)` suelto (`escena.py`, en sus dos variantes de reto), así que la parábola queda plantada en su pose inicial (medido: `m = -6` fijo de 18,5 a 23,5 s). Y aunque barriera, la franja entre la pregunta y la tarjeta MITO es tan baja que la curva se ve como una recta. Un dibujo que debe *mostrar un proceso* va en un paso, no en el reto.
* **MP4 ya entregados:** los dos archivos de `Publicar/Viernes 11-12/1300_*_Monotonia/` (09-dic) salieron con el motor sin este arreglo, así que ahí la tangente sigue sin barrer; se ven mejor solo si se vuelven a renderizar.

---

## 40. Arquitectura híbrida del motor (Fases 1–4)

* **Perfiles de duración configurables y unidades angulares:** `perfil_duracion` (`corto` 18–36 s, `medio` 37–65 s, `desarrollo` 72–108 s) permite reutilizar un mismo clip corto en las cuatro redes sin romper la retrocompatibilidad de `tiktok` e `instagram`. Los ángulos (`^\circ`, `°`, `\text{rad}`) ya no disparan falsos positivos de unidad física faltante en `revision.py`.
* **Zonas seguras unificadas y portada limpia:** `posicion_y: 0.74` quedó unificada entre `marca.yaml` y los temas activos, y `ANCHO_LEIBLE = 920` en `portada.py` asegura márgenes amplios en los cuatro bordes de `cuaderno_del_profe`.
* **Visuales modulares, arranque 0–3 s y sistemas acoplados:** `REGISTRO_DIBUJOS` y `src/tpi_videos/dibujos_custom/` desacoplan escenas nuevas de `escena.py` (`velocimetro_derivada`, `determinante_cuadricula`, `tapa_alcantarilla`), mientras `arranque` (`golpe_tachado`, `pantalla_dividida`, `accion_inmediata`) evita cuadros estáticos en el gancho.
* **Física 2D (Pymunk), 3D headless (Blender) y compositor FFmpeg:** `simulacion_fisica` precalcula trayectorias rígidas a 30 fps; `motor: blender` renderiza en 1080×1920 con overlay transparente de Manim (mostrando aviso claro si Blender no está instalado); y `compositor.py` une `broll`, `avatar` en esquina segura y audio Charon activando `requiere_etiqueta_ia: true` cuando corresponde.
