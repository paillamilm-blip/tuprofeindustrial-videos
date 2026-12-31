"""Los visuales que el motor sabe dibujar: gráfico de función, diagrama de fuerzas, circuito y polígono regular.

Un paso del guion puede llevar `visual:`. Aquí se analiza ese contenido (nunca con `eval` suelto)
y se devuelve lo que `componentes.py` necesita para dibujarlo, con errores en español claro.
"""

from __future__ import annotations

import functools
import math
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from . import simulacion

# Cuánto suma cada dibujo a la duración estimada: se revela mientras se habla, pero el ojo lo sigue mirando.
SEGUNDOS_VISUAL = {
    "grafico_funcion": 3.0,
    "diagrama_fuerzas": 2.5,
    "circuito": 3.0,
    "poligono_regular": 3.0,
    "triangulo_rectangulo": 3.0,
    "proyectil": 3.0,
    "optimizacion_en_vivo": 3.0,  # el armado es el suelo y el blanco; los arcos los pone el recorrido
    "carrera_ab": 3.0,  # dos carriles, su meta y el reloj: hay que ver que llegan juntos
    "circulo_trig": 3.0,
    "solido": 3.0,
    "solido_3d": 3.2,  # el relieve se mira un poco más que la lámina
    "vector_3d": 3.2,  # dos triángulos superpuestos hay que seguirlos con el ojo
    "venn": 3.0,
    "recta": 2.5,
    "probabilidad": 3.0,
    "escala": 3.5,  # las piezas entran de a una y se cuentan: es la demostración, no se apura
    "torta": 3.0,
    "barras": 2.5,
    "ilustracion": 1.5,
    "clip_3d": 2.5,
    "tarjeta_de_movimientos": 2.5,  # se lee en el orden en que la voz lo dice: no se apura
    "onda": 3.0,
    "energia": 2.5,
    "optica": 3.0,
    "pendulo": 3.0,
    "resorte": 2.5,
    "oscilador": 3.0,
    "pendulo_doble": 3.4,  # la traza enredada se mira más que una lámina derecha
    "polea": 3.0,
    "tanque": 3.0,
    "viga": 3.0,
    "cercha": 3.0,
    "bloques": 3.0,
    "engranaje": 3.0,
    "mohr": 3.0,
    "tolva_3d": 3.4,  # dos cuerpos que giran y se separan: se miran más que una lámina
    "tuberia_3d": 3.2,
    "eje_3d": 3.2,
    "gradiente_termico": 3.4,  # el calor entra y se asienta: hay que verlo llegar
    "perfil_flujo": 3.2,
    "copo_koch": 3.0,
    "escena_custom": 3.5,
    "simulacion_fisica": 3.5,
}

# Lo que se mueve sobre un gráfico de función, y lo que se puede leer en vivo mientras se mueve.
MOVIMIENTOS_FUNCION = ("tangente", "area", "horizontal")
MARCAS_FUNCION = ("pendiente", "area", "cortes")

# Las piezas industriales en 3D y lo que se puede leer de cada una.
TIPOS_3D = ("solido_3d", "tolva_3d", "tuberia_3d", "eje_3d")  # los que orbitan y se despiezan
MARCAS_TOLVA = ("volumen", "chapa")  # chapa: el área de lámina del manto (cilindro + cono truncado)
MARCAS_TUBERIA = ("seccion", "material")  # sección por donde pasa el fluido y volumen de material
MARCAS_EJE = ("volumen", "largo")
FLUJOS = ("couette", "poiseuille")
MARCAS_PLACA = ("centro", "isotermas")
MARCAS_FLUJO = ("esfuerzo",)

# Lo que se puede anotar en un polígono regular. «vertical» es la plomada del peso: pide rampa (angulo:),
# porque sobre una placa plana cae justo al medio de la base y no enseña nada.
MARCAS_POLIGONO = (
    "apotema",
    "radio",
    "angulo_central",
    "angulo_interior",
    "perimetro",
    "area",
    "altura",
    "centroide",
    "distancia_agujero",
    "radio_boca",
    "entre_caras",
    "entre_esquinas",
    "vertical",
)

# Lo que se puede anotar en un triángulo rectángulo.
MARCAS_TRIANGULO = ("angulo_recto", "catetos", "hipotenusa", "pitagoras")

# Lo que se puede anotar en el copo de Koch.
MARCAS_COPO_KOCH = ("perimetro", "area")

# Lo que se puede anotar en un tiro parabólico.
MARCAS_PROYECTIL = ("alcance", "altura_maxima", "componentes", "tiempo")

# Lo que se puede anotar en el círculo trigonométrico.
MARCAS_CIRCULO = ("seno", "coseno", "tangente", "complejo", "giro")

# Lo que se puede anotar en un sólido.
MARCAS_SOLIDO = ("volumen", "area", "area_base", "altura", "radio", "lado", "generatriz")

# Lo que se puede anotar en un vector del espacio: la sombra apoyada en el piso y el largo real.
MARCAS_VECTOR_3D = ("ejes", "piso", "norma")

# Los cuerpos que el motor sabe dibujar como lámina de libro.
SOLIDOS = ("cubo", "cilindro", "cono", "esfera", "tuerca")

# Lo que se puede anotar en un diagrama de Venn y en una urna de probabilidad.
MARCAS_VENN = ("total",)
MARCAS_PROBABILIDAD = ("probabilidad",)

# Lo que se puede anotar en una onda (la amplitud y λ van siempre; la velocidad es opcional).
MARCAS_ONDA = ("velocidad", "frecuencia")

# Lo que se puede anotar en cada máquina: la óptica no lleva marcas (sus dos ángulos van siempre).
MARCAS_PENDULO = ("periodo", "velocidad")
MARCAS_RESORTE = ("fuerza",)
# La escala: el contador de piezas mientras entran y la razón final («×8»).
MARCAS_ESCALA = ("contador", "razon")
MARCAS_POLEA = ("aceleracion", "tension")

# Lo que se puede anotar en un tanque con llave y fisura, una viga apoyada y una cercha.
MARCAS_TANQUE = ("llenado", "vaciado")
MARCAS_VIGA = ("reacciones", "momento")
MARCAS_CERCHA = ("esfuerzo", "angulo")

# Lo que se puede anotar en el taller: el lazo cerrado, la vuelta del eje lento y los esfuerzos.
MARCAS_BLOQUES = ("malla", "lazo_cerrado")  # malla: G·H, lo que se mira antes de cerrar el lazo
MARCAS_ENGRANAJE = ("velocidad", "relacion")
MARCAS_MOHR = ("principales", "cortante")

# Lo que se puede anotar en los dos sistemas que salen de una integral (simulacion.py).
MARCAS_OSCILADOR = ("regimen", "periodo", "decaimiento")
MARCAS_PENDULO_DOBLE = ("energia", "angulos")
HASTA_MAXIMA = 20.0  # segundos de simulación: más que eso, el video se queda esperando
DURACION_RESORTE = 1.4  # s de estiramiento cuasiestático: el resorte no es un péndulo
SEGUNDOS_INTENTO = 0.5  # lo que se mira un ángulo probado: la búsqueda dura intentos × esto

# Lo que el motor sabe dibujar como flecha en un diagrama de fuerzas.
VECTORES: dict[str, str] = {
    "P": "Peso",
    "N": "Normal",
    "f": "Rozamiento",
    "v": "Velocidad",
    "a": "Aceleración",
    "T": "Tensión",
}

CUERPOS = ("bloque", "bola")
ARREGLOS = ("serie", "paralelo")

# --------------------------------------------------------------------------------------
# El catálogo: qué campos y qué marcas tiene cada dibujo. El panel lo lee para armar el
# formulario, así que agregar un tipo al modelo sin agregarlo acá rompe una prueba.
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class CampoVisual:
    clave: str
    etiqueta: str
    forma: str = "texto"  # texto | numero | numeros | lista | opcion | booleano
    ayuda: str = ""
    opciones: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class TipoVisual:
    clave: str
    nombre: str
    materia: str  # matematica | fisica | ingenieria
    icono: str
    campos: tuple[str, ...]
    marcas: tuple[str, ...] = ()
    ejemplo: dict[str, Any] = field(default_factory=dict)


_MATERIAS = {"matematica": "Matemática", "fisica": "Física", "ingenieria": "Ingeniería"}

