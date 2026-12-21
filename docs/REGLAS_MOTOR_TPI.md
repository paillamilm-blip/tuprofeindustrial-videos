# 📐 REGLAS MAESTRAS DE CALIDAD Y MOTOR TPI (@tuprofeindustrial)
**Última actualización:** 2 de Diciembre, 2026  
**Aplica para:** Todos los videos, carruseles, moldes y temas generados por el motor `tpi_videos`.

---

## 1. Reglas de Composición Geométrica y Layout (Pantalla)
1. **Ancho Modular Único (`c.ANCHO_UTIL = 7.6` en pizarra / `7.0` en hoja):**
   - Ninguna tarjeta (Enunciado, Problema, Datos, Pasos, Gráficos, Resultado) puede salirse del ancho modular definido para su soporte (`7.6` en pizarra; `7.0` en hoja).
   - Queda estrictamente prohibido usar `scale_to_fit_height` sobre una tarjeta completa (esto encogía el ancho a 6.1 provocando cajas desalineadas). Si el texto es largo, solo se reescala el contenido interno (`contenido.scale_to_fit_height`), manteniendo el contorno exterior fijo.
2. **Alineación Visual de Contornos:**
   - La tarjeta superior (Enunciado/Problema) y la tarjeta inferior (Soporte visual/3D) deben compartir exactamente los mismos márgenes laterales, radio de esquina (`0.28`) y grosor de borde (`2.5 px`).
3. **Cero Superposiciones en Transición de Resultado:**
   - Al entrar al bloque de resultado final, el motor debe limpiar (`FadeOut(salen)`) todas las líneas de desarrollo previas durante 0.35 s **antes** de dibujar el recuadro y la fórmula final. Jamás debe montarse un texto sobre otro.

---

## 2. Reglas del Renderizador 3D e Ilustraciones
1. **Prohibición de Estética "Windows 95":**
   - Quedan prohibidos los sólidos con caras planas en gris opaco (`#94A3B8`) y aristas blancas gruesas.
2. **Material Metálico Industrial (Apple Pro / 3Blue1Brown):**
   - Base de aleación titanio/petróleo (`#1E2D3D` a `#080F18`).
   - Cara superior (+Z) con brillo metálico satinado y reflejo cian.
   - Aristas y cantos con trazo vectorial nítido en cian neón (`#38BDF8` / `#087675`), grosor `1.8 - 2.0 px`.
3. **Proporciones Físicas Reales (Plancha vs Cubo):**
   - Si el problema habla de una plancha metálica de construcción, el cuerpo debe dibujarse con su espesor real (`altura: 0.20 m - 0.25 m`), no como un cubo 1:1:1.
4. **Continuidad de Sólidos entre Pasos (`sigue`):**
   - Entre pasos correlativos, el dibujo 3D debe mantener sus dimensiones idénticas para que la cámara no destruya y reconstruya la pieza, garantizando una transición suave y continua.

---

## 3. Reglas Pedagógicas y Didácticas
1. **La Regla de Oro: La Prueba del Mudo (Auto-Explicatividad Visual Absoluta):**
   - Más del 75% de la audiencia en TikTok, Reels y Shorts consume los videos en silencio (metro, micro, clases, cama). Además, reduce a la mitad la fatiga cognitiva del estudiante.
   - **Un dibujo JAMÁS es un adorno estético ni una ilustración pasiva de fondo.** El dibujo debe explicarse solo, sin necesidad de escuchar la voz del profesor.
   - Criterios obligatorios de auto-explicatividad:
     a) **Ejes y Variables Nombrados:** Todo plano debe rotular sus ejes con su sentido físico/matemático (ej. eje Real $Re$ y eje Imaginario $Im$ en complejos; magnitudes y unidades en física).
     b) **Origen, Transformación y Destino:** No se muestran vectores sueltos. Debe marcarse el punto de partida (ej. $+1$), el arco de transformación con su operación (ej. flecha curva $\times i \ [90^\circ]$), y el punto de llegada (ej. $+i$ y $-1$).
     c) **Cotas Multidimensionales en Magnitudes Derivadas:** Para áreas (2D) o volúmenes (3D), deben mostrarse todas las cotas que intervienen en la operación (ancho $100\text{ cm}$ y profundidad $100\text{ cm}$), nunca una cota solitaria.
     d) **Deducción Visible en la Figura:** La clave del paso debe estar rotulada en el cuerpo o plano (ej. en la cara superior: $\text{Área} = 100 \times 100 = 10.000\text{ cm}^2$; o $90^\circ + 90^\circ = 180^\circ \iff i^2 = -1$).
     e) **Validación por Hoja de Contactos (Contact Sheet):** Antes de publicar, se audita una hoja de contactos generada con `ffmpeg` sobre el MP4 final (grilla de cuadros clave: gancho, enunciado, pasos, resultado, reto y cierre) para comprobar de un solo vistazo la Prueba del Mudo, la estabilidad de las cajas, el contraste y la ausencia total de solapamientos.
