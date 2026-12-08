---
inclusion: always
---

# Reglas del repo tuprofeindustrial-videos (Sistema 2)

- **Solo Python.** Stack: Python 3.11+ (el instalador usa 3.12), Manim Community Edition, manim-voiceover,
  Whisper, FFmpeg y LaTeX. Nada de Next.js, React, Node ni frontend en este repo.
- **El panel de control** (`src/tpi_videos/panel/`) es Python con NiceGUI: sin JavaScript ni HTML propios,
  sin Node ni npm. Escucha solo en `127.0.0.1` y ejecuta los comandos `tpi … --progreso-json` en procesos
  aparte (uno a la vez). Toda ruta que llega desde el navegador se valida (solo `guiones/`, `salida/`,
  `mis_ajustes/stickers` y `mis_ajustes/fondos`); nunca servir `.env`. Verificarlo con Playwright y capturas.
- **Lo propio del Mac** (`osascript`, `open`, `xattr`, `.command`) no se puede probar en el sandbox Linux:
  simularlo con comandos falsos que registren sus argumentos, y decir en la PR qué quedó sin probar en un Mac.
- **100 % independiente de la web (Sistema 1, Sistema-omicrom).** No compartir código, dependencias,
  credenciales ni despliegues con la web.
- **Usuario no técnico, español de Chile.** Textos de la CLI, errores y documentación en español claro.
  Trabaja desde la Terminal de su Mac en `~/Downloads/tuprofeindustrial-videos`: dar siempre bloques para
  copiar/pegar y no pedir que abra editores de código.
- **Entrega en rama nueva + Pull Request a `main`** (nunca push directo a `main`). Incluir en la PR los pasos
  para probar en el Mac y para actualizar:
  `cd ~/Downloads/tuprofeindustrial-videos && git checkout main && git pull origin main`
- **Verificar renderizando**, no solo revisando código: crear el borrador de los guiones de
  `guiones/ejemplos/` y mirar cuadros del video antes de abrir la PR.
- **No romper el estilo original:** con `--tema pizarra_nocturna --voz silencio --borrador`, los ejemplos
  antiguos deben salir idénticos cuadro a cuadro a los de `main`. Comparar con `PYTHONHASHSEED=0` en ambos
  lados (`TransformMatchingTex` recorre conjuntos y el orden de dibujo cambia entre procesos).
- **Estilo de cada video: una regla y un lugar.** La regla vive solo en `temas.py` (`sugerir_tema`): 1° el
  molde (salvo «Nadie te enseñó esto», que luce su materia) → 2° los dibujos (circuito→`plano_azul`, piezas industriales→`plano_noche`) → 3° si corrige un error
  (`cuaderno_con_sello`) → 4° la materia (matemáticas→`pizarra_nocturna`, física→`neon_cian`,
  ingeniería→`plano_noche`) → 5° el `tema` de `marca.yaml`. El `tema:` del guion (lo que se eligió) le gana a la
  sugerencia, y `--tema` en la Terminal le gana a todo (`resolver_tema`). En el panel el estilo se elige **solo**
  en la ficha del guion en Aprobación de Guiones (QC), que escribe o borra la línea `tema:` (`qc.cambiar_estilo`).
  No agregar otros selectores de estilo. Nunca crear ni modificar los YAML de `plantillas/temas/` para esto. Todo
  campo nuevo del guion o del tema es opcional. Lo que personaliza el usuario va en `mis_ajustes/` (ignorado por Git), nunca en
  archivos del repo.
- **Guiones:** `texto`/`tex` es lo que se ve y `voz` lo que se escucha; fórmulas LaTeX entre comillas simples.
  Los emojis van solo en el campo `emoji:` (nunca en `texto` ni `voz`).
- **Nunca subir videos ni audios** (`salida/` está en `.gitignore`).
- **Secretos:** la clave de Gemini vive solo en `.env` (ignorado por Git, permisos 600) o en la variable
  `GEMINI_API_KEY`. Nunca imprimirla, registrarla ni pedirla por el chat: el usuario la guarda con `./tpi clave`.
- **IA (`tpi redactar`):** las instrucciones del modelo están en `src/tpi_videos/plantillas/ia/`. La IA
  devuelve datos en un esquema JSON fijo (nunca código) y todo guion pasa por las validaciones del motor.
  Probar cambios con un servidor falso de Gemini (`GOOGLE_GEMINI_BASE_URL`) si no hay clave disponible.
- **Dos públicos:** enseñanza media (1° a 4° medio) y universidad (1° a 4° año de Ing. Civil Industrial, Civil
  Eléctrica y en Obras Civiles). Los niveles y las carreras viven en `niveles.py` (única fuente; el nivel del guion
  sigue siendo texto y se lee con `niveles.normalizar`). Los ramos de cada nivel, en `plantillas/malla.yaml` (o
  `mis_ajustes/malla.yaml`). `carrera` es opcional en el guion. En niveles universitarios, `redactar` agrega la
  pista de la malla: no escribir ejercicios de media para la universidad.
- **Documentación al día con cada fase:** `README.md` (uso), `docs/GUIA_GUIONES.md` (campos del guion y los 33
  dibujos), `docs/PLAN.md` (arquitectura y hoja de ruta), `DESIGN.md` (piel del panel: tokens de `PIEL`) y
  `docs/ANALISIS_TECNICO.md` (cifras medidas, no estimadas). `docs/ANALISIS_TECNICO.html` se genera con
  `python3 scripts/doc_a_html.py docs/ANALISIS_TECNICO.md docs/ANALISIS_TECNICO.html` (no editarlo a mano).
  `docs/ESTUDIO_VISUAL_MATEMATICAS.*` es una observación fechada: no se reescribe sin observar de nuevo.
  Cada fase nueva deja su diseño y su plan en `docs/superpowers/`.
- **Lecciones aprendidas y reglas de oro de producción:** ver `GEMINI.md` (reglas vivas obligatorias) y `LECCIONES_APRENDIDAS.md` (bitácora completa hasta Lección 73). En particular:
  1) Voz siempre Charon (Gemini TTS) con fallback multi-modelo;
  2) Rotación estricta entre los 5 temas (sin videos consecutivos iguales);
  3) Cámara quieta obligatoria en álgebra;
  4) Símbolos Unicode `√` y `²` en campos `texto:`, LaTeX en `tex:`;
  5) Rótulo de cabecera temático (nunca nombres de materiales como ACRÍLICO) y títulos con salto de línea bajo `PAES M1:`;
  6) Cero precios ni teléfonos hablados (embudo al WhatsApp de la bio).
