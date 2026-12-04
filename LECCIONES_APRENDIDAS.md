
## Lección 37 — Doctrina de Cámara Viva en Datos

**Fecha:** 2026-11-28  
**Disparada por:** Video 21:15 Identidad Euler — datos sin movimiento de cámara

**Regla:**  
La función `_datos()` DEBE animar la cámara con `_acercar_al_paso()` en cada ítem de datos, igual que lo hace `_paso()`.  
La cámara acompaña cada dato cuando nace — nunca un bloque estático mientras la voz lo nombra.

**Fix aplicado:**  
`escena.py → _datos()`: Se añade llamada a `_acercar_al_paso(eq)` antes del `FadeIn` de cada fila.  
Si `_acercar_al_paso` retorna animaciones, se combinan con el `FadeIn` en un solo `play()`.

**Aplica a:** TODOS los moldes con sección `datos:` (dato_nocturno, nadie_te_enseno, etc.)

## Lección 38 — Animación Geométrica Viva dentro del Marco TPI (Código de Color, Piezas Móviles y Prueba-Error Visual)

**Fecha:** 2026-11-29  
**Disparada por:** Análisis de referencia animada de álgebra visual (`x² + 7x + 12` con piezas) y definición de identidad visual TPI.

**Regla:**  
1. **Respeto absoluto al Marco Visual TPI:** Se mantiene siempre la estructura propia de tarjetas, bordes, badges y marca (`ANCHO_UTIL = 7.6`). Queda descartado eliminar el marco para hacer videos minimalistas sin cajas.
2. **Código de Color Sincronizado (Ecuación ↔ Dibujo):** Todo término relevante de la fórmula debe compartir exactamente el mismo color que su pieza geométrica o física en el dibujo (ej. término cuadrático dorado ↔ cuadrado dorado; término lineal azul ↔ tiras azules; constante verde ↔ unidades verdes).
3. **Cinemática de Piezas Reales (Cero dibujos estáticos):** En problemas de áreas, factorización, productos notables, volúmenes o descomposición, las figuras deben deslizarse, rotar y encajar físicamente en Manim para demostrar la igualdad paso a paso.
4. **Prueba y Error Visual + Comprobación:** Si se muestra un intento fallido, las piezas sobrantes o descalzadas se resaltan en rojo; al aplicar la solución correcta, las piezas encajan exactas y la comprobación final se apoya con arcos o flechas animadas sobre la expresión.

**Aplica a:** TODOS los contenidos, moldes y materias generados por el motor (`dibujos.py`, `dibujos_3d.py`, `escena.py`).

## Lección 39 — Estándar Canónico para Paso a Paso: Cascada Vertical, Diagrama Acumulativo y Resumen Final

**Fecha:** 2026-11-29  
**Disparada por:** Análisis de referencia de resolución técnica (`Teorema Divisor de Corriente`) y optimización de retención/guardados en ejercicios de desarrollo.

**Regla Canónica (Aplica por defecto al molde Paso a Paso — `consola_pasos` y ejercicios de desarrollo en `pizarra_acrilica`):**  
1. **Cascada Vertical de Fórmulas (No borrar la línea anterior):** Dentro de la tarjeta inferior de desarrollo, las ecuaciones de un mismo cálculo se apilan hacia abajo (3 a 4 líneas máximo):
   - Línea 1: Fórmula general limpia.
   - Línea 2: Reemplazo con **datos numéricos en color de acento** (naranjo/cian).
   - Línea 3: Simplificación intermedia.
   - Línea 4: Resultado final encerrado en **recuadro verde de éxito (`col.exito`)**.
2. **Diagrama Superior Fijo que Acumula Resultados (`sigue`):** La tarjeta superior con el dibujo/esquema no desaparece entre pasos. Al calcular una rama o variable, se destaca la pieza activa (`registrar_parte` + óvalo/halo de foco) y, al obtener el valor, **se estampa directamente sobre el diagrama**.
3. **Etiqueta Compacta de Etapa:** Cada bloque lleva una pestaña discreta en el borde superior izquierdo de la tarjeta inferior (`Datos`, `Paso 1`, `Paso 2`, `Comprobación`) para orientación instantánea.
4. **Comprobación + Pantalla de Resumen Final (`resumen:`):** Todo ejercicio de desarrollo cierra con una comprobación breve de sentido físico/matemático y una tarjeta limpia de **RESUMEN (3 s)** con las 1–2 fórmulas clave listas para pantallazo (imán de **Guardados**).

**Alcance:** Canónico y completo para **Paso a Paso** (Ingeniería, Física Universitaria y PAES de desarrollo). En **cualquier otro molde** (`mito_realidad`, `tres_errores`, `reto`, `nadie_te_enseno`, `dato_nocturno`), siempre que haya un bloque explicativo o despeje de 2+ líneas también se aplica la **cascada vertical + diagrama que acumula resultados**; solo la pantalla de `RESUMEN` final es opcional en TikToks ultra-cortos (20–25 s) o cierres motivacionales.


## Lección 40 — Blindaje Multicapa (`mis_ajustes/` → `plantillas/` → `archivo/`) y Preflight Automático Grilla ↔ Motor

**Fecha:** 2026-11-30  
**Disparada por:** Omisión inicial de `mis_ajustes/temas/cuaderno_del_profe.yaml` al inspeccionar solo `plantillas/temas/`, más detección de fechas antiguas en `sync-grilla.mjs` y símbolos LaTeX en `carrusel.py`.

**Reglas inquebrantables:**
1. **Verificación por las 3 capas reales del motor:** Antes de afirmar que un tema, fondo, sticker o ajuste no existe, consultar siempre las funciones reales del motor (`cargar_tema()`, `existe_tema()`, `./tpi doctor`) que recorren en orden `mis_ajustes/` (capa prioritaria del autor, ignorada por Git) → `plantillas/` → `archivo/`.
2. **Preflight Automático Grilla ↔ Motor en `./tpi doctor` y `pruebas/test_blindaje_grilla.py`:** Todo tema referenciado en `tuprofeindustrial-web/app/grilla/grilla-data.ts` y la ausencia de términos comerciales prohibidos se auditan automáticamente contra el motor antes de producir.
3. **Puente de Grilla (`sync-grilla.mjs`) alineado a las fechas ISO de la semana activa:** Actualizar `DAY_PREFIX_TO_ISO` cada inicio de semana para impedir que la poda automática borre MP4 recién renderizados.
4. **Cero LaTeX crudo en subproductos (`carrusel.py`):** `_limpiar_tex()` traduce obligatoriamente fracciones, raíces, desigualdades y conjuntos (`≥`, `≤`, `∈`, `∪`, `−`, `√`, `≠`, `∞`) antes de renderizar láminas.


## Lección 41 — Cero Precios Públicos en Redes y Cierre Hablado 100% Orgánico (Embudo en 2 Capas)

**Fecha:** 2026-11-30  
**Disparada por:** Revisión QC de reglas comerciales en TikTok e Instagram sobre el kit del Lunes 13:00 (`carrusel.py`, `historias.py`, `PINNED_COMMENT` en `grilla-data.ts` y cierre heredado de `mis_ajustes/marca.yaml`).

**Reglas inquebrantables:**
1. **Prohibición absoluta de precios públicos en piezas de redes sociales (Capa 1):** Ningún video, audio, subtítulo, portada, lámina de carrusel, historia ni comentario fijado en TikTok o Instagram puede incluir signos de peso con cifras (`$20.000`, `$100.000`, `$600.000`) ni la etiqueta `Valor:`. Esto evita que el OCR/NLP de TikTok y Meta marque la pieza como contenido promocional orgánico (~240 vistas) y obliga al interesado a abrir conversación por DM (`«TUTORÍA»`).
2. **Precios exclusivos de Capa 2 Privada:** Los aranceles oficiales (`$20.000/h`, `$100.000 / 6h`, `$600.000 / 36h`) viven únicamente en las plantillas de respuesta privada (`QUOTES_WA` / DM) y en la web propia (`tuprofeindustrial-web`).
3. **Cierre hablado 100% orgánico (`marca.yaml` + `mis_ajustes/marca.yaml`):** El cierre por defecto de los videos activa exclusivamente gatillos de **Guardar y Compartir** (*«Guarda este video para tu examen y compártelo con quien esté dando este ramo»*), sin venta directa ni menciones a enlaces o apps externas.
4. **Auditoría automática en `./tpi doctor` y `pruebas/test_blindaje_grilla.py`:** El motor falla en preflight si reaparece un precio con `$` en `carrusel.py`, `historias.py`, `marca.yaml` o en los comentarios/copies públicos de IG y TikTok en `grilla-data.ts`.


## Lección 42 — Doctrina de Escena Fija, Micro-Movimiento Sutil en Componentes y Portada TikTok 0,5 s

**Fecha:** 2026-11-30  
**Disparada por:** Revisión directa de Matías sobre `lunes-1300-ig-dominio-real.mp4` (mareo por saltos verticales de cámara en `mito_realidad` + `suave`) y `lunes-1300-tiktok-dominio-real` (exceso de texto cortado en portada/gancho).

**Regla:**  
1. **La cámara de la escena NO salta ni marea (`camara: quieta` / reposo panorámico):** El encuadre general (`camera.frame`) permanece firme en `1.0` para que el alumno vea siempre la relación completa entre ecuación y gráfico sin cortes ni latigazos verticales.
2. **Los movimientos son exclusivos para los componentes, muy sutiles y suaves:**
   - Resalte léxico (`_indicar_partes_del_dibujo`): pulso suave sobre la pieza (`scale_factor=1.08`, curva `there_and_back`), **cero paneo de `camera.frame`**.
   - Tacha de error (`paso.error`): vibración mínima (`scale_value=1.025`, `rotation_angle=0.006 * TAU`) solo sobre el término erróneo.
   - Ancho protegido en `gancho`: tanto el titular como `gancho.tex` se auto-ajustan a `ANCHO_UTIL - 0.4` para jamás cortar letras ni símbolos en los bordes.
3. **Portada y Gancho de TikTok (`pizarra_acrilica`):** Cumplen estrictamente la Regla de los primeros 0,5 s: fondo blanco limpio sin cajas recargadas, **2 a 3 palabras de alerta en 1 línea** y **1 único foco visual gigante** (la expresión matemática íntegra sin partir líneas).


## Lección 43 — Música Propia (Flow Music), Outro de 2 s y Respaldo Automático de Gemini TTS

**Fecha:** 2026-12-01  
**Disparada por:** Producción en serie para institución (6 estilos con pistas de Google Flow Music) y agotamiento de cuota diaria en `gemini-3.8-flash-tts` / `3.1-flash-tts-preview`.

**Reglas técnicas:**
1. **Pista propia por guion (`musica:` en YAML):** `archivo` (soporta `~/...`), `inicio` opcional (por defecto detecta dónde arranca el ritmo), `volumen` opcional y `outro: 2.0` (congela el último cuadro y sube la música suave antes de desvanecerse).
2. **Estabilidad de Gemini TTS (`voz_gemini.py`):**
   - Si el modelo de respaldo (`gemini-2.5-flash-preview-tts`) rechaza `annotations` (`speech_metadata`), reintenta automáticamente sin `annotations`.
   - Si el modelo devuelve PCM crudo (24 kHz, 16-bit mono) sin cabecera `RIFF`, `_audio_de()` lo envuelve en un WAV válido antes de guardarlo en caché para evitar errores de `mutagen`.
3. **Gráficos vivos (`dibujos.py`):** En `movimiento: area`, las zonas bajo el eje X (`y < 0`) pintan tanto el relleno como el barrido en color `col.error` (rojo).


## Lección 44 — Tono «¿Sabías que…?» Adaptado a los 6 Estilos y Portada TikTok de Alto Impacto

**Fecha:** 2026-12-01  
**Disparada por:** Comparación de métricas reales en el perfil de TikTok (`@tuprofeindustrial`): las portadas antiguas de alto contraste con letra gigante (*«FACTORES ¿? x⁴ − 81»* 6.944 vistas, *«¿SABÍAS QUE 0/0…?»* 1.186 vistas) superaron ~6×–30× a las portadas nuevas con letra chica centrada (194–217 vistas).

**Reglas editoriales y visuales:**
1. **Portada TikTok de alto impacto (`_crear_portada_tiktok_limpia` en `portada.py`):** Mantiene el fondo blanco limpio sin cajas, pero con **titular rojo gigante (`tam=88`, máx. 2 líneas)**, **foco matemático enorme (`tam=124`)** y **remate rojo legible en miniatura (`tam=62`, máx. 2 líneas)** para llenar la zona visible 3×3 del perfil.
2. **Conexión IG ↔ TikTok en el mismo tema diario:** El TikTok (~30 s) abre con curiosidad / dato rápido conectado al mismo concepto que el Reel largo de IG (`45–55 s`) desarrolla paso a paso.
3. **Tono «¿Sabías que…?» adaptado a cada uno de los 6 estilos oficiales:**
   - `pizarra_acrilica` (TikTok): *«¿Sabías que…?»* + fórmula gigante (curiosidad rápida en ~30 s).
   - `consola_pasos`: *«¿Sabías que en 3 pasos resuelves…?»* (método ordenado).
   - `consola_error`: *«¿Sabías que el 90% se equivoca en…?»* (error clásico vs. solución).
   - `consola_mito`: *«¿Mito o verdad? Si no entiendes esto…»* (desmontar creencia).
   - `consola_reto`: *«¿Sabías resolver esto antes que termine?»* (reto directo).
   - `consola_noche`: *«¿Sabías que…?»* (dato nocturno / aplicación real en Ingeniería).