2. **Cero Fórmulas Desnudas:**
   - Todo ejercicio geométrico, físico o algebraico debe contar con soporte visual interactivo.
   - El dibujo debe demostrar la idea antes o durante la fórmula, nunca después de que el estudiante se perdió en el álgebra.
3. **Ritmo de Lectura Protegido:**
   - Toda fórmula clave debe permanecer quieta en pantalla al menos `2.5 s` (`PISO_LECTURA`) para que el estudiante pueda procesarla en el celular.
4. **Estructura Didáctica:**
   - Gancho (3 s) → Problema concreto con dibujo ancla → Error común tachado (\(❌\)) → Deducción geométrica visual → Factor real → Cálculo final → Resultado en recuadro → Reto con pregunta abierta (la invitación a responder va en el pie).

---

## 4. Reglas de Plataforma y Conversión (TikTok, Reels, Shorts 2026)
1. **Cero Menciones a WhatsApp y "Link en Bio":**
   - Queda estrictamente prohibido incluir "WhatsApp", "link en bio" o "enlace en el perfil" en el audio sintético, en los subtítulos o en los textos de cierre. Esto gatilla penalización inmediata del algoritmo (Shadowban / suppressed reach).
2. **Llamado a la Acción Nativo a DM:**
   - El único llamado a la acción permitido para tutorías es:
     *"Tutorías personalizadas PAES M1 y Cálculo. Escríbeme por interno y coordinamos."*
3. **Hashtags y Metadatos:**
   - Exactamente 3 a 5 hashtags específicos del nicho (`#tuprofeindustrial #paesm1 #geometria #demre`).
   - Cero hashtags spam prohibidos (`#fyp`, `#parati`, `#viral`).

---

## 5. Matriz de Diseño Visual por Arquetipo de Producto (El Dibujo Asume el ADN del Formato)
El dibujo técnico no puede ser estilísticamente neutro ni genérico. Su composición, colorimetría, anotaciones y dinámica geométrica deben responder al arquetipo del producto que se está enseñando:

1. **Arquetipo ERROR COMÚN / MITO VS REALIDAD (`consola_error`, `mito_realidad`, `tres_errores`):**
   - **Misión visual:** Desmantelar la falsa intuición mostrando el error físicamente en la figura antes de corregirlo.
   - **Tinta y acentos:** En el paso con `error: true`, la cota, arista, vector o segmento erróneo se dibuja y destaca en **Rojo Eléctrico Alerta (`col.error` / `#EF4444`)** con una tacha visual (\(❌\)) o badge de alerta.
   - **Diferencia de escala / Pieza faltante:**
     - Si el error confunde una escala ($100\text{ cm}^2$ vs $10.000\text{ cm}^2$), el dibujo contrasta la diminuta losa de $10 \times 10\text{ cm}$ contra la plancha real completa de $100 \times 100\text{ cm}$.
     - Si el error olvida un término ($(a+b)^2 = a^2+b^2$), el dibujo resalta en rojo las dos áreas rectangulares $2ab$ que el alumno olvidó sumar.
   - **Transición al éxito:** En el paso siguiente (`error: false`), el rojo se transmuta en cian neón (`col.acento`) o verde éxito (`col.exito`), sellando la corrección visual.

