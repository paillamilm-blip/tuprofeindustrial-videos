# 📐 REGLAS MAESTRAS DE CALIDAD Y MOTOR TPI (@tuprofeindustrial)
**Última actualización:** 23 de Noviembre, 2026  
**Aplica para:** Todos los videos, carruseles, moldes y temas generados por el motor `tpi_videos`.

---

## 1. Reglas de Composición Geométrica y Layout (Pantalla)
1. **Ancho Modular Único (`c.ANCHO_UTIL = 7.6`):**
   - Ninguna tarjeta (Enunciado, Problema, Datos, Pasos, Gráficos, Resultado) puede tener un ancho diferente a `c.ANCHO_UTIL`.
   - Queda estrictamente prohibido usar `scale_to_fit_height` sobre una tarjeta completa (esto encogía el ancho a 6.1 provocando cajas desalineadas). Si el texto es largo, solo se reescala el contenido interno (`contenido.scale_to_fit_height`), manteniendo el contorno exterior en 7.6 fijo.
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
2. **Cero Fórmulas Desnudas:**
   - Todo ejercicio geométrico, físico o algebraico debe contar con soporte visual interactivo.
   - El dibujo debe demostrar la idea antes o durante la fórmula, nunca después de que el estudiante se perdió en el álgebra.
3. **Ritmo de Lectura Protegido:**
   - Toda fórmula clave debe permanecer quieta en pantalla al menos `2.5 s` (`PISO_LECTURA`) para que el estudiante pueda procesarla en el celular.
4. **Estructura Didáctica:**
   - Gancho (3 s) → Problema concreto con dibujo ancla → Error común tachado (\(❌\)) → Deducción geométrica visual → Factor real → Cálculo final → Resultado en recuadro → Reto a comentarios.

---

## 4. Reglas de Plataforma y Conversión (TikTok, Reels, Shorts 2026)
1. **Cero Menciones a WhatsApp y "Link en Bio":**
   - Queda estrictamente prohibido incluir "WhatsApp", "link en bio" o "enlace en el perfil" en el audio sintético, en los subtítulos o en los textos de cierre. Esto gatilla penalización inmediata del algoritmo (Shadowban / suppressed reach).
2. **Llamado a la Acción Nativo a DM:**
   - El único llamado a la acción permitido para clases particulares es:
     *"Clases particulares PAES M1 y Cálculo. Escríbeme un mensaje interno y coordinamos."*
3. **Hashtags y Metadatos:**
   - Exactamente 3 a 5 hashtags específicos del nicho (`#tuprofeindustrial #paesm1 #geometria #demre`).
   - Cero hashtags spam prohibidos (`#fyp`, `#parati`, `#viral`).
