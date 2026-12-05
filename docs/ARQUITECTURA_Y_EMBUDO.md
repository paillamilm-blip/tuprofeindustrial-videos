# 🏛️ Arquitectura del Motor y Embudo de Conversión — @tuprofeindustrial

Este documento reúne la **arquitectura técnica completa del motor de video (Sistema 2)**, sus diagramas de flujo y la **estrategia de conversión comercial dual** para transformar vistas orgánicas de TikTok, Instagram Reels y YouTube Shorts en alumnos particulares de Matemática, Física e Ingeniería (**$18.000/h**).

---

## 1. 🏗️ Arquitectura Global del Motor de Producción

El motor es un pipeline en Python autónomo e independiente de la web:

```mermaid
flowchart TD
    subgraph ENTRADA["1. Entrada y Validación"]
        IDEA["💡 Idea o Ejercicio PAES/Ingeniería"] --> REDACTOR["🤖 redactor.py / Gemini"]
        REDACTOR --> GUION["📄 guion.yaml (pydantic)"]
        GUION --> REVISION["🔍 revision.py (QC Pedagógico + Duración)"]
    end

    subgraph MOTOR["2. Renderizado Manim & Audio (100% Python)"]
        REVISION --> TEMAS["🎨 temas.py (Sugerencia 5 Formatos Oficiales)"]
        TEMAS --> MANIM["📐 escena.py (Manim Engine 9:16)"]
        MANIM --> VISUALES["📊 visuales.py + dibujos.py (33 Dibujos Vivos + 3D)"]
        MANIM --> SINCRONIA["⏱️ _indicar_partes_del_dibujo (Sincronía Voz-Pieza)"]
        GUION --> VOZ["🎙️ voz_gemini.py (Voz Charon es-CL + Fallback 4 modelos)"]
        VOZ --> PAUSAS["🤫 pausas.py (Silencio real en fórmulas)"]
    end

    subgraph POST["3. Postproducción y Productos Oficiales"]
        MANIM --> SUBTITULOS["💬 subtitulos.py (Whisper / CapCut Style Bangers)"]
        PAUSAS --> FFMPEG["🎬 postproduccion.py (FFmpeg: H.264, -14 LUFS, Faststart)"]
        SUBTITULOS --> FFMPEG
        FFMPEG --> SALIDA["📦 salida/<video>/video.mp4 (Frame 0 horneado)"]
        SALIDA --> PORTADA["🖼️ portada.py (portada.jpg automática)"]
        SALIDA --> CARRUSEL["🎠 carrusel.py (9 Láminas 4:5 + Zona Segura 3:4)"]
        SALIDA --> HISTORIAS["📱 historias.py (2 Marcos 9:16 + Zona Segura Meta 35%)"]
        SALIDA --> KIT["📝 publicar.py (Kit Multiplataforma + Comentario Fijado)"]
    end

    subgraph ENTREGA["4. Automatización de Publicación (scan.cjs)"]
        SALIDA --> DESTINO["📂 Documents/tuprofeindustrial/Publicar/"]
        PORTADA --> DESTINO
        CARRUSEL --> DESTINO
        HISTORIAS --> DESTINO
        KIT --> DESTINO
        DESTINO --> BOTS["🤖 Bots Semanales de TikTok e Instagram"]
    end
```

---

## 2. 🎯 Diagnóstico Cognitivo: Matriz de las 5 Identidades Oficiales

Para cumplir con la **Regla Anti-Clones** (cero repetición consecutiva de estilo visual en el feed), el motor diagnostica cada ejercicio según su naturaleza pedagógica:

```mermaid
flowchart TD
    EJERCICIO["📘 Ejercicio o Concepto"] --> DIAG{"¿Cuál es la naturaleza del aprendizaje?"}

    DIAG -- "Trampa frecuente del DEMRE / Falla del 80%" --> ERROR["🚨 1. CONSOLA ERROR<br/><b>Fondo:</b> Carbón (#0B0E14) / <b>Acento:</b> Rojo Carmesí (#EF4444)<br/><b>Efecto:</b> Cruz gigante + Wiggle sísmico + Rescate Verde<br/><b>Música:</b> Motivado tenso / Silencios dramáticos<br/><b>Emoción:</b> Alerta y rescate de puntos"]

    DIAG -- "Concepto contraintuitivo / Creencia popular falsa" --> MITO["🔮 2. CONSOLA MITO<br/><b>Fondo:</b> Obsidiana (#0B0E14) / <b>Acento:</b> Púrpura Cyber (#A855F7)<br/><b>Efecto:</b> Pantalla partida simultánea (Mito vs Realidad)<br/><b>Música:</b> Lofi misterio que resuelve<br/><b>Emoción:</b> Asombro y giro de perspectiva"]

    DIAG -- "Método estructurado / Algoritmo infalible" --> PASOS["⚡ 3. CONSOLA PASOS<br/><b>Fondo:</b> Azul Marino (#0B0E14) / <b>Acento:</b> Cian Eléctrico (#38BDF8)<br/><b>Efecto:</b> Pestañas (1)(2)(3) + Viaje de términos + Cámara activa<br/><b>Música:</b> Motivado tecnológico continuo<br/><b>Emoción:</b> Orden, claridad y maestría"]

    DIAG -- "Desafío viral / Pausa activa obligatoria" --> RETO["🏆 4. CONSOLA RETO<br/><b>Fondo:</b> Grafito (#0B0F19) / <b>Acento:</b> Verde Esmeralda (#22C55E)<br/><b>Efecto:</b> Tarjeta gigante + Cronómetro 3s + Incógnita oculta<br/><b>Música:</b> Tic-tac acelerado motivado<br/><b>Emoción:</b> Competitividad y necesidad de responder"]

    DIAG -- "Geometría, Sólidos 3D o Datos empíricos" --> PIZARRA["📐 5. PIZARRA ACRÍLICA<br/><b>Fondo:</b> Blanco Hielo (#F8FAFC) / <b>Acento:</b> Cobalto (#2563EB)<br/><b>Efecto:</b> Trazo tipo plumón Write + 3D girando + Cotas explícitas<br/><b>Música:</b> Lofi relajante de estudio<br/><b>Emoción:</b> Comprensión visual profunda"]
```