## Lección 45 — Limpieza Automática de `qcDefaultPending` tras Aprobación en Grilla

**Fecha:** 2026-12-02  
**Disparada por:** Videos ya aprobados en `.qc-local-state.json` que volvían a aparecer en **Control de Calidad** al abrir `vercel.app/grilla` desde otro dispositivo porque `grilla-data.ts` aún conservaba `qcDefaultPending: true`.

**Regla:**
1. Solo los videos **recién renderizados** llevan `qcDefaultPending: true` en `grilla-data.ts`. Los comodines y turnos aprobados arrancan siempre fuera de QC (`false`).
2. Antes de pushear `tuprofeindustrial-web` a `main`, ejecutar `npm run sync-qc` (integrado además en `npm test` con `--check`): lee `.qc-local-state.json` y elimina `qcDefaultPending: true` de todo video ya aprobado.


## Lección 46 — Componentes que nacen con contenido y legibilidad medida en el celular

**Fecha:** 2026-12-03  
**Disparada por:** «Pareja 1 · camino A». Al abrir un reel de `consola_pasos`, el panel persistente aparecía en el gancho mostrando solo «paso 1 de 3»: media banda de 1,6 pagada por una tarjeta vacía. Además el paso anterior era ruido ilegible en el teléfono.

**Reglas de motor:**
1. **Un componente que depende de datos acumulados nace cuando tiene algo que mostrar, no cuando arranca la escena.** `_cerrar_paso_gramatica` crea y fija el panel recién con la primera fórmula cerrada (`panel_persistente` devuelve `None` si `cerrados` está vacío).
2. **El recuerdo del paso anterior tiene piso de legibilidad:** `ESCALA_HISTORIAL = 0.68` y `OPACIDAD_HISTORIAL = 0.42`, centralizados en `linea_de_historial()` (`componentes.py`). Con 0,22 el historial se leía en el monitor y desaparecía en el celular. El parámetro `ya_reducida` evita achicar dos veces la misma línea.
3. **La banda manda sobre el contenido:** en 1,6 entran **2** mini-fórmulas legibles a 26 pt (contador 20 pt, `margen=0.15`), no 3. El tope de exhibición (`cerrados[-3:]`) no puede superar lo que la banda admite: o se baja el tope o se sube `layout.banda_panel` — nunca dejar que la tarjeta se comprima entera.
4. **Medir a resolución de entrega, no a ojo:** alturas verificadas renderizando a 1080×1920 → mini 18,6 → **21,9 px** (28,2 px con descendentes), contador 24,8 → **30,9 px**. Sin esta medición, un cambio de tipografía es una opinión.
5. **Cualquier imagen fija que se muestre como «así queda» tiene que pasar por `entorno.exigir_fuentes()`.** Solo `render.py` la llama; un script de fotogramas que la omita recibe el fallback del sistema en silencio (`WARNING Font Montserrat not in …`) y la comparación sale con otra letra. Matías lo detectó a simple vista el 2026-12-03. Si además se parcha `Scene.play` para tomar cuadros, sustituir el `file_writer` del renderer por un stub: si no, manim deja fragmentos `partial_movie_files/*.mp4` en el directorio de salida.


## Lección 47 — El escritor de YAML no puede conocer sus propios defaults

**Fecha:** 2026-12-03  
**Disparada por:** `pruebas/test_ganchos.py` llevaba rojo con `'quieta' != 'suave'`. No era una expectativa desactualizada: `guion.py` omitía la línea `camara:` al escribir cuando el valor era `"suave"` — un literal copiado a mano cuando todavía era el default del modelo. Al guardar desde el panel, la cámara elegida desaparecía del YAML.

**Reglas de motor:**
1. **Nunca comparar contra un default duplicado a mano.** Se le pregunta al modelo: `if camara not in (None, Guion.model_fields["camara"].default)`. Todo `if valor == "literal"` que signifique «es el default» es pérdida de datos esperando que alguien cambie el default.
2. **La acumulación de estado va atada al tema, no a la existencia del componente.** Al hacer `panel_persistente` devolviera `None`, `cerrados_gram` dejó de crecer porque el `append` vivía dentro de `if self.panel_gram is not None`. El gate correcto es `self.tema.gramatica.panel`.
3. **Un test rojo preexistente se investiga, no se «actualiza».** Ajustar la expectativa para devolver la suite a verde es justamente cómo un bug de guardado sobrevivió a 1400 pruebas.


## Lección 48 — Auditar el motor: sinónimos, herencias y códigos de salida

**Fecha:** 2026-12-03  
**Disparada por:** Auditoría de la propuesta externa de 6 parejas IG/TikTok. Se declaró ausente un contador de errores que sí existe (`_chip_de_errores` dibuja «✗ 1 de 3», `tachado()` pinta la cruz roja) y se confirmó como novedad seis tintas de TikTok que son exactamente `ACENTO_CLARO`, la herencia de la Lección 42.

**Reglas de auditoría:**
1. **Buscar por sinónimos antes de sentar que una mecánica no existe y hay que construirla.** Para el chip de errores se buscó `error` y no `tachado`, `chip` ni `✗`. Un inventario falso infla el trabajo y empuja a reescribir algo que ya funciona.
2. **Toda ausencia declarada se cita con los términos de búsqueda usados**, para que otra persona (u otra IA) pueda refutarla en un minuto.
3. **Verificar de dónde viene un color antes de atribuirlo a una idea nueva:** `FAMILIA_DE_ESTILO` + `ACENTO_CLARO` ya heredaban el acento IG → TikTok; la propuesta describía esa herencia como mecánica pendiente.
4. **Un comando en segundo plano devuelve el estado de la última etapa.** `python -m unittest … | tail` reportó `exit 0` siendo el estado de `tail`; el número real (`Ran 1442 tests in 256.312s — OK`) estaba en el archivo de salida. Leer el archivo antes de reportar verde.


## Lección 49 — Los números de layout se deciden con contenido real, no con `x = 1`

**Fecha:** 2026-12-03  
**Disparada por:** Yo había reportado que en la banda de 1,6 «entran 2 mini-fórmulas legibles». Era verdad solo con los strings de las pruebas (`x = 1`, `y = 2`). Con las fórmulas reales del reel de paridad — `(-x)^4 - 4(-x)^2 = x^4 - 4x^2 = f(x)` — `panel_persistente` desecha la más antigua y muestra **1**. Visto el mockup comparativo, Matías aprobó subir la banda a **1,9** en los tres estilos con panel.

**Reglas de motor:**
1. **Un umbral de layout se verifica con el payload más largo que va a recibir**, no con el más cómodo de escribir. `BandaPanelTest` fija las dos fórmulas reales de paridad como material de prueba para que nadie vuelva a decidir la banda con `x = 1`.
2. **La banda tenía dos orígenes duplicados a mano y ahora tiene uno solo.** Los YAML oficiales (`consola_pasos` / `consola_error` / `consola_reto` → `banda_panel: 1.9`) declaran la suya; quien no declara nada caía en cinco literales `1.6` repartidos por el motor (`didactica.py`, `render.py`, tres en `escena.py`). Todos leen `temas.BANDA_PANEL_POR_DEFECTO = 1.9`: un tema propio con `gramatica.panel: true` se comporta igual que los tres oficiales. (Queda pendiente, no es de este cambio: `round(posicion_y, 4)` en `componer_tema` puede redondear hacia abajo y recortar los 0,3 u de aire entre el resumen y el subtítulo.)
3. **Subir la banda se lleva el subtítulo arriba con ella** (`subtitulos_de`: `posicion_y − banda/16`), así que la separación tarjeta↔subtítulo no cambia y la banda extra se paga solo contra el dibujo. El campo está validado hasta 2,0 (`temas.py:380`): 1,9 es el último escalón útil antes del techo.
4. **Las pruebas que miden texto tienen que registrar las letras del motor** (`entorno.registrar_fuentes()` en `setUp`, como `test_geometria_didactica.py:76`). Los píes de legibilidad de la Lección 46 pasaban midiendo la fuente de reemplazo de Pango: el mismo error del punto 46.5, pero esta vez metido dentro de la suite y invisible porque el número seguía saliendo verde.
5. **Una tolerancia de `places=3` no sobrevive a una cuantización de 4 decimales.** `test_panel_nuevo_sube_el_subtitulo_solo_lo_justo` se puso rojo por 0,0008 u al pasar a 1,9: `componer_tema` guarda `posicion_y` en 4 decimales y 16 × 5e-5 = 0,0008 es justamente el paso de esa cuantización (el caso 1,6 había caído en un empate a favor). La expectativa no estaba mal: estaba escrita más ajustada de lo que el propio motor puede prometer. Se expresó el paso real (`delta=16 * 5e-5`), no se agrandó el número a ojo.
6. **`error: true` es semántica, no decoración.** El motor exige ahí «la fórmula equivocada» (`guion.py:1159`), la tacha entera en rojo (`escena.py:2195`), le pega el chip «✗ n de total» y la saca del panel y del conteo de fórmulas (`didactica.py:53`). El paso 3 del reel de paridad llevaba el flag sobre una derivación **correcta** (`h(x) = x² + x ⟹ h(−x) = x² − x`) que además era la que no entraba al panel: se quitó el flag. Un paso de «ojo / cuidado» que no muestra algo mal hecho no es un paso de error.


## Lección 50 — La caché de letras de manim reusa sin validar: rótulos invisibles con todo en verde

**Fecha:** 2026-12-03  
**Disparada por:** El tipo nuevo `optimizacion_en_vivo` (mitad TikTok de la pareja 1) salía con los rótulos dinámicos en blanco: «INTENTO 1 DE 24», «le falta 31,1 m», «BLANCO 55 m» y «¡EN EL BLANCO!» no se veían, y las pruebas pasaban. La causa no era el dibujo: `Text._text2svg` guarda el SVG en `media/texts` con un hash de texto+color y, **si el archivo existe, lo reusa sin abrirlo**. Había 14 SVG sin un solo `<path` (13 de 171 bytes y uno de 0). Cualquier rótulo con ese texto y ese color quedaba invisible para siempre, en cualquier video.

**Reglas de motor:**
1. **Un artefacto cacheado que el motor no valida es un fallo silencioso.** El arreglo es genérico, no por guion: `entorno.descartar_letras_vacias()` (`entorno.py:146`) barre los SVG sin `<path` y los mueve a `~/.Trash/tpi-letras-cache-<fecha>` (nunca `rm`), y se llama al registrar las fuentes (`entorno.py:142`). `componentes.texto` (`componentes.py:367`) rehace el rótulo una vez borrando su entrada exacta (`svg_de_letra`, `entorno.py:187`) y, si sigue vacío, levanta `ErrorMotor` con el texto, la fuente y el tamaño: el fallo se ve o se nombra, nunca se calla. `parrafo` (`componentes.py:424`) hace lo mismo por línea (`_lineas_invisibles`, `:402`). Cinco pruebas en `pruebas/test_letras_cacheadas.py` envenenan la entrada exacta y exigen que el rótulo vuelva con el mismo ancho.
2. **Las líneas de un `Paragraph` son `VGroup`, no `Text`:** no tienen `original_text` ni `_text2hash`. Para envenenar o reparar un párrafo hay que ir a `p.lines_text`, que es el `Text` único que manim construye con todas las líneas juntas.
3. **`registrar_fuentes()` está memoizada** (`@functools.cache`): volver a registrar en el mismo proceso devuelve `False` aunque las fuentes estén bien. Una prueba no puede afirmar ese booleano después de `cache_clear()`; afirma el efecto (el archivo vacío ya no está).
4. **El encaje se calcula con los rótulos llenos, no vacíos.** Medido con el tema instalado, el conjunto se salía de la franja (7,66 u en `pizarra_acrilica`, 8,14 en `cuaderno_del_profe` contra 7,6) porque `_encaje` corría antes de escribir los números, y el hilo de lectura caía a 0,153 u bajo el piso 0,17. Ahora los rótulos se llenan antes y se anclan a los bordes (`BORDE`), porque «INTENTO 1 DE 24» y «INTENTO 24 DE 24» no miden lo mismo. La barra de % de error salió del dibujo: era redundante con el corchete rojo y era lo que robaba el ancho.
5. **La escala la fija el blanco, y el blanco no achica los rótulos** (`dibujos.py:1569-1574`): `alcance_max = max(blanco, mayor alcance)` mantiene la cámara quieta entre los 24 encuadres (Lección 42). Pero escalar todo por el blanco dejaba los rótulos en 0,06 u con `blanco: 5` (4× bajo el piso): el texto va a tamaño fijo y solo la geometría escala. Hay prueba para las dos cosas.
6. **Lo que se puede señalar se registra.** El blanco quedó como `rotulo_blanco` y su número «55» en el registro de números (`dibujos.py:1755-1756`); el corchete se registra aunque esté colapsado, y colapsado va con `set_stroke(opacity=0.0)` — con opacidad baja dejaba un punto rojo flotando sobre el tiro ganador. El guard de `escribe()` (`:1619`) compara texto+color+**posición** (redondeada a 4): sin la posición, dos rótulos iguales en distinto lugar se pisaban.
7. **Un `tipo` nuevo tiene siete puertas, no cuatro.** Además de `guion.py`, `visuales.py`, `dibujos.py` y `revision.py`: `redactor.py` (lista, prompt, mapa tipo→clave y rama `_visual`), `plantillas/ia/sistema.md` (la línea literal `dibujo = "<clave>"` la exige una prueba) y `docs/GUIA_GUIONES.md`. La prueba del manual de la IA es la que descubre la quinta puerta: no prometer el número sin correr la suite.
8. **El escritor de YAML se tragaba los campos nuevos.** `_visual_yaml` caía en el `else` de circuito para `optimizacion_en_vivo` y perdía `velocidad`, `blanco` y `primer_angulo`: el guion guardado no volvía a leerse igual. Ahora hay rama propia (`guion.py:1937`) y prueba de ida y vuelta (`yaml.safe_load` de lo escrito).
9. **Los mensajes nombran el campo del guion, no el interno.** `buscar_angulo` habla de «desde»/«hasta»; el validador (`guion.py:619-632`) topa `primer_angulo` en 45° —el ángulo del alcance máximo— y dice «el ángulo por donde empieza va entre 0 y 45 grados… y dice 95». Dejar pasar 89° terminaba en un error con palabras que quien escribe el guion nunca vio.
10. **El QC no puede amenazar con un corte que no ocurre.** Con `fisico=False` la búsqueda se reparte entera en la voz del paso (24 intentos × 0,5 s = 12 s): si la voz es más corta, los intentos pasan más rápido, no se cortan. `revision.py:183` ahora dice eso para este tipo y mantiene el aviso de corte para los demás.
11. **Mis errores de medición en este cambio, para no repetirlos:** el PNG salió negro por usar `config.background` en vez de `config.background_color`; la fila de arriba salió cortada por no recentrar cada pose (`move_to(ORIGIN)` con dibujo nuevo por pose); los primeros «verdes» de encaje se midieron sin el tema instalado (`ColoresTema()` solo da verdes falsos); `get_stroke(opacity=…)` no existe en esta versión de manim (es `.stroke_opacity`); y un `exit 0` de una tubería con `tail` no es el estado de la suite (Lección 48.4): el número real se lee del archivo de salida.
12. **Los números del guion salen del motor, no se escriben a mano.** `guiones/pareja1_tiktok_angulo.yaml` usa los mismos `24 m/s` / blanco `55 m` / desde `12°` que la búsqueda: 24 intentos, gana **35°** con **55,2 m** (0,4% de sobra). QC limpio, ~67 s. El gancho muestra 45° a propósito (58,8 m, el techo) para que la búsqueda tenga sentido; los pasos repiten el mismo tiro ganador para que el QC no avise «el dibujo cambia de datos».