2. **Arquetipo DATO NOCTURNO / BLACKPRINT (`consola_noche`, `dato_nocturno`):**
   - **Misión visual:** Revelar la belleza y el sentido oculto tras fórmulas abstractas con elegancia oscura (terminal de alta ingeniería).
   - **Tinta y acentos:** Fondo negro carbón satinado (`#080F18`), trazos luminiscentes cian neón (`#38BDF8`) e índigo (`#818CF8`).
   - **Geometría profunda:** En números complejos, el plano de Argand con ejes $\text{Re}$ e $\text{Im}$, vectores que giran con arcos continuos de $90^\circ$ ($\times i$), demostrando por qué dos giros invierten el signo hacia $-1$ ($i^2 = -1$).
   - **Auto-explicatividad:** Toda rotación y equivalencia se rotula en el propio gráfico para consumo contemplativo nocturno.

3. **Arquetipo EJERCICIO PAES M1 / M2 / DEMRE (`consola_pasos`, `pizarra_acrilica`, paso a paso):**
   - **Misión visual:** Simular el plano técnico de taller/ingeniería (Blueprint industrial).
   - **Tinta y acentos:** Fondo de hoja cuadriculada técnica o pizarra acrílica. Cotas de ingeniería completas con líneas de extensión y flechas de acotado exactas.
   - **Foco por paso:** La incógnita que se despeja en el paso se ilumina en cian brillante (`col.acento`), mientras las dimensiones conocidas permanecen en color tenue (`col.tenue`), guiando el ojo del estudiante sin perder el contexto global.

4. **Arquetipo RETO / DESAFÍO INTERACTIVO (`consola_reto`, `reto`):**
   - **Misión visual:** Dejar el problema en suspenso visual activo para forzar la interacción en comentarios.
   - **Tinta y acentos:** Contorno en verde esmeralda o cian, incógnita final remarcada con un signo de interrogación brillante gigante (\(?\)) y flecha direccional.
   - **Auto-explicatividad:** Todos los datos iniciales quedan nítidamente acotados en la figura para que el alumno no necesite pausar ni rebobinar para resolver el acertijo.

5. **Arquetipo POV INDUSTRIAL / CASO REAL (`pov`, taller, física):**
   - **Misión visual:** El alumno debe sentirse en la planta o taller frente al fenómeno físico real.
   - **Tinta y acentos:** Cuerpos con espesor y volumen real (planchas de 20 cm, tanques con fluidos graduados, vigas con apoyos y reacciones, circuitos con flujo de corriente).
   - **Auto-explicatividad:** Los esfuerzos, tensiones y vectores de fuerza se dibujan aplicados exactamente en sus puntos de contacto reales.

---

## 6. Catálogo Oficial de los 7 Productos del Motor TPI (6 Videos + 1 Carrusel)

El motor `tpi_videos` produce exactamente 7 tipos de productos estandarizados:

### Los 6 Moldes de Video Vertical (9:16 para Reels, TikTok y Shorts):
1. **`mito_realidad` (Mito vs Realidad):**
   - Estructura: Afirmación incorrecta que casi todos creen → Demostración geométrica del fallo (en rojo alerta `#EF4444`) → Forma correcta y deducción → Resultado en recuadro.
2. **`tres_errores` (3 Errores Frecuentes):**
   - Estructura: 3 pasos consecutivos con `error: true` (tachas rojas y contador `✗ 1 de 3`) → Demostración limpia de la regla real → Resultado final.
3. **`pov` (Punto de Vista / Simulación Real):**
   - Estructura: Narrativa en 2ª persona («Estás en el certamen/taller y tienes que calcular...») → Desglose paso a paso con plano de ingeniería → Resultado numérico.
