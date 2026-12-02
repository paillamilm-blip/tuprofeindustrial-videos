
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
