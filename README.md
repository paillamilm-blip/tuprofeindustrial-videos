# 🎬 tuprofeindustrial-videos · Motor de video (Sistema 2)

Convierte un ejercicio de **Matemática, Física o Ingeniería** escrito en un archivo de texto (un *guion*) en un
**video vertical 9:16** listo para TikTok, Reels y Shorts:

- 🎛️ **Sala de producción en tu navegador**: «Para hoy» te propone el video del día, lo apruebas en QC y se
  produce solo, con su kit para publicar. Sin usar la Terminal y solo en tu Mac.
- 🎓 **Dos públicos**: enseñanza media (1° a 4° medio) y universidad (1° a 4° año de Ing. Industrial, Civil
  Eléctrica y en Obras Civiles), con la malla de cada año.
- 📓 **Tu estilo por defecto es `consola_pasos`** (azul abisal + cian eléctrico, pasos numerados y panel de
  progreso). Los otros cinco de la familia oficial están en `plantillas/temas/`; los antiguos «Hoja de desarrollo»
  y «Pizarra nocturna» quedaron archivados y siguen disponibles pidiéndolos por su nombre.
- 🧮 **Animaciones con Manim**: las fórmulas (LaTeX) se transforman paso a paso, como en una pizarra.
- ✏️ **33 dibujos que se trazan solos**: gráficos con tangente y área en vivo, fuerzas, circuitos, péndulos y
  osciladores simulados, Mohr, vigas, engranajes, y piezas 3D que giran y se despiezan (tolva, tubería, eje).
  Se dibujan mientras suena ese paso. Lista completa: [docs/GUIA_GUIONES.md](docs/GUIA_GUIONES.md).
- 🎨 **Catálogo consolidado de 7 estilos oficiales**
  (`src/tpi_videos/plantillas/temas/`): **6 temas 1 a 1 para Instagram** (`consola_pasos` cian/`pov`,
  `consola_error` rojo/`tres_errores`, `pizarra_cuadriculada` morado/`mito_realidad`, `consola_reto` verde/`reto`,
  `consola_noche` ámbar/`dato_nocturno` y `pizarra_acrilica` azul/`nadie_te_enseno`) + **1 tema universal para TikTok**
  (`cuaderno_del_profe` en papel `#FBF6EA`, tinta negra `#000000`, herencia de pilar y `modo_tecnico: true`).
  Todos soportan Manim 2D y `motor: blender` 3D (`zonas_3d.py`), subtítulos unificados en `y=0.74` (máx. 3 palabras),
  `pausa_lectura: 1.5`, ducking `-20 dB`, `-14 LUFS`, efectos SFX por evento y render paralelo IG+TT (`--ambas-redes`).
- 🎬 **Motor híbrido (Fases 1–4)**:
  - **Visuales modulares (`escena_custom`)** en `src/tpi_videos/dibujos_custom/`: `circulo_unitario_trig`,
    `determinante_cuadricula`, `tapa_alcantarilla` y `velocimetro_derivada` (soporte `sin_marco: true`).
  - **Física 2D real (`simulacion_fisica`)** con **Pymunk** a 30 fps (`fisica.py`).
  - **Backend 3D headless (`motor: blender`)** con Blender (EEVEE + secuencia PNG, `render_3d.py` y `assets/3d/`)
    y overlay transparente `.mov` con canal alfa desde Manim.
  - **Compositor multicapa FFmpeg (`compositor.py`)**: mezcla `fondo_3d`, `broll:` (`gancho` o `fondo`),
    Manim transparente, `avatar:` con canal alfa en zona segura, voz `Charon`, cama musical y subtítulos ASS.
  - **Perfiles de duración (`perfil_duracion`)** (`corto`, `medio`, `desarrollo`) y **arranques 0–3 s**
    (`arranque`: `golpe_tachado`, `pantalla_dividida`, `accion_inmediata`).
- 🤯 **«Error típico» y stickers**: un paso muestra la forma equivocada y la tacha con una ✗ roja («¿Resuelves así?»).
  Los emojis 3D existen (`./tpi emojis`), pero los 6 estilos oficiales los traen apagados (`emojis: false`); lo único
  que se dibuja igual es el logo/mascota de la marca, que es identidad.
- 🗣️ **Voz sintética chilena** (manim-voiceover + voces neurales `es-CL`), sincronizada con cada animación.
- 💬 **Subtítulos estilo CapCut**: letra Bangers, pocas palabras y la que suena en amarillo (FFmpeg; Whisper
  cuando hace falta).
- 📦 **Kit de publicación**: portada (`portada.jpg`, sale sola con cada video) y, con IA, título, descripción y
  hashtags para cada red. La IA ya los escribe dentro del guion (`metadatos:`), y `redes:` permite un llamado,
  hashtags y caption propios de Instagram, TikTok y YouTube.

> Es el **Sistema 2** del ecosistema Tu Profe Industrial y es **100 % independiente de la web**: este repo es solo Python.

![Cuadros del ejemplo «error típico» en el estilo Hoja de desarrollo: gancho, error tachado, pasos, resultado y reto](docs/img/vista_previa.jpg)