4. **`reto` (Reto Interactivo):**
   - Estructura: Ejercicio técnico resuelto en vivo → Desafío abierto en bloque `reto:` con incógnita brillante (\(?\)) → Llamado a comentar la respuesta.
5. **`nadie_te_enseno` (Nadie te enseñó esto):**
   - Estructura: Paradoja o propiedad contra-intuitiva en el gancho → Verificación rigurosa en el cuerpo del problema → Conclusión indiscutible.
6. **`dato_nocturno` (Dato Nocturno / Blackprint):**
   - Estructura: Mística y curiosidad matemática profunda para las 21:15 → Revelación geométrica (ej. plano de Argand con ejes $\text{Re}$, $\text{Im}$ y arcos de rotación $\times i$) → Cierre reflexivo.

### El 7° Producto: El Carrusel Educativo (4:5 para Instagram y TikTok):
7. **`carrusel` (Carrusel de 9 Láminas HD 1080×1350):**
   - Secuencia: Portada → Segundo gancho → Enunciado DEMRE → Paso 1 → Desarrollo final → Descarte → Formulario de Bolsillo → Acertijo → CTA por DM (estructura completa y justificación en §7.4).

---

## 7. Estándar Algorítmico 2026 para Carruseles de Alto Rendimiento

Basado en la investigación empírica consolidada 2025–2026 (Socialinsider, Metricool 24M posts, Buffer 52M posts y directrices de Adam Mosseri), el motor `tpi_videos` implementa la **Arquitectura Modular de 9 Láminas (4:5 HD, 1080×1350 px)**:

### 7.1 Métricas y Señales Clave del Algoritmo
1. **Guardados (9x superior a imágenes estáticas):** El carrusel se diseña como material de referencia coleccionable que el usuario guarda para consultar antes de sus ensayos PAES.
2. **Envíos por DM (Sends per Reach):** Señal #1 para que el algoritmo recomiende la publicación a no seguidores. Cada carrusel incluye llamados explícitos a compartir con compañeros de estudio.
3. **Profundidad de Deslizamiento (Dwell Time):** Al pasar de 6 a 9 láminas con lectura ágil (10–40 palabras por pantalla), se maximiza el tiempo de permanencia en la publicación.

### 7.2 La Regla de la «Segunda Portada» (Mecánica Re-serve)
* Si un usuario pasa de largo la portada en su feed, el algoritmo le vuelve a mostrar la publicación comenzando en la **Lámina 2**.
* **Regla estricta:** La Lámina 2 jamás debe ser una introducción pasiva. Debe funcionar como un **segundo gancho autónomo** centrado en *El Cazabobos / La Trampa del DEMRE donde cae el 85%*.

### 7.3 Zona Segura para la Cuadrícula 3:4 de Perfil
* El perfil de Instagram recorta la portada (Lámina 1) a proporción vertical 3:4 (1080×1440 px), perdiendo ~34 px laterales en un lienzo 4:5.
* **Regla estricta:** Todos los titulares, badges, fórmulas y logotipos deben concentrarse en el **70% central** con márgenes laterales mínimos de 95 px.

### 7.4 Estructura Oficial de las 9 Láminas:
1. **Slide 1:** Portada viral gancho con badge de materia, fórmula destacada y cota visual central ($\le 10$ palabras en titular).
2. **Slide 2 (Segundo Gancho - Re-serve):** El Cazabobos clásico / La trampa del 85% / Por qué la fórmula larga hace perder tiempo.
3. **Slide 3:** Enunciado oficial del DEMRE con variables identificadas y meta de tiempo (< 45s).
4. **Slide 4:** Paso 1 (El primer movimiento analítico con tipografía grande y limpia).
5. **Slide 5:** Paso 2 y 3 (Desarrollo final y solución oficial verificada).
6. **Slide 6:** Estrategia de Descarte Rápido en 15s (Alternativas trampa vs correcta).
7. **Slide 7:** Formulario de Bolsillo / "Chuleta" para GUARDAR (Matriz 4 fórmulas de la unidad).
8. **Slide 8 (`slide_08_acertijo.png`):** Reto interactivo (+36% comentarios) — acertijo que se responde en comentarios.
9. **Slide 9 (`slide_09_cta_dm.png`):** Llamado a la acción por DM con palabra clave «FORMULARIO» (+202% comentarios) y «TUTORÍA», sin cifras de precios en pantalla (Lección 41: los aranceles solo viven en la respuesta privada y en la web).