**Estado:** suite completa **1500 pruebas OK en 321,8 s**. Dibujo verificado mirando las 4 poses (`~/Documents/tuprofeindustrial/Mockups/2026-12-03_optimizacion_en_vivo_motor_4poses.png`, sin dejar mp4). Los nueve hallazgos del revisor se verificaron uno por uno antes de tocar nada. **Sin commitear, sin pushear y sin renderizar**: el render de este guion espera el OK de Matías.


## Lección 51 — El escritor de YAML borraba en silencio lo que no sabía escribir

**Fecha:** 2026-12-03  
**Disparada por:** Al comprobar la ida y vuelta del guion entregado de la pareja 1, el título de dos líneas volvió en una sola. Tirando de ese hilo: `a_yaml` **no escribía `musica`, `rotulo`, `portada` ni `historias`**, y los dos caminos que reescriben un guion existente —elegir gancho (`ganchos.py:189`) y pedir un dibujo nuevo (`redactor.py:1933`, cuyo comentario promete «así nada de lo otro se pierde»)— pasaban el guion completo por ese escritor. Elegir un gancho en el panel **borraba la portada, la música y las historias del archivo**. El `cargar_guion(ruta)` posterior solo comprueba que el YAML se lee, no que sea el mismo guion.

**Reglas de motor:**
1. **Un escritor que enumera campos a mano pierde los campos que no conoce.** La lista de lo que falta se saca comparando `Guion.model_fields` con el cuerpo de `a_yaml` (faltaban cuatro); esa comparación quedó como prueba permanente (`test_el_escritor_conoce_todos_los_campos_del_guion`) para que el próximo campo nuevo no se borre solo.
2. **YAML pliega un salto de línea crudo dentro de comillas dobles y lo vuelve espacio.** `_dobles` ahora escapa `\n`, `\r` y `\t`: un título o un titular de portada de dos líneas es diseño y tiene que volver con su salto. El parche ad-hoc que ya existía en `metadatos.descripcion` (`replace(chr(10), …)`) era este mismo bug reconocido a medias —y además dejaba el salto como texto literal `\n`—: se eliminó al generalizar el arreglo.
3. **«Se lee» no es «es igual».** La prueba de ida y vuelta compara modelos completos (`assertEqual(g, leido)`), no solo que el archivo cargue; y hay una prueba del camino real del panel (`elegir_gancho` sobre un archivo temporal) que exige que portada y música sigan ahí después de elegir variante.
4. **Mi error de verificación:** primero comparé solo el visual de la búsqueda en la ida y vuelta (los cuatro campos del tipo nuevo) y lo di por bueno. Esa comprobación era un proxy: pasaba mientras el título, la portada y la música se perdían al lado. **La ida y vuelta se hace con el objeto completo, no con el pedazo que me interesa.**

**Estado:** `pruebas/test_contenido_guion.py` 28 pruebas OK (cuatro nuevas); los seis módulos sensibles al YAML, 135 OK. El guion entregado de la pareja 1 ahora vuelve idéntico de la ida y vuelta. Sin commitear ni pushear.


## Lección 52 — Las puertas de un tipo nuevo se auditan por diferencia, no de memoria

**Fecha:** 2026-12-03  
**Disparada por:** Ya había reportado «optimización en vivo dada de alta en las 7 puertas». Al auditarlo de verdad —listar los archivos que nombran un tipo hermano (`proyectil`) y restarle los que nombran el tipo nuevo— apareció una octava puerta que ninguna prueba vigilaba: `src/tpi_videos/plantillas/ia/ideas.md`, el prompt con que la IA propone temas. Su lista de dibujos que se mueven no mencionaba la búsqueda en vivo, así que la IA **nunca la iba a proponer** aunque el motor supiera dibujarla.

**Reglas de motor:**
1. **La completitud se mide contra el código, no contra una lista recordada.** `grep -rl <tipo_hermano>` menos `grep -rl <tipo_nuevo>` da las puertas faltantes; después se lee cada una para decidir si es registro o prosa. Las que sobraban eran comentarios y textos de ayuda (`cli.py:1526`, `escena.py`), no registros: la diferencia sola no es el veredicto.
2. **Un prompt de IA es una puerta del motor.** `sistema.md` ya tenía prueba (`test_cada_dibujo_del_catalogo_esta_en_el_manual_de_la_ia`); `ideas.md` no tenía ninguna, y por eso se quedó atrás. Ahora `test_el_prompt_de_ideas_ofrece_la_busqueda` exige que nombre la mecánica.
3. **Lo que se promete en un prompt tiene que ser lo que el dibujo hace.** Mi primera redacción decía que la optimización en vivo sirve para «cualquier ¿qué valor hace que esto dé justo?»; el dibujo sólo busca el ángulo de un tiro con velocidad fija. Se corrigió a velocidad, distancia del blanco y primer ángulo: una promesa de más hace que la IA pida algo que el motor no sabe hacer.
4. **Una sola suite de Manim a la vez.** Corrí los módulos puntuales mientras la suite completa seguía en segundo plano y apareció `FileNotFoundError: media/texts/…svg`: los dos procesos comparten la caché de letras y uno barre lo que el otro está leyendo. Los mismos 64 pruebas, solas, dan OK. **El fallo era de concurrencia, no del código**: antes de arreglar nada, repetir en aislamiento.
5. **Mi error de reporte:** dije «las 7 puertas» como si fuera un inventario cerrado. Era la lista que yo había usado al construir el tipo, no la lista de lo que el motor exige. Un «todas las puertas» sin una diferencia de conjuntos detrás es una afirmación sin evidencia.

**Estado:** suite completa **1509 pruebas OK en 318,750 s** (`/tmp/suite_pareja1_puerta8.log`, corrida sola, con la prueba de `ideas.md` y el arreglo del escritor). Los módulos puntuales, 64 OK en aislamiento. QC del guion entregado: «✅ Sin observaciones», ~67 s. Sin commitear, sin pushear y sin renderizar (0 MP4 nuevos después de las 14:00).

## Lección 53 — Cambiar los hijos de un rótulo en plena animación deja letras fantasma si no se apagan los viejos

**Fecha:** 2026-12-03  
**Disparada por:** El video de TikTok de la pareja 1 salió con los rótulos de la búsqueda en vivo duplicados («INTENTO 13 DE 24» encima de «INTENTO 12 DE 24», dos «le falta …» a la vez). Las poses sueltas del dibujo estaban limpias y las 1509 pruebas en verde: el defecto sólo existía **dentro de la animación**. La hoja de contactos del MP4 real lo mostró; una escena mínima de Manim lo reprodujo.

**Reglas de motor:**
1. **Manim congela la lista de lo que pinta al empezar cada animación.** `begin_animations` aplana la familia de mobjects una sola vez; durante los fotogramas siguientes, un VGroup dibuja sus hijos *actuales* pero los hijos *viejos* capturados al inicio se siguen dibujando encima. Reemplazar `submobjects` no basta: hay que `set_opacity(0.0)` a cada hijo viejo antes de reemplazar.
2. **El patrón probado se copia completo.** El motor ya tenía ese apagado, con su comentario, en dos sitios (`dibujos.py`, gráfico vivo y calor de placa). El sitio nuevo de la optimización en vivo nació sin él. Antes de escribir un reemplazo de rótulos, buscar los hermanos (`grep -n "submobjects = list(_parche"`) y copiar el ciclo de apagado, no sólo la línea de reemplazo.
3. **`become()` no es la alternativa:** con otro número de letras rellena con copias y deja fantasmas propios. Hijos nuevos + viejos apagados es el único camino probado.
4. **Una pose limpia no prueba una animación limpia.** Mis pruebas muestreaban `vivo(t)` por separado y cada foto salía bien; el fantasma aparece sólo cuando Manim pinta la transición. La prueba que lo caza compara los hijos viejos contra los nuevos tras un cambio de pose (`test_los_rotulos_viejos_quedan_apagados_al_cambiar_el_intento`): exige opacidad 0 en los viejos y exactamente un rótulo prendido por papel.
5. **Mi error:** entregué el render como listo después de mirar subtítulos y duración, sin mirar los fotogramas del paso en vivo. El video se juzga viéndolo — la hoja de contactos del MP4, no el exit 0 ni las poses del mock.

**Estado:** prueba nueva en RED vigilado (`contador`, `error` y `lectura` quedaban prendidos), arreglo = el ciclo de apagado de los sitios hermanos. Suite completa **1510 pruebas OK en 295,512 s** (`/tmp/suite_fantasma_fix.log`, corrida sola). Re-render del guion de la pareja 1: 54,3 s, y la hoja de contactos más cuatro fotogramas a resolución completa dentro de la búsqueda (19,0 / 22,5 / 26,0 / 29,0 s) muestran un solo rótulo por papel: fantasma eliminado.

## Lección 54 — Un hashtag pegado con caracteres raros se separa por `#`, y el juego de letras se copia del validador del guion

**Fecha:** 2026-12-03  
**Disparada por:** El kit de la pareja 1 salió con `#tuprofeindustrial刻#fisica刻#tiroparabolico刻…`: la IA devolvió cuatro etiquetas pegadas con un carácter CJK dentro de **un solo elemento** de la lista. `_limpiar` en `publicar.py` sólo quitaba espacios, así que el pegote pasaba entero al markdown y a los tres copies.

**Reglas de motor:**
1. **Cada elemento de la lista de hashtags se parte por `#` antes de limpiarse.** Un elemento puede traer varias etiquetas; tratarlo como una sola deja pegotes que ninguna plataforma reconoce.
2. **`isalnum()` no es «letras y números» de hashtag:** los ideogramas CJK son letras Unicode y pasan el filtro. Mi primer arreglo usó `isalnum()` y el RED siguió rojo con `刻` intacto. El juego de caracteres correcto ya existía en el validador del guion (`guion.py`, `sin_tildes` + `a-z0-9_ñ`): se copia esa regla, no se inventa otra.
3. **El kit se puede regenerar sin IA:** `publicacion.json` guarda los textos; `_limpiar` + `_markdown` con el guion cargado reproducen el documento. El diff del kit regenerado tocó sólo las tres líneas de hashtags: eso es la prueba de que el arreglo no cambió nada más.
4. **Mi error de reporte:** mostré el copy del kit como entregable sin revisar los hashtags carácter por carácter; el pegote era visible a simple vista en la primera línea que leí.

**Estado:** dos pruebas nuevas en RED vigilado (el pegote con `刻` y los signos). Suite completa **1512 pruebas OK en 271,278 s** (`/tmp/suite_separador.log`, corrida sola). Kit de la pareja 1 regenerado sin IA: el diff tocó sólo las tres líneas de hashtags; `copy.txt` en `Publicar/JUEVES/2100_angulo/` ya estaba limpio.

## Lección 55 — La plantilla también puede inventar estadísticas, y el kit tiene dos salidas

**Fecha:** 2026-12-03

