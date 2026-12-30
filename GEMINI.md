# Estándar de Animación Visual y Prueba del Mudo — @tuprofeindustrial

Este archivo define las reglas obligatorias e inquebrantables de pedagogía visual, diseño y producción para todo contenido generado en este repositorio.

---

## 1. Principio Rector: Superar la «Prueba del Mudo»
- **La animación es el profesor visual (demuestra, no decora):** Si un estudiante mira el video en **silencio absoluto (sin audio)**, debe entender visualmente el 100% de la explicación: qué problema se plantea, qué propiedad se aplica, cómo se transforma cada paso y cuál es el resultado final.
- **Prohibidas las fórmulas desnudas:** Ninguna ecuación puede quedar flotando sola en la pizarra sin su modelo visual completo y dinámico.

---

## 2. Los 6 Componentes Obligatorios de TODA Animación (Universal)

Sin importar la materia (álgebra, cálculo, geometría, física, ingeniería o estadística), toda animación debe portar sus 6 componentes explicativos:

1. **Marco de Referencia y Escala Real:** Ejes graduados con unidades ($X-Y$, tiempo, altura), límites de escala (`−∞`, `+∞`), orígenes y planos de referencia explícitos.
2. **Diferenciación Visual Dato vs Incógnita:** Lo conocido en color base; lo que se busca (incógnita) en color de alerta o con etiqueta explícita (`¿?`); el valor resuelto en color de éxito (`col.exito`).
3. **Zona o Estado Activo Delimitado:** La región matemática de interés debe estar físicamente resaltada (franja con rayado diagonal *hatching* en intervalos, área sombreada bajo la curva en integrales, caras activas en 3D).
4. **Guías Direccionales y de Sentido:** Flechas vectoriales de sentido, vectores de velocidad/fuerza rotulados o flechas sobre el eje que indiquen explícitamente hacia dónde fluye o se proyecta la solución.
5. **Puntos Críticos y Singularidades con Tratamiento Especial:** Vértices, raíces, puntos cerrados `[` vs abiertos `]`, apoyos o singularidades destacados con **halos concéntricos y etiquetas semánticas claras** (ej: `cerrado [`, `vértice (h, k)`).
6. **Rótulo Dinámico Flotante (Ecuación Viva):** Cartela matemática limpia con el valor o expresión formal de lo que se muestra (ej: `x ≤ -3`, `V = 8 m³`), que muta visualmente con cada paso.

---

## 3. Cinemática y Física del Movimiento en Toda Transformación
Los cambios de regla, signo o estado nunca deben ocurrir como un corte estático:
- **Inversión de signo o polaridad (ej: dividir por negativo):** Giro físico 3D de $360^\circ$ sobre el eje vertical (`Rotate(mob, angle=2*PI, axis=UP)`), escala al $140\%$ en color cian y destello radial brillante (`Flash`).
- **Errores y trampas:** Tacha cruzada en rojo + temblor sísmico (`Wiggle`).
- **Derivadas e integrales:** Tangente que se desliza mostrando la pendiente en vivo; área que se llena progresivamente.
- **Cuerpos 3D e ingeniería:** Rotación suave axonométrica, cotas y despiece rotativo (*exploded view*).
- **Vectores y fuerzas:** Descomposición proyectada viva sobre los ejes del plano.

---

## 4. Sincronización Léxica Dinámica Universal (`registrar_parte`)
- Toda función de dibujo debe asociar sus piezas a palabras clave del lenguaje mediante `dib.registrar_parte("palabra", mob)`.
- El motor (`_indicar_partes_del_dibujo`) detecta los *timestamps* de audio de la locución y resalta automáticamente (`Indicate` / pulso suave sobre la pieza, sin paneo de cámara — Lección 42) la pieza visual exacta en el milisegundo en que se pronuncia.

---

## 5. Estándar de Tipografía y Glifos Matemáticos
- **Prohibido el LaTeX crudo en textos:** Nunca imprimir textos literales como `\leq`, `\geq`, `\infty` o `\le`.
- **Usar siempre glifos limpios:** `≤`, `≥`, `−∞`, `+∞`, `≠`, `≈`, `∈`, `√`.
- **Toda expresión matemática, física o de ingeniería en lenguaje matemático (`tex:`):** Nunca escribir fórmulas, límites, integrales, derivadas, fracciones o ecuaciones en texto plano dentro de `enunciado.texto`, `gancho.texto` o `resultado.texto` (ej. prohibido `"Calcula lim (3x² + 5) / (2x² - 1) cuando x → ∞"` o `"f(x) = √(x - 3) / (x - 5)"`). Toda expresión matemática/física/ingeniería debe renderizarse en el campo `tex:` correspondiente (`enunciado.tex`, `gancho.tex`, `pasos[].tex`, `resultado.tex`) usando LaTeX limpio (`\lim_{x\to\infty} \frac{3x^2 + 5}{2x^2 - 1}`), dejando `texto:` solo para la consigna en palabras (ej. `"Calcula el límite:"`).