---

## 8. Estándar Algorítmico 2026 para Historias (Instagram & TikTok)

Basado en la investigación empírica consolidada 2025–2026 (Meta System Card oficial para Stories actualizada a septiembre 2025, Socialinsider sobre 161.180 Historias de marcas, Metricool 2026, Rival IQ y hábitos de búsqueda de la Generación Z):

### 8.1 Rol Estratégico en el Embudo de Contenidos
* **Diferenciación Feed vs Historias:** Mientras los Reels de Instagram y los vídeos de TikTok FYP impulsan el descubrimiento ante desconocidos (50–55% de vistas provienen de no seguidores), las Historias tienen una distribución casi nula hacia cuentas no seguidas. Su función es 100% de **retención, cercanía interpersonal, prueba de conceptos y conversión privada por DM**.
* **Señales de Clasificación de la Bandeja Superior (Adam Mosseri / Meta System Card):** El orden de aparición responde a la predicción de cercanía interpersonal (probabilidad de ser amigos/contactos cercanos), historial de visualización e historial de interacción directa (DMs enviados, likes a historias, respuestas a stickers interactivos).
* **Ciclo de Conversión DM (< 24 hrs):** Cada interacción en una encuesta (+88% respuestas según Metricool) no es una estadística pasiva, sino un detonante de diálogo comercial para cerrar alumnos de tutorías personalizadas vía mensaje privado antes de 24 horas.

### 8.2 Curva de Abandono y Secuencia Óptima
* **Caída Frontal Demostrada (Socialinsider):**
  - Marco 1: 23,8% de salida.
  - Marco 2: 20,5% de salida.
  - Marco 3: 18,5% de salida.
  - Casi 1 de cada 4 usuarios abandona antes del 3er deslizamiento.
* **Estructura Secuencial de Máxima Conversión (2 a 4 marcos):**
  - **Marco 1 (Gancho Inmediato + Reto):** Conflicto directo sin saludos lentos («¿Sabrías resolver este problema?», «Más del 80% responde mal») con indicador visual («1 de 2»).
  - **Marco 2 (Conversión y CTA Privado):** Beneficios concretos para PAES/Cálculo con disparador de DM («Responde PAES a esta historia»).
* **Frecuencia y Bloques:** 1 a 2 historias por publicación (2 a 3 bloques al día: mediodía, tarde, noche) logran el mayor engagement porcentual (2,47%) frente a saturar con 5 a 10 (1,71%), y reactivan la cuenta en la delantera de la bandeja superior.

### 8.3 Zonas Seguras Críticas 2026 (1080×1920 px, 9:16)
* **Regla Estricta del 35% Inferior:** La documentación oficial vigente de Meta exige resguardar el **35% inferior (~670 px)** para evitar que la barra de respuesta de DM, el botón de compartir y el teclado nativo tapen los stickers o textos.
* **Margen Superior (14% / ~270 px):** Libre de textos y logos clave (reservado para avatar, barra de tiempo y botón de cierre).
* **Márgenes Laterales (6% / ~65 px):** Margen de seguridad lateral para no rozar los bordes de la pantalla.
* **Ventana Activa de Contenido y Stickers:** Todo el contenido clave, tarjetas, preguntas y cajas de votación deben concentrarse en la franja vertical entre **Y = 280 px y Y = 1250 px**.
* **Ergonomía del Pulgar:** El espacio para el sticker de encuesta o el botón DM debe ubicarse entre **Y = 960 px y Y = 1220 px**, zona de máximo confort para interacción táctil con una sola mano.