**Disparada por:** La recomendación «El 60% se equivoca» estaba escrita sin fuente tanto en el generador del kit (`publicar.py`) como en la guía del panel (`panel/paginas/videos.py`). No provenía del ejercicio ni de una respuesta de la IA.

**Reglas de motor:**
1. **Una plantilla no debe atribuir porcentajes de error sin datos.** Ambos textos ahora proponen «Mira la explicación en el reel.», sin inventar estadísticas ni afirmar cuándo se publicó.
2. **Se prueba lo que recibe quien publica.** Dos pruebas fallaron con el «60%»: una lee el documento generado y otra los rótulos reales de NiceGUI. No se filtran globalmente los números del ejercicio.
3. **Documento y panel deben coincidir.** El panel abre `publicacion.json`, no `publicacion.md`. Se corrigieron los hashtags guardados en el JSON de esta entrega y se verificó que el documento coincide exactamente con `_markdown(_limpiar(textos), guion)`.
4. **Mi error anterior:** había dado por regenerado el kit al modificar sólo el Markdown. Los hashtags seguían pegados en el JSON y, por tanto, en los botones para copiar del panel. Abrir el diálogo real expuso el arreglo incompleto.

**Estado:** las dos pruebas nuevas fallaron antes del arreglo; 93 pruebas del kit y del panel pasan. Suite completa **1514 pruebas OK en 259,641 s** (`/tmp/suite_historia_sin_estadistica.log`, corrida sola). Diálogo real abierto en el navegador: frase nueva presente, estadística inventada ausente y hashtags guardados ya separados. Documento verificado por igualdad con el generador desde el JSON. Sin renderizar el video, llamar a la IA ni modificar los archivos de `Publicar/`.

## Lección 56 — Una simulación de fallo necesita declarar el modelo y conservar el daño al descargar

**Fecha:** 2026-12-03

**Disparada por:** La pareja 2 necesitaba contrastar tres errores de Hooke con una sobrecarga visible del resorte existente, sin mover la cámara ni inventar una rotura.

**Reglas de motor:**
1. **El límite no permite seguir extrapolando Hooke.** El modelo elastoplástico ideal con 200 N/m, límite de 10 cm y extensión máxima de 15 cm alcanza 20 N, no 30 N; al descargar quedan 5 cm sin fuerza. El caso verde es otro resorte inicialmente sano que llega a 5 cm y recupera su forma, no una reparación del dañado.
2. **Un campo atraviesa todas sus puertas.** `limite_elastico` y `duracion` llegan por IA, modelo, catálogo del editor, YAML, dibujo y QC; guardar y reabrir no puede borrar ninguno. La duración explícita también debe respetarse sin límite: mi primera implementación conservaba los 1,4 s fijos y la prueba de 3 s detectó el error.
3. **Las unidades del modelo no se adivinan.** Las pruebas rechazaron N/cm, una constante sin unidad y cm/s; antes de corregir el parser se aceptaban. El modo con límite exige N/m y longitudes reconocidas, además de duración finita entre 0 y 20 segundos, sin incluir cero.
4. **Los rótulos vivos se miden con el tema y las fuentes instaladas.** Registrar fuentes después del primer `Text` no arregla sus medidas. Hay que apagar los hijos anteriores antes de sustituir las lecturas y conservar el desplazamiento del dibujo; pared y límite permanecen inmóviles durante el temblor local.
5. **«Sin render» también incluye los tests.** Mi primera suite produjo clips temporales mediante pruebas antiguas aunque declaraban `write_to_movie=False`; fue un error ejecutarlas sin comprobar esa ruta. La verificación posterior intercepta la apertura del codificador y omite explícitamente esos casos. También lancé `discover('pruebas')` sin `top_level_dir='.'`: un import relativo quedó sin cargar; no era un fallo del resorte.
6. **PNG, editor y QC no aprueban un MP4.** Se revisaron poses, fórmulas y guardado real en una copia temporal. No se arrancó el panel normal porque su inicio puede reanudar la cola. La generación y revisión de los dos videos y sus SRT sigue pendiente del permiso específico y del arreglo conocido del corte de voz.

**Estado:** 122 pruebas dirigidas pasan en 15,353 s con escritura de clips bloqueada. Navegador real: duración decimal guardada y recargada, límite con unidad incorrecta y duración cero rechazados, caso seguro y modo sin límite conservados, consola sin errores. Ambos guiones compilan todas sus fórmulas, sobreviven al formulario/YAML sin pérdidas y no tienen advertencias de QC (estimaciones: IG 93,5 s; TikTok 77,4 s). Comparación final: 11.953 archivos protegidos y 123 guiones originales intactos, sin archivos nuevos en `Publicar/` ni MP4 nuevos o modificados en el repositorio. La regresión sin escritura de video terminó sin fallos: **1532 pruebas en 106,509 s, con 16 omisiones explícitas de pruebas o subcasos que requieren clips** (`/tmp/tpi_pareja2_suite_sin_video_20261203.log`). No equivale a aprobar los videos finales.

## Lección 57 — Una coincidencia global no demuestra dónde termina cada frase

**Fecha:** 2026-12-03

**Disparada por:** El audio original de Instagram de la pareja 1 contenía las frases, pero Whisper omitió un tramo; el cortador aceptó sus fronteras interpoladas porque el resto superaba el 50 % de coincidencia global.

**Reglas de motor:**
1. **Reutilizar el respaldo probado, no inventar otro.** Se revisaron los PR fusionados #48, #56 y #58 y el cambio `b4cb016`. El #58 ya permite volver a pedir frases individuales cuando no se puede cortar con seguridad; los límites de reloj de #56 se conservan.
2. **La cobertura se comprueba por frase y la frontera necesita respaldo.** Ambos cortadores comparten la validación: al menos la mitad de las palabras de cada frase deben coincidir y sus extremos de corte no pueden proceder de palabras ausentes interpoladas. Las sustituciones como «4 cm» por «cuatro centímetros» se admiten dentro de una frase, nunca cruzando una frontera.
3. **No guardar piezas dudosas.** Si falla la validación, la precarga devuelve `False` antes de escribir entradas de caché; el servicio conserva su camino por frase. No se borraron ni alteraron audios o cachés anteriores.
4. **Mi error de criterio:** una coincidencia global suficiente y diez archivos WAV no demostraban diez frases bien cortadas. Tampoco correspondía atribuir a Gemini una omisión presente solo en el reconocimiento. El arreglo del motor no vuelve correcto el MP4 antiguo.
5. **Proteger el corte de voz no valida los subtítulos.** En la primera generación autorizada de Instagram de la pareja 2, la voz completa fue rechazada y las frases individuales sí están completas. Sin embargo, `subtitulos.py` aceptó un reconocimiento con sólo 13,3 % de coincidencia en el tercer error: su primera frase se muestra en 0,92 s, frente a 3,4 s en una transcripción independiente del mismo WAV. Este segundo problema queda diagnosticado, no corregido; no se sobrescribió la caché ni se regeneró el video.

**Estado:** las pruebas nuevas reprodujeron 11 fallos antes del arreglo; después, el módulo informa 30 pruebas sin fallos y 2 omisiones de pruebas que requieren clips. Sobre el WAV y reconocimiento reales del fallo, ambos métodos antes aceptaban diez piezas y ahora rechazan el corte inseguro, sin solicitar otra voz ni regenerar la pareja 1. Regresión completa: **1538 pruebas en 137,108 s, sin fallos y con 16 omisiones explícitas de clips** (`/tmp/tpi_pareja2_suite_voz_20261203.log`). Los 11.953 archivos protegidos y 123 guiones originales permanecen intactos. La primera generación autorizada de pareja 2 produjo Instagram (81,055 s) y TikTok (77,521 s) en `salida/pareja2-20261203-v1/`, con MP4 1080×1920/30 fps y SRT íntegros. Ambos se decodifican completos y las voces están completas, pero no se aprueban por los defectos descritos aquí y en la lección siguiente. No hubo regeneración automática.

## Lección 58 — El número pronunciado debe coincidir con el estado visible del dibujo

**Fecha:** 2026-12-03

**Disparada por:** La revisión de los MP4 reales de pareja 2 expuso fallos que las poses PNG, el QC del guion y la suite no cubrían.

**Hallazgos pendientes de corrección:**
1. **Cálculo estático y descarga son escenas distintas.** En Instagram, a 59,4 s, se pronuncian y subtitulan «diez newtons» sobre una fórmula de 10 N, pero el dibujo ya marca 0 cm y 0 N. Mi guion pidió un ciclo completo mediante `limite_elastico` donde debía mantener el resorte cargado a 5 cm y 10 N.
2. **La entrada del dibujo también consume tiempo.** En TikTok, a 21 s se dice «al pasar diez» con el medidor todavía en 0 cm; a 30 s se dice «cero newtons» mientras marca 9,21 N; a 43 s se dice «diez newtons» mientras marca 2,11 N. `plan_de_movimiento` reserva un cuarto del tiempo restante para entrar y luego corre la física. El guion no estaba coordinado con ese inicio; corregirlo no autoriza acelerar el reloj físico.
3. **El color se verifica en el video servido, no en el YAML.** TikTok salió azul pese a `portada.estilo: rojo`: `familia_de_nombre('rojo')` devuelve `None`, mientras `error` y `consola_error` sí devuelven la familia roja. Falta reconocer el alias literal; no faltaba el mecanismo de herencia.
4. **Un defecto de reconocimiento no demuestra una voz defectuosa.** Transcripciones independientes de los mismos WAV confirmaron las frases omitidas por la caché, tanto en Instagram como en TikTok. El SRT contiene todo el texto, pero eso no prueba sus tiempos.

**Estado:** ambos videos quedan como borradores revisados, no como entregas aprobadas. Los tachados y el contador 1/2/3 de Instagram están presentes. TikTok muestra medidor, límite punteado, daño residual de 5 cm con 0 N, otro resorte sano que vuelve a 0 cm/0 N y temblor local; ocho fotogramas entre 25,70 y 26,40 s conservan idéntica la cabecera durante el temblor. La voz, el dibujo y los subtítulos aún deben coordinarse. En ese momento los arreglos y una versión nueva quedaron pendientes de autorización; no se publicaron ni sobrescribieron entregas anteriores. El usuario autorizó después continuar con «continua a maxima velocidad».

## Lección 59 — Validar las marcas antes de subtitular y medir la voz antes de animar

**Fecha:** 2026-12-03

1. **No convertir omisiones de Whisper en tiempos inventados.** `palabras_de_bloques` comprueba cobertura por frase y rechaza huecos de varias palabras o extremos ausentes. Si falla, reconoce una vez sin el prompt, usando una caché separada; si vuelve a fallar, informa un error. Los tiempos aproximados siguen siendo una elección explícita. No se cambian los WAV ni las cachés anteriores.
2. **El consumidor prueba el color.** El alias literal `rojo` debe teñir tanto el tema y sus subtítulos como los píxeles de la portada. Las dos pruebas fallaron primero por azul y ausencia de píxeles rojos, y luego pasaron con el alias.
3. **No confundir cálculo cargado con ciclo de descarga.** El cierre de Instagram reutiliza el resorte simple: conserva 5 cm y 10 N. La sobrecarga sigue en el tercer error. TikTok anticipa la carga como una acción futura y usa las pausas reales ya existentes antes de comentar el resultado; la simulación conserva sus 12 segundos.
4. **Mi error de proceso:** un SRT completo no probaba sincronización y una portada configurada en rojo no probaba su color real. Tampoco basta con el QC: las sugerencias de cambiar datos en Instagram corresponden aquí a los casos intencionales de sobrecarga y retorno al enunciado, no se silencia el validador.

**Estado de corrección:** 19 pruebas puntuales sin fallos; el filtro rechaza los cuatro reconocimientos defectuosos observados en v1 y conserva los otros doce. Regresión completa: **1.544 pruebas en 150,687 s, sin fallos y con 16 omisiones explícitas de clips** (`/tmp/tpi_pareja2_v2_suite_20261203.log`). Guiones validados y con ida/vuelta íntegra por el editor; TikTok sin observaciones y las dos sugerencias de Instagram revisadas. Las voces nuevas y sus marcas se comprobaron antes de animar. La evaluación real de ambas escenas con `dry_run`, sin MP4 ni TTS adicional, conserva completos los dos ciclos físicos de 12 s: las conclusiones de TikTok comienzan 1,015 s y 0,473 s después de terminar cada descarga, gracias a 0,8 s de silencio inicial y 3 s antes de la conclusión. Los MP4 v2 se generaron sin sobrescribir v1: Instagram dura 80,688 s y TikTok 81,988 s, ambos a 1080×1920/30 fps. Se decodificaron completos sin errores; los SRT conservan toda la narración (24 y 20 entradas). Los fotogramas reales confirman los tres tachados, 5 cm/10 N durante la voz de Instagram y, en TikTok, la portada roja, el pico de 15 cm/20 N, la descarga a 5 cm/0 N y el otro resorte sano a 5 cm/10 N y luego 0 cm/0 N. La cabecera permanece fija: el comparador inicialmente exigía igualdad absoluta; el diagnóstico encontró solo 10 píxeles con una diferencia de un nivel RGB por compresión H.264, y se corrigió esa comprobación temporal, no el video. Ambos llegaron al final en el navegador a velocidad normal: 2.420 y 2.459 fotogramas, sin pérdidas, corrupción ni errores. Se repitieron las 19 pruebas puntuales y `git diff --check` sin fallos. Auditoría final: 11.953 archivos y 123 guiones originales intactos, las 1.884 huellas de v1 iguales y los 137 archivos de Publicar sin cambios.