CAMPOS: dict[str, CampoVisual] = {
    c.clave: c
    for c in [
        CampoVisual("funcion", "La función, en texto plano", "texto", "-4.9t^2 + 20   ·   12/U   ·   sin(x)"),
        CampoVisual("variable", "La variable", "texto", "t"),
        CampoVisual("eje_x", "Eje horizontal", "texto", "tiempo (s)"),
        CampoVisual("eje_y", "Eje vertical", "texto", "altura (m)"),
        CampoVisual("rango", "Rango del eje horizontal", "numeros", "0 a 2,5"),
        CampoVisual("marcar", "Puntos con su valor escrito", "numeros", "0; 2,45"),
        CampoVisual(
            "movimiento",
            "Lo que se mueve sobre la curva",
            "opcion",
            "la tangente recorre la curva; el área se llena; la recta horizontal prueba inyectividad",
            (
                ("", "Nada (gráfico quieto)"),
                ("tangente", "Tangente que recorre"),
                ("area", "Área que se llena"),
                ("horizontal", "Recta horizontal (inyectividad)"),
            ),
        ),
        CampoVisual("desde", "Desde x =", "numero", "0"),
        CampoVisual("hasta", "Hasta x =", "numero", "3"),
        CampoVisual("despiece", "Despiece: separar las piezas del cuerpo", "booleano"),
        CampoVisual("cuerpo", "El cuerpo", "opcion", "", (("bloque", "Bloque (una caja)"), ("bola", "Bola"))),
        CampoVisual("componentes", "Las tres componentes (x, y, z)", "numeros", "3; 4; 12"),
        CampoVisual("unidad", "La unidad de las tres", "texto", "cm"),
        CampoVisual("vectores", "Flechas del cuerpo", "lista"),
        CampoVisual("angulo", "Ángulo en grados", "numero", "30"),
        CampoVisual("descomponer", "Partir el peso en P sen θ y P cos θ", "booleano"),
        CampoVisual("fuente", "La fuente", "texto", "12 V"),
        CampoVisual("arreglo", "Arreglo", "opcion", "", (("serie", "En serie"), ("paralelo", "En paralelo"))),
        CampoVisual("resistencias", "Resistencias, de 2 a 4", "lista", "4 Ω, 6 Ω"),
        CampoVisual("lados", "Lados del polígono (de 3 a 8)", "numero", "6"),
        CampoVisual("lado", "Medida de un lado o arista", "texto", "12 cm"),
        CampoVisual("anotar", "Qué anotar en el dibujo", "lista"),
        CampoVisual(
            "velocidad", "Velocidad (de lanzamiento, de la placa o máxima del flujo)", "texto", "20 m/s"
        ),
        CampoVisual("blanco", "A dónde hay que llegar, en los metros del tiro", "numero", "55"),
        CampoVisual("primer_angulo", "El ángulo por donde se empieza", "numero", "12"),
        CampoVisual("paso_grados", "De cuántos grados en cuántos", "numero", "1   ·   0,5"),
        CampoVisual(
            "figura",
            "El sólido",
            "opcion",
            "",
            (
                ("cubo", "Cubo"),
                ("cilindro", "Cilindro"),
                ("cono", "Cono"),
                ("esfera", "Esfera"),
                ("tuerca", "Tuerca (prisma hexagonal perforado)"),
            ),
        ),
        CampoVisual("radio", "Radio", "texto", "3 cm"),
        CampoVisual("altura", "Altura", "texto", "5 cm   ·   20 m (la carrera)"),
        CampoVisual("rivales", "Los dos que corren", "lista", "5 kg, 2 kg"),
        CampoVisual("mito", "La creencia que pierde", "texto", "llega antes el de 5 kg"),
        CampoVisual(
            "vista",
            "La vista",
            "opcion",
            "axonometrica es la que mejor se entiende en un video",
            (
                ("axonometrica", "Axonométrica (en relieve)"),
                ("frente", "De frente"),
                ("ala", "De lado"),
                ("piso", "Desde arriba"),
            ),
        ),
        CampoVisual(
            "corte",
            "El corte",
            "opcion",
            "mitad parte el cuerpo y pinta la cara de corte en rojo (solo cubo)",
            (("sin_corte", "Sin corte"), ("mitad", "Partido por la mitad")),
        ),
        CampoVisual("radio_salida", "Radio de la boca de salida", "texto", "0,3 m"),
        CampoVisual("altura_cono", "Altura del cono", "texto", "1,2 m"),
        CampoVisual("espesor", "Espesor de la pared", "texto", "5 mm"),
        CampoVisual("bridas", "Con bridas en los extremos", "booleano"),
        CampoVisual("radios", "Radio de cada tramo, de izquierda a derecha", "numeros", "20; 30; 25"),
        CampoVisual("largos", "Largo de cada tramo, en el mismo orden", "numeros", "60; 120; 80"),
        CampoVisual("temp_izquierda", "Temperatura del borde izquierdo (°C)", "numero", "100"),
        CampoVisual("temp_derecha", "Temperatura del borde derecho (°C)", "numero", "20"),
        CampoVisual("temp_arriba", "Temperatura del borde de arriba (°C)", "numero", "20"),
        CampoVisual("temp_abajo", "Temperatura del borde de abajo (°C)", "numero", "20"),
        CampoVisual(
            "flujo",
            "El flujo",
            "opcion",
            "Couette: una placa arrastra el fluido · Poiseuille: lo empuja la presión",
            (
                ("couette", "Couette (placa que se mueve)"),
                ("poiseuille", "Poiseuille (empujado por presión)"),
            ),
        ),
        CampoVisual("separacion", "Separación entre las placas", "texto", "1 cm"),
        CampoVisual(
            "viscosidad", "Viscosidad del fluido (vacío = no se calcula el esfuerzo)", "texto", "0,001 Pa·s"
        ),
        CampoVisual("modulo", "Módulo personalizado en dibujos_custom/", "texto", "velocimetro_derivada"),
        CampoVisual("sin_marco", "Dibujar sin marco de tarjeta", "booleano", ""),
        CampoVisual("solo_a", "Cuántos sólo en A", "numero", "25"),
        CampoVisual("solo_b", "Cuántos sólo en B", "numero", "13"),
        CampoVisual("ambos", "Cuántos en los dos", "numero", "12"),
        CampoVisual("fuera", "Cuántos en ninguno", "numero", "5"),
        CampoVisual("extremo_a", "Extremo izquierdo (o el origen del rayo)", "numero", "2"),
        CampoVisual("extremo_b", "Extremo derecho (vacío = rayo)", "numero", "7"),
        CampoVisual("incluye_a", "Incluye el extremo izquierdo", "booleano"),
        CampoVisual("incluye_b", "Incluye el extremo derecho", "booleano"),
        CampoVisual("derecha", "El rayo apunta a la derecha", "booleano"),
        CampoVisual("favorables", "Casos favorables", "numero", "3"),
        CampoVisual("totales", "Casos totales", "numero", "8"),
        CampoVisual("categorias", "Categorías con su valor", "lista", "Fútbol 12, Básquetbol 8"),
        CampoVisual(
            "fichas",
            "Filas de fichas, en el orden en que las dice la voz",
            "filas",
            "una fila por línea y cada ficha separada por «; »:  3 \\times 4; =; 12; 25; =; 1225",
        ),
        CampoVisual("amplitud", "Amplitud", "texto", "0,5 m"),
        CampoVisual("longitud_onda", "Longitud de onda (λ)", "texto", "2 m"),
        CampoVisual("periodo", "Periodo en segundos", "numero", "0,4"),
        CampoVisual("n1", "Índice del medio de origen", "numero", "1,0"),
        CampoVisual("n2", "Índice del medio al que pasa", "numero", "1,33"),
        CampoVisual("angulo_incidence", "Ángulo de incidencia (desde la normal)", "numero", "30"),
        CampoVisual("longitud", "Longitud", "texto", "1 m"),
        CampoVisual("constante", "Constante del resorte", "texto", "200 N/m"),
        CampoVisual("factor", "Cuántas veces crece el lado (2 o 3)", "numero", "2"),
        CampoVisual("dimension", "Qué se compara: 2 = área (cuadrados), 3 = volumen (cubos)", "numero", "3"),
        CampoVisual("extension", "Extensión", "texto", "10 cm"),
        CampoVisual("limite_elastico", "Límite elástico (extensión de fluencia)", "texto", "10 cm"),
        CampoVisual("masa_a", "Masa A", "texto", "3 kg"),
        CampoVisual("masa_b", "Masa B", "texto", "2 kg"),
        CampoVisual("capacidad", "Capacidad del tanque", "texto", "120 L"),
        CampoVisual("entrada", "Lo que entra por la llave", "texto", "8 L/min"),
        CampoVisual("salida", "Lo que pierde por la fisura", "texto", "2 L/min"),
        CampoVisual("carga", "La carga", "texto", "200 N"),
        CampoVisual("repartida", "La carga va repartida en todo el tramo", "booleano"),
        CampoVisual("base", "Base", "texto", "6 m"),
        CampoVisual("adelante", "Ganancia del bloque directo", "texto", "10"),
        CampoVisual("retro", "Ganancia de la realimentación", "texto", "0.2"),
        CampoVisual("negativa", "La realimentación es negativa", "booleano"),
        CampoVisual("dientes_a", "Dientes de la conductora", "texto", "20"),
        CampoVisual("dientes_b", "Dientes de la conducida", "texto", "60"),
        CampoVisual("rpm", "Vueltas del eje de entrada", "texto", "1200 rpm"),
        CampoVisual("sigma_x", "Esfuerzo normal en X", "texto", "80 MPa"),
        CampoVisual("sigma_y", "Esfuerzo normal en Y", "texto", "20 MPa"),
        CampoVisual("cortante", "Esfuerzo cortante", "texto", "30 MPa"),
        CampoVisual("masa", "La masa que oscila", "texto", "2 kg   ·   500 g"),
        CampoVisual(
            "amortiguamiento", "Cuánto frena el amortiguador (vacío = sin fricción)", "texto", "8 N·s/m"
        ),
        CampoVisual("duracion", "Cuántos segundos se simulan", "numero", "6   ·   8   ·   12"),
        CampoVisual("masa_1", "Masa del brazo de arriba", "texto", "1 kg"),
        CampoVisual("masa_2", "Masa del brazo de abajo", "texto", "1 kg"),
        CampoVisual("longitud_1", "Largo del brazo de arriba", "texto", "1 m"),
        CampoVisual("longitud_2", "Largo del brazo de abajo", "texto", "1 m"),
        CampoVisual("angulo_1", "Grados del brazo de arriba, desde la vertical", "numero", "170"),
        CampoVisual("angulo_2", "Grados del brazo de abajo, desde la vertical", "numero", "170"),
        CampoVisual("cateto_a", "Cateto a (base)", "texto", "6"),
        CampoVisual("cateto_b", "Cateto b (altura)", "texto", "8"),
        CampoVisual("hipotenusa", "Hipotenusa", "texto", "10"),
        CampoVisual("iteracion", "Iteración del fractal (0 a 4)", "numero", "3"),
    ]
}