### 8.4 Reglas para TikTok Stories
* **Optimización SEO:** El 64% de la Generación Z usa TikTok como buscador; las historias deben llevar texto en pantalla de alto contraste y de 3 a 5 hashtags específicos.
* **Cero Marcas de Agua:** Jamás republicar con marcas de agua de otras plataformas para evitar penalizaciones de distribución algorítmica.
* **Llamado Nativo:** Dado que TikTok restringe los stickers de enlace a cuentas con más de 1.000 seguidores o verificadas, el llamado a la acción debe derivar a comentarios, DM o enlace en la biografía.

---

## 9. Fundamento Pedagógico y Cognitivo de Alta Transferencia (La Ciencia Detrás del Método TPI)

Basado en la evidencia experimental acumulada de psicología cognitiva, investigación en educación en física (PER), educación matemática y educación en ingeniería (Sweller, Bjork, Dunlosky, Rohrer $d=0.83$, Hake $N=6.542$, Rittle-Johnson, Mazur y Okano):

### 9.1 Arquitectura Cognitiva y Gestión de la Memoria de Trabajo
* **Restricción de los 4 elementos activos (Sweller):** La memoria de trabajo procesa conscientemente alrededor de 4 unidades de información a la vez. En video y carruseles técnicos, cualquier distracción visual o diseño ambiguo es «carga extrínseca» que satura la mente y bloquea el razonamiento.
* **Efecto de Atención Dividida (Larkin & Simon 1987):** Jamás separar la fórmula del diagrama geométrico. Los textos, variables, cotas y vectores deben ubicarse directamente sobre el gráfico (indexación locacional). Esto reduce el esfuerzo mental y permite inferencias perceptuales inmediatas.
* **Ejemplos Resueltos y Desvanecidos (Faded Worked Examples):**
  - Para principiantes, el aprendizaje por descubrimiento sin guía satura la memoria de trabajo con búsquedas improductivas.
  - El video TPI presenta primero el *ejemplo resuelto completo orientado al proceso* (explicando el por qué de cada paso).
  - La interacción comunitaria (reto del final o historia interactiva) aplica el *ejemplo desvanecido*: omite el paso final o pide identificar el error, obligando al estudiante a activar y consolidar el esquema mental.

### 9.2 Práctica Intercalada vs Práctica en Bloque (Rohrer, d = 0,83)
* **La trampa del estudio en bloque:** Resolver 50 ejercicios seguidos del mismo tema (ej. solo función cuadrática) genera una «ilusión de competencia» perceptual. El estudiante sabe de antemano qué algoritmo aplicar por inercia superficial.
* **El poder del intercalado en la PAES ($d = 0,83$ a los 30 días, 61% vs 37% de retención):** La prueba oficial no clasifica las preguntas por capítulo. Los contenidos de TPI entrenan la *discriminación entre categorías*: identificar qué modelo físico o matemático corresponde antes de operar mecánicamente.
* **Aplicación en Contenidos TPI:** Contrastar siempre al menos dos conceptos o curvas en la misma pieza (ej. Parábola vs Recta, raíces de Viète con parámetros trampa, escalas de área vs volumen).

### 9.3 Sentido Simbólico y Razonamiento Combinado (Blended Reasoning)
* **Superación del cálculo ciego (Kuo, Hull, Gupta, Elby 2013):** En física e ingeniería, los expertos no operan fórmulas algebraicas desconectadas del significado físico.
* **Regla TPI:** Cada término algebraico debe tener un anclaje intuitivo o geométrico:
  - Una resta representa una variación ($\Delta$) o una separación espacial.
  - Un cociente representa una razón de cambio o pendiente ($m$).
  - Las unidades deben validarse dimensionalmente en cada paso.
  - Se debe evaluar el caso límite extremo ($x \to 0$, $x \to \infty$) o estimar el orden de magnitud antes de aceptar el resultado final.