**Pendiente detectado en el MP4, no ocultarlo:** la mini-fórmula del panel inferior de TikTok casi no se lee sobre el fondo claro. `panel_persistente` fija `#FFFFFF` en `componentes.py:953`; las cifras principales y la simulación sí son correctas. No se considera cerrada la pareja 2: la corrección de contraste y otra generación quedan pendientes de autorización. No se modificó ese componente ni se relanzó el render; sin publicación, commit ni push.

## Lección 60 — La cuenta atrás se mide y la respuesta no se dibuja antes de tiempo

**Fecha:** 2026-12-03

1. **La red es un dato, no una suposición por el nombre del archivo.** `red: tiktok` activa el reto con respuesta; Instagram y los guiones anteriores conservan su recorrido. El modelo, las voces, el QC y la ida/vuelta por el editor deben conservar la respuesta nueva.
2. **Cinco segundos son cinco segundos de escena.** La barra comienza al terminar la pregunta, avanza linealmente con cámara quieta y solo después se crea la respuesta. El diagrama, la tarjeta y el reloj quedan sobre la zona de subtítulos. La línea de tiempo registra los extremos para contrastarlos con el MP4.
3. **Mi primera comprobación de texto era incompleta.** Manim elimina espacios de `Text` y el párrafo conserva sus líneas aparte; además, el triángulo calcula y rotula el lado omitido. Hay que declarar la incógnita explícitamente y comprobar que la respuesta no aparezca antes del final, no buscar solo una cadena en metadatos. Los glifos del reloj también se verifican en el video, porque `become` no actualiza el atributo textual original.
4. **Mi prueba dejó un tema activo.** El vector 3D pasaba antes del reto y fallaba después porque el fixture no restablecía el token de `usar_estilo`. Se corrigió con `finally`, no alterando el vector ni debilitando su prueba; la secuencia antes/reto/después volvió a pasar.
5. **Una estimación redondeada no es una duración medida.** Los dos YAML pasan QC sin advertencias y conservan cuadrícula y tinta `#15803D`; estiman 24,58 y 24,45 s. El QC mantiene sus sugerencias de lectura. El CLI ofrece `--borrador` para baja calidad, no `-ql`. Solo está autorizado un render de prueba; no se publica ni se sobrescriben entregas anteriores.

**Estado:** implementación y pruebas puntuales verificadas. Regresión completa: 1.554 pruebas en 128,120 s, sin fallos y con 16 omisiones explícitas de clips. Ambos QC terminaron correctamente. El único render autorizado terminó con exit 0 en 68 s: MP4 de 26,467 s a 540×960/15 fps, con AAC, decodificado íntegramente sin errores. La cuenta va de 16,133 a 21,133 s; la voz de respuesta comienza a 21,133 s. Los fotogramas reales muestran 5→4→3→2→1→0, barra de 329→260→192→123→55→0 píxeles en muestras separadas un segundo, incógnita antes del final y fórmula después. El SRT conserva los siete bloques narrados y deja libre la pausa; sus rótulos quedan bajo el diagrama y las tarjetas. Se reprodujo hasta el final en el navegador a velocidad normal, sin errores. La duración final supera los 25 s estimados: se conservaron los tiempos reales y 3,2 s de lectura, sin acelerar el reloj.

**Pendiente detectado al ver el MP4:** el nombre y el llamado del cierre casi no se leen sobre el cuaderno. `_cierre` decide sus colores con el fondo exterior oscuro (`escena.py:2672–2677`) y los vuelve blancos aunque detrás haya papel claro. No es un fallo del reloj; tampoco permite aprobar el video completo. Corrección con prueba de contraste y otra generación pendientes de autorización. No se modificó el cierre ni se repitió el render; sin publicación, commit ni push.

## Lección 61 — El ancla se planta y el pie de la carrera se reparte por bordes medidos

**Fecha:** 2026-12-03

1. **Ver el cuadro sigue siendo la prueba.** El QC salió limpio y el render terminó con exit 0, y aun así los fotogramas mostraban dos cosas incorrectas: la intro regalaba el resultado de la carrera y el letrero de la creencia quedaba montado encima del reloj. Ninguna de las dos era una advertencia que el validador pudiera dar por sí solo.
2. **El spoiler tenía causa estructural, no de guion.** `dibujar_visual` deja la pose final a propósito — así la miniatura del panel se ve terminada — y `_enunciado` reutiliza ese mismo constructor para el ancla. La regla que faltaba estaba en la escena, no en el dibujo: `ancla_en_arranque` (`escena.py:599`) devuelve la pose al arranque cuando hay reloj físico, y la llama antes de `place` y de `ajustar_a_zona` para que el encuadre mida lo que realmente se muestra. La miniatura del panel conserva su final.
3. **Antes de generalizar hay que medir la alternativa.** Devolver la pose al arranque afecta a todo dibujo `fisico` usado como ancla. Medido con los tres tipos reales de los guiones (proyectil, resorte, péndulo): la tinta y la caja son idénticas en p0 y p1, así que ningún planteo queda vacío. Sin esa medición el arreglo habría sido una suposición sobre videos ajenos.
4. **Mover por bordes medidos, no por centros supuestos.** Mi primer plano de posiciones (reloj en −1,85 y letrero en +0,95) seguía solapándose por 0,01 unidades: lo descubrió una medición, no un render. Ahora el reloj sienta bajo su propia regla de altura y el letrero se acomoda al borde derecho del reloj medido en su cuadro más ancho («t = 2,02 s», no «t = 0 s»), porque lo largo del letrero lo decide el guion.
5. **El coste de legibilidad se demuestra, no se espera.** El encuadre estaba limitado por la altura y no por el ancho: separar los dos rótulos hizo crecer el dibujo de 4,71 a 5,28 sobre 7,6 disponibles y dejó las alturas de letra idénticas (altura 0,271 · reloj 0,322 · remate 0,353 · letrero 0,253 · ficha 0,355). Medirlo antes evitó achicar letras «por si acaso».

**Estado:** tres pruebas nuevas, todas vistas fallar por su causa — dos en `pruebas/test_capas_y_zonas.py` (ancla planteada / dibujo sin reloj físico intacto) y una en `pruebas/test_carrera_ab.py` (el letrero no pisa el reloj en poses 0, 0,5 y 1). 62 pruebas verdes en esos dos archivos y regresión completa: **1.610 pruebas en 380,300 s, sin fallos** (antes 1.607). Verificado por geometría, no por exit 0: en la banda real de la intro la bola pasa de 0,36 a 2,27, las barras nacen en 0, el letrero queda al 100 % y el «JUNTOS · 2,02 s» apagado.

**Render:** el segundo render se corrió con su OK y sin gastar red — las dos voces que faltaban se sembraron desde la v1 a la caché de `salida/pareja3-tiktok-carrera-v2`. Juzgado cuadro por cuadro en el MP4 (22,6 s): la intro plantea con las dos bolas arriba, las barras vacías y sin «JUNTOS»; el reloj y el letrero van lado a lado en t = 0,4 / 1,8 / 2,0 s; el letrero baja al 35 % justo al tocar, con las dos bolas y sus nombres intactos; el subtítulo a 0,82 no pisa los carriles. Dos cosas que se ven y no son defectos: el reloj entra con la carrera y no con el dibujo (`self.add(dibujo.mobs)`, `escena.py:1687`), y los puntitos morados del cierre son el `destello` pedido en el guion. Nada movido a Publicar ni publicado.

## Lección 62 — Un cuadro con dos textos a la vez es un defecto de guion de animación, no de diseño

**Fecha:** 2026-12-03

1. **El mismo vicio estaba en los dos caminos del revelado.** Al ver el MP4 se notó en el acertijo con mito (`FadeOut(signo)` y `FadeIn(respuesta)` dentro del mismo `run_time=0.4`), pero el camino sin mito —la caja con su tapa «→ ?»— hacía `FadeOut(tapa), FadeIn(respuesta)` en un solo play. Un `FadeOut` y un `FadeIn` compartiendo play significa medio segundo de los dos textos al 50 % montados en el mismo hueco. Se secuenció en ambos (`escena.py:2619-2620` y `escena.py:2713-2715`): primero sale la incógnita, después entra la respuesta.
2. **Nadie apagaba la pista, ni siquiera el `_limpiar_tablero` del acto siguiente.** `base` y su reloj viven fuera del tablero y `_limpiar_tablero` los sacaba recién con el acto siguiente, así que «0 s» y la barra vacía se quedaban bajo la respuesta. Ahora el revelado se lleva las tres cosas (`FadeOut(base), FadeOut(reloj)`) y la prueba lo comprueba por pertenencia a la escena, no por coordenadas.
3. **La prueba que ve el cruce muestrea opacidades, no cuenta animaciones.** Contar `FadeOut` en un play no distingue un cruzamiento de una salida limpia; `update_mobjects` de la prueba registra el relleno promedio del «?» y de la respuesta en cada cuadro y exige que nunca suban de 0,05 los dos juntos (`pruebas/test_tapa.py:188`, `:194`, `:382`, `:388`). Para eso la escena guarda sus piezas (`self.reto_simple`, igual que `self.mito_realidad`): sin anclaje no hay qué medir.
4. **Medir antes de tocar salvó los videos ajenos.** Las etiquetas del triángulo parecían «encima», y medido con el tema instalado y el hueco real (alto 2,42) ninguna esquina de «6 cm», «8 cm» o «?» cae dentro del contorno: holgura 0,24–0,29 en la base, 0,24–0,33 en la hipotenusa y 0,11–0,16 en el parche de «8 cm» (≈13–19 px a 1080p, lo más apretado). Ensanchar los anclajes fijos de `dibujos.py:1337`/`:1356`/`:1380` es cambio global de `triangulo_rectangulo` y tocaría videos ya aprobados, así que queda como decisión suya.
5. **El aire posterior se calcula, no se descuenta.** Las dos esperas decían `2,5 − (transcurrido − 0,4)`, un número que solo era cierto mientras el revelado fuera un play de 0,4 s. Al partirlo en dos, esa resta se quedaba corta o larga sola. Ahora es `2,5 − (self.renderer.time − cuenta_atras["fin"])`: se agrega o se quita cualquier play y el video sigue midiendo lo mismo.

**Estado:** cuatro pruebas nuevas vistas fallar por su causa antes de tocar `escena.py` (dos en `MitoEnElRetoTest`, dos en `CuentaAtrasTikTokTest`); `pruebas/test_tapa.py` completo en verde (28). Regresión: **1.619 pruebas en 429,281 s, sin fallos** (antes 1.610). Los dos guiones de la pareja 4 conservan su `mito:` y el QC sigue dando solo la 💡 de piso de lectura (+4,9 s). Nada comiteado ni publicitado.

**Pendiente:** el video nuevo no existe todavía — hay que correrlo con su OK y juzgarlo viéndolo en el MP4, porque el motor corregido no actualiza un render anterior. Siguen en su mano el contraste del cierre del cuaderno y dar más aire al «8 cm».

## Lección 63 — El cierre se mide sobre la hoja, no sobre la página oscura que asoma alrededor

**Fecha:** 2026-12-03

1. **La decisión de color se tomaba con el dato equivocado.** `_cierre` preguntaba «¿es oscuro el fondo?» leyendo `self.col.fondo` —el escritorio— y con esa respuesta teñía de `#F8FAFC` el nombre y de `#E2E8F0` el llamado. En los temas de marco `hoja` el texto no se posa ahí: se posa sobre `tema.hoja`. En `cuaderno_del_profe` eso es tinta casi blanca sobre papel `#FBF6EA`: **contraste 1,03 el nombre y 1,14 el llamado**, es decir, invisible. Se corrigió midiendo la superficie real (`escena.py:2811-2814`); el mismo cierre pasó a 12,21 y 10,58 y el `usuario`, que es el acento y no se tocó, queda en 4,0 (el piso de texto grande es 3,0).
2. **El alcance se midió, no se dedujo.** Recorridos los 28 estilos cargables (los 6 de `FAMILIA`, `cuaderno_del_profe` y las 21 plantillas del archivo), la fórmula vieja solo rompía dos: `cuaderno_del_profe` (1,03) y `hoja_de_desarrollo` (1,05). Los demás son pizarra oscura o papel claro con fondo claro, y ahí leer el fondo daba la misma respuesta que leer la hoja. Ese es el motivo de que el defecto sobreviviera tanto tiempo: ninguno de los seis estilos del catálogo pasa por la rama mala.
3. **Desarmar una lista de animaciones por posición escribió una falsedad en el informe.** La primera medición hacía `nombre, _, _, llamado = fades`, y el `FadeIn` número 0 era el engranaje: el «nombre 4,00» que casi reporto era el logo coloreado con el acento, mientras el nombre real medía 1,03. La prueba ahora exige los cuatro `FadeIn`, los nombra (`icono`/`nombre`/`usuario`/`llamado`) y entrega un diccionario. Medir en orden es medir suposiciones.
4. **La prueba «de la pizarra oscura» no ejercitaba la pizarra oscura.** `pizarra_acrilica` es clara (`fondo #F8FAFC`), así que su caso solo probaba que el cierre respeta la tinta del estilo y daba la sensación de cubrir la rama oscura. La rama oscura verdadera es `consola_noche`; a la pizarra clara se le pide otra cosa y ahora tiene su propia prueba, comparando el hex en minúsculas porque Manim normaliza `#1e293b` a `#1E293B`.
5. **El enganche del `finally` con `token` dio `NameError` y ahí saltó la trampa buena:** las cuatro animaciones del cierre existían y venían en orden antes de que la escena terminara. Cuando una prueba falla por el armador y no por la escena, lo que hay que arreglar es el armador.