VISUALES: dict[str, TipoVisual] = {
    t.clave: t
    for t in [
        TipoVisual(
            "grafico_funcion",
            "Gráfico de la función",
            "matematica",
            "📈",
            (
                "funcion",
                "variable",
                "eje_x",
                "eje_y",
                "rango",
                "marcar",
                "movimiento",
                "desde",
                "hasta",
                "anotar",
            ),
            MARCAS_FUNCION,
            ejemplo={"funcion": "-x^2 + 4x", "eje_x": "x", "eje_y": "y"},
        ),
        TipoVisual(
            "poligono_regular",
            "Polígono regular",
            "matematica",
            "⬡",
            ("lados", "lado", "anotar", "angulo"),
            MARCAS_POLIGONO,
            ejemplo={"lados": 6, "lado": "12 cm", "anotar": ["apotema", "angulo_interior"]},
        ),
        TipoVisual(
            "triangulo_rectangulo",
            "Triángulo rectángulo",
            "matematica",
            "📐",
            ("cateto_a", "cateto_b", "hipotenusa", "anotar"),
            MARCAS_TRIANGULO,
            ejemplo={"cateto_a": "6", "cateto_b": "b = ¿?", "hipotenusa": "10", "anotar": ["angulo_recto"]},
        ),
        TipoVisual(
            "circulo_trig",
            "Círculo trigonométrico",
            "matematica",
            "◯",
            ("angulo", "anotar"),
            MARCAS_CIRCULO,
            ejemplo={"angulo": 30, "anotar": ["seno", "coseno"]},
        ),
        TipoVisual(
            "solido",
            "Sólido (lámina)",
            "matematica",
            "🧊",
            ("figura", "lado", "radio", "altura", "anotar"),
            MARCAS_SOLIDO,
            ejemplo={"figura": "cilindro", "radio": "3 cm", "altura": "5 cm", "anotar": ["volumen"]},
        ),
        TipoVisual(
            "solido_3d",
            "Sólido en 3D",
            "ingenieria",
            "🔷",
            ("figura", "lado", "radio", "altura", "vista", "corte", "despiece", "anotar"),
            MARCAS_SOLIDO,
            ejemplo={
                "figura": "cilindro",
                "radio": "3 cm",
                "altura": "5 cm",
                "vista": "axonometrica",
                "anotar": ["volumen"],
            },
        ),
        TipoVisual(
            "vector_3d",
            "Vector dentro de una caja (3D)",
            "matematica",
            "↗",
            ("componentes", "unidad", "anotar"),
            MARCAS_VECTOR_3D,
            ejemplo={"componentes": [3, 4, 12], "unidad": "cm", "anotar": ["piso", "norma"]},
        ),
        TipoVisual(
            "venn",
            "Diagrama de Venn",
            "matematica",
            "◌◌",
            ("solo_a", "solo_b", "ambos", "fuera", "anotar"),
            MARCAS_VENN,
            ejemplo={"solo_a": 25, "solo_b": 13, "ambos": 12},
        ),
        TipoVisual(
            "recta",
            "Recta numérica",
            "matematica",
            "📏",
            ("extremo_a", "extremo_b", "incluye_a", "incluye_b", "derecha"),
            (),
            ejemplo={"extremo_a": 2, "extremo_b": 7},
        ),
        TipoVisual(
            "probabilidad",
            "Urna de probabilidad",
            "matematica",
            "🎲",
            ("favorables", "totales", "anotar"),
            MARCAS_PROBABILIDAD,
            ejemplo={"favorables": 3, "totales": 8, "anotar": ["probabilidad"]},
        ),
        TipoVisual(
            "torta",
            "Torta de porcentajes",
            "matematica",
            "🥧",
            ("categorias",),
            (),
            ejemplo={"categorias": ["Fútbol 12", "Básquetbol 8", "Natación 4"]},
        ),
        TipoVisual(
            "barras",
            "Barras de datos",
            "matematica",
            "📊",
            ("categorias",),
            (),
            ejemplo={"categorias": ["2023 40", "2024 55", "2025 70"]},
        ),
        TipoVisual(
            "tarjeta_de_movimientos",
            "Tarjeta de movimientos",
            "matematica",
            "🎴",
            ("fichas",),
            (),
            ejemplo={"fichas": [["3 \\times 4", "=", "12", "25", "=", "1225"]]},
        ),
        TipoVisual(
            "diagrama_fuerzas",
            "Diagrama de fuerzas",
            "fisica",
            "➡️",
            ("cuerpo", "vectores", "angulo", "descomponer"),
            (),
            ejemplo={"cuerpo": "bloque", "vectores": ["P", "N"], "angulo": 30, "descomponer": True},
        ),
        TipoVisual(
            "proyectil",
            "Tiro parabólico",
            "fisica",
            "🎯",
            ("velocidad", "angulo", "anotar"),
            MARCAS_PROYECTIL,
            ejemplo={"velocidad": "20 m/s", "angulo": 30, "anotar": ["alcance"]},
        ),
        TipoVisual(
            # Los intentos que se corrigen solos: el dibujo no ilustra la fórmula, muestra la búsqueda.
            "optimizacion_en_vivo",
            "Optimización en vivo",
            "fisica",
            "🔁",
            ("velocidad", "blanco", "primer_angulo", "paso_grados"),
            (),
            ejemplo={"velocidad": "24 m/s", "blanco": 55, "primer_angulo": 12},
        ),
        TipoVisual(
            # Dos cuerpos sueltos desde la misma altura: el dibujo no ilustra la fórmula, es la prueba
            # de que llegan juntos. La carrera es el argumento.
            "carrera_ab",
            "Carrera A/B",
            "fisica",
            "🏁",
            ("altura", "rivales", "mito"),
            (),
            ejemplo={"altura": "20 m", "rivales": ["5 kg", "2 kg"]},
        ),
        TipoVisual(
            "circuito",
            "Circuito",
            "fisica",
            "🔌",
            ("fuente", "arreglo", "resistencias"),
            (),
            ejemplo={"fuente": "12 V", "arreglo": "serie", "resistencias": ["4 Ω", "6 Ω"]},
        ),
        TipoVisual(
            "onda",
            "Onda anotada",
            "fisica",
            "〰️",
            ("amplitud", "longitud_onda", "periodo", "anotar"),
            MARCAS_ONDA,
            ejemplo={"amplitud": "0,5 m", "longitud_onda": "2 m", "periodo": 0.4, "anotar": ["velocidad"]},
        ),
        TipoVisual(
            "energia",
            "Barras de energía",
            "fisica",
            "🔋",
            ("categorias",),
            (),
            ejemplo={"categorias": ["Cinética 60", "Térmica 40"]},
        ),
        TipoVisual(
            "optica",
            "Refracción de la luz",
            "fisica",
            "🔦",
            ("n1", "n2", "angulo_incidence"),
            (),
            ejemplo={"n1": 1.0, "n2": 1.33, "angulo_incidence": 30},
        ),
        TipoVisual(
            "pendulo",
            "Péndulo",
            "fisica",
            "🕰️",
            ("longitud", "angulo", "anotar"),
            MARCAS_PENDULO,
            ejemplo={"longitud": "1 m", "angulo": 20, "anotar": ["periodo"]},
        ),
        TipoVisual(
            "resorte",
            "Resorte",
            "fisica",
            "🌀",
            ("constante", "extension", "limite_elastico", "duracion", "anotar"),
            MARCAS_RESORTE,
            ejemplo={"constante": "200 N/m", "extension": "10 cm", "anotar": ["fuerza"]},
        ),
        TipoVisual(
            "escala",
            "Escala (caben N piezas)",
            "matematica",
            "🧊",
            ("lado", "factor", "dimension", "anotar"),
            MARCAS_ESCALA,
            ejemplo={"lado": "4 cm", "factor": 2, "dimension": 3, "anotar": ["contador", "razon"]},
        ),
        TipoVisual(
            "oscilador",
            "Oscilador que se apaga",
            "fisica",
            "🪀",
            ("masa", "constante", "amplitud", "amortiguamiento", "duracion", "anotar"),
            MARCAS_OSCILADOR,
            ejemplo={
                "masa": "2 kg",
                "constante": "200 N/m",
                "amplitud": "10 cm",
                "amortiguamiento": "8 N·s/m",
                "duracion": 6,
                "anotar": ["regimen", "periodo"],
            },
        ),
        TipoVisual(
            "pendulo_doble",
            "Péndulo doble",
            "fisica",
            "🤸",
            ("masa_1", "masa_2", "longitud_1", "longitud_2", "angulo_1", "angulo_2", "duracion", "anotar"),
            MARCAS_PENDULO_DOBLE,
            ejemplo={
                "masa_1": "1 kg",
                "masa_2": "1 kg",
                "longitud_1": "1 m",
                "longitud_2": "1 m",
                "angulo_1": 170,
                "angulo_2": 170,
                "duracion": 8,
                "anotar": ["energia"],
            },
        ),
        TipoVisual(
            "polea",
            "Polea con dos masas",
            "fisica",
            "🪝",
            ("masa_a", "masa_b", "anotar"),
            MARCAS_POLEA,
            ejemplo={"masa_a": "3 kg", "masa_b": "2 kg", "anotar": ["aceleracion", "tension"]},
        ),
        TipoVisual(
            "tanque",
            "Tanque con llave y fisura",
            "ingenieria",
            "🛢️",
            ("capacidad", "entrada", "salida", "anotar"),
            MARCAS_TANQUE,
            ejemplo={
                "capacidad": "120 L",
                "entrada": "8 L/min",
                "salida": "2 L/min",
                "anotar": ["llenado", "vaciado"],
            },
        ),
        TipoVisual(
            "viga",
            "Viga apoyada",
            "ingenieria",
            "🏗️",
            ("longitud", "carga", "repartida", "anotar"),
            MARCAS_VIGA,
            ejemplo={"longitud": "4 m", "carga": "200 N", "anotar": ["reacciones"]},
        ),
        TipoVisual(
            "cercha",
            "Cercha",
            "ingenieria",
            "🔺",
            ("base", "altura", "carga", "anotar"),
            MARCAS_CERCHA,
            ejemplo={"base": "6 m", "altura": "2 m", "carga": "500 N", "anotar": ["esfuerzo"]},
        ),
        TipoVisual(
            "bloques",
            "Lazo de control",
            "ingenieria",
            "📦",
            ("adelante", "retro", "negativa", "anotar"),
            MARCAS_BLOQUES,
            ejemplo={"adelante": "10", "retro": "0.2", "anotar": ["lazo_cerrado"]},
        ),
        TipoVisual(
            "engranaje",
            "Pareja de engranajes",
            "ingenieria",
            "⚙️",
            ("dientes_a", "dientes_b", "rpm", "anotar"),
            MARCAS_ENGRANAJE,
            ejemplo={
                "dientes_a": "20",
                "dientes_b": "60",
                "rpm": "1200 rpm",
                "anotar": ["velocidad", "relacion"],
            },
        ),
        TipoVisual(
            "mohr",
            "Círculo de Mohr",
            "ingenieria",
            "📐",
            ("sigma_x", "sigma_y", "cortante", "anotar"),
            MARCAS_MOHR,
            ejemplo={
                "sigma_x": "80 MPa",
                "sigma_y": "20 MPa",
                "cortante": "30 MPa",
                "anotar": ["principales"],
            },
        ),
        TipoVisual(
            "tolva_3d",
            "Tolva en 3D",
            "ingenieria",
            "🔻",
            ("radio", "altura", "radio_salida", "altura_cono", "vista", "despiece", "anotar"),
            MARCAS_TOLVA,
            ejemplo={
                "radio": "1,5 m",
                "altura": "2 m",
                "radio_salida": "0,3 m",
                "altura_cono": "1,2 m",
                "anotar": ["volumen"],
            },
        ),
        TipoVisual(
            "tuberia_3d",
            "Tubería con bridas (3D)",
            "ingenieria",
            "🛢",
            ("radio", "espesor", "longitud", "bridas", "vista", "despiece", "anotar"),
            MARCAS_TUBERIA,
            ejemplo={"radio": "10 cm", "espesor": "1 cm", "longitud": "80 cm", "anotar": ["seccion"]},
        ),
        TipoVisual(
            "eje_3d",
            "Eje escalonado (3D)",
            "ingenieria",
            "🔩",
            ("radios", "largos", "unidad", "vista", "despiece", "anotar"),
            MARCAS_EJE,
            ejemplo={"radios": [20, 30, 25], "largos": [60, 120, 80], "unidad": "mm", "anotar": ["volumen"]},
        ),
        TipoVisual(
            "gradiente_termico",
            "Calor en una placa",
            "ingenieria",
            "🌡",
            ("temp_izquierda", "temp_derecha", "temp_arriba", "temp_abajo", "base", "altura", "anotar"),
            MARCAS_PLACA,
            ejemplo={
                "temp_izquierda": 100,
                "temp_derecha": 20,
                "temp_arriba": 20,
                "temp_abajo": 20,
                "anotar": ["centro"],
            },
        ),
        TipoVisual(
            "perfil_flujo",
            "Flujo entre placas",
            "ingenieria",
            "🌊",
            ("flujo", "velocidad", "separacion", "viscosidad", "anotar"),
            MARCAS_FLUJO,
            ejemplo={"flujo": "poiseuille", "velocidad": "2 m/s", "separacion": "1 cm"},
        ),
        TipoVisual(
            "copo_koch",
            "Copo de Koch (fractal)",
            "matematica",
            "❄️",
            ("iteracion", "anotar"),
            MARCAS_COPO_KOCH,
            ejemplo={"iteracion": 3, "anotar": ["perimetro"]},
        ),
        TipoVisual(
            "escena_custom",
            "Escena personalizada",
            "ingenieria",
            "✨",
            ("modulo", "sin_marco"),
            (),
            ejemplo={"modulo": "velocimetro_derivada", "sin_marco": True},
        ),
        TipoVisual(
            "simulacion_fisica",
            "Simulación física en vivo",
            "fisica",
            "⚙️",
            ("sin_marco",),
            (),
            ejemplo={"sin_marco": True},
        ),
    ]
}


def opciones_select() -> dict[str, str]:
    """La lista del selector: 'Matemática · Polígono regular'. ui.select no acepta optgroup, así que
    la materia va escrita en la etiqueta y el orden agrupa."""
    salida = {"": "Sin dibujo"}
    for materia in ("matematica", "fisica", "ingenieria"):
        for tipo in VISUALES.values():
            if tipo.materia == materia:
                salida[tipo.clave] = f"{_MATERIAS[materia]} · {tipo.nombre}"
    return salida


_MUESTREO = 401  # puntos con los que se buscan raíces y vértices


@dataclass
class Funcion:
    """Una función de una variable, lista para trazar, con lo que vale la pena marcar."""

    expresion: str
    variable: str
    evaluar: Callable[[float], float | None]
    rango_x: tuple[float, float]
    puntos: list[float] = field(default_factory=list)  # marcas sobre la curva (raíces y vértice)
    vertice: tuple[float, float] | None = None
    ventana_y: tuple[float, float] | None = None  # altura fija del cuadro; None = la que ajusta el motor

    def y(self, x: float) -> float | None:
        try:
            valor = self.evaluar(x)
        except (ValueError, ZeroDivisionError, OverflowError, TypeError):
            return None
        if valor is None or isinstance(valor, complex) or not math.isfinite(float(valor)):
            return None
        return float(valor)

    def rango_y(self) -> tuple[float, float]:
        """Altura del cuadro: si hay una asíntota, se recorta el disparo para que la curva se vea."""
        if self.ventana_y is not None:
            return self.ventana_y
        ys = sorted(v for v in (self.y(x) for x in self._muestras()) if v is not None)
        if not ys:
            return -1.0, 1.0
        bajo, alto = ys[0], ys[-1]
        c0, c1 = ys[int(0.05 * (len(ys) - 1))], ys[int(0.95 * (len(ys) - 1))]
        if alto - bajo > 4 * max(c1 - c0, 1e-6):
            bajo, alto = c0, c1
        if alto - bajo < 1e-6:
            return _bonito(bajo - 1.0), _bonito(alto + 1.0)
        margen = (alto - bajo) * 0.15
        return _bonito(bajo - margen), _bonito(alto + margen)

    def _muestras(self) -> list[float]:
        (x0, x1) = self.rango_x
        paso = (x1 - x0) / (_MUESTREO - 1)
        return [x0 + i * paso for i in range(_MUESTREO)]

    def derivada(self, x: float) -> float | None:
        """La pendiente de la curva en ``x`` (diferencia central), o None si ahí no existe."""
        h = 1e-5 * max(1.0, abs(x))
        antes, despues = self.y(x - h), self.y(x + h)
        # En una asintota los dos vecinos existen y la cuenta da un numero enorme: sin f(x) no hay pendiente.
        if self.y(x) is None or antes is None or despues is None:
            return None
        valor = (despues - antes) / (2 * h)
        return valor if math.isfinite(valor) else None

    def area(self, a: float, b: float, tramos: int = 400) -> float:
        """El área con signo entre la curva y el eje, de ``a`` a ``b`` (regla del trapecio).

        Es el mismo número que se ve llenarse en el dibujo: no se integra otra cosa que la curva trazada.
        """
        if b == a:
            return 0.0
        paso = (b - a) / tramos
        total = 0.0
        previo = self.y(a)
        if previo is None:
            raise ValueError(f"la función no tiene valor en x = {a:g}")
        for i in range(1, tramos + 1):
            actual = self.y(a + i * paso)
            if actual is None:
                raise ValueError(f"la función no tiene valor en x = {a + i * paso:g}")
            total += (previo + actual) * paso / 2
            previo = actual
        return total

    def tramo_sin_huecos(self, a: float, b: float, muestras: int = 200) -> float | None:
        """El primer x de [a, b] donde la función no existe (asíntota, raíz negativa…), o None."""
        for i in range(muestras + 1):
            x = a + (b - a) * i / muestras
            if self.y(x) is None:
                return x
        return None


@dataclass
class Poligono:
    """Un polígono regular: su forma y todo lo que vale la pena anotar encima.

    ``vertices`` viene en las mismas unidades de la medida del guion, centrado en el origen, de
    modo que el dibujo solamente tiene que encajarlo en su franja.
    """

    lados: int
    lado: float
    unidad: str
    apotema: float
    radio: float
    angulo_interior: float
    angulo_central: float
    vertices: list[tuple[float, float]] = field(default_factory=list)

    def area(self) -> float:
        """Perímetro por apotema partido por dos: el lado al cuadrado solamente vale en el cuadrado."""
        return self.lados * self.lado * self.apotema / 2.0

    def baricentro(self, diametro: float, x: float, y: float) -> tuple[float, float]:
        """Adónde se corre el centro de una placa regular al perforarle un agujero de `diametro` en (x, y).

        La placa simétrica tiene su baricentro en el origen; el hueco es área negativa, así que el promedio
        se va hacia el lado contrario. Se escribe [x̄, ȳ] en las mismas unidades del lado del guion.
        """
        sobrante = self.area() - math.pi * (diametro / 2.0) ** 2
        if sobrante <= 0:
            raise ValueError("el agujero se come la placa: no queda material de qué calcular un baricentro")
        return (
            -math.pi * (diametro / 2.0) ** 2 * x / sobrante,
            -math.pi * (diametro / 2.0) ** 2 * y / sobrante,
        )