### 9.4 Mitigación de la Ansiedad Matemática (Beilock & Ramirez)
* **La paradoja del bloqueo:** La presión evaluativa afecta con mayor severidad a los alumnos de alta capacidad ejecutiva porque la rumia mental consume el ancho de banda de la memoria de trabajo.
* **Enfoque TPI:** Desmitificar el examen, transformar problemas intimidantes en atajos analíticos de 3 pasos y proveer matrices de descarte en 15 segundos para neutralizar el pánico en la prueba.

### 9.5 Consolidación y Sueño (Okano 2019, 24,4% de la varianza académica)
* **Evidencia Fisiológica:** La duración, calidad y consistencia del sueño explican casi una cuarta parte del rendimiento académico global en estudiantes de ciencias e ingeniería.
* **Misión del Dato Nocturno (21:15 hrs):** Un formato diseñado específicamente para el cierre del día, no para agotar al alumno con cálculos pesados, sino para generar asombro intelectual (geometría, números complejos, paradojas) y preparar el cerebro para la consolidación sináptica durante el descanso.

---

## 10. Directorio Oficial de Entrega de Productos: `Publicar/` (Cero Archivos en el Escritorio)

Para coordinar con el sistema automatizado de bots de publicación (`scan.cjs`, vigía y programador dominical), todos los productos generados por el motor `tpi_videos` deben entregarse estrictamente en la carpeta `Publicar/` de Tu Profe Industrial y **NUNCA en el Escritorio (`Desktop`)**.

### 10.1 Ruta Base Oficial
* **Directorio Raíz:** `/Users/documentos/Documents/tuprofeindustrial/Publicar/`
* **Directorio de Guías Generales:** `/Users/documentos/Documents/tuprofeindustrial/`

### 10.2 Estructura Obligatoria de Archivos
1. **Videos y Portadas:**
   - `Publicar/<slug-video>.mp4`
   - `Publicar/<slug-video>-portada.jpg`
2. **Descripciones para los Bots (Condición `LISTO` en `scan.cjs`):**
   - `Publicar/<slug-video>.txt` (debe tener exactamente el mismo nombre base que el video).
   - Contiene: Título gancho, copy conciso de 3 líneas (o copy extendido), reto, palabra clave para DM y exactamente 5 hashtags.
3. **Carruseles de Alto Rendimiento:**
   - `Publicar/carruseles/<slug-carrusel>/` (carpeta con las 9 láminas `.png`).
   - Mosaico de supervisión 4×2: `Publicar/carruseles/<slug-carrusel>-hoja-completa.jpg`.
4. **Historias Verticales:**
   - `Publicar/historias/<slug-historia>.png`
   - Mosaico de supervisión: `Publicar/historias/<prefijo>-historias-hoja-completa.jpg`.
5. **Formularios Imprimibles y Recursos por DM:**
   - `Publicar/formulario_maestro_ingenieria.pdf`
6. **Guías de Difusión y Programación:**
   - `Documents/tuprofeindustrial/<DIA>_PROGRAMACION.txt`
   - `Documents/tuprofeindustrial/<DIA>_DIFUSION_WHATSAPP_Y_FACEBOOK.txt`

### 10.3 Política de Escritorio Limpio
* El Escritorio (`Desktop`) del usuario debe mantenerse libre de archivos de producción, renders temporales y hojas de contacto.
* Todo script o comando de exportación debe apuntar directamente a `Publicar/`.

---

---

## 11. Estrategia Dual de Canales: TikTok (Blanco Rápido) vs Instagram (Consola Profunda)
1. **TikTok (`--tema pizarra_acrilica` o `--tema cuaderno_del_profe`):**
   - Videos cortos de **24–36 segundos** (objetivo `30 s` con tolerancia de ±20 %) orientados a curiosidad aplicada (*«¿Sabías que...?»* de matemática, física e ingeniería en la vida real) y trampas algebraicas universales.
   - Estética de **hoja cuadriculada / pizarra blanca** con un único foco visual gigante en el primer cuadro para frenar el *scroll* en menos de 0,5 segundos.