**Estado:** `pruebas/test_cierre_marca.py` en verde (19 pruebas, tres de ellas vistas fallar antes del arreglo: la del cuaderno por el blanco, la de consola por la rama oscura y la de la pizarra por la fidelidad de la tinta). Regresión completa al cerrar la tanda: **1.626 pruebas en 393,974 s, sin fallos** (antes 1.619).

## Lección 64 — La banda que protege el subtítulo es la del tema instalado, no la constante del motor

**Fecha:** 2026-12-03

1. **El enunciado decía 0,78–0,82 y el video quema en 0,70.** `consola_reto` declara `subtitulos.posicion_y: 0.82`, pero `render.subtitulos_de` (`render.py:182-187`) sube el subtítulo una banda entera cuando el estilo trae resumen: con la banda de 1,9 de la pareja 1, el centro queda en `8 − 0,70125·16 = −3,22` y las dos líneas empiezan en −2,345. Lo que hay que respetar es `didactica.piso_de_lectura(tema)` = **−2,045** (subtítulo de dos líneas + 0,3 de aire), que es la medida que ya usan `_encajar_conclusion` y el QC. Anclar ahí y reportar la diferencia con el número pedido: si se respetaba 0,82 literal, el reel perdía 0,5 unidades de planta.
2. **`Y_SOBRE_SUBTITULOS = −1,22` es una herencia del cuadro de 8 unidades, no la banda de este video.** Su propio comentario habla del «72 % del alto (y ≈ −1,76)». Usándola, la tarjeta «AHORA TÚ» quedaba a **1,07 unidades** del subtítulo: pantalla muerta en el cierre del reto. Se comprobó revirtiendo el arreglo y viendo la prueba roja con ese número, no deduciéndolo.
3. **El diagrama grande no pidió un mecanismo nuevo.** `visual.tamano` ya existía (`guion.py:253` → `RELLENO` en `dibujos.py:191` → `factor_de_encaje`, `:207-214`) y devuelve `relleno/excedido`, que es la única vía que agranda. Medido con el tema instalado y la banda real de 5,38: `auto` 2,86 × 3,62 (67 %), `mediano` 3,18 × 4,02 (75 %), `grande` 3,98 × 5,03 (93 %), con los trazos intactos ({4, 6}) y las letras 22 → 31 pt. Se puso `tamano: grande` en el guion; tocar `triangulo_rectangulo` habría movido los videos ya aprobados.
4. **Las calcomanías viven o mueren según el tema, y la prueba lo suponía mal.** De los estilos oficiales solo `cuaderno_del_profe` trae `emojis: True`: en `consola_reto`, `dibuja_el_sticker` apaga el emoji del reto aunque el guion lo pida (el logo de la marca va igual, porque es identidad). La prueba exigía un `ImageMobject` en un tema sobrio y por eso fallaba; ahora `ejecutar()` recibe el tema y hay dos casos: el sticker sube con la tarjeta en el cuaderno y no aparece en la consola.
5. **Una escena nueva sin anclaje es una escena sin prueba.** `self.reto_ig = {pregunta, dibujo, tarjeta, sticker}` es lo que permite afirmar que nada baja del piso y que la pregunta y el diagrama se ven antes que la tarjeta; la secuencia se comprueba por tiempo de aparición en el muestreo de `update_mobjects`, no por el orden en que se escribieron los `play`.

**Estado:** `pruebas/test_tapa.py::RetoInstagramTest` en verde (8 pruebas; la del piso vista roja con la constante vieja), cubierta por la misma corrida de **1.626 pruebas sin fallos**. QC de `guiones/pareja4_instagram_cateto.yaml`: sin advertencias, ~41 s con su 💡 de piso de lectura (+1,5 s).

**Pendiente:** el `-ql` todavía no existe: hay que correrlo y juzgarlo mirando los fotogramas. Como los ocho pedidos de Gemini del render de TikTok de las 21:27 ya van contra el tope diario del modelo (~10/día), la prueba de planta conviene correrla con `--voz edge`, que no gasta cuota; la voz definitiva queda para el render bueno.

## Lección 65 — La portada limpia se decide por el papel del video, no por el nombre del estilo

**Fecha:** 2026-12-04

1. **El mismo error de la Lección 63, tres semanas después y en otro módulo.** §7.A dice «TikTok con fondo limpio», y el motor leía *nombres*: la rama limpia se activaba si `tema` o `nombre_paleta` estaban en `("pizarra_acrilica", "cuaderno_del_profe")` o si la paleta traía `modo_claro`. Un tema claro creado desde el panel —`pizarra_cuadriculada`, el de la pareja 3— no está en ninguna lista y salía con volante oscuro: medido, **brillo 46/255 sobre un video que se dibuja en papel `#F4F4F0`**. La superficie real es la que manda, no la etiqueta.
2. **El arreglo es una lectura, no un sistema.** `_papel_es_claro()` toma `tema.hoja.color` cuando `marco == "hoja"` y `colores.fondo` cuando es pizarra, y aplica la luminancia de Rec. 709 (`0.2126R + 0.7152G + 0.0722B > 140`). El umbral no es decorativo: separa el kraft `#D6BA8C` (188,6, claro) de la tiza `#241A12` (27,5, oscuro) con margen de sobra a ambos lados.
3. **Se midió el alcance en lugar de deducirlo «son dos estilos».** Recorridos los **31 estilos cargables** (los 6 de `FAMILIA`, `cuaderno_del_profe`, las 21 del archivo y los temas de `mis_ajustes/`): **11 pasan a portada limpia** —`rotulador`, `rotulador_fucsia`, `kraft_claro`, `comic_semitono`, `comic_azul`, `cuaderno_con_sello`, `cuaderno_tinta_roja`, `consola_examen`, `hoja_de_desarrollo`, `pizarra_cuadriculada` y `pizarra_cuadriculada_ambar`—, todos con papel entre 188 y 255 de luminancia. Los 13 oscuros siguen con su volante oscuro, así que la regla no se convirtió en «siempre limpia».
4. **Un hallazgo viejo, confirmado de paso: la rama limpia nunca miró la red.** `portada.py` no menciona `guion.red` en ninguna línea; la portada de `pizarra_acrilica` ya era limpia también en Instagram. Esta lección no cambia esa dimensión, solo quita el filtro por nombre.
5. **La prueba que sujeta el arreglo es la del caso contrario.** `PortadaLimpiaPorPapelTest` tiene dos casos: papel claro fuera de la lista → brillo > 150 (rojo con 46,2 antes del arreglo), y `consola_noche` → brillo < 120. Sin el segundo, cualquier «pinta todo blanco» pasaría igual.

**Estado:** `pruebas/test_portada_tiktok.py` en verde (10 pruebas) y `pruebas/test_portada.py` + `pruebas/test_kit_resistente.py` también (10 pruebas, con su ⚠️ esperada de video ausente). La portada de la pareja 5 quedó medida: TikTok `pizarra_cuadriculada_ambar` + `estilo: ambar` → **brillo 226,9, 19,8 % de tinta dentro del 3:4**; Instagram `consola_noche` + `estilo: noche` → **brillo 36,3, 13,3 %**.

**Pendiente:** falta el veredicto de la suite completa con las dos pruebas nuevas y el juicio a ojo de los dos `-ql` de la pareja 5.

## Lección 66 — La lupa acerca el dibujo, no la cámara: la pausa del guion es su combustible

**Fecha:** 2026-12-04

1. **Lección 42 sigue en pie: lo que se acerca es el grupo, no `camera.frame`.** El pedido era «movimiento continuo de cámara» sin invadir el subtítulo, y las dos cosas no caben juntas: mover el cuadro hace que el motor *esconda* el rótulo (`escena.py:804`), no que lo clave. La lupa de `zoom_continuo` escala `dibujo.mobs` sobre su propio centro (`about_point=foco.get_center()`), así que subtítulos, rótulo y cabecera quedan quietos **por construcción**, no por un cálculo de cuánto se movieron. Probado con `test_la_camara_no_se_mueve_mientras_la_lupa_barra`: ancho, alto y centro del cuadro idénticos tras ocho barridos.
2. **El barrido se paga con las pausas que ya existen.** Sumar `wait()` propios era el defecto medido en la pareja 5 (el video engordaba silencio). Igual que la deriva, `wait()` se reescribe como animación: la pausa dura lo mismo (`run_time=duration`) y solo cambia *qué* se mueve. Cada tajada tope es `SEGUNDOS_ZOOM / 2` para que una sola pausa larga no se gaste el arco entero y deje el dibujo colgado agrandado (`test_una_pausa_larga_no_se_gasta_el_barrido_entero`).
3. **La banda que limita el acercamiento es la del tema instalado, otra vez (Lección 64), y hay que pasarla a unidades de pantalla.** `piso_de_lectura(self.tema) + margen` se mide en el cuadro del celular: el lienzo mide 16 unidades pero `camera.frame.width / ancho_cuadro` vale 9, así que sin el factor `camara` la lupa creería tener más aire del que tiene y recortaría trazos. Si el dibujo ya ocupa la banda, `escala_de_zoom` devuelve 1 y la lupa **se apaga sola** en vez de acercarse a la fuerza (`test_un_dibujo_que_llena_la_banda_del_tema_no_se_agrandece`).
4. **Soltar y desarmar no son lo mismo.** `_desarmar_lupa()` devuelve el dibujo a su medida porque la hoja se queda quieta para el cierre; donde el dibujo se va de la escena (el gancho lo funda con la pregunta, `escena.py:1433`, y el paso que cambia de dibujo, `:2103`) eso sería un salto: ahí va `_soltar_lupa()`, que olvida el foco sin tocar la escala. Sin ese corte, una pausa posterior gastaba el barrido sobre un grupo invisible y le robaba el movimiento a la deriva.
5. **La salida del barrido estaba cortada por una guarda mal puesta.** `_lupa_de()` rechazaba `factor <= 1.0`, o sea solo dejaba agrandar: la pata de regreso del arco nunca existía y el dibujo se quedaba acercado para siempre. Corregida a `abs(factor - 1.0) <= 1e-4`, la prueba `test_la_salida_de_la_lupa_tambien_es_una_animacion` la vio roja primero.
6. **Ni un estilo nuevo para el azul.** Los 6 de `FAMILIA` siguen cerrados: el TikTok de la pareja 6 usa `tema: pizarra_cuadriculada` (la hoja `#F4F4F0` de la pareja 3) y `portada: estilo: azul`, que por `heredar_acento` (`temas.py:510`) toma `ACENTO_CLARO["azul"] = #2563EB` — 4,69:1 sobre el papel, legible. No se creó ningún archivo en `mis_ajustes/temas/`. La regla del QC va gated por la bandera (`revision._avisos_de_zoom`): sin `zoom_continuo` el cuadro sigue teniendo que quedar quieto, así que la excepción no se convirtió en el default.

7. **Medido en el MP4: la lupa armada nunca se disparó, y el motivo es el modelo de financiamiento del punto 2.** En el borrador `-ql` de TikTok el gráfico de barras del paso 4 queda completo a los 24,3 s y el paso termina a los 28,3 s. En esos 4,6 s el ancho de la barra azul es **siempre el mismo (45–46 px) y su base no se mueve (y = 596)**, cuadro por cuadro a 5 fps: no hubo acercamiento. No es que `_armar_lupa()` se negara — con el gráfico medido en pantalla (184 px de alto) `escala_de_zoom` daría **1,34**, el tope `ZOOM_MAX`. Es que `_lupa_espera` solo se consulta desde `wait()`, y ese `wait()` exige `duration >= PAUSA_MINIMA_DERIVA` (0,6 s): terminado el dibujo, la voz del paso sigue ocupando el tiempo con animaciones y **no queda ninguna pausa que pagar**. El video entero tuvo 2,3 s de silencio y están repartidos en las fórmulas de los pasos 1–3, que no tienen dibujo. Lección: *«se financia con el silencio que ya había» solo funciona si el paso que tiene dibujo también tiene silencio después de terminarlo**; con un solo dibujo en el guion y la voz corrida, el formato `zoom_continuo` es invisible. Las salidas son (a) pegar el barrido a las animaciones del propio paso, (b) repartirlo en los tramos de voz (`hasta`), o (c) garantizar una pausa tras `_dibujo_terminado` — y (c) vuelve a meter el aire que se midió en la pareja 5.

8. **Mirar la lámina encontró una regresión que la prueba no veía.** Al sacar `destacar` como aviso, casi todas las tarjetas quedaron con la nota vacía y `f"• {nota}"` seguía imprimiendo la viñeta sola: un punto suelto debajo de cada fórmula, en una lámina que la gente guarda. Las pruebas de `formulario_de_guion` estaban verdes porque el aviso vacío es un caso que solo se ve en el PNG. Queda `_linea_aviso()` (`carrusel.py:114`): sin aviso, sin línea, con su prueba `test_un_aviso_vacio_no_deja_un_vieto_suelt`.