@dataclass
class TrianguloRectangulo:
    """Un triángulo rectángulo con sus catetos, hipotenusa y rótulos de lados."""

    cateto_a: float
    cateto_b: float
    hipotenusa: float
    rotulo_a: str
    rotulo_b: str
    rotulo_c: str
    unidad: str = ""
    marcas: list[str] = field(default_factory=list)


def _bonito(valor: float) -> float:
    """Redondea a un decimal «de pizarra» para que los ejes no salgan con 3,999999 (ni con -0)."""
    return 0.0 if round(valor, 2) == 0 else round(valor, 2)


def _analizar_funcion(texto: str, variable: str | None) -> tuple[Any, Any]:
    """Devuelve (expresión sympy, símbolo). Errores en español para que el profe los entienda."""
    from sympy.parsing.sympy_parser import (
        implicit_multiplication_application,
        parse_expr,
        standard_transformations,
    )

    # «x^2» es potencia y «9,8» es decimal con coma chilena: ambas llegan escritas así.
    limpio = re.sub(r"(?<=\d),(?=\d)", ".", (texto or "").strip()).replace("^", "**").replace("−", "-")
    if not limpio:
        raise ValueError("el gráfico necesita una función, por ejemplo: funcion: '-x**2 + 4*x'")
    try:
        expr = parse_expr(
            limpio,
            transformations=standard_transformations + (implicit_multiplication_application,),
            evaluate=True,
        )
    except Exception as e:  # sympy lanza de todo según el error
        raise ValueError(f"no entiendo la función «{texto}» ({type(e).__name__}: {e})") from e
    libres = sorted(expr.free_symbols, key=str)
    if not libres:
        raise ValueError(f"«{texto}» no tiene ninguna variable; escribe algo como '2*x + 3'")
    if len(libres) > 1:
        nombres = ", ".join(str(s) for s in libres)
        raise ValueError(f"«{texto}» tiene más de una variable ({nombres}); el gráfico es de una sola")
    simbolo = libres[0]
    if variable and variable.strip() and variable.strip() != str(simbolo):
        raise ValueError(f"la función usa «{simbolo}», pero el guion dice variable: '{variable}'")
    try:
        # evaluate=False preserva el dominio real de expresiones como sqrt(x)**2 o (x**2-4)/(x-2),
        # evitando que SymPy cancele la raíz o el denominador antes de evaluar con math.
        expr_dominio = parse_expr(
            limpio,
            local_dict={str(simbolo): simbolo},
            transformations=standard_transformations + (implicit_multiplication_application,),
            evaluate=False,
        )
    except Exception:
        expr_dominio = expr
    return expr_dominio, simbolo


def _biseccion(f: Callable[[float], float | None], a: float, b: float) -> float | None:
    fa, fb = f(a), f(b)
    if fa is None or fb is None or fa * fb > 0:
        return None
    for _ in range(60):
        m = (a + b) / 2
        fm = f(m)
        if fm is None:
            return None
        if abs(fm) < 1e-12 or (b - a) < 1e-9:
            return m
        if fa * fm <= 0:
            b, fb = m, fm
        else:
            a, fa = m, fm
    return (a + b) / 2


def _cambios_de_signo(pares: list[tuple[float, float]], f: Callable[[float], float | None]) -> list[float]:
    """Raíces de una serie muestreada, afinadas por bisección sobre la función real.

    Si la bisección falla es porque entre los dos puntos la función no existe (un 1/x en el 0),
    así que ese salto se descarta: una asíntota vertical no es una raíz.
    """
    puntos: list[float] = []
    for (x0, y0), (x1, y1) in zip(pares, pares[1:], strict=False):
        if y0 == 0.0:
            puntos.append(x0)
        elif y0 * y1 < 0:
            r = _biseccion(f, x0, x1)
            if r is not None:
                puntos.append(r)
    return _sin_repetidos(puntos)


def _sin_repetidos(valores: list[float], tolerancia: float = 0.05) -> list[float]:
    """Puntos redondeados a lo que se puede escribir en la pizarra, sin duplicados."""
    salida: list[float] = []
    for v in sorted(_bonito(x) for x in valores):
        if not salida or abs(v - salida[-1]) > tolerancia:
            salida.append(v)
    return salida


def _muestrear(ventana: tuple[float, float], f: Callable[[float], float | None]) -> list[tuple[float, float]]:
    x0, x1 = ventana
    pares: list[tuple[float, float]] = []
    for i in range(_MUESTREO):
        x = x0 + (x1 - x0) * i / (_MUESTREO - 1)
        y = f(x)
        if y is not None:
            pares.append((x, y))
    return pares


def _vertice(
    pares: list[tuple[float, float]], f: Callable[[float], float | None]
) -> tuple[float, float] | None:
    """El máximo o mínimo, solo si la curva tiene exactamente uno (una parábola; no un seno)."""
    pendiente = [
        (x0, (y1 - y0) / (x1 - x0)) for (x0, y0), (x1, y1) in zip(pares, pares[1:], strict=False) if x1 != x0
    ]
    cambios = [(x0, x1) for (x0, p0), (x1, p1) in zip(pendiente, pendiente[1:], strict=False) if p0 * p1 < 0]
    if len(cambios) != 1:
        return None
    a, b = cambios[0]
    h = max((b - a) / 4, 1e-9)

    def derivada(x: float) -> float | None:
        ya, yb = f(x - h), f(x + h)
        return None if ya is None or yb is None else (yb - ya) / (2 * h)

    vx = _biseccion(derivada, a, b)
    if vx is None:
        vx = (a + b) / 2
    vy = f(vx)
    return None if vy is None else (_bonito(vx), _bonito(vy))


def _rango_por_defecto(raices: list[float], vertice_x: float | None) -> tuple[float, float]:
    """La ventana que se entiende en un celular, alrededor de lo que pasa cerca del eje Y.

    `sen(x)` tiene decenas de raíces en la pasada amplia: tomar la primera y la última dejaría
    una onda diminuta en el medio del cuadro, así que se mira el grupo de 2 o 3 que cruza el 0.
    """
    r = sorted(raices)
    if len(r) >= 2:
        tramos = [r[i : i + 2] for i in range(len(r) - 1)] + [r[i : i + 3] for i in range(len(r) - 2)]
        grupo = min(tramos, key=lambda t: abs((t[0] + t[-1]) / 2) - 0.3 * (t[-1] - t[0]))
        x0, x1 = grupo[0], grupo[-1]
        margen = max(x1 - x0, 1.0) * 0.35
        return _bonito(x0 - margen), _bonito(x1 + margen)
    if len(raices) == 1:
        return _bonito(raices[0] - 5), _bonito(raices[0] + 5)
    if vertice_x is not None:
        return _bonito(vertice_x - 4), _bonito(vertice_x + 4)
    return -5.0, 5.0


def analizar_funcion(
    texto: str,
    variable: str | None = None,
    rango: list[float] | None = None,
    marcar: list[float] | None = None,
    rango_y: list[float] | None = None,
) -> Funcion:
    """Lee `funcion:` del guion y calcula raíces, vértice y un rango que se entienda en el celular."""
    from sympy import lambdify

    expr, simbolo = _analizar_funcion(texto, variable)
    nombre = str(simbolo)
    crudo = lambdify(simbolo, expr, modules="math")

    def evaluar(x: float) -> float | None:
        """Nada de excepciones: un 1/0 o una raíz de número negativo simplemente no devuelven punto."""
        try:
            valor = crudo(float(x))
        except (ValueError, ZeroDivisionError, OverflowError, TypeError):
            return None
        if valor is None or isinstance(valor, complex):
            return None
        valor = float(valor)
        return valor if math.isfinite(valor) else None

    ventana: tuple[float, float] | None = None
    if rango:
        if len(rango) != 2:
            raise ValueError("el rango son dos números: el mínimo y el máximo, ej. rango: [0, 5]")
        x0, x1 = float(rango[0]), float(rango[1])
        if not (math.isfinite(x0) and math.isfinite(x1)) or x0 >= x1:
            raise ValueError(f"el rango de {nombre} no sirve: [{rango[0]}, {rango[1]}]")
        ventana = (x0, x1)

    alto: tuple[float, float] | None = None
    if rango_y:
        if len(rango_y) != 2:
            raise ValueError("el rango_y son dos números: el mínimo y el máximo, ej. rango_y: [0, 1.15]")
        y0, y1 = float(rango_y[0]), float(rango_y[1])
        if not (math.isfinite(y0) and math.isfinite(y1)) or y0 >= y1:
            raise ValueError(f"el rango_y de {nombre} no sirve: [{rango_y[0]}, {rango_y[1]}]")
        alto = (y0, y1)

    pares = _muestrear(ventana or (-10.0, 10.0), evaluar)
    if len(pares) < 2:
        raise ValueError(f"«{texto}» no entrega números en la ventana mirada; prueba otra función")

    raices = _cambios_de_signo(pares, evaluar)
    vertice = _vertice(pares, evaluar)
    if ventana is None:
        ventana = _rango_por_defecto(
            [r for r in raices if -10.0 <= r <= 10.0], vertice[0] if vertice else None
        )
        raices = [r for r in raices if ventana[0] <= r <= ventana[1]]

    marcas: list[float] = []
    for p in list(marcar or []):
        if not math.isfinite(float(p)) or not (ventana[0] <= float(p) <= ventana[1]):
            raise ValueError(f"el punto marcado {p} queda fuera del rango [{ventana[0]}, {ventana[1]}]")
        marcas.append(float(p))
    if not marcas:
        # Sin `marcar:`, se rotulan las raíces más céntricas (tres como mucho) y el vértice.
        marcas = sorted(_bonito(r) for r in sorted(raices, key=lambda r: abs(r))[:3])
        if vertice and vertice[0] not in marcas:
            marcas.append(vertice[0])

    return Funcion(
        expresion=re.sub(r"\s+", " ", (texto or "").strip()),
        variable=nombre,
        evaluar=evaluar,
        rango_x=ventana,
        puntos=_sin_repetidos(marcas),
        vertice=vertice,
        ventana_y=alto,
    )


def normalizar_vectores(valores: list[str]) -> list[str]:
    """Acepta las flechas sin distinguir mayúsculas y las devuelve como las conoce el motor.

    «f», «v» y «a» son minúsculas a propósito (rozamiento, velocidad, aceleración), así que
    no se pueden pasar a mayúsculas: se busca el símbolo canónico ignoriendo las mayúsculas.
    """
    canonicos = {clave.lower(): clave for clave in VECTORES}
    salida: list[str] = []
    for v in valores:
        clave = canonicos.get(str(v).strip().lower())
        if clave is None:
            raise ValueError(f"no sé dibujar la flecha «{v}»; usa las que conozco: {', '.join(VECTORES)}")
        if clave not in salida:
            salida.append(clave)
    if not salida:
        raise ValueError("el diagrama necesita al menos una flecha, ej. vectores: ['P', 'N']")
    return salida


def analizar_circuito(fuente: str | None, resistencias: list[str]) -> tuple[float, list[float]]:
    """Saca el número de «12 V» y de «4 Ω»; sin eso no hay proporciones que dibujar."""

    def numero(valor: str, que: str, ejemplo: str) -> float:
        m = re.search(r"-?\d+(?:[.,]\d+)?", str(valor or ""))
        if not m:
            raise ValueError(f"{que} necesita un número con su unidad, ej. «{ejemplo}»")
        n = float(m.group().replace(",", "."))
        if n <= 0:
            raise ValueError(f"{que} debe ser un número positivo, y leí «{valor}»")
        return n

    if not fuente:
        raise ValueError("el circuito necesita la fuente, ej. fuente: '12 V'")
    if len(resistencias) < 2:
        raise ValueError("el circuito necesita al menos dos resistencias para verse algo")
    if len(resistencias) > 4:
        raise ValueError("con más de 4 resistencias el dibujo ya no se entiende en un celular")
    return numero(fuente, "la fuente", "9 V"), [
        numero(r, f"la resistencia #{i}", "4 Ω") for i, r in enumerate(resistencias, 1)
    ]