```
guion .yaml ─► ./tpi revisar ─► Manim + voz ─► subtítulos ─► FFmpeg ─► salida/…/video.mp4 (1080×1920) + portada.jpg
```

---

## 1. Instalación (una sola vez, en tu Mac)

Abre la app **Terminal** y copia/pega estos bloques, uno a la vez.

**a) Descargar el repo**

```bash
cd ~/Downloads
git clone https://github.com/paillamilm-blip/tuprofeindustrial-videos.git
cd tuprofeindustrial-videos
```

**b) Instalar todo** (Homebrew, FFmpeg completo, LaTeX, Python 3.12, Manim, voz, Whisper y el panel)

```bash
./scripts/instalar_mac.sh
```

- Tarda entre 10 y 25 minutos la primera vez. Te pedirá **tu contraseña del Mac** (al instalar LaTeX).
- Puedes repetirlo cuando quieras: lo que ya está instalado se salta.
- Al final ejecuta `./tpi doctor`, que revisa todo. Si algo sale con ❌, sigue la flecha amarilla.
- Si todo está bien, deja en tu Escritorio el ícono **«Panel Tu Profe Industrial»** (la primera vez se abre
  Finder para mostrártelo).

## 2. El panel de control (lo más fácil)

<img src="src/tpi_videos/assets/icono/panel.png" alt="Ícono del panel: cuadrado azul con un engranaje amarillo y un ▶ rojo" width="88" align="right">

Abre el panel con **doble clic en el ícono «Panel Tu Profe Industrial»** de tu Escritorio (el cuadrado azul con
el engranaje amarillo), o desde la Terminal:

```bash
cd ~/Downloads/tuprofeindustrial-videos && ./tpi panel
```

¿No encuentras el ícono? `./tpi icono` lo crea de nuevo y abre Finder con el ícono marcado. Tip: arrástralo al
lado derecho del Dock (junto a la papelera) y lo abres con un clic.

Se abre en tu navegador, en `http://127.0.0.1:8765`. **Solo funciona en tu Mac**: nadie más puede entrar,
ni siquiera desde tu WiFi. Deja abierta la ventana de la Terminal mientras lo usas; para cerrar el panel,
cierra esa ventana (o presiona `Control + C`).

El panel tiene **tres pestañas**:

![Cola de Producción: «Para hoy» con tres guiones de 3° medio, uno por materia, y la cola debajo](docs/img/panel_cola.png)

| Pestaña | Para qué sirve |
|---|---|
| **Sala de producción** (`/cola`, una sola pantalla) | Arriba, el título con el resumen («1 produciendo · 2 en espera · 5 listos») y un botón **Producir videos**. Debajo, una lista: **Produciendo ahora**, **En espera**, **Con problemas** y **Listos**. Cada video muestra sus cuatro etapas (**Guion, Animación, Video y Kit**), cada una con su porcentaje y un check verde cuando termina; si algo falla, la etapa se marca en rojo. Un clic en un video abre su detalle. Cada video lleva un **tacho**: en los que esperan o fallaron, **quita el video de la cola** (los archivos que ya salieron no se tocan); en los **listos**, **envía el video y sus archivos a la Papelera** (se recupera desde Finder). Siempre pide confirmación. Si hay guiones por aprobar, aparece un aviso que lleva a QC; **Idea para hoy** (los tres guiones del día) queda plegada abajo. |
| **Aprobar guiones** (`/qc`, una sola pantalla) | Un guion a la vez, con «1 de 3», flechas para moverte y «Ver la lista». Arriba, la insignia de su materia, el título y unos **chequeos con check** (guion válido, texto para la voz, título y hashtags, estilo listo, dudas de la IA: verde = bien, ámbar = mira esto, rojo = corrige). Luego, **lo que dice la voz** y el **estilo del video** en una línea con **Cambiar**. Contenido y herramientas, «Para redes» y «Detalles técnicos» están plegados. Abajo, siempre a la vista: **Borrar guion** (lo manda a la Papelera; se recupera desde Finder; no disponible si ya está en la cola), **Rechazar o editar** y **Aprobar y enviar a la cola**. |
| **Herramientas** (`/avanzado`, una sola pantalla) | Cinco tarjetas y nada más: **Crear a mano** (Un video, Lote de 3 y el editor Paso a paso), **Cola por lotes** (reanudar, reintentar, descartar), **Mis videos** (con su kit), **Estilos visuales** y **Ajustes** (clave de Gemini, voz, marca y el chequeo del equipo). Tocas una y se abre sola, con un botón para volver. Las rutas de antes (`/crear`, `/videos`, `/estilos`, `/ajustes`…) siguen funcionando y abren directo su herramienta. |

![Aprobación de Guiones (QC): la lista con insignias y Vista Previa Rápida, y la ficha con el estilo sugerido](docs/img/panel_qc.png)

Dentro de **Avanzado → Crear a mano**:

