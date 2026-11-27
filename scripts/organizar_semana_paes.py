#!/usr/bin/env python3
"""
organizar_semana_paes.py
Reorganiza la carpeta Publicar/ para que contenga estrictamente el contenido de la semana actual
(Lunes 23 a Domingo 29 de Noviembre 2026), ordenado en carpetas por día y horario/video,
con todos sus productos de redes sociales adentro.
Todo el material legado/antiguo previo al lunes se traslada a archivo_escritorio/historico_antiguo/.
"""

import os
import shutil
import glob
import re

PUBLICAR = "/Users/documentos/Documents/tuprofeindustrial/Publicar"
ARCHIVO = "/Users/documentos/Documents/tuprofeindustrial/archivo_escritorio"
HISTORICO = os.path.join(ARCHIVO, "historico_antiguo")
TPI_ROOT = "/Users/documentos/Documents/tuprofeindustrial"

# Definición de los 21 slots oficiales de la semana PAES
SLOTS = [
    # LUNES 23
    {
        "dia": "LUNES",
        "carpeta": "1230_no_simplifiques",
        "keys": ["lunes", "1230"],
        "slug": "lunes-1230-no-simplifiques",
    },
    {
        "dia": "LUNES",
        "carpeta": "1730_m2_a_cm2",
        "keys": ["lunes", "1730"],
        "slug": "lunes-1730-m2-a-cm2",
    },
    {
        "dia": "LUNES",
        "carpeta": "2115_i_cuadrado",
        "keys": ["lunes", "2115"],
        "slug": "lunes-2115-i-cuadrado",
    },
    # MARTES 24
    {
        "dia": "MARTES",
        "carpeta": "1230_olvido_mas_menos",
        "keys": ["martes", "1230"],
        "slug": "martes-1230-olvido-del-mas-menos",
    },
    {
        "dia": "MARTES",
        "carpeta": "1730_signo_vertice",
        "keys": ["martes", "1730"],
        "slug": "martes-1730-signo-del-vertice",
    },
    {
        "dia": "MARTES",
        "carpeta": "2115_el_secreto_de_pi",
        "keys": ["martes", "2115"],
        "slug": "martes-2115-el-secreto-de-pi",
    },
    # MIERCOLES 25
    {
        "dia": "MIERCOLES",
        "carpeta": "1230_discriminante_cuadratica",
        "keys": ["miercoles", "1230"],
        "slug": "miercoles-1230-discriminante-cuadratica",
    },
    {
        "dia": "MIERCOLES",
        "carpeta": "1730_duplica_arista_volumen",
        "keys": ["miercoles", "1730"],
        "slug": "miercoles-1730-duplica-arista-volumen",
    },
    {
        "dia": "MIERCOLES",
        "carpeta": "2115_dividir_por_cero",
        "keys": ["miercoles", "2115"],
        "slug": "miercoles-2115-dividir-por-cero",
    },
    # JUEVES 26
    {
        "dia": "JUEVES",
        "carpeta": "1230_parabola_recta",
        "keys": ["jueves", "1230"],
        "slug": "jueves-1230-parabola-recta",
    },
    {
        "dia": "JUEVES",
        "carpeta": "1730_viete_propiedades",
        "keys": ["jueves", "1730"],
        "slug": "jueves-1730-viete-propiedades",
    },
    {
        "dia": "JUEVES",
        "carpeta": "2115_identidad_euler",
        "keys": ["jueves", "2115"],
        "slug": "jueves-2115-identidad-euler",
    },
    # VIERNES 27 (HOY)
    {
        "dia": "VIERNES",
        "carpeta": "1230_inecuaciones_signo",
        "keys": ["viernes", "1230"],
        "slug": "viernes-1230-inecuaciones-trampa-signo",
    },
    {
        "dia": "VIERNES",
        "carpeta": "1730_maxima_ganancia_vertice",
        "keys": ["viernes", "1730"],
        "slug": "viernes-1730-maxima-ganancia-vertice",
    },
    {
        "dia": "VIERNES",
        "carpeta": "2115_copo_koch",
        "keys": ["viernes", "2115"],
        "slug": "viernes-2115-fractal-copo-koch",
    },
    # SABADO 28
    {
        "dia": "SABADO",
        "carpeta": "1230_funcion_inversa",
        "keys": ["sabado", "1230"],
        "slug": "sabado-1230-tres-errores-funcion-inversa",
    },
    {
        "dia": "SABADO",
        "carpeta": "1730_interseccion_ejes",
        "keys": ["sabado", "1730"],
        "slug": "sabado-1730-interseccion-ejes-10s",
    },
    {
        "dia": "SABADO",
        "carpeta": "2115_identidad_euler",
        "keys": ["sabado", "2115"],
        "slug": "sabado-2115-identidad-euler-poster",
    },
    # DOMINGO 29
    {
        "dia": "DOMINGO",
        "carpeta": "1230_5_trampas_demre",
        "keys": ["domingo", "1230"],
        "slug": "domingo-1230-cinco-trampas-demre",
    },
    {
        "dia": "DOMINGO",
        "carpeta": "1730_ingenieria_de_tiempos",
        "keys": ["domingo", "1730"],
        "slug": "domingo-1730-gestion-tiempos-45s",
    },
    {
        "dia": "DOMINGO",
        "carpeta": "2115_ritual_confianza",
        "keys": ["domingo", "2115"],
        "slug": "domingo-2115-ritual-calma-paes",
    },
]