def analizar_poligono(lados: int, lado: str | None) -> Poligono:
    """Todo lo que se puede saber de un polígono regular sabiendo cuántos lados tiene y cuánto mide uno.

    La base queda apoyada horizontal a propósito: un cuadrado que se sostiene en una punta se lee
    mal en la pantalla del celular, aunque geométricamente sea el mismo cuadrado.
    """
    if lados < 3:
        raise ValueError(f"un polígono necesita 3 lados o más, y el guion pide {lados}")
    texto = str(lado or "").strip()
    m = re.search(r"\d+(?:[.,]\d+)?", texto)
    if not m:
        raise ValueError(f"la medida del lado necesita un número, ej. «12 cm»; el guion dice «{lado}»")
    valor = float(m.group().replace(",", "."))
    if valor <= 0:
        raise ValueError(f"el lado debe medir más que cero, y leí «{lado}»")

    mitad = math.pi / lados
    radio = valor / (2 * math.sin(mitad))
    desfase = 90.0 if lados % 2 else 90.0 + 180.0 / lados
    vertices = [
        (
            radio * math.cos(math.radians(desfase + k * 360.0 / lados)),
            radio * math.sin(math.radians(desfase + k * 360.0 / lados)),
        )
        for k in range(lados)
    ]
    return Poligono(
        lados=lados,
        lado=valor,
        unidad=texto[m.end() :].strip().split("/")[0],
        apotema=valor / (2 * math.tan(mitad)),
        radio=radio,
        angulo_interior=(lados - 2) * 180.0 / lados,
        angulo_central=360.0 / lados,
        vertices=vertices,
    )


def analizar_agujero(
    figura: Poligono, diametro: str | None, sitio: Any = None
) -> tuple[float, float, float]:
    """El diámetro del agujero y su centro [x, y], en las mismas unidades del lado del polígono.

    No basta comparar el radio con la apotema: corrido hacia un vértice, el círculo puede salirse por
    las dos aristas que se juntan allí aunque su centro quede adentro. Se mide la distancia a cada
    arista, y si el agujero la cruza, el guion pidió algo que ninguna placa tiene.
    """
    d, _ = _medida_solido(diametro, "diámetro del agujero")
    x, y = 0.0, 0.0
    if sitio is not None:
        coords = [float(v) for v in sitio]
        if len(coords) != 2:
            raise ValueError(f"agujero_en son dos coordenadas [x, y] y el guion dio {len(coords)}")
        x, y = coords
    radio = d / 2.0

    borde = min(
        abs((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]))
        / math.hypot(b[0] - a[0], b[1] - a[1])
        for a, b in zip(figura.vertices, [*figura.vertices[1:], figura.vertices[0]])
    )
    if borde < radio - 1e-6:
        raise ValueError(
            f"en ese sitio la placa deja un agujero de {_bonito(2 * borde)} como mucho: "
            f"con «{diametro}» asoma por una arista"
        )
    return d, _bonito(x), _bonito(y)


def analizar_triangulo_rectangulo(
    cateto_a: Any = None,
    cateto_b: Any = None,
    hipotenusa: Any = None,
    anotar: list[str] | None = None,
) -> TrianguloRectangulo:
    """Calcula las medidas y rótulos de un triángulo rectángulo según el Teorema de Pitágoras.

    Permite que dos lados sean conocidos y el tercero incógnita (ej. '¿?', 'b = ¿?'),
    calculando geométricamente la proporción correcta para el dibujo en pantalla.
    """
    def parse_lado(val: Any) -> tuple[float | None, str, str]:
        if val is None:
            return None, "", ""
        s = str(val).strip()
        if not s:
            return None, "", ""
        if "?" in s or "¿" in s:
            return None, "", s
        m = re.search(r"\d+(?:[.,]\d+)?", s)
        if not m:
            return None, "", s
        num = float(m.group().replace(",", "."))
        uni = s[m.end() :].strip().split("/")[0]
        return num, uni, s

    va, ua, ra = parse_lado(cateto_a)
    vb, ub, rb = parse_lado(cateto_b)
    vc, uc, rc = parse_lado(hipotenusa)
    unidad = ua or ub or uc or ""

    if va is not None and vb is not None:
        geom_a = va
        geom_b = vb
        geom_c = vc if vc is not None else math.hypot(va, vb)
    elif va is not None and vc is not None:
        geom_a = va
        geom_c = vc
        if vc <= va:
            raise ValueError(f"la hipotenusa ({vc}) debe ser mayor que el cateto ({va})")
        geom_b = vb if vb is not None else math.sqrt(vc**2 - va**2)
    elif vb is not None and vc is not None:
        geom_b = vb
        geom_c = vc
        if vc <= vb:
            raise ValueError(f"la hipotenusa ({vc}) debe ser mayor que el cateto ({vb})")
        geom_a = va if va is not None else math.sqrt(vc**2 - vb**2)
    else:
        geom_a, geom_b, geom_c = 3.0, 4.0, 5.0

    def _num_str(v: float) -> str:
        return str(int(v)) if v == int(v) else str(round(v, 2))

    rot_a = ra or f"{_num_str(geom_a)}{unidad}".strip()
    rot_b = rb or f"{_num_str(geom_b)}{unidad}".strip()
    rot_c = rc or f"{_num_str(geom_c)}{unidad}".strip()

    return TrianguloRectangulo(
        cateto_a=geom_a,
        cateto_b=geom_b,
        hipotenusa=geom_c,
        rotulo_a=rot_a,
        rotulo_b=rot_b,
        rotulo_c=rot_c,
        unidad=unidad,
        marcas=list(anotar or []),
    )


@dataclass
class Proyectil:
    """Un lanzamiento sin roce: el vuelo completo resuelto desde la velocidad inicial."""

    velocidad: float
    angulo: float
    unidad: str  # la de las distancias: de «20 m/s» sale «m»
    tiempo: float  # s, del lanzamiento a la caída
    alcance: float  # m, cuánto avanza en horizontal
    altura: float  # m, lo más alto que llega
    horizontal: float  # m/s, la componente que no cambia nunca
    vertical: float  # m/s, la componente con la que parte hacia arriba


def analizar_proyectil(velocidad: str | None, angulo: float, gravedad: float = 9.8) -> Proyectil:
    """Convierte la velocidad a m/s y resuelve el vuelo con sus componentes."""
    v0, unidad = _medida_solido(velocidad, "velocidad de lanzamiento", hasta_barra=True)
    clave = unidad.replace(" ", "").lower()
    if clave and clave not in _VELOCIDAD_EN_MS:
        raise ValueError(
            f"no reconozco la unidad de la velocidad («{unidad}»): usa mm/s, cm/s, m/s o km/h"
        )
    v0 *= _VELOCIDAD_EN_MS.get(clave, 1.0)
    if not 0 < angulo < 90:
        raise ValueError(f"el ángulo de lanzamiento va entre 0 y 90 grados, y dice {angulo}")
    rad = math.radians(angulo)
    vertical = v0 * math.sin(rad)
    horizontal = v0 * math.cos(rad)
    tiempo = 2 * vertical / gravedad
    return Proyectil(
        velocidad=v0,
        angulo=angulo,
        unidad="m",
        tiempo=tiempo,
        alcance=horizontal * tiempo,
        altura=vertical**2 / (2 * gravedad),
        horizontal=horizontal,
        vertical=vertical,
    )


@dataclass
class Rival:
    """Un cuerpo de la carrera: el letrero que se ve en pantalla y la masa que ese letrero nombra."""

    etiqueta: str
    masa: float | None  # None si el letrero no dice un número («pluma», «martillo»)


@dataclass
class Carrera:
    """Dos cuerpos soltados desde la misma altura: la masa no entra en su tiempo de caída."""

    altura: float  # en la unidad del guion, lo que se escribe en pantalla
    unidad: str  # "m", "cm"…
    tiempo: float  # s reales de caída
    gravedad: float  # m/s²
    rivales: list[Rival]
    mito: str | None = None  # la creencia que se desmiente, ej. «el de 5 kg llega antes»

    def altura_en(self, t: float) -> float:
        """La altura que les queda a LOS DOS a los ``t`` segundos, en la unidad del guion."""
        if t <= 0.0:
            return self.altura
        if t >= self.tiempo:
            return 0.0
        return self.altura * (1.0 - (t / self.tiempo) ** 2)


def _masa_del_letrero(etiqueta: str) -> float | None:
    """El número que el letrero nombra («5 kg» → 5,0); None si el nombre no dice ninguno."""
    m = re.search(r"\d+(?:[.,]\d+)?", etiqueta)
    return float(m.group().replace(",", ".")) if m else None


def analizar_carrera(
    altura: str | None, rivales: list[str], gravedad: float = 9.8, mito: str | None = None
) -> Carrera:
    """La caída libre del reel, resuelta: ``t = √(2h/g)``, sin masa en la fórmula.

    La unidad del guion es la que se dibuja; los segundos salen de pasarla a metros, así «120 cm»
    tarda lo que tarda 1,2 m y no 120 segundos.
    """
    valor, unidad = _medida_solido(altura, "altura de la carrera")
    clave = unidad.strip().lower()
    if clave not in _LONGITUD_EN_METROS:
        raise ValueError(
            f"la altura de la carrera tiene que ser una distancia, ej. «20 m», y leí «{altura}»"
        )
    metros = valor * _LONGITUD_EN_METROS[clave]
    nombres = [str(r).strip() for r in rivales if str(r).strip()]
    if len(nombres) != 2:
        raise ValueError(
            f"una carrera necesita exactamente dos rivales, ej. ['5 kg', '2 kg'], y leí {len(nombres)}"
        )
    rivales_resueltos = [Rival(etiqueta=n, masa=_masa_del_letrero(n)) for n in nombres]
    return Carrera(
        altura=valor,
        unidad=unidad.strip(),
        tiempo=math.sqrt(2.0 * metros / gravedad),
        gravedad=gravedad,
        rivales=rivales_resueltos,
        mito=(mito or "").strip() or None,
    )


def analizar_busqueda(
    velocidad: str, blanco: float, primer_angulo: float, paso_grados: float | None = None
) -> simulacion.BusquedaAngulo:
    """Los ángulos que se prueban uno por uno hasta que la bola llega al blanco (``simulacion.py``).

    Cada alcance lo calcula ``analizar_proyectil``, la misma cuenta del reel: lo que cae en el TikTok es
    exactamente lo que el reel resuelve con la fórmula.
    """
    from . import simulacion

    return simulacion.buscar_angulo(
        velocidad, blanco, primer_angulo, 1.0 if paso_grados is None else paso_grados
    )


@dataclass
class AnguloTrig:
    """Un ángulo en el círculo: el punto donde cae el radio y las tres razones que se ven ahí."""

    grados: float  # ya dentro de la vuelta (0 a 360)
    seno: float
    coseno: float
    tangente: float | None  # None en 90° y 270°: ahí la recta del radio nunca toca la tangente
    cuadrante: int  # 1 a 4