9. **La fuente del carrusel no tiene emoji ni palomas: el pie de la lámina 7 sale con cajita.** Medido comparando el mapa de bits de cada carácter contra un codepoint de uso privado (U+E123, seguro sin glifo) en `Montserrat-ExtraBold.ttf`: `□ → √ ≥ ≠ ·` **sí existen**; `📌 👇 ✓ ✗` **no** y caen al `.notdef`. Por eso el pie «📌 GUARDA ESTE CARRUSEL PARA TU REPASO» (`carrusel.py:658`) imprime una cajita vacía en las 9 láminas de todas las parejas, y el aviso `"✗ Error típico"` (`carrusel.py:167`) imprimiría otra en cuanto un guion marque un paso con `error:` — los dos guiones de la pareja 6 no lo marcan, así que hoy no se ve. No es un fallo del `□` de «3 □ 2», que es glifo real. Queda pendiente de autorización cambiar el carácter o pintarlo con un rectángulo.

10. **El ancla del enunciado se lleva el dibujo del último paso, y con él la respuesta.** `ancla_del_enunciado()` (`escena.py:637`) devuelve el PRIMER `visual:` que encuentre recorriendo los pasos; en los dos guiones de la pareja 6 el único dibujo está en el último paso y es el gráfico que contiene el resultado. `ancla_en_arranque()` (`escena.py:644`) solo repone la pose inicial de los dibujos con reloj físico (`dibujo.vivo is not None and dibujo.fisico`), así que un `barras` queda planteado en su pose final. Medido en los `-ql`: el IG muestra las dos barras rotuladas «8» desde los 4,4 s y el TikTok el par «320 / 32» desde los 3,2 s, antes de cualquier explicación. El docstring de la propia función ya nombraba el riesgo («una carrera aparecería con las dos bolas abajo y el veredicto escrito»); la guarda no cubre los dibujos sin reloj.

11. **La forma de correr la suite decide cuántas pruebas se corren.** `PYTHONPATH=. .venv/bin/python -m unittest discover -s pruebas` (sin `-t .`) importa los módulos sin su paquete y `pruebas/test_optimizacion_en_vivo.py:14` (`from .test_busqueda_de_angulo import BLANCO, VELOCIDAD`) revienta en la carga: **1636 pruebas y `FAILED (errors=1)` en vez de 1682 `OK`**. La aritmética, medida: ese módulo aporta **47 pruebas** y sin `-t .` entra como **1** `_FailedTest`, así que desaparecen 47 y el conteo baja en 46. Es un rojo que no es del código. La corrida válida es `discover -s pruebas -t .`, porque `pruebas/__init__.py` existe. La forma correcta sí está escrita en el repo — `.github/workflows/render.yml:43` y `:176`, y `docs/ANALISIS_TECNICO.md:298` — pero **no** está en `README.md`, `GEMINI.md`, `DESIGN.md` ni `.kiro/steering/reglas-del-repo.md`, que es donde se busca antes de correr.

12. **Archivar los guiones del 29-nov dejó el CI de la rama apuntando a siete rutas muertas.** El commit `6894789` movió los guiones PAES a `guiones/archivados/paes_2026-11-29/`, pero `render.yml` sigue citándolos en la ruta vieja: `:67-68` (las cinco variantes de la familia consola), `:87` (los cubos) y `:109` (el tiro). Medido: `tpi crear guiones/caben_ocho_cubos.yaml --borrador --voz silencio` sale con **exit 1** y «No encuentro el guion», y GitHub corre cada `run:` con `bash -e`, así que el paso se corta ahí y el job `render` — que no tiene `continue-on-error` — queda rojo en cualquier PR de esta rama. `origin/main` todavía tiene los siete archivos en la ruta vieja, por eso en `main` el workflow pasa: la rotura la introdujo la rama y ya está subida (`origin/feat/dibujos-vista-y-mezcla`). Los siete existen en `guiones/archivados/paes_2026-11-29/` (verificado uno por uno), así que arreglar son siete rutas en el YAML, nada del motor.

13. **Cincuenta y cuatro pruebas de esta sesión nunca las vio el CI.** `pruebas/test_zoom_continuo.py` (39) y `pruebas/test_lamina7_formulario.py` (15) no están en git: `git cat-file -e HEAD:…` falla y `git ls-files 'pruebas/test_*.py'` da **137 contra 139 en disco**. O sea que la lupa y la lámina 7 tienen pruebas locales verdes que en GitHub no se corren; se cierran comiteándolas. Mismo patrón, más abajo: `pruebas/__pycache__` guarda `.cpython-312-pytest-9.2.0.pyc` y existe `.pytest_cache/` del 15-nov, así que alguien corrió pytest en un repo donde `docs/superpowers/plans/2026-11-11-auditoria-prioridades.md:9` dice que no se use.

14. **Tres huecos de la suite que se ven con mutación, no con lectura.** (a) `pruebas/test_zoom_continuo.py:223-226` liga `_armar_lupa`, `_lupa_espera`, `_desarmar_lupa` y `_soltar_lupa` a mano sobre un `SimpleNamespace`: **ninguna** prueba los llama desde el flujo real (verificado con grep: esos son los únicos 5 hits en `pruebas/`), así que borrar el enganche en `escena.py` deja la lupa inerte y el test verde. (b) Seis pruebas de `test_carrera_ab.py` y `test_optimizacion_en_vivo.py` tienen **cuerpo AST idéntico** (medido con hash: 9 nombres compartidos, 6 cuerpos iguales; difieren solo el global `TIPO`), o sea 6 pruebas pagadas dos veces. (c) `pruebas/test_portada_tiktok.py:55,59,64` llaman a `_fuente_que_cabe(..., 190)` con el mismo 190 que usa producción en `src/tpi_videos/portada.py:561`: si alguien baja el remate a 62 en el motor, el test sigue verde porque no mira lo que sale de `crear_portada`, aunque el archivo sí la llama en `:78` y `:121` para otras cosas.

15. **La suite entera la mandan tres pruebas.** `pruebas/test_geometria_didactica.py:71,140,146` suman **132 s de los 324,9 s** de la corrida (≈41 %): aunque `_CONFIG` pone `skip_animations: True` y `write_to_movie: False` (`:32`), Manim sigue compilando y grabando `partial_movie_files` (verificado en el log de la corrida, a 160p10 en una carpeta temporal). Además `pruebas/test_letras_cacheadas.py:35` usa el `text_dir` del config global sin `tempconfig`: tras las dos corridas de esta auditoría hay **525 archivos tocados en `media/texts`** (gitignored, pero ocupan disco en una Mac al 100 %) y `:27,41-43` escriben en `~/.Trash` con nombre fechado, así que dependen de la papelera real y del reloj del sistema.

16. **La capa personal del repo no está en git y cambia el video.** `.gitignore:21` ignora `mis_ajustes/` entero: **44 archivos, 34 MB**, `git ls-files mis_ajustes/` = 0. Adentro vive el `marca.yaml` del autor (`config.py:172` lo lee encima del `marca.yaml` versionado) y sus diferencias con el del repo son visibles en el render: `cierre.emoji: logo` contra `emoji: ""` (`marca.yaml:77`), `voz.velocidad: "+5%"` y `voz.estilo: ""` contra el prompt largo que el repo declara (`marca.yaml:66`). Un clon limpio de esta rama produce el mismo ejercicio con otro cierre y otra voz. Lo mismo con los assets: **0 mp3 versionados** y **20 guiones** que piden música de `~/Documents/tuprofeindustrial/Musica_Flow/` (6 archivos reales), donde `render.py:290` lanza `ErrorMotor` en vez de avisar y seguir sin cama. Falta fino pero existe: `pizarra_cuadriculada` y `pizarra_cuadriculada_ambar` solo están en `mis_ajustes/temas/`, y los piden 3 guiones activos (`pareja3_tiktok_carrera_ab`, `pareja5_tiktok_sabias_que`, `pareja6_tiktok_zoom`); los otros 25 temas sí están versionados en `src/tpi_videos/plantillas/temas/`. Nada de esto rompe el CI actual porque `guiones/ejemplos/visuales_tres_tipos.yaml` y `moldes_virales.yaml` no declaran `tema:` ni música.

17. **Dos cifras para la misma banda, y un `or` que borra el cero escrito a propósito.** `tema.layout.banda_subtitulo` (`temas.py:383`, 0,28 en los seis temas) y `subtitulos.posicion_y` (0,82) dicen lo mismo y se contradicen en 0,10 de cuadro: `1 − 0,82 = 0,18`, y `escena.py:296` reserva 0,28 → **1,6 unidades de las 16 del lienzo** de piso que la hoja entrega de más (la banda sí se lee: `escena.py:254-256`, `:500`, `componentes.py:170`, `didactica.py:179`). En los temas con panel eso está compensado a medias porque `render.py:184-186` sube el subtítulo `banda_panel/16` solo si `gramatica.panel` es true. Mismo vicio en `banda_panel`: los cinco lectores (`render.py:185`, `escena.py:668`, `:1280`, `:1310`, `didactica.py:163`) hacen `tema.layout.banda_panel or BANDA_PANEL_POR_DEFECTO`, así que el `banda_panel: 0.0` explícito de `consola_noche.yaml:45` es indistinguible de «no declarado» y sale 1,9. Hoy no se nota porque los cuatro de `escena`/`render` están tras la guarda del panel, pero `didactica.py:163` no la tiene: ahí el cero ignorado sí sube 1,9 u el techo del resumen. Arreglo: default `None` + `is not None`, y derivar `banda_subtitulo` de `posicion_y` en vez de declararla dos veces.

18. **Cuatro bandas de duración para un mismo video.** `revision.py:337` comenta «90–115 s sin perder a nadie», el aviso que arma a los 120 s dice «lo ideal es 45–100 s» (`:344`), a los 100 s baja a sugerencia (`:347` y el piso es 20 s TikTok / 25 s resto en `:354`), `cli.py:175` pinta de verde solo `30 ≤ s ≤ 100`, `ideas.py:121` promete «entre 45 y 100» y `ideas.py:197` recorta a `max(25, min(90, ...))`. Un guion de 110 s sale verde en el QC con el propio texto de 90–115 en el comentario y amarillo en el CLI. Falta una banda sola, exportada desde `revision.py`.

19. **La perilla de velocidad que tenís puesta no hace nada con Gemini.** `guion.py:1525` exige signo (`[+-]\d{1,3}%`, y deja pasar `+999%`), `marca.yaml:67` trae `velocidad: "0%"` **sin signo** — `config.py:75-82` no valida ese campo — así que el `fullmatch` de `panel/paginas/ajustes.py:241` no calza y el panel muestra el valor sin entenderlo. Y aunque calce: `voz_gemini.py:64-70` convierte el porcentaje en palabras solo desde **±10**, o sea el `+5%` de `mis_ajustes/marca.yaml` no cambia ni un milisegundo sus renders hablados (con edge sí se aplica). Arreglo: un solo normalizador compartido y decir en el panel que con Gemini el paso útil es ±10.

20. **Tres campos del esquema que el motor lee poco o nada.** `historias.encuesta.paso1`, `paso2` y `nota` (`guion.py:1394-1398`) no los dibuja `historias.py` (cero ocurrencias de `paso1` en el archivo) y el barrido de palabras vetadas de `revision.py:103` recorre exactamente `badge/titulo/pregunta/opcion_a/opcion_b`: un término prohibido escrito en `paso1` o `nota` pasa el QC y no se ve nunca. `guion.py:1439` deja `rotulo` sin tope mientras `temas.py:418` lo acota a 14 caracteres, y `escena.py:1350-1351` lo mete en el `chip` de la cabecera pegado al borde derecho: un rótulo largo choca con la marca. Y `revision.py:755 necesita_segundos()` y `escena.py:603 componente_resultado()` no tienen ni un llamado en producción (verificado con grep sobre `src/` y `scripts/`): viven solo en sus pruebas.

21. **Copias literales donde ya hay una fuente canónica.** `"consola_pasos"` está escrito a mano en `config.py:130`, `panel/sugerencia.py:69`, `panel/paginas/estudio.py:72`, `panel/paginas/un_video.py:740` y `panel/miniaturas.py:48,70` en vez de `temas.py:30 TEMA_POR_DEFECTO`; `portada.py:422` mantiene `_ESTILOS_LIMPIOS = ("pizarra_acrilica","cuaderno_del_profe")` por nombre aunque el mismo archivo ya mide el papel (`_papel_es_claro`, `:401-411`); y diez listas de `tipo:` duplican el catálogo de dibujos (`dibujos.py:193` vs `visuales.py:63`) en `dibujos.py:4715`, `guion.py:594,670,1020,1965`, `redactor.py:1105,1271`, `revision.py:254`. Más código muerto sin uso en el repo: `carrusel.py:35 COLOR_TEAL_LIGHT`, `visuales.py:59,136,137`, `subtitulos.py:27 MODOS`, `formatos.py:188 tabla_para_ia`, `historias.py:434 crear_hoja_completa_historias`, `dibujos_3d.py:1247 dibujar_solido_3d_lamina`, y `escena.py:1789-1790` escribe `paso.visual._es_error` y `_molde` que nadie lee.