---

## 6. Posicionamiento Oficial de Marca y Regla de Precios (Embudo en 2 Capas)
- El término comercial único, obligatorio e invariable en historias, carruseles, web y copys es **«Tutorías personalizadas»** y **«Programa Intensivo de Ingeniería»**.
- Queda estrictamente prohibido utilizar expresiones genéricas como «clases particulares», «clases 1 a 1» o «tutorías 1 a 1».
- **Cero Precios Públicos en Redes (Lección 41 / Lección 7):** Queda terminantemente prohibido mostrar precios (`$20.000`, `$100.000`, `$600.000`, signo `$` + monto o `Valor:`) en videos, audio, subtítulos, portadas, láminas de carrusel, historias o comentarios fijados de TikTok e Instagram (evita penalización OCR/NLP por contenido comercial y protege la conversión por DM). Los valores se entregan exclusivamente en **Capa 2 privada** (mensajes DM/WhatsApp y sitio web oficial).
- **Cierre Hablado 100% Orgánico:** El cierre de `marca.yaml` y de los videos jamás vende ni menciona links/redes externas; usa gatillos algorítmicos puros (*Guardar para el examen + Compartir*).
- Foco académico activo post-PAES: **Matemática, Física e Ingeniería** (exámenes universitarios, nivelación «Cálculo Cero» y refuerzo de media).

---

---

## 7. Estrategia Dual de Canales (TikTok Blanco Limpio vs Instagram Consola)
El motor separa el **molde narrativo** del **tema visual** para maximizar el algoritmo de cada red social:

### A. TikTok (alcance masivo y curiosidad en 18–36 s)
- **Contenido ligado al reel del día:** el video de TikTok es un *«¿Sabías que…?»* del **mismo tema** del reel de Instagram, no un tema aparte. La idea se reconoce entre canales; lo que cambia es la profundidad (18–36 s en TikTok/Shorts —18–25 s en trucos mentales—; 40–108 s en Instagram/FB Reels según sea ágil o desarrollo).
- **Temas obligatorios (fondo claro siempre):** `cuaderno_del_profe` (hoja de desarrollo cuadriculada `#FBF6EA` modernizada con `Montserrat`, `0,82` y `ACENTO_CLARO`, oficial para moldes `tres_errores`, `mito_realidad`, `reto` y ejercicios de desarrollo en TikTok) y `pizarra_acrilica` (datos, física/ingeniería real, `nadie_te_enseno`).
- **El color se hereda del reel de Instagram:** se pide en `portada: estilo:` con la familia del par (`ambar`, `morado`, `rojo`, `verde`, `cian`) y el motor lo aplica al **video y a la portada** a la vez (acento, materias y resaltado del subtítulo). Nunca se copian los hex de la Consola sobre blanco: el oro `#F59E0B` da 2,05:1 y desaparece. `ACENTO_CLARO` en `temas.py` guarda la versión legible de cada familia (todas ≥4,5:1 sobre `#F8FAFC`, medido en `pruebas/test_acento_heredado.py`). Sin `estilo:` pedido, la pieza sigue el color de su propio tema.
- **Regla de los primeros 0.5 s:** Portada limpia en fondo claro con tres bloques grandes y legibles de lejos: pastilla de alerta, foco (la ecuación o el dibujo de la función) y **remate gigante**. Todo dentro del recorte 3:4 del perfil (filas 240 a 1680 de 1920): nada esencial por encima de la línea de corte y el `@` por debajo. Cero flyers oscuros, cero cajas recargadas.
- **Línea editorial:** Errores algebraicos universales (estilo 13k vistas) y cápsulas rápidas de *«¿Sabías que...?»* aplicadas a la vida real (matemática, física e ingeniería cotidiana).
- **Bio/Copy TikTok:** Prohibido poner números de WhatsApp o `@` de otras redes en la bio mientras la cuenta esté bajo 1.000 seguidores.

### B. Instagram Reels (Autoridad, Guardados y Conversión a Tutorías)
- **Temas oficiales Instagram (6, relación 1 a 1 con los moldes):** `consola_pasos` (`pov`), `consola_error` (`tres_errores`), `pizarra_cuadriculada` (`mito_realidad`), `consola_reto` (`reto`), `consola_noche` (`dato_nocturno`) y `pizarra_acrilica` (`nadie_te_enseno`). TikTok usa universalmente `cuaderno_del_profe`.
- **Línea editorial:** Contenido técnico en profundidad (PAES M1/M2 y Universidad), carruseles de 9 láminas con Slide 7 Formulario de Bolsillo, Slide 8 Acertijo y Slide 9 CTA por DM con palabra clave hacia **Tutorías Personalizadas** y **Programas de Nivelación e Intensivo de Ingeniería**.