2. **Instagram (`consola_pasos`, `consola_error`, `consola_noche`, etc.):**
   - Mantener la estética oscura tecnológica **Consola Neón / Blackprint** y contenido técnico profundo (PAES M1/M2 y Plan Común Universitario) enfocado en **Guardados** y conversión por DM a **Tutorías Personalizadas** y **Programas**.
   - Reel largo de **72–108 segundos** (objetivo `90 s` con tolerancia de ±20 %; `revision.py` admite desde `40 s` en piezas ágiles y desde `18 s` en trucos mentales de TikTok). Los dos rangos los revisa `revision.py` según `red`, en coherencia con la Lección 37 de `docs/LECCIONES_APRENDIDAS.md`.

---

## 12. Reglas vigentes de fracciones, zoom al hueco, portada y voz única

1. **Fracciones completas (`\frac{a}{b}`):** toda fracción matemática en fórmulas (`gancho.tex`, `enunciado.tex`, `pasos[].tex`, `resultado.tex`) se escribe con `\frac{a}{b}`. `revision.py` advierte si aparece `/` inclinado fuera de unidades (`\mathrm` / `\text`).
2. **Huecos y lupa de objeto (`hueco: [x, y]` / `enfocar: [x, y]`):** en `grafico_funcion`, el motor dibuja un círculo abierto y ejecuta un zoom suave acotado dentro de la hoja (`camara: quieta`), sin mover la cámara global ni invadir subtítulos o cabecera.
3. **Márgenes y portada en `cuaderno_del_profe`:** la auditoría post-render usa `umbral_diff=64.0` en `portada.jpg` para distinguir las líneas grises de cuadrícula del papel frente a desbordes reales de texto o tinta.
4. **Voz oficial `Charon` sin respaldo silencioso a Edge TTS:** `crear_servicio("gemini", ...)` mantiene `respaldo=None` y añade matices actorales según molde y red (`voz_gemini.py`, `voces.py`).
5. **Subtítulos y restricciones:** máximo `4` palabras o `22` caracteres por bloque (`3` / `18` en consolas y `pizarra_acrilica`), cero menciones de aplicaciones externas o enlaces en voz/subtítulos y uso de `#ejerciciosresuelto` cuando corresponda sin menciones innecesarias de IA.

---

## 13. Esquema YAML híbrido (perfiles, arranque, física, 3D y compositor)

1. **Perfiles de duración (`perfil_duracion`):** acepta `corto` (18–36 s), `medio` (37–65 s) y `desarrollo` (72–108 s). Cuando se declara, reemplaza al rango por defecto de `tiktok` (24–36 s) o `instagram` (72–108 s).
2. **Modos de arranque (`arranque`):** `golpe_tachado`, `pantalla_dividida` y `accion_inmediata` activan la acción visual desde el segundo `0.0`.
3. **Escenas modulares y acopladas (`tipo: escena_custom`):** requiere `modulo` y `params` opcionales (ej. `velocimetro_derivada`, `determinante_cuadricula`, `tapa_alcantarilla`).
4. **Física 2D (`tipo: simulacion_fisica`):** simula cuerpos rígidos con Pymunk a 30 fps (`fisica.py`) y dibuja sus trayectorias cuadro a cuadro en Manim.
5. **Backend 3D (`motor: blender`):** usa `escena_3d` (en `assets/3d/`) y `modelo_blend` opcional para renderizar 1080×1920 a 30 fps con luces y materiales PBR, combinándolo con Manim `--transparent`.
6. **Capas híbridas (`broll` y `avatar`):** `broll` (`archivo`, `modo: gancho | fondo`, `duracion`, `sintetico`) y `avatar` (`archivo`, `posicion: esquina_sup_izq | esquina_sup_der | pantalla_dividida`, `escala`, `sintetico`) se componen en `compositor.py` sin tapar ecuaciones ni subtítulos. Cuando `broll.sintetico` o `avatar` están activos, `publicar.py` marca `requiere_etiqueta_ia: true`.