def main():
    os.makedirs(HISTORICO, exist_ok=True)
    
    # 1. Crear carpetas de destino por día y hora
    for slot in SLOTS:
        dest_dir = os.path.join(PUBLICAR, slot["dia"], slot["carpeta"])
        os.makedirs(dest_dir, exist_ok=True)
        slot["dest_dir"] = dest_dir

    print("✅ Estructura base de carpetas creada en Publicar/")

    # 2. Mapear y mover archivos de Publicar/ a su slot correspondiente
    # Primero buscamos en Publicar/ raíz, historias/, carruseles/, y archivo_escritorio/
    
    # Fuentes de búsqueda
    sources = [
        PUBLICAR,
        os.path.join(PUBLICAR, "carruseles"),
        os.path.join(PUBLICAR, "historias"),
        ARCHIVO,
        os.path.join(ARCHIVO, "HISTORIAS-MARTES"),
        os.path.join(ARCHIVO, "HISTORIAS-MIERCOLES"),
    ]

    processed_paths = set()

    for slot in SLOTS:
        keys = slot["keys"]
        dest = slot["dest_dir"]
        
        # Buscar en las fuentes
        for src in sources:
            if not os.path.exists(src):
                continue
            for item in os.listdir(src):
                full_path = os.path.join(src, item)
                if full_path in processed_paths:
                    continue
                item_lower = item.lower()
                
                # Descartar archivos que son de otras horas antiguas (1330, 2030)
                if "1330" in item_lower or "2030" in item_lower:
                    continue
                
                # Comprobar coincidencia con este slot
                if all(k in item_lower for k in keys):
                    # Comprobar si es un carrusel
                    if "carrusel" in item_lower and os.path.isdir(full_path):
                        target_carrusel = os.path.join(dest, "carrusel")
                        if not os.path.exists(target_carrusel):
                            shutil.copytree(full_path, target_carrusel)
                            print(f"  [Carrusel dir] {item} -> {slot['dia']}/{slot['carpeta']}/carrusel/")
                        processed_paths.add(full_path)
                    elif os.path.isfile(full_path):
                        # Es un archivo individual
                        # Copiar al destino si no existe ya
                        target_file = os.path.join(dest, item)
                        if not os.path.exists(target_file):
                            shutil.copy2(full_path, target_file)
                            print(f"  [Archivo] {item} -> {slot['dia']}/{slot['carpeta']}/{item}")
                        processed_paths.add(full_path)

    # También asegurar carrusel lunes si está suelto
    carrusel_lunes = os.path.join(PUBLICAR, "carrusel-lunes-m2-a-cm2")
    if os.path.exists(carrusel_lunes):
        dest_lunes_carrusel = os.path.join(PUBLICAR, "LUNES", "1730_m2_a_cm2", "carrusel")
        if not os.path.exists(dest_lunes_carrusel):
            shutil.copytree(carrusel_lunes, dest_lunes_carrusel)
            print("  [Carrusel Lunes copiado]")
        processed_paths.add(carrusel_lunes)

    # 3. Mover fanpage a tuprofeindustrial/fanpage si existe en Publicar
    fanpage_dir = os.path.join(PUBLICAR, "fanpage")
    if os.path.exists(fanpage_dir):
        dest_fanpage = os.path.join(TPI_ROOT, "fanpage")
        if os.path.exists(dest_fanpage):
            shutil.rmtree(dest_fanpage)
        shutil.move(fanpage_dir, dest_fanpage)
        print("✅ Carpeta fanpage movida a Documents/tuprofeindustrial/fanpage/")

    # 4. Mover formulario_maestro_ingenieria.pdf si está en Publicar
    pdf_form = os.path.join(PUBLICAR, "formulario_maestro_ingenieria.pdf")
    if os.path.exists(pdf_form):
        shutil.move(pdf_form, os.path.join(TPI_ROOT, "formulario_maestro_ingenieria.pdf"))
        print("✅ Formulario maestro movido a Documents/tuprofeindustrial/")

    # 5. Limpieza de archivos antiguos y legado en Publicar/ raíz:
    # Todo archivo o carpeta que no sea uno de los 7 días (LUNES, MARTES, MIERCOLES, JUEVES, VIERNES, SABADO, DOMINGO)
    # se traslada a HISTORICO (archivo_escritorio/historico_antiguo/)
    dias_permitidos = {"LUNES", "MARTES", "MIERCOLES", "JUEVES", "VIERNES", "SABADO", "DOMINGO"}
    
    root_items = os.listdir(PUBLICAR)
    movidos_count = 0
    for item in root_items:
        if item in dias_permitidos:
            continue
        item_path = os.path.join(PUBLICAR, item)
        dest_path = os.path.join(HISTORICO, item)
        
        # Mover
        if os.path.exists(dest_path):
            if os.path.isdir(dest_path):
                shutil.rmtree(dest_path)
            else:
                os.remove(dest_path)
        shutil.move(item_path, dest_path)
        movidos_count += 1

    print(f"✅ Se movieron {movidos_count} archivos/carpetas legados de Publicar/ a historico_antiguo/.")

    # 6. Estandarizar nombres dentro de cada slot para máxima usabilidad
    # Cada carpeta debe tener enlaces simbólicos o copias con nombres claros y canónicos:
    # video.mp4, portada.jpg, copy.txt, historia_01_encuesta.png, historia_02_clases.png, contact_sheet.jpg
    for slot in SLOTS:
        dest = slot["dest_dir"]
        files = os.listdir(dest)
        
        # Detectar video
        vids = [f for f in files if f.lower().endswith(('.mp4', '.mov'))]
        if vids:
            # Seleccionar el mejor video (preferir el más reciente / calibrado si hay varios)
            best_vid = sorted(vids, key=lambda f: os.path.getsize(os.path.join(dest, f)), reverse=True)[0]
            canonical_vid = os.path.join(dest, "video.mp4")
            if not os.path.exists(canonical_vid) and best_vid != "video.mp4":
                shutil.copy2(os.path.join(dest, best_vid), canonical_vid)

        # Detectar portada
        portadas = [f for f in files if "portada" in f.lower() and f.lower().endswith(('.jpg', '.png'))]
        if portadas:
            best_portada = sorted(portadas, key=lambda f: os.path.getmtime(os.path.join(dest, f)), reverse=True)[0]
            canonical_portada = os.path.join(dest, "portada.jpg")
            if not os.path.exists(canonical_portada) and best_portada != "portada.jpg":
                shutil.copy2(os.path.join(dest, best_portada), canonical_portada)

        # Detectar copy .txt
        txts = [f for f in files if f.lower().endswith('.txt') and not f.startswith("historia")]
        if txts:
            best_txt = sorted(txts, key=lambda f: os.path.getmtime(os.path.join(dest, f)), reverse=True)[0]
            canonical_txt = os.path.join(dest, "copy.txt")
            if not os.path.exists(canonical_txt) and best_txt != "copy.txt":
                shutil.copy2(os.path.join(dest, best_txt), canonical_txt)

        # Detectar historias
        h1 = [f for f in files if any(k in f.lower() for k in ["quiz", "encuesta", "historia-01", "historia_01"])]
        if h1:
            best_h1 = sorted(h1, key=lambda f: os.path.getmtime(os.path.join(dest, f)), reverse=True)[0]
            canonical_h1 = os.path.join(dest, "historia_01_encuesta.png")
            if not os.path.exists(canonical_h1) and best_h1 != "historia_01_encuesta.png":
                shutil.copy2(os.path.join(dest, best_h1), canonical_h1)

        h2 = [f for f in files if any(k in f.lower() for k in ["clases", "whatsapp", "dm", "historia-02", "historia_02"])]
        if h2:
            best_h2 = sorted(h2, key=lambda f: os.path.getmtime(os.path.join(dest, f)), reverse=True)[0]
            canonical_h2 = os.path.join(dest, "historia_02_clases.png")
            if not os.path.exists(canonical_h2) and best_h2 != "historia_02_clases.png":
                shutil.copy2(os.path.join(dest, best_h2), canonical_h2)

        # Detectar contact sheet
        cs = [f for f in files if any(k in f.lower() for k in ["contact", "contactos"])]
        if cs:
            best_cs = sorted(cs, key=lambda f: os.path.getmtime(os.path.join(dest, f)), reverse=True)[0]
            canonical_cs = os.path.join(dest, "contact_sheet.jpg")
            if not os.path.exists(canonical_cs) and best_cs != "contact_sheet.jpg":
                shutil.copy2(os.path.join(dest, best_cs), canonical_cs)

    print("✅ Estandarización de nombres internos (video.mp4, portada.jpg, copy.txt, historias) completada.")

if __name__ == "__main__":
    main()