def analizar_angulo(grados: float) -> AnguloTrig:
    """Resuelve el ángulo en el círculo unitario: 390° es lo mismo que 30°."""
    g = float(grados) % 360.0
    rad = math.radians(g)
    seno, coseno = math.sin(rad), math.cos(rad)
    tangente = None if abs(coseno) < 1e-9 else seno / coseno
    return AnguloTrig(
        grados=g,
        seno=seno,
        coseno=coseno,
        tangente=tangente,
        cuadrante=int(g // 90) % 4 + 1,
    )


@dataclass
class Solido:
    """Un cuerpo de los de siempre, con su volumen y su área ya resueltos."""

    figura: str  # cubo, cilindro, cono, esfera o tuerca
    unidad: str  # la de las medidas: de «3 cm» sale «cm»
    volumen: float
    area: float  # el área total de su superficie
    area_base: float = 0.0  # la cara que se ve de piso: la que multiplica la altura en V = A_b·h
    radio: float | None = None
    altura: float | None = None
    lado: float | None = None

    def nota(self, marca: str, vista: str = "") -> tuple[str, float, str]:
        """(rótulo, valor, sufijo) de una anotación del cuerpo.

        De piso la cámara mira la base, así que el área que se anota es la basal; mirando el cuerpo
        entero sigue siendo la de toda la superficie (la lata y el cubo partido la piden así).
        """
        if marca == "volumen":
            return "V", self.volumen, "³"
        if marca in ("altura", "h"):
            return "h", self.altura or 0.0, ""
        if marca in ("radio", "r"):
            return "r", self.radio or 0.0, ""
        if marca in ("lado", "a"):
            return "a", self.lado or 0.0, ""
        if marca in ("generatriz", "g"):
            g = math.hypot(self.radio or 0.0, self.altura or 0.0) if self.figura == "cono" else 0.0
            return "g", round(g, 2), ""
        if vista == "piso" or marca in ("area_base", "base"):
            return "A base", self.area_base, "²"
        return "A", self.area, "²"


def _medida_solido(texto: str | None, nombre: str, hasta_barra: bool = False) -> tuple[float, str]:
    """Saca el número y la unidad de «3 cm»; si no hay número, lo dice en español.

    Con `hasta_barra` se conserva lo que va después de la «/», que hace falta en un caudal.
    """
    crudo = str(texto or "")
    m = re.search(r"-?\d+(?:[.,]\d+)?", crudo)
    if not m:
        raise ValueError(
            f"la medida de {nombre} necesita un número con su unidad, ej. «3 cm», y leí «{crudo}»"
        )
    valor = float(m.group().replace(",", "."))
    if valor <= 0:
        raise ValueError(f"la medida de {nombre} debe ser positiva, y leí «{crudo}»")
    resto = crudo[m.end() :].strip()
    return valor, resto if hasta_barra else resto.split("/")[0]


def analizar_solido(
    figura: str, lado: str | None = None, radio: str | None = None, altura: str | None = None
) -> Solido:
    """Resuelve el cuerpo con las fórmulas del cuaderno (el cono usa su generatriz)."""
    if figura not in SOLIDOS:
        raise ValueError(f"el motor sabe dibujar {', '.join(SOLIDOS)}, y le pedí «{figura}»")
    pares = [
        (nombre, crudo)
        for nombre, crudo in (("lado", lado), ("radio", radio), ("altura", altura))
        if crudo not in (None, "")
    ]
    for nombre, crudo in pares:
        _, uni = _medida_solido(crudo, nombre, hasta_barra=True)
        if uni and uni.lower() not in _LONGITUD_EN_METROS:
            raise ValueError(f"no reconozco la unidad de {nombre} («{uni}»): usa mm, cm, dm, m o km")
    valores, unidad = _longitudes(pares)
    unidad = unidad.lower()
    medidas = {nombre: valor for (nombre, _), valor in zip(pares, valores, strict=True)}

    def exigir(*nombres: str) -> None:
        for nombre in nombres:
            if nombre not in medidas:
                raise ValueError(
                    f"el {figura} necesita la medida de {nombre} con su unidad, ej. {nombre}: '3 cm'"
                )

    if figura == "cubo":
        exigir("lado")
        a = medidas["lado"]
        volumen, area, base = a**3, 6 * a * a, a * a
    elif figura == "esfera":
        exigir("radio")
        r = medidas["radio"]
        volumen, area, base = 4 * math.pi * r**3 / 3, 4 * math.pi * r * r, math.pi * r * r
    elif figura == "cilindro":
        exigir("radio", "altura")
        r, h = medidas["radio"], medidas["altura"]
        volumen, area, base = math.pi * r * r * h, 2 * math.pi * r * (r + h), math.pi * r * r
    elif figura == "tuerca":
        # El cuerpo del perno: un prisma hexagonal con su boca abierta. La sección es el hexágono menos el
        # círculo, y al área le toca también la pared del agujero, que es superficie de verdad.
        exigir("lado", "altura", "radio")
        s, e, rb = medidas["lado"], medidas["altura"], medidas["radio"]
        apotema = s * math.sqrt(3) / 2
        if rb >= apotema:
            raise ValueError(
                f"una boca de radio {rb:g} se comería la pared de la tuerca: un hexágono de lado {s:g} mm "
                f"solo tiene {apotema:g} mm hasta su cara plana"
            )
        cara = (3 * math.sqrt(3) / 2) * s * s - math.pi * rb * rb
        volumen, area, base = cara * e, 6 * s * e + 2 * cara + 2 * math.pi * rb * e, cara
    else:
        exigir("radio", "altura")
        r, h = medidas["radio"], medidas["altura"]
        volumen, area, base = math.pi * r * r * h / 3, math.pi * r * (r + math.hypot(r, h)), math.pi * r * r
    return Solido(
        figura=figura,
        unidad=unidad,
        volumen=volumen,
        area=area,
        area_base=base,
        radio=medidas.get("radio"),
        altura=medidas.get("altura"),
        lado=medidas.get("lado"),
    )


@dataclass
class Vector3D:
    """Un vector metido en una caja: su sombra sobre el piso y su largo, ya resueltos."""

    x: float
    y: float
    z: float
    piso: float  # la diagonal de la base: el Pitágoras que se ve acostado
    norma: float  # el largo del vector: el Pitágoras que se ve parado
    unidad: str = ""


def analizar_vector_3d(componentes: list[float], unidad: str = "") -> Vector3D:
    """Las dos longitudes que se dibujan: √(x²+y²) en el piso y √(piso²+z²) a lo largo del vector."""
    if len(componentes or []) != 3:
        raise ValueError("un vector en el espacio necesita sus tres componentes (x, y, z), ej. «3; 4; 12»")
    try:
        x, y, z = (float(v) for v in componentes)
    except (TypeError, ValueError):
        crudo = "; ".join(str(v) for v in componentes)
        raise ValueError(f"las tres componentes del vector tienen que ser números, y leí «{crudo}»") from None
    if x == 0 and y == 0 and z == 0:
        raise ValueError("un vector de (0, 0, 0) no tiene largo ni dirección: revisa las tres componentes")
    piso = math.hypot(x, y)
    return Vector3D(x=x, y=y, z=z, piso=piso, norma=math.hypot(piso, z), unidad=unidad or "")


@dataclass
class Venn:
    """Dos conjuntos que se cruzan: cuántos viven en cada una de las cuatro regiones."""

    solo_a: int
    solo_b: int
    ambos: int
    fuera: int
    total: int


def analizar_venn(solo_a: int, solo_b: int, ambos: int, fuera: int = 0) -> Venn:
    """Suma las cuatro regiones; ningún contaje puede faltar ni ser negativo."""
    regiones = {"solo A": solo_a, "solo B": solo_b, "ambos": ambos, "fuera": fuera}
    for nombre, valor in regiones.items():
        if valor is None or int(valor) < 0:
            raise ValueError(f"el contaje de «{nombre}» no puede ser negativo ni faltar, y leí «{valor}»")
    valores = [int(v) for v in regiones.values()]
    return Venn(valores[0], valores[1], valores[2], valores[3], sum(valores))


@dataclass
class Recta:
    """La recta numérica con un intervalo o un rayo marcado, y la ventana donde se dibuja."""

    a: float
    b: float | None
    incluye_a: bool
    incluye_b: bool
    derecha: bool  # hacia dónde apunta el rayo cuando no hay b
    es_rayo: bool
    x0: float  # ventana visible de la recta
    x1: float


def analizar_recta(
    a: float, b: float | None = None, incluye_a: bool = True, incluye_b: bool = True, derecha: bool = True
) -> Recta:
    """Deja la ventana con aire a los lados: el intervalo nunca toca el borde de la hoja."""
    a = float(a)
    if b is None:
        x0, x1 = (a - 1.5, a + 4.5) if derecha else (a - 4.5, a + 1.5)
        return Recta(a, None, incluye_a, incluye_b, derecha, True, x0, x1)
    b = float(b)
    if b <= a:
        raise ValueError(
            f"el extremo derecho de la recta debe ser mayor que el izquierdo: {b} no es mayor que {a}"
        )
    pad = max(1.0, (b - a) * 0.35)
    return Recta(a, b, incluye_a, incluye_b, derecha, False, a - pad, b + pad)


@dataclass
class Probabilidad:
    """La regla de Laplace: casos favorables sobre casos totales."""

    favorables: int
    totales: int
    p: float


def analizar_probabilidad(favorables: int, totales: int) -> Probabilidad:
    f, t = int(favorables), int(totales)
    if t <= 0:
        raise ValueError(f"los casos totales deben ser al menos 1, y leí {t}")
    if not 0 <= f <= t:
        raise ValueError(f"los casos favorables van entre 0 y los totales ({t}), y leí {f} favorables")
    return Probabilidad(f, t, f / t)


@dataclass
class Categoria:
    """Un pedazo de los datos: su nombre, su valor y la fracción que ocupa del total."""

    nombre: str
    valor: float
    fraccion: float


@dataclass
class Torta:
    """Las porciones de la torta, listas para convertirse en ángulos."""

    categorias: list[Categoria]
    total: float


@dataclass
class Barras:
    """Las barras, con el total y el valor más alto para escalar la altura."""

    categorias: list[Categoria]
    total: float
    maximo: float


def _leer_categorias(categorias: list[str]) -> list[tuple[str, float]]:
    """De una lista como ['Fútbol 12', ...] saca (nombre, valor); el número va al final."""
    lista = list(categorias or [])
    if len(lista) < 2 or len(lista) > 6:
        raise ValueError(
            f"una torta o unas barras van entre dos y seis categorías para que se lean en el celular, y leí {len(lista)}"
        )
    pares: list[tuple[str, float]] = []
    for entrada in lista:
        texto = str(entrada).strip()
        coincidencia = re.match(r"^(.*?)\s+(-?\d+(?:[.,]\d+)?)$", texto)
        if not coincidencia:
            raise ValueError(
                f"la categoría «{texto}» no termina en un número; escribe por ejemplo «Fútbol 12»"
            )
        nombre = coincidencia.group(1).strip()
        valor = float(coincidencia.group(2).replace(",", "."))
        pares.append((nombre, valor))
    return pares


def analizar_torta(categorias: list[str]) -> Torta:
    pares = _leer_categorias(categorias)
    for nombre, valor in pares:
        if valor <= 0:
            raise ValueError(
                f"el valor de «{nombre}» debe ser positivo (una porción de torta no puede ser {valor})"
            )
    total = sum(v for _, v in pares)
    datos = [Categoria(nombre, valor, valor / total) for nombre, valor in pares]
    return Torta(datos, total)


def analizar_barras(categorias: list[str]) -> Barras:
    pares = _leer_categorias(categorias)
    for nombre, valor in pares:
        if valor <= 0:
            raise ValueError(f"el valor de «{nombre}» debe ser positivo (una barra no puede medir {valor})")
    total = sum(v for _, v in pares)
    maximo = max(v for _, v in pares)
    datos = [Categoria(nombre, valor, valor / total) for nombre, valor in pares]
    return Barras(datos, total, maximo)


@dataclass
class Onda:
    """Una onda transversal: amplitud y longitud de onda, y lo que se pueda deducir del período."""

    amplitud: float
    longitud: float  # lambda, la distancia entre dos crestas
    unidad: str  # la de las medidas: de «2 m» sale «m»
    periodo: float | None  # segundos entre dos crestas
    frecuencia: float | None  # 1 / periodo
    velocidad: float | None  # lambda / periodo


def analizar_onda(amplitud: str, longitud_onda: str, periodo: float | None = None) -> Onda:
    """Con período dice frecuencia y velocidad (v = λ/T); sin él, solo dibuja la forma."""
    a, uni_a = _medida_solido(amplitud, "amplitud")
    lam, uni_l = _medida_solido(longitud_onda, "longitud de onda")
    if periodo is None:
        return Onda(a, lam, uni_a or uni_l, None, None, None)
    T = float(periodo)
    if T <= 0:
        raise ValueError(f"el período debe ser positivo (es un tiempo), y leí {T}")
    return Onda(a, lam, uni_a or uni_l, T, 1.0 / T, lam / T)


@dataclass
class Energia:
    """La energía total repartida en sus formas: cada tramo con su fracción del todo."""

    tramos: list[Categoria]
    total: float


def analizar_energia(categorias: list[str]) -> Energia:
    pares = _leer_categorias(categorias)
    for nombre, valor in pares:
        if valor <= 0:
            raise ValueError(f"la energía en «{nombre}» debe ser positiva (un tramo no puede ser {valor})")
    total = sum(v for _, v in pares)
    tramos = [Categoria(nombre, valor, valor / total) for nombre, valor in pares]
    return Energia(tramos, total)


@dataclass
class Optica:
    """La refracción de Snell: el ángulo que sale y el crítico por si hay reflexión total."""

    n1: float
    n2: float
    incidencia: float  # grados medidos desde la normal
    refraccion: float | None  # None = reflexión total: el raye no pasa al segundo medio
    critico: float | None  # sólo existe cuando se viene de un medio más denso


def analizar_optica(n1: float, n2: float, incidencia: float) -> Optica:
    a, b = float(n1), float(n2)
    if a <= 0 or b <= 0:
        raise ValueError(f"los índices de refracción deben ser positivos, y leí {a} y {b}")
    g = float(incidencia)
    if not 0 <= g < 90:
        raise ValueError(f"el ángulo de incidencia va de 0 a 90 grados (medido desde la normal), y dice {g}")
    sen_r = a * math.sin(math.radians(g)) / b
    critico = math.degrees(math.asin(b / a)) if a > b else None
    if sen_r > 1:
        return Optica(a, b, g, None, critico)
    return Optica(a, b, g, math.degrees(math.asin(sen_r)), critico)


@dataclass
class Pendulo:
    """Un hilo con un peso al cabo: su período solo depende del largo (y de la gravedad)."""

    longitud: float
    unidad: str
    angulo: float  # cuánto se apartó de la vertical, en grados
    periodo: float


def analizar_pendulo(longitud: str, angulo: float, gravedad: float = 9.8) -> Pendulo:
    L, uni = _medida_solido(longitud, "longitud")
    a = float(angulo)
    if not 0 < a < 90:
        raise ValueError(
            f"el ángulo del péndulo va entre 0 y 90 grados (lo que se aparta de la vertical), y dice {a}"
        )
    # El período se calcula en metros: «80 cm» son 0,8 m, no 80.
    return Pendulo(L, uni, a, 2 * math.pi * math.sqrt(_a_metros(L, uni) / gravedad))


@dataclass
class Resorte:
    """La ley de Hooke: cuánto cuesta estirar el resorte lo dice su constante."""

    constante: float  # N/m
    extension: float  # ya en metros
    fuerza: float
    limite_elastico: float | None = None
    duracion: float = DURACION_RESORTE

    @property
    def permanente(self) -> float:
        return max(0.0, self.extension - self.limite_elastico) if self.limite_elastico is not None else 0.0

    def estado(self, progreso: float) -> tuple[float, float, float]:
        """Extensión, fuerza y extensión plástica de un ciclo cuasiestático ideal."""
        p = min(max(progreso, 0.0), 1.0)
        if self.limite_elastico is None:
            x = self.extension * p * p * (3.0 - 2.0 * p)
            return x, self.constante * x, 0.0
        if p <= 0.5:
            x = self.extension * p / 0.5
            plastica = max(0.0, x - self.limite_elastico)
        else:
            plastica = self.permanente
            descarga = min((p - 0.5) / 0.35, 1.0)
            x = plastica + (self.extension - plastica) * (1.0 - descarga)
        return x, self.constante * (x - plastica), plastica


def _a_metros(valor: float, unidad: str) -> float:
    if unidad.startswith("km"):
        return valor * 1000
    if unidad.startswith("mm"):
        return valor / 1000
    if unidad.startswith("cm"):
        return valor / 100
    return valor


def analizar_resorte(
    constante: str, extension: str, limite_elastico: str | None = None, duracion: float | None = None
) -> Resorte:
    k, uni_k = _medida_solido(constante, "constante", hasta_barra=True)
    x, uni_x = _medida_solido(extension, "extensión", hasta_barra=True)
    x_m = _a_metros(x, uni_x)
    limite = None
    if limite_elastico is not None:
        if uni_k != "N/m":
            raise ValueError("la constante del modelo con límite debe expresarse en N/m")
        valor, unidad = _medida_solido(limite_elastico, "límite elástico", hasta_barra=True)
        if unidad not in _LONGITUD_EN_METROS:
            raise ValueError("el límite elástico necesita una longitud con unidad: mm, cm, dm, m o km")
        if uni_x not in _LONGITUD_EN_METROS:
            raise ValueError("la extensión necesita una longitud con unidad: mm, cm, dm, m o km")
        limite = valor * _LONGITUD_EN_METROS[unidad]
        x_m = x * _LONGITUD_EN_METROS[uni_x]
    segundos = (12.0 if limite is not None else DURACION_RESORTE) if duracion is None else duracion
    if not math.isfinite(segundos) or not 0 < segundos <= HASTA_MAXIMA:
        raise ValueError("la duración del resorte debe ser mayor que 0 y hasta 20 segundos")
    fuerza = k * (min(x_m, limite) if limite is not None else x_m)
    return Resorte(k, x_m, fuerza, limite, segundos)


@dataclass
class Escala:
    """Agrandar el lado «factor» veces: caben factor² cuadrados o factor³ cubos del original.

    Es el dibujo que demuestra: las piezas entran de a una y se cuentan antes de la fórmula.
    """

    lado: float
    unidad: str
    factor: int
    dimension: int  # 2 = área (cuadrados), 3 = volumen (cubos)

    @property
    def piezas(self) -> int:
        return self.factor**self.dimension

    @property
    def lado_grande(self) -> float:
        return self.lado * self.factor


def analizar_escala(lado: str, factor: int | float, dimension: int | float) -> Escala:
    a, unidad = _medida_solido(lado, "lado")
    if float(factor) != int(factor) or int(factor) not in (2, 3):
        raise ValueError(
            f"el factor de la escala va de 2 a 3 (el lado crece 2 o 3 veces), y leí «{factor}»"
        )
    if float(dimension) != int(dimension) or int(dimension) not in (2, 3):
        raise ValueError(
            f"la dimensión de la escala es 2 (área, cuadrados) o 3 (volumen, cubos), y leí «{dimension}»"
        )
    return Escala(a, unidad, int(factor), int(dimension))


@dataclass
class Polea:
    """La máquina de Atwood: la diferencia de masas manda y el conjunto entero se mueve."""

    m1: float
    m2: float
    aceleracion: float
    tension: float
    unidad: str = ""  # la de las masas: de «3 kg» sale «kg»


def analizar_polea(masa_a: str, masa_b: str, gravedad: float = 9.8) -> Polea:
    m1, uni = _medida_solido(masa_a, "masa A")
    m2, uni_b = _medida_solido(masa_b, "masa B")
    if m1 == m2:
        raise ValueError("con masas iguales la polea no se mueve: el video necesita otra pregunta")
    a = abs(m1 - m2) * gravedad / (m1 + m2)
    tension = 2 * m1 * m2 * gravedad / (m1 + m2)
    return Polea(m1, m2, a, tension, uni or uni_b)


# ---------------------------------------------------------------- tanque, viga y cercha


@dataclass
class Tanque:
    """El clásico de «entra y se escapa»: con la fisura el tanque tarda más y nunca se vacía solo."""

    capacidad: float
    unidad: str  # la del volumen: de «120 L» sale «L»
    entrada: float
    salida: float | None
    neto: float
    llenado: float  # capacidad / neto
    vaciado: float | None  # capacidad / salida; None si no hay fisura
    unidad_tiempo: str  # de «8 L/min» sale «min»


def _caudal(texto: str | None, nombre: str) -> tuple[float, str, str]:
    """Un caudal va siempre en «algo por tiempo»: 8 L/min, 1,5 m³/h."""
    valor, unidad = _medida_solido(texto, nombre, hasta_barra=True)
    if "/" not in unidad:
        raise ValueError(f"el caudal de {nombre} va por unidad de tiempo, ej. «8 L/min», y leí «{texto}»")
    volumen, tiempo = unidad.split("/", 1)
    return valor, volumen.strip(), tiempo.strip()


def analizar_tanque(capacidad: str, entrada: str, salida: str | None = None) -> Tanque:
    """Resuelve el tanque que se llena con una fisura abierta."""
    litros, uni = _medida_solido(capacidad, "capacidad")
    q_in, _, tiempo = _caudal(entrada, "entrada")
    q_out = None
    if (salida or "").strip():
        q_out, _, tiempo_out = _caudal(salida, "salida")
        if tiempo_out != tiempo:
            raise ValueError(
                f"la entrada mide en «por {tiempo}» y la salida en «por {tiempo_out}»: usan la misma unidad"
            )
    neto = q_in - (q_out or 0.0)
    if neto <= 0:
        raise ValueError(
            f"entra {q_in:g} y sale {(q_out or 0):g}: el tanque nunca se llena, el video necesita otra pregunta"
        )
    return Tanque(
        litros,
        uni,
        q_in,
        q_out,
        neto,
        litros / neto,
        litros / q_out if q_out else None,
        tiempo,
    )


@dataclass
class Viga:
    """Viga apoyada de luz L: con carga al centro o repartida, los apoyos y el momento máximo."""

    longitud: float
    unidad: str  # la del vano: de «4 m» sale «m»
    carga: float  # P en N, o w en N/m si viene repartida
    unidad_carga: str
    reaccion: float  # cada apoyo aguanta la mitad
    momento: float  # PL/4 o wL²/8, en el centro
    repartida: bool = False


def analizar_viga(longitud: str, carga: str, repartida: bool = False) -> Viga:
    """Aplica las fórmulas de la viga simplemente apoyada que salen en cualquier ramo."""
    L, uni = _medida_solido(longitud, "luz de la viga")
    valor, uni_carga = _medida_solido(carga, "carga de la viga", hasta_barra=True)
    if repartida:
        # w va en N/m: si el guion escribió «50 N» sin la barra, la pantalla mentiría.
        if "/" not in uni_carga:
            raise ValueError(f"una carga repartida se mide por metro, ej. «50 N/m», y leí «{carga}»")
        total = valor * L  # la carga repartida pesa sobre toda la luz
        momento = valor * L * L / 8.0
    else:
        total = valor
        momento = valor * L / 4.0
    return Viga(L, uni, valor, uni_carga, total / 2.0, momento, repartida)


@dataclass
class Cercha:
    """Cercha triangular simétrica: la carga al vértice se reparte en los dos paños inclinados."""

    base: float
    altura: float
    unidad: str
    carga: float
    unidad_carga: str
    angulo: float  # inclinación del paño sobre la horizontal, en grados
    esfuerzo: float  # P / (2 sen θ)
    reaccion: float  # P / 2


def analizar_cercha(base: str, altura: str, carga: str) -> Cercha:
    """El paño más tendido aguanta más: por eso una cercha baja da un esfuerzo mayor."""
    b, uni = _medida_solido(base, "base de la cercha")
    h, _ = _medida_solido(altura, "altura de la cercha")
    p, uni_carga = _medida_solido(carga, "carga de la cercha")
    angulo = math.degrees(math.atan2(h, b / 2.0))
    return Cercha(b, h, uni, p, uni_carga, angulo, p / (2.0 * math.sin(math.radians(angulo))), p / 2.0)


# ------------------------------------------------------------------ lazo, engranajes y Mohr


@dataclass
class Bloques:
    """El lazo de control: la realimentación se come ganancia, y con signo equivocado lo vuelve loco."""

    adelante: float  # la ganancia del bloque directo
    retro: float  # la ganancia del tramo de realimentación
    lazo_cerrado: float  # G / (1 ± G·H)
    negativa: bool = True  # la resta en el comparador, que es la que estabiliza


def _ganancia(texto: str | None, nombre: str) -> float:
    """Una ganancia va suelta, sin unidad: «10», «0.2», «-3,5»."""
    crudo = str(texto or "").strip().replace(",", ".")
    try:
        valor = float(crudo)
    except ValueError:
        raise ValueError(
            f"la ganancia de {nombre} necesita un número solo, ej. «10» o «0.2», y leí «{texto}»"
        ) from None
    if not math.isfinite(valor):
        raise ValueError(f"la ganancia de {nombre} tiene que ser un número finito, y leí «{texto}»")
    return valor


def analizar_bloques(adelante: str, retro: str, negativa: bool = True) -> Bloques:
    """Cierra el lazo con la fórmula que se aprende en el primer ramo de control."""
    g = _ganancia(adelante, "el bloque directo")
    h = _ganancia(retro, "la realimentación")
    malla = g * h
    denom = 1 + malla if negativa else 1 - malla
    if abs(denom) < 1e-9 or (not negativa and malla >= 1):
        raise ValueError(
            f"con G·H = {malla:g} el lazo es inestable: la salida se va al infinito y no hay video"
        )
    return Bloques(g, h, g / denom, negativa)


@dataclass
class Engranaje:
    """La pareja de dientes: el grande gira menos veces, y siempre al revés."""

    z1: int  # dientes de la conductora
    z2: int  # dientes de la conducida
    entrada: float  # las vueltas del eje rápido
    salida: float
    relacion: float  # z2 / z1: cuánto se multiplicó el torque
    unidad: str  # de «1200 rpm» sale «rpm»
    invertida: bool = True


def analizar_engranajes(dientes_a: str, dientes_b: str, rpm: str) -> Engranaje:
    """La relación de transmisión: los dientes mandan y el sentido se invierte en cada contacto."""

    def dientes(texto: str | None, nombre: str) -> int:
        valor = _ganancia(texto, nombre)
        if valor <= 0 or valor != int(valor):
            raise ValueError(f"los dientes de {nombre} se cuentan con un entero positivo, y leí «{texto}»")
        return int(valor)

    z1, z2 = dientes(dientes_a, "la rueda conductora"), dientes(dientes_b, "la rueda conducida")
    if z1 == z2:
        raise ValueError(
            f"con los mismos {z1} dientes no hay relación de transmisión: las dos ruedas dan lo mismo"
        )
    n, uni = _medida_solido(rpm, "la velocidad de entrada", hasta_barra=True)
    return Engranaje(z1, z2, n, n * z1 / z2, z2 / z1, uni or "rpm")


@dataclass
class Mohr:
    """El círculo de Mohr del estado plano de esfuerzos, con sus principales ya leídos."""

    sigma_x: float
    sigma_y: float
    cortante: float
    unidad: str  # de «80 MPa» sale «MPa»
    centro: float  # (σx + σy) / 2, sobre el eje horizontal
    radio: float
    principal_1: float  # el esfuerzo normal mayor
    principal_2: float
    max_cortante: float  # vale lo mismo que el radio
    angulo: float  # cuánto hay que girar el elemento para llegar al plano principal, en grados


def _esfuerzo(texto: str | None, nombre: str) -> tuple[float, str]:
    """Un esfuerzo con su unidad, admitiendo cero y negativos (que en Mohr son compresión)."""
    crudo = str(texto or "")
    m = re.search(r"-?\d+(?:[.,]\d+)?", crudo)
    if not m:
        raise ValueError(
            f"el esfuerzo de {nombre} necesita un número con su unidad, ej. «80 MPa», y leí «{crudo}»"
        )
    return float(m.group().replace(",", ".")), crudo[m.end() :].strip()


def analizar_mohr(sigma_x: str, sigma_y: str, cortante: str) -> Mohr:
    """Traza el círculo: su centro, su radio y los dos esfuerzos principales que lee el ingeniero."""
    sx, uni = _esfuerzo(sigma_x, "σx")
    sy, _ = _esfuerzo(sigma_y, "σy")
    t, _ = _esfuerzo(cortante, "τxy")
    centro = (sx + sy) / 2.0
    radio = math.hypot((sx - sy) / 2.0, t)
    return Mohr(
        sx,
        sy,
        t,
        uni,
        centro,
        radio,
        centro + radio,
        centro - radio,
        radio,
        math.degrees(math.atan2(2.0 * t, sx - sy)) / 2.0,
    )


# --------------------------------------------------------------------------------------
# Los dos que no tienen fórmula: se integran con SciPy (simulacion.py)
# --------------------------------------------------------------------------------------


def _a_kilos(valor: float, unidad: str) -> float:
    """«500 g» son 0,5 kg: la integral se escribe en kilo y en metro, no en lo que salió en la clase."""
    u = unidad or ""
    if u.startswith("mg"):
        return valor / 1_000_000.0
    return valor / 1000.0 if u.startswith("g") else valor


def _desde_metros(unidad: str) -> float:
    """Cuántas unidades del guion hay en un metro, para devolver la curva en la medida que se escribió."""
    u = (unidad or "").strip()
    if u.startswith("km"):
        return 0.001
    if u.startswith("mm"):
        return 1000.0
    if u.startswith("cm"):
        return 100.0
    return 1.0


def _duracion_simulada(valor: float | None, por_defecto: float) -> float:
    hasta = por_defecto if valor is None else float(valor)
    if not 0 < hasta <= HASTA_MAXIMA:
        raise ValueError(f"duracion son segundos de video y va entre 0 y {HASTA_MAXIMA:.0f} (leí {valor})")
    return hasta


# Cacheada: el guion, la revisión y el dibujo piden lo mismo; solve_ivp corre una sola vez.
# Devuelve una instancia compartida: quien la recibe sólo la lee, no la modifica.
@functools.cache
def analizar_oscilador(
    masa: str,
    constante: str,
    amplitud: str,
    amortiguamiento: str = "",
    duracion: float | None = None,
) -> simulacion.Oscilador:
    """La curva x(t) de una masa con resorte y amortiguador, integrada con SciPy.

    La posición se devuelve en la unidad que escribió el guion: si dice «10 cm», el eje del dibujo
    dice 10, no 0,1.
    """
    from . import simulacion

    m = _a_kilos(*_medida_solido(masa, "masa"))
    k = _medida_solido(constante, "constante")[0]
    a, uni_a = _medida_solido(amplitud, "amplitud")
    factor = _desde_metros(uni_a)
    c = 0.0
    if (amortiguamiento or "").strip():
        c = _medida_solido(amortiguamiento, "amortiguamiento")[0]
    o = simulacion.integrar_oscilador(m, k, c, a / factor, _duracion_simulada(duracion, 6.0))
    o.x = [v * factor for v in o.x]
    o.amplitud = a
    o.unidad = (uni_a or "m").strip() or "m"
    return o


# Cacheada igual que el oscilador: una integración por consulta, resultado compartido de sólo lectura.
@functools.cache
def analizar_pendulo_doble(
    masa_1: str,
    masa_2: str,
    longitud_1: str,
    longitud_2: str,
    angulo_1: float,
    angulo_2: float,
    duracion: float | None = None,
) -> simulacion.PenduloDoble:
    """Dos brazos enganchados, soltados desde el reposo: la traza sale de integrar la ecuación completa."""
    from . import simulacion

    m1 = _a_kilos(*_medida_solido(masa_1, "masa_1"))
    m2 = _a_kilos(*_medida_solido(masa_2, "masa_2"))
    l1 = _a_metros(*_medida_solido(longitud_1, "longitud_1"))
    l2 = _a_metros(*_medida_solido(longitud_2, "longitud_2"))
    return simulacion.integrar_pendulo_doble(
        m1, m2, l1, l2, float(angulo_1 or 0.0), float(angulo_2 or 0.0), _duracion_simulada(duracion, 10.0)
    )


# ------------------------------------------------------------------------------------------
# Piezas industriales en 3D: tolva, tubería con bridas y eje escalonado
# ------------------------------------------------------------------------------------------

_LONGITUD_EN_METROS = {"mm": 0.001, "cm": 0.01, "dm": 0.1, "m": 1.0, "km": 1000.0}


def _unidad_de_longitud(unidad: str) -> str:
    u = (unidad or "").strip().lower()
    for clave in ("mm", "cm", "dm", "km", "m"):
        if u.startswith(clave):
            return clave
    return ""


def _longitudes(pares: list[tuple[str, str | None]]) -> tuple[list[float], str]:
    """Las medidas en una misma unidad (la del primero que la diga): «1,5 m» y «30 cm» se pueden mezclar."""
    leidas = [(nombre, *_medida_solido(texto, nombre)) for nombre, texto in pares]
    unidad = next((_unidad_de_longitud(u) for _, _, u in leidas if _unidad_de_longitud(u)), "")
    crudas = next((u.strip() for _, _, u in leidas if _unidad_de_longitud(u)), "")
    valores = []
    for nombre, valor, u in leidas:
        propia = _unidad_de_longitud(u)
        if propia and unidad and propia != unidad:
            valor = valor * _LONGITUD_EN_METROS[propia] / _LONGITUD_EN_METROS[unidad]
        elif u.strip() and not propia:
            raise ValueError(f"no reconozco la unidad de {nombre} («{u.strip()}»): usa mm, cm o m")
        valores.append(valor)
    return valores, crudas


@dataclass
class Tolva:
    """Cilindro arriba y cono truncado abajo: la tolva de un silo o de una mezcladora."""

    radio: float  # el del cilindro (y de la boca grande del cono)
    altura: float  # la del cilindro
    radio_salida: float
    altura_cono: float
    unidad: str
    volumen: float
    chapa: float  # área de lámina: manto del cilindro + manto del cono truncado (abierta arriba y abajo)
    generatriz: float


def analizar_tolva(radio: str, altura: str, radio_salida: str, altura_cono: str) -> Tolva:
    (r_, h, r, hc), unidad = _longitudes(
        [("radio", radio), ("altura", altura), ("radio_salida", radio_salida), ("altura_cono", altura_cono)]
    )
    if r >= r_:
        raise ValueError(
            "la boca de salida tiene que ser más angosta que el cilindro: radio_salida debe ser menor que radio"
        )
    generatriz = math.hypot(hc, r_ - r)
    volumen = math.pi * r_ * r_ * h + math.pi * hc * (r_ * r_ + r_ * r + r * r) / 3
    chapa = 2 * math.pi * r_ * h + math.pi * (r_ + r) * generatriz
    return Tolva(r_, h, r, hc, unidad, volumen, chapa, generatriz)


@dataclass
class Tuberia:
    """Un tramo de ducto: radio exterior, pared y largo, con una brida en cada extremo."""

    radio: float  # exterior
    espesor: float
    longitud: float
    unidad: str
    radio_interior: float
    seccion: float  # área por donde pasa el fluido
    material: float  # volumen de la pared del tubo (sin las bridas)


def analizar_tuberia(radio: str, espesor: str, longitud: str) -> Tuberia:
    (re_, e, largo), unidad = _longitudes([("radio", radio), ("espesor", espesor), ("longitud", longitud)])
    if e >= re_:
        raise ValueError(
            "el espesor tiene que ser menor que el radio exterior: si no, el tubo no tiene hueco"
        )
    ri = re_ - e
    return Tuberia(re_, e, largo, unidad, ri, math.pi * ri * ri, math.pi * (re_ * re_ - ri * ri) * largo)


@dataclass
class Eje:
    """Un eje de transmisión escalonado: tramos cilíndricos concéntricos, uno tras otro."""

    radios: list[float]
    largos: list[float]
    unidad: str
    volumen: float
    largo: float


def analizar_eje(radios: list[float], largos: list[float], unidad: str = "") -> Eje:
    if not 2 <= len(radios) <= 5:
        raise ValueError(f"el eje va de 2 a 5 tramos, y el guion trae {len(radios)} radios")
    if len(largos) != len(radios):
        raise ValueError(
            f"cada tramo necesita su radio y su largo: hay {len(radios)} radios y {len(largos)} largos"
        )
    for nombre, lista in (("radios", radios), ("largos", largos)):
        for v in lista:
            if not math.isfinite(float(v)) or float(v) <= 0:
                raise ValueError(f"los {nombre} del eje tienen que ser números mayores que cero (leí {v})")
    rs, ls = [float(v) for v in radios], [float(v) for v in largos]
    volumen = sum(math.pi * r * r * largo for r, largo in zip(rs, ls, strict=True))
    return Eje(rs, ls, (unidad or "").strip(), volumen, sum(ls))


# ------------------------------------------------------------------------------------------
# Calor en una placa y flujo entre placas
# ------------------------------------------------------------------------------------------


@functools.cache
def analizar_placa(izquierda: float, derecha: float, arriba: float, abajo: float, aspecto: float = 2.0):
    """La placa con sus cuatro bordes a temperatura fija, integrada hasta el régimen permanente.

    ``aspecto`` es ancho/alto; la malla mantiene celdas cuadradas para que el calor avance igual
    en las dos direcciones.
    """
    from . import simulacion

    aspecto = min(max(float(aspecto), 0.5), 4.0)
    ny = 17 if aspecto >= 1 else 33
    nx = int(round((ny - 1) * aspecto)) + 1
    if nx > 49:
        nx = 49
        ny = int(round((nx - 1) / aspecto)) + 1
    return simulacion.conducir_placa(izquierda, derecha, arriba, abajo, nx=max(nx, 5), ny=max(ny, 5))


def aspecto_placa(base: str | None, altura: str | None) -> float:
    """Ancho/alto de la placa del guion; sin medidas, una placa el doble de ancha que de alta."""
    if not (base or "").strip() or not (altura or "").strip():
        return 2.0
    (b, h), _ = _longitudes([("base", base), ("altura", altura)])
    return b / h


_VELOCIDAD_EN_MS = {"mm/s": 0.001, "cm/s": 0.01, "m/s": 1.0, "km/h": 1 / 3.6}


@dataclass
class Flujo:
    flujo: str  # couette | poiseuille
    velocidad: float  # m/s: la de la placa (Couette) o la máxima del centro (Poiseuille)
    separacion: float  # m
    viscosidad: float | None  # Pa·s
    texto_velocidad: str
    texto_separacion: str
    media: float  # velocidad media, m/s
    esfuerzo_pared: float | None  # Pa, en la placa de abajo


def analizar_flujo(flujo: str, velocidad: str, separacion: str, viscosidad: str | None = None) -> Flujo:
    if flujo not in FLUJOS:
        raise ValueError(f"el flujo es couette o poiseuille, y el guion dice «{flujo}»")
    v, uni = _medida_solido(velocidad, "velocidad", hasta_barra=True)
    clave = uni.replace(" ", "").lower()
    if clave and clave not in _VELOCIDAD_EN_MS:
        raise ValueError(f"no reconozco la unidad de la velocidad («{uni}»): usa m/s, cm/s o km/h")
    v_ms = v * _VELOCIDAD_EN_MS.get(clave, 1.0)
    h, uni_h = _medida_solido(separacion, "separacion")
    h_m = _a_metros(h, (uni_h or "m").strip())
    mu = None
    if (viscosidad or "").strip():
        mu = _medida_solido(viscosidad, "viscosidad")[0]
    media = v_ms / 2 if flujo == "couette" else 2 * v_ms / 3
    gradiente = v_ms / h_m if flujo == "couette" else 4 * v_ms / h_m
    return Flujo(
        flujo,
        v_ms,
        h_m,
        mu,
        str(velocidad).strip(),
        str(separacion).strip(),
        media,
        mu * gradiente if mu is not None else None,
    )