---

## 3. 💼 El Embudo de Conversión en Dos Capas (De Vistas a Alumnos Particulares)

Este modelo resuelve la contradicción entre el algoritmo viral y la venta de servicios de alto valor:

```mermaid
flowchart TD
    subgraph CAPA1["CAPA 1: DENTRO DEL VIDEO (100% Algoritmo y Retención)"]
        V_INICIO["0s: Gancho de Alto Impacto<br/>('¡El 80% cae en esta ecuación!')"] --> V_DESARROLLO["10-40s: Explicación Visual Viva Manim<br/>(Cero fórmulas desnudas + sincronía milimétrica)"]
        V_DESARROLLO --> V_CIERRE["40-50s: Activación de los 3 Gatillos Virales<br/>(CERO venta directa de clases en audio)"]
        
        V_CIERRE --> G1["🔄 1. COMPARTIR (Shares):<br/>'Mándale esto a tu compa PAES para que no pierda esta pregunta'"]
        V_CIERRE --> G2["🔖 2. GUARDAR (Saves):<br/>'Guarda este video para tu repaso antes de la prueba'"]
        V_CIERRE --> G3["💬 3. COMENTAR (Reto binario):<br/>'¿Te dio 3 o 12 días? Déjalo abajo a ver si entras a la U'"]
    end

    subgraph ALGORITMO["Impacto en Algoritmo TikTok / Reels / Shorts"]
        G1 --> VIRAL["🚀 Supera la cohorte de prueba (250 views)<br/>Escala a 2.000 - 50.000 reproducciones"]
        G2 --> VIRAL
        G3 --> VIRAL
    end

    subgraph CAPA2["CAPA 2: FUERA DEL VIDEO (Conversión Comercial a Clases $18.000/h)"]
        VIRAL --> ACCION_USUARIO["El estudiante abre la sección de comentarios para responder"]
        ACCION_USUARIO --> PIN["📌 COMENTARIO FIJADO (Lead Magnet Directo):<br/>'¿Quieres asegurar 800+ puntos en la PAES M1?<br/>Tutorías personalizadas intensivas de última semana.<br/>Escríbeme por interno (DM) o al enlace de mi perfil 📩'"]
        
        VIRAL --> STORIES["📱 HISTORIAS INTERACTIVAS (13:35 / 20:35 / 21:15):<br/>Story Quiz con encuesta A/B de la trampa demostrada"]
        STORIES --> DM_CALIENTE["DM Inmediato a quienes votan la trampa:<br/>'¡Hola! Vi que votaste la trampa del DEMRE.<br/>Tengo 2 cupos para repasar este tema...'"]
        
        PIN --> WHATSAPP["📲 WhatsApp Directo Oficial (+56 9 5793 6649):<br/>wa.me/56957936649 con mensaje pre-armado"]
        DM_CALIENTE --> WHATSAPP
        WHATSAPP --> CIERRE_VENTA["💰 ALUMNO CERRADO: Programa de Clases Particulares ($18.000/h)"]
    end
```

---

## 4. ⏱️ Sincronía Milimétrica Voz-Dibujo (`_indicar_partes_del_dibujo`)

El motor garantiza que el dibujo en Manim «escuche» lo que la voz de Charon explica:

```
Línea de tiempo de audio (Charon):
[0.0s] "Tenemos un triángulo rectángulo con hipotenusa diez..."
                                             │
                                             ▼ t = 2.4s (detectado por self.momento)
Manim visual:                          Indicate(hipotenusa, color=col.acento, scale=1.22)
                                             │
[3.5s] "...y un cateto de seis metros..."     │
                  │                          │
                  ▼ t = 4.1s                 │
        Indicate(cateto_a, color=col.acento)  │
                                             │
[6.0s] "Calculamos la altura b..."           │
                  │                          │
                  ▼ t = 6.8s                 │
        Transform(b = ¿?, b = 8 m, col=col.exito) [VERDE ESMERALDA]
```

---

## 5. 🛡️ Protocolo Anti-Shadowban Estricto

| Plataforma | Lo que penaliza con Shadowban | La Solución Naitva del Motor |
| :--- | :--- | :--- |
| **TikTok** | Pronunciar "WhatsApp", "Link en bio", decir precios en voz alta. | En audio, solo *«Guarda esto para el repaso»* y una pregunta abierta; la invitación a comentar o compartir va en el texto del pie, y la venta en el comentario fijado y DMs. |
| **Instagram Reels** | Tratar de sacar al usuario fuera de la app en los primeros segundos. | Retención > 100% con pausa activa. Captación en Stories nocturnas (21:15) y enlace en perfil. |
| **YouTube Shorts** | Enlaces spam en descripción sin contexto. | Miniatura atractiva, título con gancho de trampa y enlace limpio en la bio del canal. |