**Estado:** suite completa en verde: **1682 pruebas, `OK`, exit 0** (377,9 s con `discover -s pruebas -t .`), con las 15 de `pruebas/test_lamina7_formulario.py` y las 39 de `pruebas/test_zoom_continuo.py` — estas dos carpetas todavía sin comitear (hallazgo 13). La lámina 7 ya sale del guion: verificado generando el carrusel de los dos guiones de la pareja 6 — el IG da «Invertimos el orden / 16% · 50 = 50% · 16», «Cincuenta por ciento es la mitad / 50% · 16 = 16 / 2», «Dividimos en dos / 16 / 2 = 8»; el TikTok da «Separamos los dígitos / 32 × 11 = 3 □ 2» (el `□` es el glifo, no la palabra `square`) y ninguna tarjeta arrastra la unidad de la parábola. A ojo, en los dos `-ql`: **subtítulos quietos en la banda pedida** (tinta entre 0,767 y 0,794 del cuadro en ambos, sin cambiarse de `y` en todo el video) y **cabecera, rótulo y hoja clavados** — la Lección 42 se ve respetada en el render, no solo en la prueba. El IG (39,9 s) se ve directo y completo; el TikTok (57,8 s) muestra el hallazgo 7. Los dos QC siguen sin ⚠️; `revisar` estima 43 s y 62 s contra 39,9 s y 57,8 s reales.

**Pendiente:** decidir cómo se paga el barrido de la lupa (se recomienda (a)) y volver a medirlo en un `-ql`. En el guion de IG queda una frase mal escrita en la verificación («da lo mismo sin importa el orden») y en el de TikTok dos imprecisiones del paso 4 («porque por once son dos cuentas», «un treinta y dos suelto, que es el cinco del medio»).

## Lección 67 — Lo que la tipografía no tiene se avisa antes de dibujarlo, y lo que el paso calcula no se muestra bajo el enunciado

**Fecha:** 2026-12-04

1. **El `□` se arregla en la puerta de salida, y esa puerta —hoy— es solo la del carrusel.** `sin_glifos_faltantes()` (`carrusel.py:231`) se llama en los tres sitios donde PIL pisa texto (`:342`, `:348`, `:354`): tira lo que no tiene glifo y cambia lo que tiene traducción escrita (`✗ → ×`, `✓ → √`, `ℝ → R`, `θ → theta`). El pie de la lámina 7 además se limpió en el origen: `:809` dice «GUARDA ESTE CARRUSEL PARA TU REPASO» sin el 📌. La ruta de Manim (`componentes.texto`, en `componentes.py:367`) **no** pasa por ese saneador; qué imprime ahí —cajita o la letra de otra familia, porque Pango hace fallback— no está medido. Por eso el aviso nuevo habla del texto del guion, no de la lámina.

2. **El `□` del pie de la lámina no era el carácter `□`: eran glifos que la fuente no tiene.** Medido pixel a pixel contra un codepoint de uso privado (U+E123, garantizado sin glifo) en los cuatro pesos Montserrat que pisan láminas, PDF y portada: `∅ ∂ ∫ ± ÷ × ≈ ≠ ≤ ≥ ° µ Ω π Δ ← ↑ ↓ ↔ √ ² ³ ⁴ ₀ ₁ ‰ « » • · …` **sí existen**; `θ ω ℝ ℤ ℕ ℚ ✓ ✔ ✗ ✘ ⇒ ⇔ ⁻⁺ ⁰-⁹ ↓` tienen traducción escrita en el diccionario nuevo y salen bien; y se pierden sin remedio `∠ ⊥ ∥ ∈ ∉ ⊂ ∪ ∩ ∀ ∃ ∇ ∮ ≪ ≫ Σ Θ Φ Ψ α β γ δ ε ζ η ξ ρ σ τ φ ℂ ↦` y las cajitas de emoji. Escrito antes de programar: una prueba que asumiera «todo no-ASCII se pierde» habría marcado `θ = 30°` como defecto, y `θ` tiene cómo escribirse.

3. **El semáforo nuevo no podía duplicar el aviso del emoji, y el límite de `PATRON_EMOJI` decidió dónde.** `emojis.PATRON_EMOJI` (`emojis.py:41`) llega hasta **U+27BF**, así que `⟹` (U+27F9) —que sí se pierde— no lo ve el aviso viejo, mientras `👇` (U+1F447) lo cubre con la solución escrita («ponlo en el campo `emoji»`). Por eso `_avisos_de_glifos` (`revision.py:329`) resta `PATRON_EMOJI.fullmatch` y `test_el_emoji_solo_se_avisa_una_vez` exige **un solo** aviso para `🤯`. Barrido real sobre los guiones del repo: **8 ocurrencias en 7 archivos**, todas en material archivado menos una — `ˣ` (U+02E3) en el enunciado de `guiones/nocturno_01_por_que_elevado_a_cero_da_uno.yaml:27` («la curva 2ˣ»). Los superíndices `² ³` existen; la letra modificativa `ˣ` no.

4. **La pista de la lámina 8 no puede salir de la verificación.** `verificacion` comprueba el ejercicio que el video acaba de resolver, no el acertijo que la lámina plantea: responderla dejaba una pista que contradice la pregunta de arriba. `pista_del_acertijo()` (`carrusel.py:284`) ahora toma `reto.pista` → `contenido.objetivo` → `PISTA_POR_DEFECTO`, y `pruebas/test_pista_acertijo.py` (6 pruebas) persigue los dos escapes que tuvo: que el texto de verificación aparezca literal en la pista y que el `resultado` («12» de IG, «407» de TikTok) se filtre.

5. **El spoiler del ancla vive en los dibujos sin reloj, y el único que sabe qué parte es la respuesta es el propio dibujo.** `ancla_en_arranque()` (`escena.py:644`) solo repone `dibujo.vivo(0)` cuando `fisico` es true, así que un `barras` o un `grafico_funcion` estático quedaban planteado en su pose final — medido en los `-ql` de la pareja 6 (hallazgo 10 de la Lección 66). El arreglo no es una lista central de tipos: `Dibujo` trajo `arranque: Callable | None` y cada dibujo declara su planteo. `barras()` deja tres muñones al 12 % y apaga el número; `grafico_funcion()` apaga el grupo `marcas` (punto, guías punteadas, halo y su coordenada) y conserva ejes, graduación y curva — que es justo lo que 54 visuales activos del repo ponen bajo el enunciado, con `marcar: [5.0]` siendo el cero que el paso tiene que hallar.

6. **Y la revelación del paso 1 sale sola, por cómo se compara una pieza.** `clave_de_pieza` (`escena.py:185`) hash-ea puntos redondeados, colores y **opacidades**, así que la barra en muñón y la barra llena no son la misma pieza: `_reemplazar_dibujo` la manda a `FadeOut` y la nueva entra a `FadeIn`. No hubo que animar nada nuevo; el planteo se convirtió en el estado inicial que la comparación ya sabe reconocer.

7. **`VGroup.get_fill_opacity()` mide el contenedor, no lo que se ve.** La primera versión de la prueba usó `marcas.get_fill_opacity()` y dio `0.0` con las marcas perfectamente visibles: un VGroup no tiene relleno propio. Rojo por el motivo equivocado es rojo igual. Se mide la familia (`[m for m in grupo.get_family() if m is not grupo]`), con su guardas de «el dibujo ya nacía tapado» para que el verde no pueda salir de un vacío.

8. **En el CI, arreglar las siete rutas no alcanzaba: la aserción del tema estaba muerta por otro lado.** `consola_dato` dejó de ser un archivo: `temas._rutas` (`temas.py:442`) lo tiene de **alias** a `pizarra_acrilica.yaml`, y `FAMILIA` son seis claves (`consola_pasos, consola_error, pizarra_acrilica, consola_mito, consola_reto, consola_noche`). Como `render.py:219` guarda `tema_clave = resolver_tema(...)`, el guion `dato` —molde `nadie_te_enseno`— escribía `pizarra_acrilica` y el `grep "consola_$variante"` fallaba igual con la ruta arreglada. El paso fija ahora el tema con `--tema "$tema"` y pide la clave real: prueba la variante, no la heurística de sugerencia del molde, que se retoca seguido.

9. **Un paso de CI se puede verificar sin renderizar nada.** Extraído el `run:` del YAML con PyYAML, corrido el troceado de `variante:tema:guion` en bash, y resuelto el tema de cada guion con `resolver_tema` en Python: **5/5 variantes** con ruta viva, clave coincidente y bandera `--tema` existente en `cli.py`. Lo único que sigue necesitando un render es lo que se mira en el MP4 (durations y `test -f`).

10. **Queda un hueco del mismo tamaño, con causa identificada y sin tocar.** Para un dibujo con reloj físico usado de ancla, `ancla_en_arranque()` hace `vivo(0.0)` pero deja `pose_final = 1.0`; en el paso 1, `_trazar_dibujo` (`escena.py:1849`) copia `previo.pose_final` creyendo que el recorrido ya se vio, y la pelota aparece caída sin haber caído. Arreglarlo exige una marca «recorrido hecho» y retoca el ritmo de proyectil, resorte y carrera — tres formatos ya juzgados a ojo — así que se reporta, no se cambia a ciegas.

11. **Con cuatro días de árbol sin comitear, el `HEAD` es el único testigo de qué estaba roto de verdad.** Antes de tocar nada se comparó disco contra `git show HEAD:`: el pie de la lámina todavía llevaba el 📌 literal (`HEAD:carrusel.py:595`), `pista_del_acertijo` no existía en esa versión y `pruebas/test_zoom_continuo.py` no estaba en git (Lección 66, hallazgo 13). O sea que los hallazgos 1, 2 y 3 de la auditoría estaban vivos y su arreglo es de esta sesión, no heredado. Sin esa comparación se reporta cualquiera de las dos mentiras: «ya estaba hecho» o «esto sigue pendiente».

12. **Tres pruebas rojas no eran código: eran el caché de rótulos.** `ResorteLimiteVivoTest` marcaba el choque `('k = 200 N/m', 'DEFORMACIÓN PERMANENTE')` en `cuaderno_del_profe` y daba verde con el MISMO código desde otra carpeta. La diferencia era `media/texts`: medido con una sonda idéntica, el mismo rótulo de 24,15 pt salía `4,894 × 0,321` en el árbol sucio y `4,106 × 0,343` en el limpio — letras más anchas y bajas, las de una familia de reemplazo. Y `manimpango.list_fonts()` confirma que «Shadows Into Light Two» **no existe en el sistema**: aparece solo después de `registrar_fuentes()`. Cualquier proceso que pintó texto sin registrar dejó su SVG en el caché, y de ahí en adelante ese ancho se reusa (el motor ya advierte lo mismo con los vacíos: «si el archivo existe, lo reusa sin revisarlo»). Movido `media/texts` a la Papelera, la misma prueba pasó sin tocar una línea. `descartar_letras_vacias()` no lo cubre: saca solo los SVG sin un `<path>`, no los dibujados con la tipografía equivocada. El render del video sí está protegido (`render.py:134` llama a `exigir_fuentes()`, que falla ruidoso), pero el caché es el mismo `media/texts`: un proceso que pintó antes de registrar deja ahí su SVG y el siguiente —aunque sea un render de verdad— lo reusa con el ancho de la letra de reemplazo.

13. **El semáforo nuevo rompió una prueba de punta a punta, y el arreglo estaba aguas arriba del test.** `test_los_tres_temas_dejan_un_yaml_con_los_campos_vivos` exige cero pendientes, y el cliente falso escribía «ρ = 1000 kg/m³»: ρ (U+03C1) no tiene glifo en los cuatro pesos, así que los dos pendientes eran ciertos. No se ensanchó el filtro del test ni se silenció el aviso: se agregó a `plantillas/ia/sistema.md:150` la regla de qué letras griegas imprimen (θ λ μ π χ ω Δ Λ Χ Ω) y el fixture se reescribió como «densidad 1000 kg/m³», que es lo que el modelo debe devolver con esa regla en el prompt. El `\rho` del campo `tex` queda intacto: esa vía es LaTeX (`MathTex`, `componentes.py:642`) y ya se publica así en `guiones/archivados/paes_2026-11-29/ocho_veces_mas_pesado.yaml:25`.

**Estado:** bloque P1 terminado, verificado y comiteado en `feat/dibujos-vista-y-mezcla` (`6b259de` el motor con sus pruebas y el CI; `1a7500f` las plantas de las parejas 5 y 6), con las pruebas que lo sujetan — `pruebas/test_glifos_carrusel.py` (8), `pruebas/test_qc_glifos.py` (10), `pruebas/test_pista_acertijo.py` (6) y `GraficoFuncionSinSpoilerTest` (3) dentro de `pruebas/test_capas_y_zonas.py`, que pasó de 15 a 22. Cada una se vio roja primero por su motivo (glifo inexistente, pista filtrada, marcas a la vista). El paso del CI quedó simulado en bash y en Python, sin render. Suite certificada contra el archivo redirigido: **1713 pruebas, OK, exit 0, 287,9 s** (eran 1682 antes de este bloque: +31 pruebas nuevas).

**Pendiente:** (a) decidir si `torta`, `venn`, `circulo_trig`, `solido` y `optimizacion_en_vivo` también plantean tapados —todos muestran su pose final bajo el enunciado y ninguno tiene reloj—; (b) el `pose_final` del punto 10; (c) reescribir el `2ˣ` del nocturno 01 y los `σ τ ζ ⟹ ∪ ∩` de los guiones archivados si vuelven a publicarse; (d) medir qué hace Manim con esos caracteres —el saneador es de PIL y la ruta del video usa Pango, que hace fallback de familias, así que puede salir otra letra en vez de cajita; no se aseguró nada al respecto—; (e) ver el efecto del ancla en un `-ql` (las 39 pruebas de `test_zoom_continuo.py` siguen sin MP4 que las juzgue).