- **Un video:** escribes el enunciado o la idea y al lado ves cómo va quedando armado (familia, molde, estilo
  sugerido, voz, duración, gancho y rodaje). Cada pieza dice **por qué** está así y tiene su **«cambiar»**.
- **Lote de 3:** escribes el tema y aprietas **«Crear los 3 videos»**. La IA reparte los ángulos y las dificultades.
- **Paso a paso:** Ideas, Escribir con IA (texto, foto o PDF), Abrir un guion o Empezar en blanco. El guion se edita
  en tarjetas, con cada fórmula dibujada tal como saldrá en el video.

**📦 Kit de publicación:** la **portada** y, con IA, el **título, la descripción y los hashtags** para YouTube
Shorts, TikTok e Instagram Reels, con botones para copiar. Si el guion ya trae `metadatos:` (la IA los escribe
siempre), se usan tal cual; si trae `redes:`, cada plataforma usa su propio llamado, hashtags y caption. Sin
clave de Gemini se arma con una plantilla. Además, cada video deja una **`portada.jpg`** junto al `.mp4` (el
final del gancho, entre los segundos 2 y 4). Desde la Terminal:
`./tpi publicar salida/mi-video/mi-video.mp4`.

Todo lo que hace el panel lo hacen los mismos comandos `./tpi` de las secciones siguientes: puedes usar los dos.

## 3. Tu primer video desde la Terminal

```bash
cd ~/Downloads/tuprofeindustrial-videos
./tpi crear guiones/ejemplos/fisica_caida_libre.yaml --borrador --abrir
```

`--borrador` hace una versión rápida en calidad baja para revisar. Cuando te guste, crea la versión final:

```bash
./tpi crear guiones/ejemplos/fisica_caida_libre.yaml --abrir
```

El video queda en `salida/fisica-caida-libre/fisica-caida-libre.mp4`, junto a un `.srt` con subtítulos
para subir a YouTube.

## 4. El día a día: un video al día

**En el panel (lo recomendado):**

1. Abre el panel: queda en **Cola de Producción**.
2. En **«Para hoy»** elige el nivel y mira las tres opciones. Si quieres verla en movimiento, **Vista Previa Rápida**.
3. Toca **Crear este** en la que más te guste: se aprueba, entra a la cola y se produce sola.
4. Cuando aparezca en **Completados**, abre su kit, copia el texto y publícalo.

Si prefieres revisar a fondo antes, ve a **Aprobación de Guiones (QC)**, lee la ficha, cambia el estilo si quieres
y toca **Aprobar y Enviar a Cola**. Para tener siempre guiones de todos los niveles: `./tpi completar-niveles`
(sección 5).

**Desde un enunciado propio:**

1. **Consigue el guion.** Cuatro caminos:
   - **En el panel:** **Avanzado → Crear a mano → Paso a paso** → «Escribir con IA» (ver sección 2).
   - **Con IA, en un comando:** pásale el enunciado escrito, una **foto** o un **PDF** (ver sección 5). La IA
     resuelve el ejercicio y escribe el guion; con `--crear` también hace el borrador.
   - **Con Kiro:** pásale el enunciado en el chat y te entrega el guion en un Pull Request.
   - **Tú mismo:** crea uno desde la plantilla y ábrelo con TextEdit:
     ```bash
     ./tpi nuevo plano_inclinado --materia fisica
     open -e guiones/plano_inclinado.yaml
     ```
     (En TextEdit desactiva *Edición → Sustituciones → Comillas inteligentes*.)
2. **Revísalo** (duración, gancho, frases largas, símbolos que la voz leería mal):
   ```bash
   ./tpi revisar guiones/plano_inclinado.yaml
   ```
3. **Crea el borrador**, míralo, ajusta el guion y repite. Al final, crea la versión final (sin `--borrador`).

Cómo escribir un buen guion (con ejemplos de LaTeX): **[docs/GUIA_GUIONES.md](docs/GUIA_GUIONES.md)**.

### Emojis y «error típico» en el guion

```yaml
gancho:
  texto: "¿Resuelves así?"
  tex: '(x + 5)^2 = x^2 + 25'     # una fórmula bajo la pregunta (opcional)
  emoji: "🚨"                      # emoji 3D que aparece con un salto (opcional)

pasos:
  - nota: "Error típico"
    tex: '(x + 5)^2 = x^2 + 25'
    voz: "El error es elevar cada término por separado."
    error: true                    # se tacha con una ✗ roja; el paso siguiente muestra la forma correcta
```

- Los emojis van en su campo `emoji:` (en el gancho, los pasos, el resultado, la verificación, el reto y el
  cierre), nunca dentro de `texto` o `voz`. Lista: `./tpi emojis`.
- **Tus propias imágenes:** guarda un PNG con fondo transparente en `mis_ajustes/stickers/` (por ejemplo
  `mascota.png`, o súbelo en el panel: Ajustes → Tus stickers) y escribe `emoji: mascota`. En el `cierre`
  reemplaza al engranaje de la marca. El `emoji:` de la marca (tu logo) va además arriba, en la cabecera
  de todo el video.