### C. YouTube Shorts y Facebook (Activados 8 Diciembre 2026)
- **YouTube Shorts:** Reutiliza el render Consola (`consola_*`) o Pizarra Blanca junto al `.srt` automático generado por el motor; titular orientado a búsqueda SEO (ej. *"Cómo resolver X en 30 segundos"*) y enlace directo a web/WhatsApp en comentario fijado.
- **Facebook (Página + Reels):** Reutiliza los Reels de Instagram con copy orientado a **apoderados y universitarios** (incluyendo enlace directo a web/WhatsApp, sin penalización de link en grupos/página).

---

## 8. Estándar Canónico de Animación y Paso a Paso (Lecciones 38 y 39)
- **Marco TPI Intacto (Lección 38):** Mantener siempre tarjetas, bordes y marca (`ANCHO_UTIL = 7.6` en pizarra; `7.0` en hoja); animar internamente con código de color sincronizado (ecuación ↔ dibujo), piezas físicas móviles y prueba-error visual.
- **Paso a Paso Canónico (Lección 39):** En ejercicios de desarrollo (`consola_pasos` / `pizarra_acrilica`), mostrar fórmulas en **cascada vertical** (fórmula → reemplazo en color → resultado en caja verde), mantener el **diagrama fijo en la franja inferior estampando resultados parciales**, usar etiqueta compacta de etapa y cerrar con **tarjeta de RESUMEN** para maximizar guardados.

---

## 9. Reglas Vivas de Producción (Lecciones 70–73)
- **Cero cruces de plataforma (Lección 70):** un guion de IG nunca dice `"TikTok"` ni uno de TikTok dice `"Instagram"`/`"Reels"`; sin frases telegráficas (< 2 s).
- **Portadas IG minimalistas (Lección 71):** máximo 4 elementos dentro del recorte 3:4 (`badge`, titular gigante, pregunta y sello) sin cajas recargadas ni saltos de línea que partan expresiones.
- **Dirección visual pedagógica (Lección 72):** cero decoración, construcción progresiva, foco único, código de color consistente y cámara estable (`camara: quieta` en P1–P5).
- **Continuidad visual y escáner en vivo (Lección 73):** nunca desaparecer `visual:` ni mezclar `recta` con `grafico_funcion` entre pasos seguidos; si la voz explica signos, tramos o regiones (`> 0`, `< 0`), activar `movimiento: area` desde el Paso 1.
- **6 Parejas y Colores Nítidos:** sin fusionar moldes, cada pareja comparte color/tema entre IG y TikTok (`ACENTO_CLARO` sobre `pizarra_acrilica` en TikTok; negro profundo `#000000`/`#050505` en `consola_error`, oro `#F59E0B` en `consola_noche` oscuro y `#B45309` en pizarra). Ver tabla completa en `docs/GUIA_GUIONES.md` §12.
- **Aprovechamiento Dinámico de Espacio y Asesor Visual IA (`./tpi asesorar`):** las gráficas y animaciones solo entran en la escena donde el relato las nombra (y mutan de función/rango cuando se compara otra curva). Las escenas sin `visual:` ocupan el centro vertical pleno del lienzo 9:16 (incluyendo `mito_realidad` en cámara quieta, que expande/reacomoda sus casilleros según haya 1 bloque, 2 bloques o gráfica). Usa `./tpi asesorar <guion.yaml> [--aplicar]` para auditar y corregir sincronización narrativa, LaTeX puro y ocupación espacial con Gemini Vision + `hoja-contactos.jpg`.

---

## 10. Arquitectura híbrida del motor (Fases 1–4)
- **Perfiles de duración (`perfil_duracion`):** `corto` (18–36 s, apto para las 4 redes), `medio` (37–65 s) y `desarrollo` (72–108 s); tienen prioridad sobre el rango por defecto de `red`. Los ángulos (`^\circ`, `°`, `\text{rad}`) se excluyen del aviso de unidad faltante.
- **Zonas seguras unificadas:** `posicion_y: 0.74` entre `marca.yaml` y temas activos, respetando el 15 % superior y el 25 % inferior despejados, y `ANCHO_LEIBLE = 920` px en `portada.py`.
- **Visuales modulares y arranque 0–3 s (`arranque`):** `escena_custom` con `REGISTRO_DIBUJOS` y `dibujos_custom/` (`velocimetro_derivada`, `determinante_cuadricula`, `tapa_alcantarilla`), soporte de perforación con cota y halo en `poligono_regular`, y modos `golpe_tachado`, `pantalla_dividida` y `accion_inmediata`.
- **Física 2D y 3D real:** `simulacion_fisica` con Pymunk a 30 fps (`fisica.py`) y `motor: blender` headless (`render_3d.py` + `assets/3d/`) con overlay transparente de Manim.
- **Compositor multicapa (`compositor.py`):** mezcla en FFmpeg de fondo externo (`broll:` en modo `gancho` o `fondo`, o `fondo_3d`), Manim transparente, `avatar:` con canal alfa en zona segura, audio Charon, cama musical y subtítulos ASS. Si `broll.sintetico` es `true` o hay `avatar`, `publicacion.json` marca `requiere_etiqueta_ia: true`.