- Ejemplo completo: `guiones/ejemplos/matematica_error_binomio.yaml`. La IA (`./tpi redactar`) también
  elige emojis y agrega un error típico cuando existe uno famoso — y un dibujo (gráfico, fuerzas o circuito)
  cuando el ejercicio lo pide. Para verlo en pantalla: `./tpi crear guiones/ejemplos/visuales_tres_tipos.yaml`.

## 5. Redactar guiones con IA (Gemini)

**Una sola vez:** crea tu clave gratis en [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
(botón *Create API key*), cópiala y guárdala (o pégala en el panel: Ajustes → Clave de Gemini):

```bash
./tpi clave
```

La clave queda en el archivo `.env` de esta carpeta, solo en tu Mac: nunca se sube a GitHub.

**Cada vez:**

```bash
./tpi redactar "Un bus viaja a 72 km/h constantes. ¿Cuántos minutos tarda en recorrer 18 km?" --crear --abrir
```

También acepta un archivo: una foto del libro o de la pizarra (`.jpg`, `.png`, `.heic`), un `.pdf` o un `.txt`.
Hay ejemplos en `enunciados/ejemplos/`:

```bash
./tpi redactar enunciados/ejemplos/matematica_escalera_pitagoras.txt --crear --abrir
./tpi redactar ~/Desktop/foto_ejercicio.jpg --nivel "1° medio"
```

Qué hace por dentro:

1. **Gemini resuelve el ejercicio** y escribe el guion siguiendo las reglas de `docs/GUIA_GUIONES.md`.
2. **El motor lo revisa:** compila cada fórmula con LaTeX y aplica las reglas de `./tpi revisar`.
3. **Gemini lo revisa de nuevo como profesor revisor**: rehace los cálculos por su cuenta.
4. Si algo falla, **se lo devuelve para corregir** (hasta 2 veces). Lo que no logre arreglar queda anotado
   al inicio del guion, junto con los supuestos que hizo.

> ⚠️ **La IA puede equivocarse.** Mira siempre el borrador y revisa la matemática antes de publicar.

Opciones útiles: `--materia fisica`, `--nivel "técnico en electricidad"`, `--nombre mi_guion`,
`--sin-revision` (más rápido, sin la segunda revisión) y `--modelo` (por defecto `gemini-3.8-flash`, que
funciona con la cuenta gratuita).

### ¿De qué hago mi próximo video? 3 ideas y eliges

No tienes que partir con el ejercicio listo. Escribe un tema y Gemini propone **3 ideas distintas** (un error
típico, una aplicación real, un dato curioso), pensadas para frenar el scroll, cada una con su gancho, el
ejercicio con números, el nivel, **la dificultad** y la duración que se promete y después se cumple:

```bash
./tpi ideas "Teorema de Pitágoras"
```

Las tres ideas salen en **distinta dificultad** (Fácil, Media, Difícil): fácil es una sola fórmula con números
redondos, media el ejercicio estándar de prueba, difícil un paso más de lo esperado o una trampa. La dificultad
**no es el curso** (eso sigue siendo `--nivel`): es qué tan hondo llega el ejercicio. Si este mes quieres una
serie de un solo nivel, mándalo tú con `--dificultad facil` (o `media`, `dificil`) en `ideas`, `producir` o `lote`.

Cada idea trae además un **molde** (la estructura del video: `mito_realidad`, `tres_errores`, `pov`, `reto` o
`nadie_te_enseno`) y **de 3 a 5 ganchos alternativos**. El primero es el recomendado y es el que llega al video;
los otros quedan guardados para probarlos.

Aparecen numeradas. Escribe `1`, `2` o `3` para hacer ese video, `[Enter]` si ninguna te convence (pide otras
3 sin repetir las que ya viste) o `q` para salir. Si solo quieres leer las ideas: `./tpi ideas "Porcentajes" --sin-video`.

Al elegir, el motor hace **todo solo** (es lo mismo que `./tpi producir`):

1. Resuelve el ejercicio y escribe el guion, con las tres revisiones de arriba. **El gancho de la idea que
   elegiste llega al video tal cual**: la IA no escribe otro. **La duración prometida también se cumple**:
   si la tarjeta decía ≈45 s y el guion se estira a 60 s, el motor lo manda a achicar (menos pasos, frases
   más cortas) y, si no cabe, te lo avisa antes de renderizar.
2. Crea el **video final** (o el borrador con `--borrador`).
3. Arma el **kit de publicación** (portada + título, descripción y hashtags).

```bash
./tpi producir "Un electricista apoyará una escalera a 1,5 m de la pared para llegar a 4 m de altura. ¿Qué largo mínimo necesita?" --materia matematica --nivel "técnico en electricidad" --abrir
```

Sirven las mismas opciones de `crear` y `redactar`: `--borrador`, `--estilo consola_dato`,
`--voz es-CL-CatalinaNeural`, `--sin-kit`, `--sin-revision`, y `--segundos 45` para exigir la duración
de la tarjeta (el panel lo pasa solo al presionar «Hacer este video»).

**En el panel es todavía más fácil:** **Avanzado → Crear a mano → Paso a paso → Ideas**. Escribes el tema (o tocas uno sugerido, como
*Ley de Ohm* o *Caída libre*), ves las 3 tarjetas, presionas **«Otras 3 ideas»** si no te convencen y en la que
eliges presionas **«Hacer este video»**. Ahí mismo ves el avance: el guion, el video y el kit.

### Dato, mito, error o ejercicio

No todo video tiene que ser un ejercicio. En Estudio elige **Qué enseña** (dato, mito, error o ejercicio) y escribe qué aprenderá la persona; la IA escribe el guion para eso, sin cálculos de relleno. Un dato o un mito puede cerrar con una conclusión en palabras. Las herramientas de la explicación (contador de pasos, resumen de fórmulas, colores, énfasis) se sugieren solas y se cambian con «Cambiar», sin tocar el estilo. Detalles en `docs/GUIA_GUIONES.md`, sección 7b.

### Probar los ganchos antes de grabar el video entero

El gancho es lo que decide si el video se ve o se pasa de largo. En vez de grabar 45 s para descubrirlo, el
motor renderiza **solo la cabecera y el gancho** de cada alternativa (unos 4 s por clip, calidad de borrador):

```bash
./tpi ganchos guiones/ejemplos/moldes_virales.yaml
```

Quedan en `salida/ganchos/<título>/gancho-1.mp4`, `gancho-2.mp4`… con un `clips.json` que dice qué gancho es
cada uno. Los ves, eliges el que más frena el pulgar y lo dejas fijo en el guion:

```bash
./tpi ganchos guiones/mi_guion.yaml --elegir 2
```

El elegido pasa a ser el gancho del guion y los demás quedan como alternativas. En el panel es el botón
**«Probar ganchos»** de cada tarjeta: los clips aparecen ahí mismo y **«Usar este»** deja ese gancho listo para
«Hacer este video». Con `--sin-voz` los clips salen sin internet, para revisar solo el texto.

### Hacer los 3 de una sola vez (el lote)

Si ninguna idea sobra y quieres la semana cubierta de una pasada, usa **Avanzado → Crear a mano → Lote de 3**: un
campo, el botón **«Crear los 3 videos»** y a otra cosa. O, debajo de las tarjetas de Paso a paso → Ideas, el mismo
botón. En la Terminal:

```bash
./tpi lote "Porcentajes"
```

El motor busca las 3 ideas, y de cada una hace el guion revisado, el **video final** y su kit de publicación.
Salen **de uno en uno** (los tres videos pelearían por la misma máquina), así que son unos **9 minutos**: lo
dejas corriendo y vuelves. Al final ves la tabla, con ✅ el que salió, ⚠️ el que quedó con avisos por revisar y
❌ el que no pudo.

**Si una idea falla, el lote no se detiene:** sigue con las siguientes y guarda lo que alcanzó a salir. Cuando el
fallo es de los que se arreglan esperando (Gemini saturado o el servicio caído), el video queda **pendiente** y el
motor espera sin rendirse: 60 s, luego 2 min, 5 min y cada 5 min mientras el proceso viva. Con `--espera 0` lo deja
pendiente sin esperar. Un guion con avisos pendientes no cuenta como fallo: el video sale igual y lo revisas en el
panel.

Cada video guarda su avance y sus hitos (guion, video, kit) en una **cola** en `salida/.cola/`, así que si la IA se
cae, cierras el panel o se corta el render, **no pierdes lo ya hecho**:

- En el **panel**, **Cola de Producción** muestra cada video en su columna (Pendientes, En renderizado, Completados)
  con su barra y su fase, y **Avanzado → Cola detallada por lote** permite reanudar, reintentar o descartar. Al reabrir
  el panel, lo que quedó a medio hacer se marca «interrumpido» y lo que esperaba a la IA **se reanuda solo**.
- En la **Terminal**, `./tpi lote --reanudar` retoma el lote pendiente con los mismos ajustes guardados, sin volver a
  pedirle las ideas a Gemini y sin repetir el guion, el video o el kit que ya salieron.

Sirven las mismas opciones de `producir` (`--borrador`, `--estilo`, `--voz`, `--sin-kit`, `--sin-revision`) más
`--evitar "título"` para no repetir ideas que ya viste, `--dificultad media` si los tres videos van a ser del
mismo nivel y `--workers 2` para hacer dos videos a la vez (usa dos núcleos). Con guiones ya escritos,
`./tpi lote guiones/a.yaml guiones/b.yaml --solo-encolar` los deja en la cola sin producirlos (es lo que hace
el botón «Aprobar» de QC).

> 💡 Las ideas usan lo que el motor ya sabe dibujar (los 33 dibujos, incluidas las piezas 3D y las simulaciones).
> Si el ejercicio se entiende mejor con un dibujo, la idea lo pide sola. Y el dibujo **acompaña cada paso**: el mismo dibujo vuelve en cada paso que se puede ver, mostrando lo que dice esa voz (por ejemplo, la lata en 3D: la base, luego el volumen y al final las tapas y el manto separados). Para ver qué guiones tienen pasos sin su dibujo: `python3 scripts/dibujos_que_faltan.py`.

### Dos públicos: enseñanza media y universidad de ingeniería

El canal hace Matemáticas, Física e Ingeniería para dos públicos:

- **Enseñanza media:** 1° a 4° medio.
- **Universidad:** 1° a 4° año de **Ingeniería Civil Industrial**, **Ingeniería Civil Eléctrica** e **Ingeniería en
  Obras Civiles**. Desde 3° año, Ingeniería tiene ramos propios de cada carrera.

Los ramos y temas de cada nivel están en `src/tpi_videos/plantillas/malla.yaml`. Si tu universidad usa otros, copia
ese archivo a `mis_ajustes/malla.yaml` y edítalo. Cuando el nivel es universitario, la IA escribe el ejercicio de un
ramo de ese año, no uno de media.

«Para hoy» (en Cola de Producción) te propone tres guiones del mismo nivel, uno por materia. Si a un nivel le falta
una materia, toca **«Pedírselo a la IA»**, o completa todo desde la Terminal:

```bash
./tpi completar-niveles --simular                 # muestra lo que falta y qué escribiría
./tpi completar-niveles --publico universidad     # escribe hasta 3 (usa Gemini); repite para seguir
./tpi redactar "…" --nivel "3° año ingeniería" --carrera electrica
```

## 6. Comandos

| Comando | Qué hace |
|---|---|
| `./tpi panel` | Abre el panel de control en tu navegador (solo en tu Mac) |
| `./tpi icono` | Crea (o repara) el ícono del panel en tu Escritorio y te lo muestra en Finder |
| `./tpi doctor` | Revisa que todo esté instalado (agrega `--red` para probar también la voz y la clave de IA) |
| `./tpi redactar ENUNCIADO --crear` | La IA escribe el guion desde un texto, foto o PDF (y crea el borrador) |
| `./tpi pareja "CONTENIDO"` | Un contenido, dos videos: Instagram explicativo y TikTok de impacto |
| `./tpi redibujar GUION.yaml --paso N --tipo TIPO` | Cambia el dibujo de un paso usando la IA con los datos del ejercicio |
| `./tpi ideas "TEMA"` | La IA propone 3 ideas de video; eliges una y la hace completa (`--sin-video` solo las muestra) |
| `./tpi producir ENUNCIADO` | Del enunciado al video final + kit de publicación, todo en un comando |
| `./tpi lote "TEMA"` | Los 3 videos de las 3 ideas en una sola pasada (guion + video final + kit de cada uno) |
| `./tpi completar-niveles` | La IA escribe los guiones que faltan para que cada nivel tenga las 3 materias (`--simular` para ver primero) |
| `./tpi ganchos GUION.yaml` | Prueba los ganchos alternativos del guion como clips cortos (`--elegir N` deja uno fijo) |
| `./tpi asesorar GUION.yaml [--aplicar]` | Asesor Visual IA: sincroniza gráficas con el relato, valida LaTeX y audita espacio 9:16 |
| `./tpi asesorar-gancho GUION.yaml [--aplicar]` | Propone 3 ganchos 0–3 s, previsualiza y ejecuta Test en Mudo con Gemini Vision |
| `./tpi ab-gancho GUION.yaml` | Genera Variante B de 0–3 s reutilizando un solo render base (`--angulo`, `--broll`) |
| `./tpi validar-lote [--solo FILTRO]` | Blindaje pre-exportación: YAMLs, `tex:`, asesor visual, `cancelar:` y frescura de MP4 |
| `./tpi auditar VIDEO_O_GUION` | Audita un MP4 terminado, portada y guion contra las lecciones aprendidas |
| `./tpi metricas [--resumen \| --importar JSON]` | Registra, importa o resume la bitácora de métricas a 48 h (`salida/bitacora_metricas.csv`) |
| `./tpi clave` | Guarda tu clave de Gemini para `redactar` y el kit de publicación |
| `./tpi nuevo NOMBRE --materia fisica` | Crea `guiones/NOMBRE.yaml` desde la plantilla |
| `./tpi revisar GUION.yaml` | Revisa el guion sin crear el video |
| `./tpi crear GUION.yaml` | Crea el video final (1080×1920, 30 fps); admite `--asesorar`, `--kit`, `--carrusel`, `--musica` |
| `./tpi crear GUION.yaml --borrador` | Versión rápida para revisar (540×960) |
| `./tpi crear GUION.yaml --tema pizarra_cuadriculada` | Con otro estilo visual oficial (ver `./tpi temas`) |
| `./tpi crear GUION.yaml --ambas-redes` | Renderiza en paralelo Instagram y TikTok desde un único YAML |
| `./tpi crear GUION.yaml --voz es-CL-CatalinaNeural` | Otra voz (ver `./tpi voces`) |
| `./tpi crear GUION.yaml --voz silencio` | Sin voz y sin internet: para revisar el diseño |
| `./tpi crear GUION.yaml --sin-subtitulos` | Sin subtítulos quemados |
| `./tpi podar` | Borra cachés temporales viejos (dibujos 3D, voz, borradores de vista previa y trozos de Manim) para liberar espacio |
| `./tpi cuota` | Muestra cuánto te queda de la cuota gratuita de Gemini |
| `./tpi publicar VIDEO.mp4 [--carrusel]` | Kit de publicación: portada + título, descripción y hashtags (`--carrusel` añade 9 láminas y PDF) |
| `./tpi subtitular VIDEO.mp4` | Subtítulos estilo CapCut para **cualquier** video (por ejemplo, uno grabado por ti) |
| `./tpi temas` | Lista los estilos visuales (⭐ = el que se usa por defecto) |
| `./tpi pilares [--json \| --parametros]` | Lista los 6 pilares de contenido (color, IG, TikTok, objetivo, KPI) en solo lectura |
| `./tpi vista-previa --tema consola_reto` | 3 cuadros de muestra de un estilo, en segundos |
| `./tpi emojis` | Lista los emojis 3D y tus stickers |
| `./tpi voces` | Lista las voces en español |

Agrega `--abrir` a `crear` o `subtitular` para que el video se abra solo al terminar.

## 7. Personalizar la marca y el estilo

- **Lo más fácil:** en el panel, **Avanzado → Estilos visuales** (colores, letras, fondo, subtítulos) y
  **Avanzado → Ajustes y diagnóstico** (marca, voz y tu público). Cada estilo muestra una vista previa de 3 cuadros
  y en qué videos se sugiere.
- **Estilo de cada video (un solo lugar):** en el panel, **Aprobación de Guiones (QC)** → la ficha del guion →
  **Estilo del video**. El motor sugiere uno de los 6 estilos oficiales, en este orden (`sugerir_tema` en
  `src/tpi_videos/temas.py`): 1° el molde — Reto → `consola_reto`, Mito/realidad → `pizarra_cuadriculada`, 3 errores →
  `consola_error`, Dato Nocturno → `consola_noche`, «Nadie te enseñó esto» y POV → `pizarra_acrilica` /
  `consola_pasos`; 2° si el guion dibuja una pieza 3D → `pizarra_acrilica`; 3° si corrige un error sin molde →
  `consola_error`; 4° todo lo demás → `consola_pasos`. Elegir otro escribe `tema:` en el guion; volver al sugerido
  lo borra. Los nombres antiguos (Neón sobre reja, Pizarra de cine, Rotulador, Kraft y tiza, Plano azul, Cuaderno
  con sello, Pizarra nocturna, Neón cian) siguen vivos pero solo como archivo: se piden por su nombre, el motor ya
  no los sugiere.
- **En la Terminal:** `--tema` al crear le gana a todo. El `tema:` de `marca.yaml` solo se usa si no hay nada más.
- **`marca.yaml`** también define nombre, usuario (@), voz por defecto y frase de cierre. Su `tema:` es
  `consola_pasos`, así que los colores y subtítulos que hereda un guion sin `tema:` son los de ese estilo
  (cada uno de los 6 trae los suyos en su YAML y `mis_ajustes/` los puede sobreescribir).
- **Tus ajustes van en `mis_ajustes/`** (temas, fondos, stickers y cambios de marca). Git ignora esa carpeta:
  al actualizar el motor nunca se pierden ni chocan.

Así se ve el estilo original «Pizarra nocturna»:

![Cuadros del ejemplo de caída libre en el estilo Pizarra nocturna](docs/img/vista_previa_pizarra.jpg)

## 8. Dónde queda cada cosa

```
guiones/ejemplos/     8 guiones de ejemplo (uno por materia, «error típico», dibujos, moldes, motor vivo y sólidos 3D)
guiones/institucion/  guiones institucionales de la serie base
guiones/archivados/   guiones de semanas anteriores archivados
guiones/              tus guiones activos (y los que redacta la IA o guardas en el panel)
assets/               escenas 3D de Blender (3d/) y clips externos (broll/)
fuera_de_uso/         guiones retirados, por si quieres recuperar alguno
enunciados/ejemplos/  enunciados de prueba para ./tpi redactar
marca.yaml            identidad visual y sonora (y el estilo por defecto)
mis_ajustes/          tus temas, fondos, stickers, música, malla propia y ajustes del panel (no se sube a GitHub)
.env                  tu clave de Gemini (solo en tu Mac, no se sube)
salida/               videos, portadas, kits, la cola (.cola/), bitácora y aprobaciones de QC (no se sube a GitHub)
src/tpi_videos/       el motor (Python); panel en panel/, módulos acoplados en dibujos_custom/
pruebas/              181 archivos de pruebas automáticas (pytest)
docs/                 guía de guiones, reglas del motor (REGLAS_MOTOR_TPI.md), plan, análisis y specs
scripts/              instalar_mac.sh, generar_semana.py, sync_a_grilla.py, preflight_y_sync.py y utilidades
tpi                   lanzador de comandos
```

## 9. Problemas frecuentes

| Mensaje | Solución |
|---|---|
| `zsh: permission denied: ./tpi` | `chmod +x tpi scripts/instalar_mac.sh` |
| `No module named 'google'` o algo falla tras actualizar | Vuelve a ejecutar `./scripts/instalar_mac.sh` (instala lo nuevo) |
| `Falta instalar el panel de control` | `./scripts/instalar_mac.sh` (instala lo nuevo y no toca lo que ya tienes) |
| El panel no se abre en el navegador | Abre a mano `http://127.0.0.1:8765` (con la ventana de la Terminal abierta) |
| `El panel ya está abierto` | Ya hay un panel funcionando: usa esa pestaña del navegador, o cierra la otra ventana de la Terminal |
| No veo el ícono del panel (o no abre) | `./tpi icono` lo crea de nuevo y abre Finder con el ícono marcado. Si en Finder está pero no en el escritorio: clic derecho en el escritorio → desmarca «Usar pilas», o en Ajustes del Sistema → Escritorio y Dock → «Mostrar ítems», marca «En el escritorio». La primera vez el Mac puede preguntar: responde «Abrir» |
| `Falta la clave de Gemini` / `Gemini rechazó la clave` | `./tpi clave` (créala en aistudio.google.com/apikey) |
| `Llegaste al límite de uso de Gemini` | La cuenta gratuita tiene un límite por minuto y por día: espera y repite |
| `Falta LaTeX` | Cierra la Terminal, ábrela de nuevo y ejecuta `./scripts/instalar_mac.sh` |
| `Tu FFmpeg no puede dibujar subtítulos` | `brew install ffmpeg-full` (el `ffmpeg` normal de Homebrew ya no trae libass) |
| `No pude generar la voz` | Revisa internet. Alternativas: `--voz gtts` o `--voz silencio` |
| `parece que la fórmula está entre comillas dobles` | En el guion, escribe las fórmulas entre comillas **simples**: `tex: 'h = \frac{1}{2} g t^2'` |
| `No pude dibujar la fórmula` | Revisa el LaTeX (llaves `{ }`, comandos con `\`). Pruébala en overleaf.com |
| `No existe el tema «…»` | Revisa el nombre con `./tpi temas` (en el guion, en `marca.yaml` o en `--tema`) |
| `el emoji «…» no existe` | Elige uno de `./tpi emojis` o guarda tu imagen en `mis_ajustes/stickers/` |
| Algo inesperado | Repite con `./tpi --debug crear …` y comparte el mensaje con Kiro (en el panel: «Detalle técnico») |

## 10. Bueno saber

- **Tiempos** (medidos en las pruebas del sandbox, Linux de 8 núcleos, para ~1 minuto de video): borrador
  ~15–25 s, final ~40–50 s. En tu Mac pueden variar.
- **El panel** solo escucha en tu propio Mac (`127.0.0.1`) y solo muestra lo que está en `salida/` y tus
  stickers y fondos; nunca tu clave. Hace un video a la vez: mientras trabaja, el resto del panel sigue
  respondiendo y puedes cancelar.
- **Voz:** por defecto usa **Gemini TTS (`Charon`)** con entonación de profesor chileno cercano y respaldo automático entre modelos (`3.8-flash-tts` → `2.5-flash-preview-tts`); si no hay cuota, puedes usar `--voz edge` como respaldo temporal.
- **Estilos oficiales (7):** `consola_pasos`, `consola_error`, `pizarra_cuadriculada`, `consola_reto`, `consola_noche`, `pizarra_acrilica` y `cuaderno_del_profe` (los estilos históricos están archivados en `src/tpi_videos/plantillas/temas/archivo/`). Los carruseles de IG generan **9 láminas** (incluyendo el Formulario de Bolsillo, el Acertijo y el CTA por DM).
- **Música de fondo y entrega:** cama musical `motivado` al `0.12` por defecto (`marca.yaml`). La entrega oficial para publicación va en `~/Documents/tuprofeindustrial/Publicar/` (creada y validada con `scripts/generar_semana.py` y `scripts/sync_a_grilla.py`), nunca en el Escritorio.
- **Whisper** se usa cuando la voz no trae marcas de tiempo (`--voz gtts`, `tpi subtitular`). La primera vez
  descarga su modelo (~140 MB).
- **IA (Gemini):** con la cuenta gratuita, Google puede usar lo que envías para mejorar sus productos. Para
  enunciados de ejercicios no suele importar; no envíes datos personales de estudiantes. Cada guion usa
  entre 2 y 6 consultas; cada kit de publicación, 1.
- **Pruebas automáticas:** `pruebas/` contiene 181 archivos de tests (pytest) y GitHub Actions renderiza un video de
  ejemplo de verdad en Ubuntu, macOS y Windows. En Mac y Windows se saltan solas las pruebas que necesitan LaTeX.
- **Letras:** Montserrat, Comic Neue, Bangers, Cinzel, Caveat y Patrick Hand (SIL Open Font License) y
  Luckiest Guy (Apache 2.0). Licencias en `src/tpi_videos/assets/fuentes/licencias/`.
- **Emojis:** Noto Emoji 3D de Google (SIL Open Font License), en `src/tpi_videos/assets/emojis/`.
