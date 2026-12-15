#!/usr/bin/env python3
"""Genera las figuras SVG de los apuntes.

Las figuras son código, no binarios: se escriben aquí y se regeneran con

    python3 scripts/figuras.py

Así un cambio en un diagrama se ve en el diff de git como cualquier otro
cambio, y no hay que abrir un editor gráfico para corregir una etiqueta.

Convenios:

- Nada decorativo. Si un elemento no explica algo que el texto no explique
  mejor, sobra (Mayer, principio de coherencia).
- El texto va DENTRO de la figura, junto a lo que nombra, no en una leyenda
  aparte (principio de contigüidad espacial).
- Todas llevan <title> y <desc> y role="img": un lector de pantalla debe
  poder contar lo mismo que ve quien mira el dibujo.
- viewBox sin width/height fijos, para que escalen solas en HTML.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FIGURAS = RAIZ / "apuntes" / "fisica-quimica" / "2eso" / "figuras"
FIGURAS_BG = RAIZ / "apuntes" / "biologia-geologia" / "1eso" / "figuras"
FIGURAS_BG3 = RAIZ / "apuntes" / "biologia-geologia" / "3eso" / "figuras"
FIGURAS_MAT = RAIZ / "apuntes" / "matematicas" / "1eso" / "figuras"
FIGURAS_FQ3 = RAIZ / "apuntes" / "fisica-quimica" / "3eso" / "figuras"
FIGURAS_MAT2 = RAIZ / "apuntes" / "matematicas" / "2eso" / "figuras"
FIGURAS_MAT3 = RAIZ / "apuntes" / "matematicas" / "3eso" / "figuras"
FIGURAS_MAT4A = RAIZ / "apuntes" / "matematicas" / "4esoA" / "figuras"
FIGURAS_MAT4B = RAIZ / "apuntes" / "matematicas" / "4esoB" / "figuras"
FIGURAS_FQ4 = RAIZ / "apuntes" / "fisica-quimica" / "4eso" / "figuras"
FIGURAS_BG4 = RAIZ / "apuntes" / "biologia-geologia" / "4eso" / "figuras"
FIGURAS_FQ2_EJ = RAIZ / "apuntes" / "fisica-quimica" / "2eso" / "ejercicios" / "figuras"

# --- Paleta -----------------------------------------------------------------
# Pensada para papel en blanco y negro además de pantalla: los contrastes se
# sostienen al imprimir en gris.
TINTA = "#1f2933"
SUAVE = "#7b8794"
BORDE = "#52606d"
AGUA_R = "#cfe4f0"
AGUA_B = "#3d7ea6"
FRIO = "#4a7fb5"
CALOR = "#c0563a"
SOLIDO = "#3d6b8c"
LIQUIDO = "#4a90b8"
GAS = "#9fbdd1"
ORO = "#c99a2e"

TIPO = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"


# --- Utilidades -------------------------------------------------------------

def documento(ancho: int, alto: int, titulo: str, descripcion: str,
              cuerpo: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}"
     role="img" aria-labelledby="titulo desc">
  <title id="titulo">{titulo}</title>
  <desc id="desc">{descripcion}</desc>
  <style>
    text {{ font-family: {TIPO}; fill: {TINTA}; }}
    .et {{ font-size: 15px; }}
    .pq {{ font-size: 12.5px; fill: {SUAVE}; }}
    .tt {{ font-size: 16px; font-weight: 600; }}
    .num {{ font-size: 13px; fill: {SUAVE}; }}
    .caja {{ fill: #ffffff; stroke: {BORDE}; stroke-width: 1.6; }}
  </style>
{cuerpo}
</svg>
"""


def texto(x, y, contenido, clase="et", anclaje="middle", extra="") -> str:
    return (f'  <text x="{x}" y="{y}" class="{clase}" '
            f'text-anchor="{anclaje}"{extra}>{contenido}</text>')


def flecha_def(nombre: str, color: str) -> str:
    return f"""  <marker id="{nombre}" viewBox="0 0 10 10" refX="9" refY="5"
          markerWidth="6" markerHeight="6" orient="auto-start-reverse">
    <path d="M 0 0 L 10 5 L 0 10 z" fill="{color}"/>
  </marker>"""


def flecha(x1, y1, x2, y2, color, marcador, ancho=1.8, guion="") -> str:
    d = f' stroke-dasharray="{guion}"' if guion else ""
    return (f'  <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'stroke="{color}" stroke-width="{ancho}"{d} '
            f'marker-end="url(#{marcador})"/>')


def pie_figura(x: int, y: int, lineas: list[str], salto: int = 18) -> list[str]:
    """Nota al pie, alineada a la izquierda y en varias líneas.

    SVG no reparte texto solo: una línea larga se sale del viewBox y la parte
    que sobra desaparece al renderizar. Con 12,5 px de cuerpo y un lienzo de
    720, caben unos 88 caracteres por línea; por encima de eso hay que partir
    a mano.
    """
    fuera = []
    for i, linea in enumerate(lineas):
        if len(linea) > 92:
            raise ValueError(f"línea de pie demasiado larga ({len(linea)}): "
                             f"{linea[:50]}...")
        fuera.append(f'  <text x="{x}" y="{y + i * salto}" class="pq" '
                     f'text-anchor="start">{linea}</text>')
    return fuera


def escribe(nombre: str, contenido: str, destino: Path | None = None) -> None:
    carpeta = destino or FIGURAS
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / nombre).write_text(contenido, encoding="utf-8")
    print(f"  {carpeta.name}/{nombre}")


# --- 1. Partículas en los tres estados --------------------------------------

def particulas_tres_estados() -> None:
    """La figura que sostiene todo el tema 2: por qué se comportan así."""
    ancho, alto = 720, 300
    p = []
    p.append(flecha_def("vib", CALOR))
    p.append(flecha_def("desl", CALOR))

    cajas = [
        (40, "Sólido", SOLIDO, "muy juntas · vibran en su sitio"),
        (270, "Líquido", LIQUIDO, "juntas · se deslizan"),
        (500, "Gas", GAS, "muy separadas · libres y rápidas"),
    ]
    for x0, nombre, color, pie in cajas:
        p.append(texto(x0 + 90, 32, nombre, "tt"))
        p.append(f'  <rect x="{x0}" y="46" width="180" height="180" rx="6" '
                 f'class="caja"/>')
        p.append(texto(x0 + 90, 252, pie.split(" · ")[0], "pq"))
        p.append(texto(x0 + 90, 270, pie.split(" · ")[1], "pq"))

    r = 12
    paso = 2 * r + 1            # las partículas se tocan: "muy juntas"
    # Sólido: retícula regular, seis por seis. Ordenadas y en contacto.
    ox, oy = 40 + 27, 46 + 25
    for fila in range(6):
        for col in range(6):
            cx, cy = ox + col * paso, oy + fila * paso
            p.append(f'  <circle cx="{cx}" cy="{cy}" r="{r}" fill="{SOLIDO}" '
                     f'fill-opacity="0.85"/>')
    # Cuatro flechitas cortas de vibración, solo en una partícula: si se
    # ponen en todas, el dibujo se vuelve ruido y deja de leerse.
    vx, vy = ox + 2 * paso, oy + 3 * paso
    p.append(f'  <circle cx="{vx}" cy="{vy}" r="{r}" fill="none" '
             f'stroke="{CALOR}" stroke-width="2.2"/>')
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        x1, y1 = vx + dx * (r + 2), vy + dy * (r + 2)
        p.append(flecha(x1, y1, x1 + dx * 9, y1 + dy * 9, CALOR, "vib", 1.5))

    # Líquido: las MISMAS partículas y en contacto —igual de juntas que en el
    # sólido, esa es la idea—, pero desordenadas. Se colocan por rechazo
    # sobre una retícula desplazada, que llena mejor que el azar puro.
    rnd = random.Random(7)          # semilla fija: el SVG no cambia sin motivo
    puestas = []
    for fila in range(6):
        for col in range(6):
            cx = 270 + 27 + col * paso + (paso / 2 if fila % 2 else 0)
            cy = 46 + 27 + fila * (paso + 1)
            cx += rnd.uniform(-3, 3)
            cy += rnd.uniform(-3, 3)
            if 270 + 14 < cx < 270 + 166 and 46 + 14 < cy < 46 + 166:
                puestas.append((cx, cy))
    for cx, cy in puestas:
        p.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" '
                 f'fill="{LIQUIDO}" fill-opacity="0.85"/>')
    p.append(flecha(298, 208, 342, 186, CALOR, "desl", 1.8))
    p.append(flecha(392, 92, 432, 114, CALOR, "desl", 1.8))

    # Gas: pocas partículas, mucho hueco. Se separan a la fuerza para que el
    # contraste con el líquido sea el hueco, no la casualidad del azar.
    rnd = random.Random(11)
    gas = []
    intentos = 0
    while len(gas) < 7 and intentos < 6000:
        intentos += 1
        cx = 500 + 30 + rnd.random() * 120
        cy = 46 + 30 + rnd.random() * 120
        if all((cx - a) ** 2 + (cy - b) ** 2 > 58 ** 2 for a, b in gas):
            gas.append((cx, cy))
    for cx, cy in gas:
        ang = rnd.random() * 2 * math.pi
        p.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" '
                 f'fill="{GAS}" stroke="{AGUA_B}" stroke-width="1.4"/>')
        p.append(flecha(cx, cy, cx + 24 * math.cos(ang), cy + 24 * math.sin(ang),
                        CALOR, "desl", 1.5))

    escribe("estados-particulas.svg", documento(
        ancho, alto,
        "Las partículas en los tres estados de agregación",
        "Tres recuadros con el mismo número de partículas dibujadas como "
        "círculos. En el sólido forman una retícula regular, se tocan y solo "
        "vibran en su sitio. En el líquido se tocan también, pero están "
        "desordenadas y se deslizan unas sobre otras. En el gas hay muy pocas "
        "en el mismo espacio, muy separadas entre sí y con trayectorias "
        "largas en todas direcciones.",
        "\n".join(p)))


# --- 2. Los seis cambios de estado ------------------------------------------

def cambios_de_estado() -> None:
    ancho, alto = 720, 400
    p = [flecha_def("cal", CALOR), flecha_def("fri", FRIO)]

    # Las cajas son estrechas de alto (56 px) para dejar sitio a las cuatro
    # etiquetas que van entre ellas: dos arriba y dos abajo. Con cajas más
    # altas el texto acaba pisando el borde.
    cy, media = 190, 28
    centros = [(120, "SÓLIDO", SOLIDO), (360, "LÍQUIDO", LIQUIDO),
               (600, "GAS", GAS)]
    for cx, nombre, color in centros:
        p.append(f'  <rect x="{cx-70}" y="{cy-media}" width="140" '
                 f'height="{2*media}" rx="8" fill="{color}" '
                 f'fill-opacity="0.18" stroke="{color}" stroke-width="2"/>')
        p.append(texto(cx, cy + 6, nombre, "tt"))

    # Calentar: en rojo, de izquierda a derecha, por la mitad superior.
    for x1, x2, nombre in ((194, 282, "fusión"), (434, 522, "vaporización")):
        medio = (x1 + x2) / 2
        p.append(flecha(x1, cy - 10, x2, cy - 10, CALOR, "cal", 2.2))
        p.append(texto(medio, cy - 26, nombre, "et"))
        p.append(texto(medio, cy - 43, "calentar", "pq"))

    # Enfriar: en azul, de derecha a izquierda, por la mitad inferior.
    for x1, x2, nombre in ((522, 434, "condensación"), (282, 194, "solidificación")):
        medio = (x1 + x2) / 2
        p.append(flecha(x1, cy + 10, x2, cy + 10, FRIO, "fri", 2.2))
        p.append(texto(medio, cy + 38, nombre, "et"))
        p.append(texto(medio, cy + 55, "enfriar", "pq"))

    # Sublimación: el arco que se salta el líquido. Sale y entra por arriba y
    # por abajo de las cajas de los extremos, para que se vea que NO toca la
    # casilla del medio.
    p.append(f'  <path d="M 120 {cy-media-4} Q 360 60 600 {cy-media-4}" '
             f'fill="none" stroke="{CALOR}" stroke-width="2.2" '
             f'marker-end="url(#cal)"/>')
    p.append(texto(360, 82, "sublimación", "et"))
    p.append(texto(360, 66, "calentar · se salta el líquido", "pq"))
    p.append(f'  <path d="M 600 {cy+media+4} Q 360 320 120 {cy+media+4}" '
             f'fill="none" stroke="{FRIO}" stroke-width="2.2" '
             f'marker-end="url(#fri)"/>')
    p.append(texto(360, 314, "sublimación inversa", "et"))
    p.append(texto(360, 330, "enfriar · se salta el líquido", "pq"))

    p.append(f'  <line x1="40" y1="352" x2="680" y2="352" stroke="{SUAVE}" '
             f'stroke-width="1" stroke-dasharray="3 4"/>')
    p.append(f'  <text x="60" y="376" class="pq" text-anchor="start">'
             f'<tspan fill="{CALOR}">■</tspan> Rojo: hay que calentar. '
             f'<tspan fill="{FRIO}">■</tspan> Azul: hay que enfriar. '
             f'Cada cambio tiene su contrario justo debajo.</text>')

    escribe("cambios-estado.svg", documento(
        ancho, alto,
        "Los seis cambios de estado",
        "Tres cajas en fila: sólido, líquido y gas. Entre cajas contiguas, "
        "una flecha roja hacia la derecha indica el cambio que ocurre al "
        "calentar (fusión de sólido a líquido, vaporización de líquido a gas) "
        "y una flecha azul hacia la izquierda el que ocurre al enfriar "
        "(condensación de gas a líquido, solidificación de líquido a sólido). "
        "Dos arcos que se saltan la caja del líquido unen directamente sólido "
        "y gas: sublimación al calentar y sublimación inversa al enfriar.",
        "\n".join(p)))


# --- 3. Curva de calentamiento del agua -------------------------------------

def curva_calentamiento() -> None:
    """La gráfica del apartado 5. Los tramos planos son el contenido."""
    ancho, alto = 720, 400
    ox, oy = 90, 330          # origen de los ejes
    fx, fy = 660, 60          # extremos

    def px(t):                # tiempo (0-100) a coordenada x
        return ox + t * (fx - ox) / 100

    def py(temp):             # temperatura (-20 a 130) a coordenada y
        return oy - (temp + 20) * (oy - fy) / 150

    p = [flecha_def("eje", TINTA)]
    p.append(flecha(ox, oy + 10, ox, fy - 10, TINTA, "eje", 1.6))
    p.append(flecha(ox - 10, oy, fx + 10, oy, TINTA, "eje", 1.6))
    p.append(texto(ox - 14, fy - 18, "T (ºC)", "et", "middle"))
    p.append(texto(fx + 4, oy + 30, "tiempo", "et", "end"))

    for t in (-20, 0, 50, 100, 130):
        p.append(f'  <line x1="{ox-5}" y1="{py(t):.1f}" x2="{ox}" '
                 f'y2="{py(t):.1f}" stroke="{TINTA}" stroke-width="1.4"/>')
        p.append(texto(ox - 12, py(t) + 5, str(t), "num", "end"))

    # Guías horizontales en 0 y 100: los dos cambios de estado.
    for t in (0, 100):
        p.append(f'  <line x1="{ox}" y1="{py(t):.1f}" x2="{fx}" '
                 f'y2="{py(t):.1f}" stroke="{SUAVE}" stroke-width="1" '
                 f'stroke-dasharray="3 5"/>')

    # Perfil: hielo sube, funde (plano), agua sube, hierve (plano), vapor sube.
    puntos = [(0, -20), (14, 0), (34, 0), (52, 100), (86, 100), (100, 125)]
    d = " ".join(f"{'M' if i == 0 else 'L'} {px(t):.1f} {py(g):.1f}"
                 for i, (t, g) in enumerate(puntos))
    p.append(f'  <path d="{d}" fill="none" stroke="{CALOR}" stroke-width="3" '
             f'stroke-linejoin="round"/>')

    # Los dos tramos planos, resaltados: es lo único que hay que entender.
    for t1, t2, temp in ((14, 34, 0), (52, 86, 100)):
        p.append(f'  <line x1="{px(t1):.1f}" y1="{py(temp):.1f}" '
                 f'x2="{px(t2):.1f}" y2="{py(temp):.1f}" stroke="{AGUA_B}" '
                 f'stroke-width="7" stroke-opacity="0.35" '
                 f'stroke-linecap="round"/>')

    # Qué hay en el vaso en cada tramo. Van al lado de la curva, no encima:
    # una etiqueta cruzada por la línea deja de leerse.
    # "hielo" va por ENCIMA de la primera rampa: debajo se cruzaría con la
    # etiqueta de la fusión, que ocupa la franja de 0 ºC.
    p.append(texto(px(4), py(16), "hielo", "pq", "start"))
    p.append(texto(px(46) + 12, py(46), "agua líquida", "pq", "start"))
    p.append(texto(px(95), py(118) - 14, "vapor", "pq"))

    p.append(texto(px(24), py(0) + 28, "fusión · 0 ºC", "et"))
    p.append(texto(px(24), py(0) + 46, "la T no sube", "pq"))
    p.append(texto(px(69), py(100) - 30, "ebullición · 100 ºC", "et"))
    p.append(texto(px(69), py(100) - 13, "la T no sube", "pq"))

    p += pie_figura(ox - 30, 372, [
        "En los tramos planos sigues calentando y el termómetro no se mueve:",
        "toda la energía se emplea en separar las partículas, no en acelerarlas.",
    ])

    escribe("curva-calentamiento.svg", documento(
        ancho, alto,
        "Curva de calentamiento del agua desde hielo hasta vapor",
        "Gráfica de temperatura frente a tiempo. La línea parte de veinte "
        "grados bajo cero y sube mientras la muestra es hielo. Al llegar a "
        "cero grados se vuelve completamente horizontal durante un tramo "
        "largo: es la fusión, y ahí conviven hielo y agua líquida. Después "
        "vuelve a subir como agua líquida hasta cien grados, donde aparece un "
        "segundo tramo horizontal, todavía más largo: la ebullición. "
        "Terminada la ebullición, la línea sube de nuevo ya como vapor.",
        "\n".join(p)))


# --- 4. Un centímetro cúbico de cada sustancia ------------------------------

def cubos_densidad() -> None:
    """Densidad hecha visible: mismo volumen, masas muy distintas."""
    ancho, alto = 720, 300
    p = []
    p.append(texto(360, 30, "Un cubo de 1 cm³ de cada sustancia", "tt"))
    p.append(texto(360, 50, "mismo tamaño · masas muy distintas", "pq"))

    sustancias = [("Corcho", 0.24, "#cbae7f"), ("Agua", 1.00, AGUA_R),
                  ("Aluminio", 2.70, "#b8bfc6"), ("Hierro", 7.90, "#8a939b"),
                  ("Plomo", 11.30, "#6b7078"), ("Oro", 19.30, ORO)]

    lado = 62
    for i, (nombre, dens, color) in enumerate(sustancias):
        x = 46 + i * 108
        y = 96
        # Cara frontal más una arista superior y otra lateral: da idea de
        # volumen sin necesidad de una proyección isométrica completa.
        p.append(f'  <polygon points="{x},{y} {x+16},{y-16} '
                 f'{x+lado+16},{y-16} {x+lado},{y}" fill="{color}" '
                 f'fill-opacity="0.55" stroke="{BORDE}" stroke-width="1.3"/>')
        p.append(f'  <polygon points="{x+lado},{y} {x+lado+16},{y-16} '
                 f'{x+lado+16},{y+lado-16} {x+lado},{y+lado}" fill="{color}" '
                 f'fill-opacity="0.75" stroke="{BORDE}" stroke-width="1.3"/>')
        p.append(f'  <rect x="{x}" y="{y}" width="{lado}" height="{lado}" '
                 f'fill="{color}" stroke="{BORDE}" stroke-width="1.6"/>')
        p.append(texto(x + lado / 2, y + lado + 26, nombre, "et"))
        masa = f"{dens:.2f}".replace(".", ",")
        p.append(texto(x + lado / 2, y + lado + 46, f"{masa} g", "et"))

    # Barra proporcional: la comparación numérica, en forma de longitud.
    base = 246
    p.append(f'  <line x1="46" y1="{base}" x2="674" y2="{base}" '
             f'stroke="{SUAVE}" stroke-width="1"/>')
    maxd = 19.30
    for i, (nombre, dens, color) in enumerate(sustancias):
        x = 46 + i * 108 + 8
        h = 34 * dens / maxd + 1
        p.append(f'  <rect x="{x}" y="{base - h:.1f}" width="62" '
                 f'height="{h:.1f}" fill="{CALOR}" fill-opacity="0.7"/>')
    p.append(texto(46, 274, "Altura de la barra ∝ masa de 1 cm³ (= densidad, "
                   "en g/cm³)", "pq", "start"))

    escribe("densidad-cubos.svg", documento(
        ancho, alto,
        "Masa de un centímetro cúbico de seis sustancias",
        "Seis cubos dibujados exactamente del mismo tamaño, uno por "
        "sustancia, con la masa que tiene ese centímetro cúbico: corcho 0,24 "
        "gramos; agua 1,00; aluminio 2,70; hierro 7,90; plomo 11,30; oro "
        "19,30. Debajo, una barra por sustancia cuya altura es proporcional a "
        "esa masa, para comparar de un vistazo: la del oro es unas ochenta "
        "veces la del corcho aunque los dos cubos ocupen lo mismo.",
        "\n".join(p)))


# --- 5. Volumen por desplazamiento de agua ----------------------------------

def desplazamiento_agua() -> None:
    ancho, alto = 720, 340
    p = [flecha_def("paso", CALOR)]
    p.append(texto(360, 30, "Volumen de un cuerpo irregular", "tt"))

    def probeta(x, nivel_ml, con_piedra, titulo, pie):
        """nivel_ml de 0 a 100; la probeta mide 200 px de alto útil."""
        q = []
        top, altura, w = 70, 200, 92
        q.append(texto(x + w / 2, 56, titulo, "et"))
        # Escala graduada: sin marcas, una probeta no explica nada.
        for ml in range(0, 101, 20):
            y = top + altura - ml * altura / 100
            q.append(f'  <line x1="{x}" y1="{y:.1f}" x2="{x+14}" '
                     f'y2="{y:.1f}" stroke="{BORDE}" stroke-width="1.2"/>')
            q.append(texto(x - 6, y + 5, str(ml), "num", "end"))
        y_agua = top + altura - nivel_ml * altura / 100
        q.append(f'  <rect x="{x}" y="{y_agua:.1f}" width="{w}" '
                 f'height="{top + altura - y_agua:.1f}" fill="{AGUA_R}"/>')
        if con_piedra:
            q.append(f'  <path d="M {x+30} {top+altura-24} l 12 -26 l 22 -6 '
                     f'l 16 20 l -8 22 z" fill="{SUAVE}" stroke="{BORDE}" '
                     f'stroke-width="1.4"/>')
        q.append(f'  <path d="M {x} {top} L {x} {top+altura} L {x+w} '
                 f'{top+altura} L {x+w} {top}" fill="none" stroke="{BORDE}" '
                 f'stroke-width="2"/>')
        # La línea del nivel, marcada: es el dato que se lee.
        q.append(f'  <line x1="{x-4}" y1="{y_agua:.1f}" x2="{x+w+4}" '
                 f'y2="{y_agua:.1f}" stroke="{AGUA_B}" stroke-width="2.4"/>')
        q.append(texto(x + w / 2, top + altura + 26, pie, "et"))
        return q

    p += probeta(96, 50, False, "1. Solo agua", "50 mL")
    p += probeta(316, 70, True, "2. Con el objeto dentro", "70 mL")

    p.append(flecha(228, 170, 300, 170, CALOR, "paso", 2))

    # El resultado, a la derecha, como resta explícita.
    p.append(f'  <rect x="500" y="120" width="184" height="104" rx="8" '
             f'fill="{CALOR}" fill-opacity="0.08" stroke="{CALOR}" '
             f'stroke-width="1.6"/>')
    p.append(texto(592, 148, "3. Resta", "et"))
    p.append(texto(592, 176, "70 − 50 = 20 mL", "tt"))
    p.append(texto(592, 200, "20 mL = 20 cm³", "et"))
    p.append(flecha(452, 170, 492, 170, CALOR, "paso", 2))

    p += pie_figura(60, 312, [
        "El objeto empuja tanta agua como espacio ocupa: lo que sube el nivel",
        "es su volumen. Debe quedar sumergido del todo, o saldrá menor.",
    ])

    escribe("desplazamiento-agua.svg", documento(
        ancho, alto,
        "Medida del volumen de un sólido irregular por desplazamiento de agua",
        "Dos probetas graduadas de cero a cien mililitros. En la primera hay "
        "agua hasta la marca de cincuenta mililitros. En la segunda se ha "
        "sumergido por completo una piedra y el nivel ha subido hasta setenta. "
        "A la derecha, la resta: setenta menos cincuenta son veinte "
        "mililitros, que equivalen a veinte centímetros cúbicos. Ese es el "
        "volumen de la piedra.",
        "\n".join(p)))


# --- 6. Densidad y flotación -------------------------------------------------

def flotacion() -> None:
    ancho, alto = 720, 372
    p = []
    p.append(texto(360, 30, "Flota lo que tiene menos densidad que el líquido",
                   "tt"))

    # La cuba empieza en 80, no en 60: el corcho asoma 35 px sobre el agua y
    # su etiqueta necesita ese hueco para no montarse en el título.
    cuba_x, cuba_y, cuba_w, cuba_h = 70, 80, 580, 200
    y_agua = cuba_y + 46
    p.append(f'  <rect x="{cuba_x}" y="{y_agua}" width="{cuba_w}" '
             f'height="{cuba_y + cuba_h - y_agua}" fill="{AGUA_R}"/>')
    p.append(f'  <path d="M {cuba_x} {cuba_y} L {cuba_x} {cuba_y+cuba_h} '
             f'L {cuba_x+cuba_w} {cuba_y+cuba_h} L {cuba_x+cuba_w} {cuba_y}" '
             f'fill="none" stroke="{BORDE}" stroke-width="2"/>')
    p.append(f'  <line x1="{cuba_x}" y1="{y_agua}" x2="{cuba_x+cuba_w}" '
             f'y2="{y_agua}" stroke="{AGUA_B}" stroke-width="2.4"/>')
    p.append(texto(cuba_x + cuba_w - 8, y_agua - 10,
                   "agua · d = 1,00 g/cm³", "et", "end"))

    # Los que flotan asoman por encima de la línea; los que se hunden, al fondo.
    objetos = [
        (150, "Corcho", "0,24", "#cbae7f", True),
        (270, "Hielo", "0,92", "#dceaf2", True),
        (390, "Aluminio", "2,70", "#b8bfc6", False),
        (510, "Plomo", "11,30", "#6b7078", False),
    ]
    for cx, nombre, dens, color, flota in objetos:
        lado = 46
        if flota:
            # Cuanto menor la densidad, más asoma: el corcho casi entero.
            hundido = lado * float(dens.replace(",", "."))
            y = y_agua - (lado - hundido)
        else:
            y = cuba_y + cuba_h - lado - 4
        p.append(f'  <rect x="{cx-lado/2}" y="{y:.1f}" width="{lado}" '
                 f'height="{lado}" rx="3" fill="{color}" stroke="{BORDE}" '
                 f'stroke-width="1.6"/>')
        # El que flota se etiqueta por encima; el que se hunde, por debajo.
        # En los dos casos el nombre va primero y la densidad justo después,
        # leyendo de arriba abajo.
        arriba = (y - 30) if flota else (y + lado + 20)
        p.append(texto(cx, arriba, nombre, "et"))
        p.append(texto(cx, arriba + 17, dens, "pq"))

    # El resumen va abajo del todo y separado: los bloques hundidos ya llevan
    # su etiqueta a 276-292 y se pisarían.
    p.append(f'  <line x1="70" y1="338" x2="350" y2="338" stroke="{AGUA_B}" '
             f'stroke-width="2"/>')
    p.append(f'  <line x1="370" y1="338" x2="650" y2="338" stroke="{CALOR}" '
             f'stroke-width="2"/>')
    p.append(texto(210, 360, "d &lt; 1,00 g/cm³  →  FLOTA", "et"))
    p.append(texto(510, 360, "d &gt; 1,00 g/cm³  →  SE HUNDE", "et"))

    escribe("flotacion.svg", documento(
        ancho, alto,
        "Relación entre densidad y flotación en agua",
        "Un recipiente con agua, cuya densidad es 1,00 gramos por centímetro "
        "cúbico. Cuatro bloques del mismo tamaño. El corcho, de densidad 0,24, "
        "flota asomando casi entero. El hielo, de 0,92, flota pero apenas "
        "asoma. El aluminio, de 2,70, y el plomo, de 11,30, están los dos en "
        "el fondo. La frontera es la densidad del agua: por debajo se flota, "
        "por encima se hunde.",
        "\n".join(p)))


# --- 7. Clasificación de la materia -----------------------------------------

def clasificacion_materia() -> None:
    ancho, alto = 720, 400
    p = []

    def caja(x, y, w, h, titulo, lineas, color, grueso=False):
        q = [f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" '
             f'fill="{color}" fill-opacity="0.14" stroke="{color}" '
             f'stroke-width="{2.4 if grueso else 1.6}"/>']
        q.append(texto(x + w / 2, y + 26, titulo, "tt"))
        for i, linea in enumerate(lineas):
            q.append(texto(x + w / 2, y + 46 + i * 16, linea, "pq"))
        return q

    def conector(x1, y1, x2, y2):
        """Conector en L. El tramo horizontal va a media altura del hueco."""
        medio = (y1 + y2) / 2
        return (f'  <path d="M {x1} {y1} V {medio} H {x2} V {y2}" fill="none" '
                f'stroke="{SUAVE}" stroke-width="1.6"/>')

    p += caja(290, 16, 140, 48, "MATERIA", [], TINTA, True)

    # Las preguntas van pegadas al tramo horizontal del conector, no encima:
    # el hueco entre niveles es de 52 px y da para las dos cosas.
    p.append(conector(360, 64, 150, 116))
    p.append(conector(360, 64, 570, 116))
    p.append(texto(360, 106, "¿una sola sustancia, o varias?", "pq"))

    p += caja(40, 116, 220, 92, "Sustancia pura",
              ["composición fija", "propiedades fijas",
               "agua destilada, hierro, oro"], SOLIDO)
    p += caja(460, 116, 220, 92, "Mezcla",
              ["composición variable", "se separa por medios físicos",
               "aire, agua del mar, granito"], CALOR)

    p.append(conector(570, 208, 400, 250))
    p.append(conector(570, 208, 610, 250))
    p.append(texto(500, 242, "¿distingues los componentes?", "pq"))

    p += caja(290, 250, 220, 92, "Homogénea",
              ["no distingues nada", "= disolución",
               "agua con sal, acero"], CALOR)
    p += caja(530, 250, 160, 92, "Heterogénea",
              ["sí los distingues", "a simple vista",
               "agua y arena"], CALOR)

    p.append(conector(400, 342, 400, 366))
    p += caja(290, 366, 220, 32, "soluto + disolvente", [], AGUA_B)

    escribe("clasificacion-materia.svg", documento(
        ancho, alto,
        "Árbol de clasificación de la materia",
        "Esquema que parte de la materia y se bifurca según dos preguntas. "
        "Primera pregunta: ¿una sola sustancia o varias? Si es una sola, es "
        "sustancia pura, con composición y propiedades fijas. Si son varias, "
        "es mezcla, de composición variable y separable por medios físicos. "
        "Segunda pregunta, solo para las mezclas: ¿distingues los "
        "componentes? Si no los distingues es homogénea, también llamada "
        "disolución, y se describe como soluto más disolvente. Si los "
        "distingues es heterogénea.",
        "\n".join(p)))


# --- 8. Homogénea y heterogénea a nivel de partículas -----------------------

def homogenea_heterogenea() -> None:
    """El criterio no es «ser transparente», es si los componentes se separan."""
    ancho, alto = 720, 322
    p = []
    p.append(texto(360, 28, "El criterio no es si se ve a través, "
                   "sino si distingues los componentes", "pq"))

    rnd = random.Random(3)

    # Homogénea: soluto repartido por igual, en cualquier zona la proporción
    # es la misma.
    x0, y0, w, h = 70, 52, 250, 170
    p.append(texto(x0 + w / 2, 48 - 4, "", "et"))
    p.append(f'  <rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="5" '
             f'fill="{AGUA_R}" stroke="{BORDE}" stroke-width="1.8"/>')
    # Retícula con un temblor pequeño, no azar puro. Es importante: si los
    # puntos se colocan al azar salen grumos, y un grumo es exactamente lo
    # que NO tiene una disolución. Aquí cualquier recorte contiene lo mismo.
    for fila in range(9):
        for col in range(13):
            cx = x0 + 14 + col * 18 + (9 if fila % 2 else 0)
            cy = y0 + 14 + fila * 18
            cx += rnd.uniform(-2.5, 2.5)
            cy += rnd.uniform(-2.5, 2.5)
            if x0 + 6 < cx < x0 + w - 6 and y0 + 6 < cy < y0 + h - 6:
                p.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.4" '
                         f'fill="{AGUA_B}"/>')
    p.append(texto(x0 + w / 2, y0 + h + 26, "Homogénea (disolución)", "tt"))
    p.append(texto(x0 + w / 2, y0 + h + 46,
                   "agua con sal · el soluto está repartido por igual", "pq"))
    # Dos ventanas de muestreo iguales: refuerzan «mismo aspecto en todo punto».
    for vx, vy in ((x0 + 30, y0 + 26), (x0 + 160, y0 + 106)):
        p.append(f'  <rect x="{vx}" y="{vy}" width="56" height="46" '
                 f'fill="none" stroke="{CALOR}" stroke-width="1.6" '
                 f'stroke-dasharray="4 3"/>')

    # Heterogénea: dos fases con frontera. Aquí la muestra sí depende de dónde
    # la tomes, y eso es justo lo que la define.
    x0 = 400
    p.append(f'  <rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="5" '
             f'fill="#f2e2c4" stroke="{BORDE}" stroke-width="1.8"/>')
    corte = y0 + 72
    p.append(f'  <path d="M {x0} {corte} H {x0+w} V {y0+h-5} '
             f'a 5 5 0 0 1 -5 5 H {x0+5} a 5 5 0 0 1 -5 -5 Z" '
             f'fill="{AGUA_R}"/>')
    p.append(f'  <line x1="{x0}" y1="{corte}" x2="{x0+w}" y2="{corte}" '
             f'stroke="{BORDE}" stroke-width="1.8"/>')
    p.append(f'  <rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="5" '
             f'fill="none" stroke="{BORDE}" stroke-width="1.8"/>')
    p.append(texto(x0 + w / 2, corte - 26, "aceite", "et"))
    p.append(texto(x0 + w / 2, corte + 40, "agua", "et"))
    p.append(texto(x0 + w / 2, y0 + h + 26, "Heterogénea", "tt"))
    p.append(texto(x0 + w / 2, y0 + h + 46,
                   "agua y aceite · se ve la frontera entre las dos", "pq"))
    for vx, vy in ((x0 + 30, y0 + 14), (x0 + 160, y0 + 106)):
        p.append(f'  <rect x="{vx}" y="{vy}" width="56" height="46" '
                 f'fill="none" stroke="{CALOR}" stroke-width="1.6" '
                 f'stroke-dasharray="4 3"/>')

    p += pie_figura(70, 284, [
        "Los recuadros de puntos son dos muestras tomadas en sitios distintos:",
        "salen iguales en la homogénea y distintas en la heterogénea.",
    ])

    escribe("homogenea-heterogenea.svg", documento(
        ancho, alto,
        "Mezcla homogénea y mezcla heterogénea vistas por dentro",
        "Dos recipientes. En el de la izquierda, agua con sal: los puntos que "
        "representan el soluto están repartidos de manera uniforme por todo "
        "el líquido, y dos muestras tomadas en zonas distintas contienen lo "
        "mismo. Es una mezcla homogénea o disolución. En el de la derecha, "
        "agua y aceite: hay dos capas con una frontera nítida entre ellas, y "
        "una muestra tomada arriba es aceite mientras que una tomada abajo es "
        "agua. Es una mezcla heterogénea.",
        "\n".join(p)))


# --- 9. Montajes de separación ----------------------------------------------

def metodos_separacion() -> None:
    ancho, alto = 720, 320
    p = [flecha_def("goteo", AGUA_B)]
    p.append(texto(360, 28, "Cada método aprovecha una diferencia distinta",
                   "tt"))

    # --- Filtración: el sólido no pasa por el poro del papel.
    bx = 40
    p.append(texto(bx + 100, 62, "Filtración", "et"))
    p.append(texto(bx + 100, 80, "el sólido no se disuelve", "pq"))
    p.append(f'  <path d="M {bx+62} 96 L {bx+138} 96 L {bx+100} 152 Z" '
             f'fill="#fdf6e3" stroke="{BORDE}" stroke-width="1.8"/>')
    for i in range(9):
        cx = bx + 74 + (i % 5) * 12
        cy = 106 + (i // 5) * 11
        p.append(f'  <circle cx="{cx}" cy="{cy}" r="3.2" fill="{SUAVE}"/>')
    p.append(f'  <line x1="{bx+100}" y1="152" x2="{bx+100}" y2="196" '
             f'stroke="{AGUA_B}" stroke-width="2" marker-end="url(#goteo)"/>')
    p.append(f'  <path d="M {bx+66} 202 L {bx+134} 202 L {bx+126} 260 '
             f'L {bx+74} 260 Z" fill="{AGUA_R}" stroke="{BORDE}" '
             f'stroke-width="1.8"/>')
    p.append(texto(bx + 100, 288, "la arena queda arriba", "pq"))

    # --- Decantación: dos líquidos que no se mezclan, y la llave abajo.
    bx = 270
    p.append(texto(bx + 100, 62, "Decantación", "et"))
    p.append(texto(bx + 100, 80, "no se mezclan · distinta densidad", "pq"))
    p.append(f'  <path d="M {bx+64} 96 L {bx+136} 96 L {bx+136} 168 '
             f'L {bx+104} 214 L {bx+96} 214 L {bx+64} 168 Z" '
             f'fill="#f2e2c4" stroke="{BORDE}" stroke-width="1.8"/>')
    p.append(f'  <path d="M {bx+64} 140 L {bx+136} 140 L {bx+136} 168 '
             f'L {bx+104} 214 L {bx+96} 214 L {bx+64} 168 Z" '
             f'fill="{AGUA_R}" stroke="none"/>')
    p.append(f'  <line x1="{bx+64}" y1="140" x2="{bx+136}" y2="140" '
             f'stroke="{BORDE}" stroke-width="1.6"/>')
    p.append(texto(bx + 100, 124, "aceite", "pq"))
    p.append(texto(bx + 100, 164, "agua", "pq"))
    p.append(f'  <rect x="{bx+94}" y="214" width="12" height="16" '
             f'fill="{BORDE}"/>')
    p.append(f'  <line x1="{bx+100}" y1="230" x2="{bx+100}" y2="252" '
             f'stroke="{AGUA_B}" stroke-width="2" marker-end="url(#goteo)"/>')
    p.append(texto(bx + 100, 288, "se abre la llave: sale el agua", "pq"))

    # --- Destilación: hierven a temperaturas distintas.
    bx = 500
    p.append(texto(bx + 100, 62, "Destilación", "et"))
    p.append(texto(bx + 100, 80, "distinta T de ebullición", "pq"))
    p.append(f'  <path d="M {bx+40} 130 a 26 26 0 1 0 52 0 L {bx+72} 100 '
             f'L {bx+60} 100 Z" fill="{AGUA_R}" stroke="{BORDE}" '
             f'stroke-width="1.8"/>')
    # Mechero: tres lengüetas justo DEBAJO del matraz (y ≈ 158-176). Antes
    # estaban en y=30 y la llama aparecía flotando junto al título.
    for dx in (-12, 0, 12):
        p.append(f'  <path d="M {bx+66+dx} 176 q {-5} -12 0 -18 q 5 8 0 18 z" '
                 f'fill="{CALOR}" fill-opacity="0.85"/>')
    p.append(f'  <line x1="{bx+44}" y1="178" x2="{bx+88}" y2="178" '
             f'stroke="{BORDE}" stroke-width="2.4"/>')
    p.append(texto(bx + 66, 198, "calor", "pq"))
    # Tubo refrigerante inclinado
    p.append(f'  <path d="M {bx+72} 104 L {bx+152} 148" fill="none" '
             f'stroke="{BORDE}" stroke-width="6" stroke-linecap="round"/>')
    p.append(f'  <path d="M {bx+72} 104 L {bx+152} 148" fill="none" '
             f'stroke="#ffffff" stroke-width="2.6" stroke-linecap="round"/>')
    p.append(f'  <line x1="{bx+152}" y1="150" x2="{bx+152}" y2="192" '
             f'stroke="{AGUA_B}" stroke-width="2" marker-end="url(#goteo)"/>')
    p.append(f'  <path d="M {bx+134} 198 L {bx+170} 198 L {bx+166} 244 '
             f'L {bx+138} 244 Z" fill="{AGUA_R}" stroke="{BORDE}" '
             f'stroke-width="1.8"/>')
    p.append(texto(bx + 100, 288, "hierve antes el de menor T", "pq"))

    escribe("separacion-metodos.svg", documento(
        ancho, alto,
        "Tres montajes de separación de mezclas",
        "Filtración: un embudo con papel de filtro retiene la arena mientras "
        "el agua pasa y se recoge en un vaso debajo; sirve cuando el sólido no "
        "se disuelve. Decantación: un embudo de decantación con aceite arriba "
        "y agua abajo, separados por una frontera nítida, y una llave en la "
        "parte inferior por la que sale primero el agua; sirve cuando dos "
        "líquidos no se mezclan y tienen distinta densidad. Destilación: un "
        "matraz que se calienta, un tubo refrigerante inclinado por el que "
        "sube el vapor y un recipiente donde se recoge el líquido condensado; "
        "sirve cuando los dos líquidos hierven a temperaturas distintas.",
        "\n".join(p)))


# --- 10. Pictogramas de peligro ---------------------------------------------

def pictogramas() -> None:
    """Criterio 3.3 del decreto pide identificar estos símbolos por su nombre.

    Los pictogramas del reglamento CLP son un rombo rojo sobre fondo blanco con
    un símbolo negro dentro. Se dibujan aquí de forma esquemática: lo que hay
    que reconocer es la silueta, no el detalle artístico.
    """
    ancho, alto = 720, 300
    p = []
    p.append(texto(360, 26, "Los pictogramas que verás en un frasco", "tt"))

    def rombo(cx, cy, lado=44):
        return (f'  <rect x="{cx-lado/2}" y="{cy-lado/2}" width="{lado}" '
                f'height="{lado}" transform="rotate(45 {cx} {cy})" '
                f'fill="#ffffff" stroke="{CALOR}" stroke-width="4"/>')

    simbolos = [
        ("Inflamable", "llama", "alcohol, acetona"),
        ("Tóxico", "calavera", "metanol"),
        ("Corrosivo", "corrosion", "ácido clorhídrico"),
        ("Nocivo", "admiracion", "lejía diluida"),
        ("Comburente", "comburente", "agua oxigenada"),
        ("Medio ambiente", "ambiente", "muchos disolventes"),
    ]
    for i, (nombre, clave, ejemplo) in enumerate(simbolos):
        cx = 100 + (i % 3) * 240
        cy = 96 + (i // 3) * 128
        p.append(rombo(cx, cy))

        if clave == "llama":
            p.append(f'  <path d="M {cx} {cy+14} q -13 -10 -5 -20 q 2 6 6 7 '
                     f'q -4 -11 4 -17 q 0 9 8 13 q 6 5 -1 17 z" fill="{TINTA}"/>')
        elif clave == "calavera":
            p.append(f'  <circle cx="{cx}" cy="{cy-4}" r="10" fill="{TINTA}"/>')
            p.append(f'  <circle cx="{cx-4}" cy="{cy-6}" r="2.6" fill="#fff"/>')
            p.append(f'  <circle cx="{cx+4}" cy="{cy-6}" r="2.6" fill="#fff"/>')
            p.append(f'  <rect x="{cx-4}" y="{cy+5}" width="8" height="5" '
                     f'rx="1.5" fill="{TINTA}"/>')
            p.append(f'  <path d="M {cx-11} {cy+13} L {cx+11} {cy+5} M {cx+11} '
                     f'{cy+13} L {cx-11} {cy+5}" stroke="{TINTA}" '
                     f'stroke-width="2.6"/>')
        elif clave == "corrosion":
            # Un tubo de ensayo vertiendo sobre una superficie que se come.
            p.append(f'  <path d="M {cx-14} {cy-14} l 8 -4 l 7 14 z" '
                     f'fill="{TINTA}"/>')
            p.append(f'  <path d="M {cx-4} {cy-2} l 2 8 M {cx-1} {cy+8} l 1 4" '
                     f'stroke="{TINTA}" stroke-width="2"/>')
            p.append(f'  <path d="M {cx-16} {cy+14} h 32 l -4 4 h -24 z" '
                     f'fill="{TINTA}"/>')
            p.append(f'  <path d="M {cx+2} {cy-14} l 8 -4 l 7 14 z" '
                     f'fill="{TINTA}"/>')
            p.append(f'  <path d="M {cx+12} {cy-2} l 2 8" stroke="{TINTA}" '
                     f'stroke-width="2"/>')
        elif clave == "admiracion":
            p.append(f'  <rect x="{cx-3}" y="{cy-16}" width="6" height="20" '
                     f'rx="2" fill="{TINTA}"/>')
            p.append(f'  <circle cx="{cx}" cy="{cy+11}" r="3.6" fill="{TINTA}"/>')
        elif clave == "comburente":
            p.append(f'  <circle cx="{cx}" cy="{cy+6}" r="11" fill="none" '
                     f'stroke="{TINTA}" stroke-width="3"/>')
            p.append(f'  <path d="M {cx} {cy-6} q -11 -8 -4 -16 q 1 5 5 6 '
                     f'q -3 -9 3 -13 q 0 7 7 10 q 5 4 -1 13 z" fill="{TINTA}"/>')
        elif clave == "ambiente":
            p.append(f'  <path d="M {cx-14} {cy+8} h 28" stroke="{TINTA}" '
                     f'stroke-width="2.4"/>')
            # Árbol seco a la izquierda, pez del revés a la derecha.
            p.append(f'  <path d="M {cx-10} {cy+8} v -14 M {cx-10} {cy-2} '
                     f'l -5 -5 M {cx-10} {cy-6} l 5 -5" stroke="{TINTA}" '
                     f'stroke-width="2.2" fill="none"/>')
            p.append(f'  <path d="M {cx+2} {cy+2} q 7 -6 14 0 q -7 6 -14 0 z" '
                     f'fill="{TINTA}"/>')
            p.append(f'  <path d="M {cx+16} {cy-2} l 4 -3 v 10 l -4 -3 z" '
                     f'fill="{TINTA}"/>')

        p.append(texto(cx, cy + 44, nombre, "et"))
        p.append(texto(cx, cy + 60, ejemplo, "pq"))

    escribe("pictogramas.svg", documento(
        ancho, alto,
        "Los seis pictogramas de peligro más frecuentes en el laboratorio",
        "Seis rombos rojos sobre fondo blanco, cada uno con un símbolo negro "
        "dentro. Una llama significa inflamable, como el alcohol o la acetona. "
        "Una calavera sobre dos tibias significa tóxico, como el metanol. Dos "
        "chorros que corroen una superficie significan corrosivo, como el "
        "ácido clorhídrico. Un signo de admiración significa nocivo o "
        "irritante, como la lejía diluida. Una llama sobre un círculo "
        "significa comburente, es decir, que aviva el fuego aunque no arda: "
        "así se etiqueta el agua oxigenada concentrada. Un árbol seco junto a "
        "un pez muerto significa peligroso para el medio ambiente, como muchos "
        "disolventes.",
        "\n".join(p)))


# --- 11. Los dos modelos atómicos -------------------------------------------

def modelos_atomicos() -> None:
    ancho, alto = 720, 330
    p = [flecha_def("ray", CALOR)]
    p.append(texto(360, 26, "Por qué hubo que cambiar de modelo", "tt"))

    rnd = random.Random(5)

    # --- Thomson: esfera positiva maciza con electrones incrustados.
    cx, cy, r = 170, 140, 74
    p.append(texto(cx, 56, "Thomson (1904)", "et"))
    p.append(f'  <circle cx="{cx}" cy="{cy}" r="{r}" fill="{CALOR}" '
             f'fill-opacity="0.20" stroke="{CALOR}" stroke-width="2"/>')
    for _ in range(11):
        a = rnd.random() * 2 * math.pi
        d = math.sqrt(rnd.random()) * (r - 14)
        p.append(f'  <circle cx="{cx + d*math.cos(a):.1f}" '
                 f'cy="{cy + d*math.sin(a):.1f}" r="6" fill="{SOLIDO}"/>')
    p.append(texto(cx, cy + r + 26, "carga positiva repartida", "pq"))
    p.append(texto(cx, cy + r + 42, "electrones incrustados", "pq"))
    # Todas las partículas pasarían de largo: ninguna rebota.
    for y in (110, 140, 170):
        p.append(flecha(cx - r - 40, y, cx + r + 34, y, CALOR, "ray", 1.6))
    p.append(texto(cx, cy + r + 66, "predice: ninguna rebota", "pq"))

    # --- Rutherford: núcleo diminuto y corteza vacía.
    cx = 530
    p.append(texto(cx, 56, "Rutherford (1911)", "et"))
    p.append(f'  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
             f'stroke="{SUAVE}" stroke-width="1.4" stroke-dasharray="4 5"/>')
    p.append(f'  <circle cx="{cx}" cy="{cy}" r="9" fill="{CALOR}"/>')
    for a in (0.4, 1.9, 3.4, 4.9):
        p.append(f'  <circle cx="{cx + (r-12)*math.cos(a):.1f}" '
                 f'cy="{cy + (r-12)*math.sin(a):.1f}" r="6" fill="{SOLIDO}"/>')
    p.append(texto(cx, cy + r + 26, "núcleo diminuto y macizo", "pq"))
    p.append(texto(cx, cy + r + 42, "el resto, vacío", "pq"))
    # Dos pasan de largo; la que apunta al núcleo, rebota.
    for y in (110, 170):
        p.append(flecha(cx - r - 40, y, cx + r + 34, y, CALOR, "ray", 1.6))
    p.append(f'  <path d="M {cx-r-40} 140 L {cx-14} 140 Q {cx-2} 140 '
             f'{cx-16} 126 L {cx-r-30} 96" fill="none" stroke="{CALOR}" '
             f'stroke-width="2.4" marker-end="url(#ray)"/>')
    p.append(texto(cx, cy + r + 66, "predice: unas pocas rebotan", "pq"))

    p += pie_figura(60, 316, [
        "Las flechas son las partículas del experimento de la lámina de oro. "
        "Unas pocas rebotaban.",
    ])

    escribe("modelos-atomicos.svg", documento(
        ancho, alto,
        "El modelo de Thomson y el de Rutherford frente al experimento de la lámina de oro",
        "A la izquierda, el modelo de Thomson: una esfera grande de carga "
        "positiva repartida por igual, con los electrones incrustados dentro "
        "como pasas en un bizcocho. Las partículas disparadas contra ella la "
        "atravesarían todas, sin que ninguna rebotase. A la derecha, el modelo "
        "de Rutherford: un núcleo diminuto y macizo en el centro, cuatro "
        "electrones muy alejados y vacío entre medias. Casi todas las "
        "partículas pasan de largo por el vacío, pero la que apunta "
        "directamente al núcleo sale despedida hacia atrás. Eso es lo que se "
        "observó, y por eso se cambió de modelo.",
        "\n".join(p)))


# --- 12. Cambio físico y cambio químico -------------------------------------

def cambio_fisico_quimico() -> None:
    """La diferencia se ve en las partículas, no en el aspecto."""
    ancho, alto = 720, 356
    p = [flecha_def("cam", CALOR)]

    def bolas(x0, y0, w, h, pares, radio=9):
        q = [f'  <rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="6" '
             f'class="caja"/>']
        for cx, cy, color in pares:
            q.append(f'  <circle cx="{x0+cx}" cy="{y0+cy}" r="{radio}" '
                     f'fill="{color}" stroke="{BORDE}" stroke-width="1.1"/>')
        return q

    A, B = AGUA_B, CALOR       # dos tipos de átomo

    # --- Fila 1: cambio físico. Las MISMAS moléculas, solo más separadas.
    p.append(texto(360, 28, "Cambio físico: las mismas moléculas", "tt"))
    juntas = [(30, 30, A), (48, 30, A), (30, 62, A), (48, 62, A),
              (86, 30, A), (104, 30, A), (86, 62, A), (104, 62, A)]
    p += bolas(120, 46, 150, 96, juntas)
    p.append(texto(195, 160, "hielo", "pq"))
    sueltas = [(26, 24, A), (44, 24, A), (100, 34, A), (118, 34, A),
               (34, 74, A), (52, 74, A), (96, 78, A), (114, 78, A)]
    p += bolas(450, 46, 150, 96, sueltas)
    p.append(texto(525, 160, "agua líquida", "pq"))
    p.append(flecha(290, 94, 430, 94, CALOR, "cam", 2.2))
    p.append(texto(360, 84, "fundir", "et"))

    # --- Fila 2: cambio químico. Los mismos ÁTOMOS, agrupados de otra manera.
    p.append(texto(360, 204, "Cambio químico: los mismos átomos, otras moléculas",
                   "tt"))
    reactivos = [(30, 30, A), (48, 30, A), (86, 30, B), (104, 30, B),
                 (30, 66, A), (48, 66, A), (86, 66, B), (104, 66, B)]
    p += bolas(120, 226, 150, 96, reactivos)
    productos = [(28, 32, A), (46, 32, B), (88, 32, A), (106, 32, B),
                 (28, 68, A), (46, 68, B), (88, 68, A), (106, 68, B)]
    p += bolas(450, 226, 150, 96, productos)
    p.append(flecha(290, 274, 430, 274, CALOR, "cam", 2.2))
    p.append(texto(360, 264, "reaccionar", "et"))
    # Debajo de cada caja, no encima: arriba se pisan con el título.
    p.append(texto(195, 340, "reactivos", "pq"))
    p.append(texto(525, 340, "productos", "pq"))

    # El recuento, que es la ley de conservación hecha dibujo.
    p.append(texto(660, 274, "8 + 8", "pq"))
    p.append(texto(660, 290, "átomos", "pq"))
    p.append(texto(60, 274, "8 + 8", "pq"))
    p.append(texto(60, 290, "átomos", "pq"))

    escribe("cambio-fisico-quimico.svg", documento(
        ancho, alto,
        "Cambio físico y cambio químico vistos en las partículas",
        "Arriba, un cambio físico: a la izquierda ocho moléculas iguales muy "
        "juntas y ordenadas, que representan el hielo; a la derecha, las "
        "mismas ocho moléculas, idénticas, solo que desordenadas y algo más "
        "separadas, que representan el agua líquida. Ninguna molécula ha "
        "cambiado. Abajo, un cambio químico: a la izquierda cuatro moléculas "
        "formadas por dos átomos del primer tipo y cuatro formadas por dos "
        "átomos del segundo; a la derecha, ocho moléculas nuevas, cada una con "
        "un átomo de cada tipo. Los átomos son los mismos y siguen siendo "
        "dieciséis, pero están agrupados de otra manera: por eso la masa se "
        "conserva aunque las sustancias sean distintas.",
        "\n".join(p)))


# --- 13. Las dos gráficas del movimiento ------------------------------------

def graficas_mru() -> None:
    """El error del tema 7: leer las dos gráficas como si fueran la misma."""
    ancho, alto = 720, 340
    p = [flecha_def("ejem", TINTA)]

    def ejes(ox, oy, ancho_ej, alto_ej, etiqueta_y, valores_y):
        q = [flecha(ox, oy + 8, ox, oy - alto_ej - 14, TINTA, "ejem", 1.6),
             flecha(ox - 8, oy, ox + ancho_ej + 14, oy, TINTA, "ejem", 1.6)]
        q.append(texto(ox - 6, oy - alto_ej - 22, etiqueta_y, "et"))
        # "t (s)" va ENCIMA del eje, no debajo: abajo se cruza con el pie.
        q.append(texto(ox + ancho_ej + 12, oy - 10, "t (s)", "et", "end"))
        for v, alt in valores_y:
            q.append(f'  <line x1="{ox-5}" y1="{oy-alt}" x2="{ox}" '
                     f'y2="{oy-alt}" stroke="{TINTA}" stroke-width="1.3"/>')
            q.append(texto(ox - 11, oy - alt + 5, v, "num", "end"))
        return q

    # --- Izquierda: espacio-tiempo. Recta inclinada = velocidad.
    ox, oy = 90, 250
    p.append(texto(190, 34, "Espacio – tiempo", "tt"))
    p += ejes(ox, oy, 200, 170, "e (m)", [("0", 0), ("10", 68), ("20", 136)])
    p.append(f'  <line x1="{ox}" y1="{oy}" x2="{ox+160}" y2="{oy-136}" '
             f'stroke="{CALOR}" stroke-width="3"/>')
    # El triángulo de la pendiente: eso ES la velocidad.
    p.append(f'  <path d="M {ox+80} {oy-68} H {ox+160} V {oy-136}" '
             f'fill="none" stroke="{AGUA_B}" stroke-width="2" '
             f'stroke-dasharray="4 3"/>')
    p.append(texto(ox + 120, oy - 54, "Δt", "pq"))
    p.append(texto(ox + 178, oy - 106, "Δe", "pq"))
    p.append(texto(190, 288, "La pendiente ES la velocidad", "et"))
    p.append(texto(190, 306, "línea plana = cuerpo parado", "pq"))

    # --- Derecha: velocidad-tiempo. Recta horizontal = velocidad constante.
    ox = 470
    p.append(texto(570, 34, "Velocidad – tiempo", "tt"))
    p += ejes(ox, oy, 200, 170, "v (m/s)", [("0", 0), ("5", 68), ("10", 136)])
    p.append(f'  <line x1="{ox}" y1="{oy-68}" x2="{ox+180}" y2="{oy-68}" '
             f'stroke="{CALOR}" stroke-width="3"/>')
    p.append(texto(ox + 90, oy - 80, "v = 5 m/s", "pq"))
    p.append(texto(570, 288, "Línea plana = velocidad constante", "et"))
    p.append(texto(570, 306, "es decir: el cuerpo SÍ se mueve", "pq"))

    p += pie_figura(60, 332, [
        "El mismo movimiento contado dos veces. Mira siempre el eje vertical "
        "antes de interpretar.",
    ])

    escribe("graficas-mru.svg", documento(
        ancho, alto,
        "Las dos gráficas de un movimiento rectilíneo y uniforme",
        "A la izquierda, la gráfica espacio-tiempo del mismo movimiento: una "
        "recta que sube desde el origen, con un triángulo punteado que marca "
        "el incremento de tiempo y el de distancia, porque la pendiente de esa "
        "recta es la velocidad. En esta gráfica una línea plana significaría "
        "que el cuerpo está parado. A la derecha, la gráfica "
        "velocidad-tiempo: una recta horizontal a la altura de cinco metros "
        "por segundo. Aquí la línea plana significa lo contrario, que el "
        "cuerpo se mueve a velocidad constante. Las dos tienen el tiempo en el "
        "eje horizontal, y por eso se confunden.",
        "\n".join(p)))


# --- 14. Composición de fuerzas y palanca -----------------------------------

def fuerzas_palanca() -> None:
    ancho, alto = 720, 400
    p = [flecha_def("fza", CALOR), flecha_def("fzb", FRIO)]

    # --- Arriba: sumar y restar fuerzas de la misma dirección.
    p.append(texto(360, 28, "Fuerzas de la misma dirección", "tt"))
    for j, (f1, f2, signo, res, sentido) in enumerate(
            [(30, 20, "mismo sentido", 50, "→"), (30, 20, "sentidos contrarios", 10, "→")]):
        y = 76 + j * 62
        cajax = 260
        p.append(f'  <rect x="{cajax}" y="{y-20}" width="70" height="40" '
                 f'rx="4" fill="{SUAVE}" fill-opacity="0.25" stroke="{BORDE}" '
                 f'stroke-width="1.6"/>')
        # F1 siempre empuja hacia la derecha desde la izquierda.
        p.append(flecha(cajax - 90, y, cajax - 6, y, CALOR, "fza", 2.4))
        p.append(texto(cajax - 48, y - 10, f"{f1} N", "pq"))
        if j == 0:
            p.append(flecha(cajax + 76, y, cajax + 140, y, CALOR, "fza", 2.4))
            p.append(texto(cajax + 108, y - 10, f"{f2} N", "pq"))
        else:
            p.append(flecha(cajax + 140, y, cajax + 76, y, FRIO, "fzb", 2.4))
            p.append(texto(cajax + 108, y - 10, f"{f2} N", "pq"))
        p.append(texto(150, y + 5, signo, "et", "end"))
        p.append(texto(560, y + 5, f"resultante {res} N {sentido}", "et", "start"))

    p.append(f'  <line x1="60" y1="180" x2="660" y2="180" stroke="{SUAVE}" '
             f'stroke-width="1" stroke-dasharray="3 4"/>')

    # --- Abajo: la palanca. Las distancias, desde el apoyo.
    p.append(texto(360, 206, "La palanca: lo que cuenta es la distancia al apoyo",
                   "tt"))
    apoyo_x, barra_y = 460, 300
    p.append(f'  <rect x="120" y="{barra_y-6}" width="480" height="12" rx="3" '
             f'fill="{SUAVE}" fill-opacity="0.5" stroke="{BORDE}" '
             f'stroke-width="1.6"/>')
    p.append(f'  <path d="M {apoyo_x} {barra_y+8} l -16 24 h 32 z" '
             f'fill="{BORDE}"/>')
    # "apoyo" va ENCIMA de la barra: debajo choca con las dos cotas.
    p.append(texto(apoyo_x, barra_y - 22, "apoyo", "pq"))

    # Nuestra fuerza, lejos: pequeña. La resistencia, cerca: grande.
    # La flecha de F2 es corta a propósito: si llega arriba pisa el título.
    p.append(flecha(150, barra_y - 46, 150, barra_y - 12, CALOR, "fza", 3))
    p.append(texto(150, barra_y - 56, "F₁ = 100 N", "et"))
    p.append(flecha(540, barra_y - 12, 540, barra_y - 46, FRIO, "fzb", 3))
    p.append(texto(540, barra_y - 56, "F₂ = 600 N", "et"))

    # d₁ por debajo de la barra; d₂ más abajo todavía, para que las dos cotas
    # no se monten ni pisen el triángulo del apoyo.
    for x1, x2, etiqueta, dy in ((150, apoyo_x, "d₁ = 120 cm", 22),
                                 (apoyo_x, 540, "d₂ = 20 cm", 52)):
        p.append(f'  <path d="M {x1} {barra_y+dy} H {x2}" stroke="{AGUA_B}" '
                 f'stroke-width="1.6"/>')
        p.append(f'  <path d="M {x1} {barra_y+dy-4} v 8 M {x2} '
                 f'{barra_y+dy-4} v 8" stroke="{AGUA_B}" stroke-width="1.6"/>')
        p.append(texto((x1 + x2) / 2, barra_y + dy - 6, etiqueta, "pq"))

    p.append(texto(360, 386, "100 · 120 = 600 · 20   →   F₁ · d₁ = F₂ · d₂", "et"))

    escribe("fuerzas-palanca.svg", documento(
        ancho, alto,
        "Composición de fuerzas de la misma dirección y ley de la palanca",
        "Arriba, dos casos con una caja y dos fuerzas de 30 y 20 newtons. Si "
        "las dos empujan en el mismo sentido, la resultante es de 50 newtons "
        "en ese sentido. Si empujan en sentidos contrarios, la resultante es "
        "de 10 newtons en el sentido de la mayor. Abajo, una palanca apoyada "
        "en un punto: a 120 centímetros del apoyo se aplica una fuerza de 100 "
        "newtons y a solo 20 centímetros al otro lado hay una resistencia de "
        "600 newtons. Los dos productos coinciden: cien por ciento veinte es "
        "igual a seiscientos por veinte. Cuanto más lejos del apoyo se "
        "empuja, menos fuerza hace falta.",
        "\n".join(p)))


# --- 15. Serie y paralelo ----------------------------------------------------

def serie_paralelo() -> None:
    ancho, alto = 720, 340
    p = []
    p.append(texto(360, 28, "Por qué tu casa está en paralelo", "tt"))

    def pila(x, y):
        """Símbolo normalizado: raya larga (+) y raya corta (−).

        Las rayas van PERPENDICULARES al cable. Como aquí la pila se intercala
        en el tramo vertical izquierdo, las rayas son horizontales; dibujadas
        verticales se confundirían con el propio cable y no se vería nada.
        Además se tapa el trozo de cable que queda entre las dos rayas.
        """
        return [f'  <rect x="{x-3}" y="{y-7}" width="6" height="14" '
                f'fill="#ffffff"/>',
                f'  <line x1="{x-15}" y1="{y-6}" x2="{x+15}" y2="{y-6}" '
                f'stroke="{TINTA}" stroke-width="2.8"/>',
                f'  <line x1="{x-8}" y1="{y+6}" x2="{x+8}" y2="{y+6}" '
                f'stroke="{TINTA}" stroke-width="2.8"/>',
                texto(x + 24, y - 6, "+", "et"),
                texto(x + 24, y + 14, "−", "et")]

    def lampara(cx, cy, fundida=False):
        color = "#ffffff" if fundida else "#ffe9a8"
        q = [f'  <circle cx="{cx}" cy="{cy}" r="14" fill="{color}" '
             f'stroke="{TINTA}" stroke-width="2"/>',
             f'  <path d="M {cx-10} {cy-10} L {cx+10} {cy+10} M {cx+10} '
             f'{cy-10} L {cx-10} {cy+10}" stroke="{TINTA}" stroke-width="1.8"/>']
        if fundida:
            q.append(f'  <path d="M {cx-19} {cy-19} L {cx+19} {cy+19}" '
                     f'stroke="{CALOR}" stroke-width="3"/>')
        return q

    def cable(d):
        return f'  <path d="{d}" fill="none" stroke="{TINTA}" stroke-width="2"/>'

    # --- Serie: un solo camino. Si se corta, se apaga todo.
    p.append(texto(180, 64, "En serie", "et"))
    p.append(cable("M 70 100 H 290 V 190 H 70 Z"))
    p += pila(70, 145)
    p += lampara(140, 100, fundida=True)
    p += lampara(230, 100)
    p.append(texto(180, 214, "un solo camino", "pq"))
    p.append(texto(180, 232, "si una se funde, se apagan TODAS", "pq"))
    p.append(f'  <text x="180" y="252" class="pq" text-anchor="middle" '
             f'fill="{CALOR}">✗ circuito abierto</text>')

    # --- Paralelo: un camino por rama. Las otras siguen.
    p.append(texto(540, 64, "En paralelo", "et"))
    p.append(cable("M 430 100 H 650 V 190 H 430 Z"))
    p.append(cable("M 490 100 V 190"))
    p.append(cable("M 590 100 V 190"))
    p += pila(430, 145)
    p += lampara(490, 145, fundida=True)
    p += lampara(590, 145)
    p.append(texto(540, 214, "un camino por lámpara", "pq"))
    p.append(texto(540, 232, "si una se funde, las demás SIGUEN", "pq"))
    p.append(f'  <text x="540" y="252" class="pq" text-anchor="middle" '
             f'fill="{AGUA_B}">✓ las otras ramas siguen cerradas</text>')

    p.append(f'  <line x1="60" y1="272" x2="660" y2="272" stroke="{SUAVE}" '
             f'stroke-width="1" stroke-dasharray="3 4"/>')
    p += pie_figura(60, 296, [
        "La lámpara tachada en rojo es la que se ha fundido. En serie corta el "
        "único camino que hay;",
        "en paralelo solo corta el suyo. Por eso apagar la cocina no te deja a "
        "oscuras en el salón.",
    ])

    escribe("serie-paralelo.svg", documento(
        ancho, alto,
        "Circuito en serie y circuito en paralelo con una lámpara fundida",
        "A la izquierda, un circuito en serie: una pila y dos lámparas "
        "colocadas una detrás de otra en un único camino cerrado. La primera "
        "lámpara está fundida, marcada con un aspa roja, y al cortarse el "
        "único camino ninguna de las dos luce. A la derecha, un circuito en "
        "paralelo: la misma pila y las mismas dos lámparas, pero cada una en "
        "su propia rama entre los mismos dos puntos. La primera también está "
        "fundida, pero la segunda sigue encendida porque su rama continúa "
        "cerrada.",
        "\n".join(p)))


# ===========================================================================
# Biología y Geología · 1º ESO
# ===========================================================================

# --- 16. Las capas de la geosfera -------------------------------------------

def capas_geosfera() -> None:
    """Un cuarto de Tierra a escala real de profundidades.

    Lo importante de esta figura es que las capas estén EN PROPORCIÓN. Casi
    todos los esquemas de libro dibujan la corteza gorda para que se vea, y
    con eso el alumno se queda con la idea contraria a la correcta: que la
    corteza es una capa importante. Aquí el manto ocupa lo que le toca.
    """
    ancho, alto = 720, 420
    p = [flecha_def("cota", TINTA)]
    p.append(texto(360, 28, "Un corte de la Tierra, con las capas a escala", "tt"))

    # Centro del planeta abajo a la izquierda; se dibuja el cuadrante.
    cx, cy, R = 90, 380, 300
    # De FUERA hacia dentro: cada cuadrante se dibuja encima del anterior, así
    # que el más grande tiene que ir primero. Al revés, la corteza —que es el
    # círculo completo— tapaba todo lo demás.
    capas = [
        (0, "Corteza", "#6b8f3a"),
        (70, "Manto", "#c9a227"),
        (2900, "Núcleo externo", "#e08a5f"),
        (5150, "Núcleo interno", "#b5462f"),
    ]
    for prof_techo, nombre, color in capas:
        r_ext = R * (6371 - prof_techo) / 6371
        p.append(f'  <path d="M {cx} {cy - r_ext:.1f} A {r_ext:.1f} '
                 f'{r_ext:.1f} 0 0 1 {cx + r_ext:.1f} {cy} L {cx} {cy} Z" '
                 f'fill="{color}" fill-opacity="0.85" stroke="{BORDE}" '
                 f'stroke-width="1.2"/>')

    # Las etiquetas van fuera, con línea guía: dentro no caben en la corteza.
    etiquetas = [
        (35, "Corteza", "0 – 70 km", "sólida"),
        (1500, "Manto", "70 – 2 900 km", "sólido que fluye"),
        (4000, "Núcleo externo", "2 900 – 5 150 km", "LÍQUIDO"),
        (5760, "Núcleo interno", "5 150 – 6 371 km", "sólido"),
    ]
    for prof, nombre, rango, estado in etiquetas:
        r = R * (6371 - prof) / 6371
        ang = math.radians(38)
        x1, y1 = cx + r * math.cos(ang), cy - r * math.sin(ang)
        x2 = 430
        y2 = cy - r * math.sin(ang)
        p.append(f'  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2}" y2="{y2:.1f}" '
                 f'stroke="{SUAVE}" stroke-width="1.2" stroke-dasharray="3 3"/>')
        p.append(texto(x2 + 8, y2 - 4, nombre, "et", "start"))
        p.append(texto(x2 + 8, y2 + 12, f"{rango} · {estado}", "pq", "start"))

    p += pie_figura(60, 404, [
        "El manto es casi todo el planeta. La corteza es esa línea del borde: "
        "aquí mide 3 píxeles.",
    ])

    escribe("capas-geosfera.svg", documento(
        ancho, alto,
        "Corte de la Tierra con el espesor real de cada capa",
        "Un cuarto de circunferencia que representa el radio terrestre de 6 371 "
        "kilómetros, dividido en capas dibujadas a escala. La corteza, de 0 a 70 "
        "kilómetros, es una línea finísima en el borde exterior. El manto, de 70 "
        "a 2 900 kilómetros, ocupa con diferencia la mayor parte del dibujo y es "
        "sólido aunque fluya lentamente. El núcleo externo, de 2 900 a 5 150 "
        "kilómetros, es la única capa líquida y está formado por hierro y "
        "níquel. El núcleo interno, de 5 150 kilómetros hasta el centro, vuelve "
        "a ser sólido por efecto de la presión.",
        "\n".join(p)), FIGURAS_BG)


# --- 17. El ciclo de las rocas ----------------------------------------------

def ciclo_rocas() -> None:
    ancho, alto = 720, 400
    p = [flecha_def("cr", CALOR), flecha_def("cr2", AGUA_B)]
    p.append(texto(360, 28, "Ninguna roca es definitiva", "tt"))

    nodos = [
        (360, 90, "MAGMÁTICA", "#c0563a", "granito, basalto"),
        (580, 250, "SEDIMENTARIA", "#c9a227", "caliza, arenisca"),
        (140, 250, "METAMÓRFICA", "#4a7fb5", "mármol, pizarra"),
    ]
    for x, y, nombre, color, ej in nodos:
        p.append(f'  <rect x="{x-95}" y="{y-30}" width="190" height="60" rx="8" '
                 f'fill="{color}" fill-opacity="0.18" stroke="{color}" '
                 f'stroke-width="2"/>')
        p.append(texto(x, y - 4, nombre, "tt"))
        p.append(texto(x, y + 16, ej, "pq"))

    # Magma en el centro: es de donde sale y adonde vuelve todo.
    p.append(f'  <ellipse cx="360" cy="252" rx="70" ry="34" fill="{CALOR}" '
             f'fill-opacity="0.30" stroke="{CALOR}" stroke-width="2"/>')
    p.append(texto(360, 250, "MAGMA", "tt"))
    p.append(texto(360, 268, "roca fundida", "pq"))

    def arco(d, color, marca, etiqueta, ex, ey):
        return [f'  <path d="{d}" fill="none" stroke="{color}" '
                f'stroke-width="2.2" marker-end="url(#{marca})"/>',
                texto(ex, ey, etiqueta, "pq")]

    # Magma -> magmática (enfriamiento)
    p += arco("M 330 220 Q 300 150 320 122", CALOR, "cr", "se enfría", 356, 172)
    # Magmática -> sedimentaria (erosión y depósito)
    p += arco("M 458 104 Q 560 130 574 216", AGUA_B, "cr2",
              "erosión y depósito", 560, 150)
    # Sedimentaria -> metamórfica (presión y calor). La etiqueta va a un lado
    # del arco, no en su vértice: ahí abajo pasa el atajo discontinuo.
    p += arco("M 484 274 Q 360 336 236 274", AGUA_B, "cr2",
              "presión y calor", 430, 304)
    # Metamórfica -> magma (fusión)
    p += arco("M 176 218 Q 250 184 288 232", CALOR, "cr", "se funde", 214, 174)
    # Atajo: metamórfica -> sedimentaria por erosión, sin fundirse
    p.append(f'  <path d="M 140 290 Q 360 396 580 290" fill="none" '
             f'stroke="{SUAVE}" stroke-width="1.8" stroke-dasharray="5 4" '
             f'marker-end="url(#cr2)"/>')
    p.append(texto(360, 382, "atajo: también se erosiona sin fundirse", "pq"))

    escribe("ciclo-rocas.svg", documento(
        ancho, alto,
        "El ciclo de las rocas",
        "Un esquema circular con tres cajas —roca magmática arriba, "
        "sedimentaria a la derecha y metamórfica a la izquierda— y el magma en "
        "el centro. Del magma sale una flecha hacia la roca magmática, marcada "
        "«se enfría». De la magmática parte otra hacia la sedimentaria, "
        "marcada «erosión y depósito». De la sedimentaria hacia la "
        "metamórfica, marcada «presión y calor». Y de la metamórfica de vuelta "
        "al magma, marcada «se funde». Una flecha discontinua adicional une "
        "directamente la metamórfica con la sedimentaria: el atajo por el que "
        "una roca puede erosionarse sin llegar a fundirse.",
        "\n".join(p)), FIGURAS_BG)


# --- 18. Las capas de la atmósfera ------------------------------------------

def capas_atmosfera() -> None:
    ancho, alto = 720, 466
    p = []
    p.append(texto(360, 26, "Las capas de la atmósfera", "tt"))

    # Escala vertical no lineal: si fuera lineal, la troposfera —donde ocurre
    # todo— sería una raya invisible frente a los 500 km de la termosfera.
    # Se avisa en el pie, porque falsear una escala sin decirlo es un mal
    # hábito que luego cuesta corregir.
    bandas = [
        ("Exosfera", "más de 500 km", "#eef3f7", 60, "se pierde en el espacio"),
        ("Termosfera", "80 – 500 km", "#d6e4ef", 66, "auroras · satélites"),
        ("Mesosfera", "50 – 80 km", "#bcd4e6", 66, "se queman los meteoritos"),
        ("Estratosfera", "12 – 50 km", "#9dc0dc", 74, "CAPA DE OZONO · aviones"),
        ("Troposfera", "0 – 12 km", "#7aa9cf", 80, "nubes, lluvia, viento"),
    ]
    y = 44
    for nombre, rango, color, h, nota in bandas:
        p.append(f'  <rect x="70" y="{y}" width="470" height="{h}" '
                 f'fill="{color}" stroke="{BORDE}" stroke-width="1.1"/>')
        p.append(texto(84, y + h / 2 - 2, nombre, "et", "start"))
        p.append(texto(84, y + h / 2 + 16, nota, "pq", "start"))
        p.append(texto(552, y + h / 2 + 4, rango, "pq", "start"))
        y += h

    # El suelo
    p.append(f'  <rect x="70" y="{y}" width="470" height="14" fill="#6b8f3a"/>')
    p.append(texto(305, y + 32, "superficie terrestre", "pq"))

    # Marca de dónde está el 75 % de la masa. La etiqueta va DENTRO de la
    # banda: a la izquierda del corchete se sale del lienzo.
    p.append(f'  <path d="M 60 {y-80} v 80" stroke="{CALOR}" '
             f'stroke-width="3"/>')
    p.append(f'  <text x="526" y="{y-32}" class="pq" text-anchor="end" '
             f'fill="{CALOR}">aquí está el 75 %</text>')
    p.append(f'  <text x="526" y="{y-16}" class="pq" text-anchor="end" '
             f'fill="{CALOR}">de la masa de la atmósfera</text>')

    p += pie_figura(70, 446, [
        "Ojo: las bandas NO están a escala. Si lo estuvieran, la troposfera "
        "sería una raya.",
    ])

    escribe("capas-atmosfera.svg", documento(
        ancho, alto,
        "Las cinco capas de la atmósfera",
        "Cinco bandas horizontales apiladas sobre la superficie terrestre. "
        "Abajo la troposfera, de 0 a 12 kilómetros, donde ocurren las nubes, la "
        "lluvia y el viento y donde está el 75 por ciento de la masa de la "
        "atmósfera. Encima la estratosfera, de 12 a 50 kilómetros, que contiene "
        "la capa de ozono y por la que vuelan los aviones. Después la "
        "mesosfera, de 50 a 80 kilómetros, donde se queman los meteoritos. "
        "Luego la termosfera, de 80 a 500 kilómetros, donde se ven las auroras "
        "y orbitan los satélites. Y arriba la exosfera, que se pierde en el "
        "espacio. Las alturas de las bandas no están dibujadas a escala.",
        "\n".join(p)), FIGURAS_BG)


# --- 19. El ciclo del agua ---------------------------------------------------

def ciclo_agua() -> None:
    ancho, alto = 720, 400
    p = [flecha_def("ag", AGUA_B), flecha_def("va", CALOR)]
    p.append(texto(360, 26, "El ciclo del agua lo mueve el Sol", "tt"))

    # Sol
    p.append(f'  <circle cx="86" cy="76" r="26" fill="#f0c419"/>')
    for a in range(0, 360, 45):
        r = math.radians(a)
        p.append(f'  <line x1="{86+31*math.cos(r):.1f}" '
                 f'y1="{76+31*math.sin(r):.1f}" x2="{86+40*math.cos(r):.1f}" '
                 f'y2="{76+40*math.sin(r):.1f}" stroke="#f0c419" '
                 f'stroke-width="3"/>')

    # Mar a la derecha, tierra a la izquierda con relieve
    suelo_y = 300
    p.append(f'  <rect x="430" y="{suelo_y}" width="250" height="70" '
             f'fill="{AGUA_R}"/>')
    p.append(f'  <path d="M 40 {suelo_y+70} L 40 {suelo_y} '
             f'L 150 {suelo_y-70} L 250 {suelo_y-20} L 430 {suelo_y} '
             f'L 430 {suelo_y+70} Z" fill="#c8b municipal" />'.replace(
                 "#c8b municipal", "#cbbf9e"))
    p.append(texto(560, suelo_y + 40, "mar", "et"))
    p.append(texto(150, suelo_y + 44, "tierra", "et"))

    # Nube
    p.append(f'  <g fill="#ffffff" stroke="{BORDE}" stroke-width="1.6">'
             f'<ellipse cx="330" cy="120" rx="52" ry="30"/>'
             f'<ellipse cx="378" cy="128" rx="42" ry="24"/>'
             f'<ellipse cx="288" cy="132" rx="38" ry="22"/></g>')
    p.append(texto(334, 76, "condensación", "pq"))

    # Evaporación del mar y transpiración del bosque
    p.append(flecha(540, suelo_y - 6, 470, 166, CALOR, "va", 2.2))
    p.append(texto(556, 240, "evaporación", "pq", "start"))
    p.append(flecha(150, suelo_y - 76, 250, 168, CALOR, "va", 2.2))
    p.append(texto(112, 178, "transpiración", "pq"))
    # arbolito
    p.append(f'  <path d="M 150 {suelo_y-70} v -18" stroke="#5a4632" '
             f'stroke-width="4"/>')
    p.append(f'  <circle cx="150" cy="{suelo_y-96}" r="14" fill="#4f7a35"/>')

    # Precipitación
    for x in (280, 300, 320, 340, 360):
        p.append(f'  <line x1="{x}" y1="158" x2="{x-6}" y2="196" '
                 f'stroke="{AGUA_B}" stroke-width="2.4"/>')
    p.append(texto(310, 216, "precipitación", "pq"))

    # Escorrentía e infiltración
    p.append(flecha(250, suelo_y - 14, 424, suelo_y - 2, AGUA_B, "ag", 2.4))
    p.append(texto(340, suelo_y - 22, "escorrentía", "pq"))
    p.append(flecha(200, suelo_y + 10, 200, suelo_y + 56, AGUA_B, "ag", 2.2))
    p.append(texto(258, suelo_y + 46, "infiltración", "pq"))

    p += pie_figura(40, 392, [
        "Al evaporarse, el agua deja atrás las sales. Por eso llueve agua dulce "
        "aunque venga del mar.",
    ])

    escribe("ciclo-agua.svg", documento(
        ancho, alto,
        "El ciclo del agua",
        "Un paisaje con el mar a la derecha y tierra con relieve a la "
        "izquierda, y el Sol en la esquina superior. Del mar sube una flecha de "
        "evaporación hacia una nube; de un árbol sube otra de transpiración. En "
        "la nube el vapor se condensa. De la nube caen gotas de precipitación "
        "sobre la tierra. Ya en el suelo, una flecha horizontal muestra la "
        "escorrentía que devuelve el agua al mar y otra vertical la "
        "infiltración hacia el subsuelo. El motor de todo el recorrido es la "
        "energía del Sol.",
        "\n".join(p)), FIGURAS_BG)


# --- 20. Tres células comparadas --------------------------------------------

def celulas_comparadas() -> None:
    """Procariota, animal y vegetal, en la misma figura y a escala relativa."""
    ancho, alto = 720, 322
    p = []
    p.append(texto(360, 26, "Tres células, al mismo aumento", "tt"))

    # --- Procariota: diminuta, sin núcleo.
    cx, cy = 120, 150
    p.append(texto(cx, 56, "Procariota", "et"))
    p.append(texto(cx, 72, "bacteria", "pq"))
    p.append(f'  <rect x="{cx-40}" y="{cy-20}" width="80" height="40" rx="20" '
             f'fill="#cfe0b4" stroke="{BORDE}" stroke-width="2"/>')
    p.append(f'  <path d="M {cx-16} {cy-6} q 8 -8 16 0 q 8 8 16 0" '
             f'fill="none" stroke="{CALOR}" stroke-width="2"/>')
    p.append(texto(cx, cy + 40, "ADN suelto", "pq"))
    p.append(texto(cx, cy + 56, "sin núcleo", "pq"))
    p.append(texto(cx, cy + 80, "1 – 5 µm", "et"))

    # --- Animal: redondeada, con núcleo, sin pared.
    cx, cy = 330, 170
    p.append(texto(cx, 56, "Eucariota animal", "et"))
    p.append(f'  <circle cx="{cx}" cy="{cy}" r="78" fill="#f2d3d0" '
             f'stroke="{BORDE}" stroke-width="2"/>')
    p.append(f'  <circle cx="{cx-10}" cy="{cy-12}" r="26" fill="#b5462f" '
             f'fill-opacity="0.7" stroke="{BORDE}" stroke-width="1.4"/>')
    # style, no fill: la regla CSS `.pq { fill: ... }` gana al atributo de
    # presentación, y el texto salía gris sobre granate.
    p.append(f'  <text x="{cx-10}" y="{cy-8}" class="pq" text-anchor="middle" '
             f'style="fill:#ffffff">núcleo</text>')
    for dx, dy in ((28, 30), (-34, 34), (36, -30)):
        p.append(f'  <ellipse cx="{cx+dx}" cy="{cy+dy}" rx="13" ry="7" '
                 f'fill="#8a6d3b" transform="rotate(25 {cx+dx} {cy+dy})"/>')
    p.append(texto(cx, cy + 96, "sin pared · sin cloroplastos", "pq"))

    # --- Vegetal: prismática, con pared, cloroplastos y vacuola grande.
    cx, cy = 570, 170
    p.append(texto(cx, 56, "Eucariota vegetal", "et"))
    p.append(f'  <rect x="{cx-86}" y="{cy-80}" width="172" height="160" rx="4" '
             f'fill="#7d8f4a" stroke="{BORDE}" stroke-width="2"/>')
    p.append(f'  <rect x="{cx-78}" y="{cy-72}" width="156" height="144" rx="2" '
             f'fill="#e8f0d8" stroke="{BORDE}" stroke-width="1.2"/>')
    p.append(f'  <rect x="{cx-52}" y="{cy-46}" width="104" height="92" rx="6" '
             f'fill="{AGUA_R}" stroke="{AGUA_B}" stroke-width="1.4"/>')
    p.append(texto(cx, cy + 4, "vacuola", "pq"))
    p.append(f'  <circle cx="{cx-64}" cy="{cy-4}" r="17" fill="#b5462f" '
             f'fill-opacity="0.7" stroke="{BORDE}" stroke-width="1.2"/>')
    p.append(f'  <text x="{cx-64}" y="{cy+1}" class="pq" text-anchor="middle" '
             f'style="fill:#ffffff">núc.</text>')
    for dx, dy in ((-6, -60), (30, -58), (-30, 60), (34, 58)):
        p.append(f'  <ellipse cx="{cx+dx}" cy="{cy+dy}" rx="15" ry="9" '
                 f'fill="#3f7d2e"/>')
    p.append(f'  <text x="{cx+86}" y="{cy-86}" class="pq" text-anchor="end">'
             f'pared celular</text>')
    p.append(texto(cx, cy + 96, "pared · cloroplastos · vacuola grande", "pq"))

    p += pie_figura(40, 308, [
        "Los puntos verdes son cloroplastos. La vegetal tiene todo lo de la "
        "animal, y tres cosas más.",
    ])

    escribe("celulas-comparadas.svg", documento(
        ancho, alto,
        "Célula procariota, animal y vegetal comparadas",
        "Tres células dibujadas al mismo aumento. A la izquierda, una célula "
        "procariota, muy pequeña, alargada y sin núcleo: su ADN aparece suelto "
        "en el citoplasma. Mide entre uno y cinco micrómetros. En el centro, "
        "una célula eucariota animal, redondeada y mucho mayor, con un núcleo "
        "bien delimitado y varias mitocondrias, pero sin pared ni "
        "cloroplastos. A la derecha, una célula eucariota vegetal, de forma "
        "prismática, rodeada por una pared celular gruesa, con núcleo "
        "desplazado a un lado, cuatro cloroplastos verdes y una vacuola central "
        "que ocupa buena parte del interior.",
        "\n".join(p)), FIGURAS_BG)


# --- 21. Red trófica --------------------------------------------------------

def red_trofica() -> None:
    """La flecha va del comido al que come: ese es el error que ataja."""
    ancho, alto = 720, 400
    p = [flecha_def("tr", CALOR)]
    p.append(texto(360, 26, "La flecha va del que es comido al que come", "tt"))
    p.append(texto(360, 44, "porque señala hacia dónde va la energía", "pq"))

    nodos = {
        "hierba":   (110, 300, "#4f7a35", "productor"),
        "conejo":   (300, 300, "#a98b6b", "c. primario"),
        "saltamontes": (110, 170, "#7d8f4a", "c. primario"),
        "rana":     (300, 170, "#5f8c5a", "c. secundario"),
        "zorro":    (500, 240, "#b5462f", "c. secundario"),
        "aguila":   (640, 130, "#7b6b52", "c. terciario"),
    }
    etiquetas = {"aguila": "águila"}
    for k, (x, y, color, nivel) in nodos.items():
        p.append(f'  <rect x="{x-56}" y="{y-22}" width="112" height="44" rx="8" '
                 f'fill="{color}" fill-opacity="0.25" stroke="{color}" '
                 f'stroke-width="2"/>')
        p.append(texto(x, y - 2, etiquetas.get(k, k), "et"))
        p.append(texto(x, y + 15, nivel, "pq"))

    aristas = [("hierba", "conejo"), ("hierba", "saltamontes"),
               ("saltamontes", "rana"), ("conejo", "zorro"),
               ("rana", "zorro"), ("zorro", "aguila"), ("conejo", "aguila")]
    for a, b in aristas:
        x1, y1 = nodos[a][0], nodos[a][1]
        x2, y2 = nodos[b][0], nodos[b][1]
        # Se recorta el segmento para que no entre en las cajas.
        dx, dy = x2 - x1, y2 - y1
        d = math.hypot(dx, dy)
        ux, uy = dx / d, dy / d
        p.append(flecha(x1 + ux * 60, y1 + uy * 26, x2 - ux * 62, y2 - uy * 28,
                        CALOR, "tr", 2))

    # Descomponedores, que cierran el ciclo devolviendo materia al suelo.
    p.append(f'  <rect x="240" y="352" width="240" height="36" rx="8" '
             f'fill="{SUAVE}" fill-opacity="0.22" stroke="{SUAVE}" '
             f'stroke-width="2"/>')
    p.append(texto(360, 375, "descomponedores: hongos y bacterias", "et"))
    p.append(f'  <path d="M 640 158 Q 660 340 484 370" fill="none" '
             f'stroke="{SUAVE}" stroke-width="1.8" stroke-dasharray="5 4" '
             f'marker-end="url(#tr)"/>')
    p.append(f'  <path d="M 236 370 Q 48 358 96 326" fill="none" '
             f'stroke="{SUAVE}" stroke-width="1.8" stroke-dasharray="5 4" '
             f'marker-end="url(#tr)"/>')
    p.append(texto(604, 330, "restos", "pq"))
    p.append(texto(140, 344, "minerales", "pq"))

    escribe("red-trofica.svg", documento(
        ancho, alto,
        "Una red trófica sencilla",
        "Seis organismos unidos por flechas. La hierba, que es el productor, "
        "alimenta al conejo y al saltamontes, ambos consumidores primarios. El "
        "saltamontes alimenta a la rana, consumidor secundario. El conejo y la "
        "rana alimentan al zorro, y el zorro y el conejo al águila, que es el "
        "consumidor terciario. Todas las flechas apuntan del organismo que es "
        "comido al que se lo come, porque indican en qué sentido se transmite "
        "la energía. Abajo, una caja con los descomponedores —hongos y "
        "bacterias— recibe los restos de toda la red mediante una flecha "
        "discontinua y devuelve minerales a la hierba mediante otra, cerrando "
        "el ciclo de la materia.",
        "\n".join(p)), FIGURAS_BG)


# --- 22. Los horizontes del suelo -------------------------------------------

def horizontes_suelo() -> None:
    ancho, alto = 720, 420
    p = []
    p.append(texto(360, 26, "Un suelo maduro, por capas", "tt"))

    horizontes = [
        ("O", 34, "#6b5a33", "Hojarasca sin descomponer"),
        ("A", 62, "#3f3223", "HUMUS: la capa fértil, oscura"),
        ("B", 74, "#9c7b4f", "Minerales arrastrados desde arriba"),
        ("C", 68, "#b0a184", "Fragmentos de la roca madre"),
        ("R", 56, "#8d8d8d", "Roca madre"),
    ]
    y = 56
    for letra, h, color, desc in horizontes:
        p.append(f'  <rect x="90" y="{y}" width="300" height="{h}" '
                 f'fill="{color}" stroke="{BORDE}" stroke-width="1.2"/>')
        p.append(f'  <text x="66" y="{y + h/2 + 6}" class="tt" '
                 f'text-anchor="middle">{letra}</text>')
        p.append(texto(404, y + h / 2 + 5, desc, "et", "start"))
        y += h

    # Vegetación arriba, para que se vea de dónde sale el horizonte O.
    p.append(f'  <path d="M 140 56 v -18 M 140 46 q -9 -6 -11 -14 '
             f'M 140 42 q 9 -6 11 -14" fill="none" stroke="#4f7a35" '
             f'stroke-width="2.2"/>')
    p.append(f'  <circle cx="230" cy="44" r="10" fill="#4f7a35"/>')
    p.append(f'  <path d="M 230 56 v -6" stroke="#5a4632" stroke-width="3"/>')
    # Raíces que atraviesan O y A
    p.append(f'  <path d="M 230 56 q -14 40 -34 62 M 230 56 q 16 44 40 58" '
             f'fill="none" stroke="#5a4632" stroke-width="1.8"/>')

    p += pie_figura(60, 386, [
        "El horizonte A da de comer al planeta, y es el que se lleva la lluvia "
        "si no hay plantas.",
        "Formar un centímetro lleva siglos.",
    ])

    escribe("horizontes-suelo.svg", documento(
        ancho, alto,
        "Los horizontes de un suelo maduro",
        "Un corte vertical del suelo con cinco capas superpuestas. Arriba del "
        "todo, con vegetación y raíces, el horizonte O, formado por hojarasca "
        "sin descomponer. Debajo el horizonte A, de color muy oscuro, que "
        "contiene el humus y es la capa fértil. Después el horizonte B, más "
        "claro, con minerales arrastrados desde arriba. Luego el horizonte C, "
        "con fragmentos de la roca madre apenas alterados. Y al fondo el "
        "horizonte R, la roca madre. Las raíces de las plantas atraviesan los "
        "horizontes O y A.",
        "\n".join(p)), FIGURAS_BG)


# ===========================================================================
# Biología y Geología · 3º ESO
# ===========================================================================

# --- 23. Bordes de placa ------------------------------------------------------

def bordes_placa() -> None:
    ancho, alto = 720, 340
    p = [flecha_def("bp", TINTA)]
    p.append(texto(360, 26, "Los tres bordes de placa", "tt"))

    manto = "#d9b25f"
    ocean = "#5f7f9c"
    conti = "#8a9c6b"

    def base(x0, titulo, sub):
        return [texto(x0 + 105, 56, titulo, "et"),
                texto(x0 + 105, 72, sub, "pq"),
                f'  <rect x="{x0}" y="150" width="210" height="66" '
                f'fill="{manto}" fill-opacity="0.55"/>']

    # --- Divergente: dorsal, sale magma, se crea corteza.
    x0 = 20
    p += base(x0, "Divergente", "se separan")
    p.append(f'  <rect x="{x0}" y="118" width="88" height="32" fill="{ocean}"/>')
    p.append(f'  <rect x="{x0+122}" y="118" width="88" height="32" fill="{ocean}"/>')
    p.append(f'  <path d="M {x0+94} 150 l 11 -32 l 11 32 z" fill="{CALOR}"/>')
    p.append(flecha(x0 + 84, 100, x0 + 40, 100, TINTA, "bp", 2))
    p.append(flecha(x0 + 126, 100, x0 + 170, 100, TINTA, "bp", 2))
    p.append(texto(x0 + 105, 240, "dorsal: sale magma", "pq"))
    p.append(texto(x0 + 105, 256, "se crea corteza nueva", "pq"))

    # --- Convergente: subduce la oceánica, que es más densa.
    x0 = 255
    p += base(x0, "Convergente", "chocan")
    p.append(f'  <rect x="{x0}" y="118" width="96" height="32" fill="{ocean}"/>')
    p.append(f'  <path d="M {x0+96} 118 L {x0+96} 150 L {x0+150} 216 '
             f'L {x0+120} 216 L {x0+72} 150 Z" fill="{ocean}" '
             f'fill-opacity="0.75"/>')
    p.append(f'  <rect x="{x0+110}" y="110" width="100" height="40" '
             f'fill="{conti}"/>')
    p.append(f'  <path d="M {x0+118} 110 l 16 -22 l 16 22 z" fill="{conti}"/>')
    p.append(flecha(x0 + 40, 96, x0 + 84, 96, TINTA, "bp", 2))
    p.append(flecha(x0 + 190, 92, x0 + 146, 92, TINTA, "bp", 2))
    p.append(texto(x0 + 105, 240, "subduce la oceánica:", "pq"))
    p.append(texto(x0 + 105, 256, "es MÁS DENSA", "pq"))

    # --- Transformante: se deslizan de lado.
    x0 = 490
    p += base(x0, "Transformante", "se deslizan")
    p.append(f'  <rect x="{x0}" y="112" width="102" height="38" fill="{conti}"/>')
    p.append(f'  <rect x="{x0+108}" y="112" width="102" height="38" '
             f'fill="{conti}" fill-opacity="0.72"/>')
    p.append(f'  <line x1="{x0+104}" y1="108" x2="{x0+104}" y2="154" '
             f'stroke="{CALOR}" stroke-width="3"/>')
    p.append(flecha(x0 + 80, 96, x0 + 30, 96, TINTA, "bp", 2))
    p.append(flecha(x0 + 130, 96, x0 + 180, 96, TINTA, "bp", 2))
    p.append(texto(x0 + 105, 240, "falla: muchos terremotos", "pq"))
    p.append(texto(x0 + 105, 256, "y poco volcanismo", "pq"))

    p += pie_figura(40, 300, [
        "En los tres casos el motor es el mismo: las corrientes de convección "
        "del manto (en ocre).",
        "Por eso los mapas de volcanes, de terremotos y de bordes de placa "
        "coinciden.",
    ])

    escribe("bordes-placa.svg", documento(
        ancho, alto,
        "Los tres tipos de borde de placa",
        "Tres cortes esquemáticos del terreno, todos sobre el manto. En el "
        "borde divergente, dos placas oceánicas se separan y por el hueco "
        "asciende magma que forma corteza nueva: es una dorsal. En el borde "
        "convergente, una placa oceánica choca contra una continental y se "
        "hunde bajo ella porque es más densa, mientras la continental se "
        "arruga y forma montañas. En el borde transformante, dos placas se "
        "deslizan lateralmente una junto a otra a lo largo de una falla, "
        "generando muchos terremotos pero poco volcanismo.",
        "\n".join(p)), FIGURAS_BG3)


# --- 24. Aparato digestivo ----------------------------------------------------

def aparato_digestivo() -> None:
    ancho, alto = 720, 440
    p = [flecha_def("dig", CALOR)]
    p.append(texto(360, 26, "El recorrido y quién aporta qué", "tt"))

    tubo = "#e8c9a0"
    borde_t = "#9c7b4f"

    # Tubo digestivo, esquemático y vertical para que quepan las etiquetas.
    p.append(f'  <ellipse cx="250" cy="70" rx="42" ry="22" fill="{tubo}" '
             f'stroke="{borde_t}" stroke-width="2"/>')
    p.append(texto(250, 75, "boca", "pq"))
    p.append(f'  <rect x="238" y="92" width="24" height="70" fill="{tubo}" '
             f'stroke="{borde_t}" stroke-width="2"/>')
    p.append(texto(196, 132, "esófago", "pq", "end"))
    # Estómago
    p.append(f'  <path d="M 238 162 q -46 10 -40 56 q 6 44 52 40 q 34 -4 32 -44 '
             f'q -2 -34 -20 -52 z" fill="{tubo}" stroke="{borde_t}" '
             f'stroke-width="2"/>')
    p.append(texto(238, 218, "estómago", "pq"))
    # Intestino delgado, en zigzag
    p.append(f'  <path d="M 282 258 q 40 16 -6 34 q -50 18 4 34 q 48 14 -8 30 '
             f'q -46 14 6 28" fill="none" stroke="{borde_t}" '
             f'stroke-width="16" stroke-linecap="round"/>')
    p.append(f'  <path d="M 282 258 q 40 16 -6 34 q -50 18 4 34 q 48 14 -8 30 '
             f'q -46 14 6 28" fill="none" stroke="{tubo}" '
             f'stroke-width="11" stroke-linecap="round"/>')
    p.append(texto(196, 320, "intestino", "pq", "end"))
    p.append(texto(196, 336, "delgado", "pq", "end"))
    # Intestino grueso
    p.append(f'  <path d="M 284 384 h 52 v -120" fill="none" stroke="{borde_t}" '
             f'stroke-width="20" stroke-linecap="round"/>')
    p.append(f'  <path d="M 284 384 h 52 v -120" fill="none" stroke="#c8a97e" '
             f'stroke-width="14" stroke-linecap="round"/>')
    p.append(texto(352, 392, "intestino grueso", "pq", "start"))

    # Glándulas anexas, a la derecha, con flecha a donde vierten.
    # Las cajas miden 262 y no 228: con 228 el texto del páncreas rozaba el
    # borde. Se mide siempre el texto más largo, no el primero que se escribe.
    glandulas = [
        (444, 80, "Glándulas salivares", "amilasa: empieza el almidón", 292, 70),
        (444, 190, "HÍGADO", "bilis: emulsiona grasas (sin enzimas)", 300, 262),
        (444, 300, "PÁNCREAS", "jugo pancreático: enzimas para todo", 300, 288),
    ]
    for x, y, nombre, que, dx, dy in glandulas:
        p.append(f'  <rect x="{x}" y="{y-26}" width="262" height="52" rx="8" '
                 f'fill="{CALOR}" fill-opacity="0.12" stroke="{CALOR}" '
                 f'stroke-width="1.8"/>')
        p.append(texto(x + 131, y - 4, nombre, "et"))
        p.append(texto(x + 131, y + 14, que, "pq"))
        p.append(f'  <path d="M {x} {y} Q {(x+dx)/2} {y} {dx} {dy}" '
                 f'fill="none" stroke="{CALOR}" stroke-width="1.6" '
                 f'stroke-dasharray="4 3" marker-end="url(#dig)"/>')

    # Dónde ocurre la absorción, resaltado.
    p.append(f'  <text x="196" y="356" class="pq" text-anchor="end" '
             f'style="fill:{CALOR}">casi toda la</text>')
    p.append(f'  <text x="196" y="372" class="pq" text-anchor="end" '
             f'style="fill:{CALOR}">ABSORCIÓN</text>')

    p += pie_figura(40, 420, [
        "El estómago digiere proteínas y absorbe casi nada. El protagonista es "
        "el intestino delgado.",
    ])

    escribe("aparato-digestivo.svg", documento(
        ancho, alto,
        "El aparato digestivo y las glándulas anexas",
        "Esquema del tubo digestivo dispuesto verticalmente: boca, esófago, "
        "estómago, intestino delgado replegado en zigzag e intestino grueso. A "
        "la derecha, tres cajas con las glándulas anexas y una flecha "
        "discontinua que indica dónde vierte cada una. Las glándulas salivares "
        "aportan amilasa a la boca, que empieza a romper el almidón. El hígado "
        "aporta bilis al intestino delgado, que emulsiona las grasas y no "
        "contiene enzimas. El páncreas aporta jugo pancreático, con enzimas "
        "para todos los nutrientes, también al intestino delgado. Junto al "
        "intestino delgado se destaca que allí ocurre casi toda la absorción.",
        "\n".join(p)), FIGURAS_BG3)


# --- 25. La doble circulación -------------------------------------------------

def doble_circulacion() -> None:
    """Ataja el error de los colores: arteria = sale, no = con oxígeno."""
    ancho, alto = 720, 400
    p = [flecha_def("ox", "#c0392b"), flecha_def("des", "#2c6fa8")]
    p.append(texto(360, 26, "Arteria significa «sale del corazón»", "tt"))
    p.append(texto(360, 44, "no significa «lleva oxígeno»", "pq"))

    ROJO, AZUL = "#c0392b", "#2c6fa8"

    # Corazón, con las cuatro cavidades y las dos mitades separadas.
    cx, cy = 360, 220
    p.append(f'  <rect x="{cx-80}" y="{cy-70}" width="160" height="140" rx="10" '
             f'fill="#f6e6e4" stroke="{BORDE}" stroke-width="2"/>')
    p.append(f'  <line x1="{cx}" y1="{cy-70}" x2="{cx}" y2="{cy+70}" '
             f'stroke="{BORDE}" stroke-width="2.4"/>')
    p.append(f'  <line x1="{cx-80}" y1="{cy-14}" x2="{cx+80}" y2="{cy-14}" '
             f'stroke="{BORDE}" stroke-width="1.6"/>')
    for dx, dy, etq, color in ((-40, -42, "AD", AZUL), (40, -42, "AI", ROJO),
                               (-40, 28, "VD", AZUL), (40, 28, "VI", ROJO)):
        p.append(f'  <text x="{cx+dx}" y="{cy+dy}" class="et" '
                 f'text-anchor="middle" style="fill:{color}">{etq}</text>')
    p.append(texto(cx - 100, cy, "corazón", "pq", "end"))

    # Pulmones arriba, cuerpo abajo.
    p.append(f'  <ellipse cx="360" cy="96" rx="96" ry="34" fill="#f2d8d8" '
             f'stroke="{BORDE}" stroke-width="2"/>')
    p.append(texto(360, 101, "PULMONES", "et"))
    p.append(f'  <rect x="252" y="330" width="216" height="46" rx="8" '
             f'fill="#e6ede4" stroke="{BORDE}" stroke-width="2"/>')
    p.append(texto(360, 358, "RESTO DEL CUERPO", "et"))

    # Circulación menor: VD -> pulmones (azul), pulmones -> AI (rojo)
    p.append(f'  <path d="M {cx-40} {cy-70} V 150 Q {cx-70} 120 {cx-56} 116" '
             f'fill="none" stroke="{AZUL}" stroke-width="3" '
             f'marker-end="url(#des)"/>')
    p.append(f'  <path d="M {cx+56} 116 Q {cx+70} 120 {cx+40} 150 V {cy-70}" '
             f'fill="none" stroke="{ROJO}" stroke-width="3" '
             f'marker-end="url(#ox)"/>')
    p.append(f'  <text x="{cx-118}" y="150" class="pq" text-anchor="end" '
             f'style="fill:{AZUL}">arteria pulmonar</text>')
    p.append(f'  <text x="{cx-118}" y="166" class="pq" text-anchor="end" '
             f'style="fill:{AZUL}">SIN oxígeno</text>')
    p.append(f'  <text x="{cx+118}" y="150" class="pq" text-anchor="start" '
             f'style="fill:{ROJO}">venas pulmonares</text>')
    p.append(f'  <text x="{cx+118}" y="166" class="pq" text-anchor="start" '
             f'style="fill:{ROJO}">CON oxígeno</text>')

    # Circulación mayor: VI -> cuerpo (rojo), cuerpo -> AD (azul)
    p.append(f'  <path d="M {cx+40} {cy+70} V 300 Q {cx+60} 330 {cx+52} 336" '
             f'fill="none" stroke="{ROJO}" stroke-width="3" '
             f'marker-end="url(#ox)"/>')
    p.append(f'  <path d="M {cx-52} 336 Q {cx-60} 330 {cx-40} 300 V {cy+70}" '
             f'fill="none" stroke="{AZUL}" stroke-width="3" '
             f'marker-end="url(#des)"/>')
    p.append(f'  <text x="{cx+118}" y="300" class="pq" text-anchor="start" '
             f'style="fill:{ROJO}">arteria aorta</text>')
    p.append(f'  <text x="{cx-118}" y="300" class="pq" text-anchor="end" '
             f'style="fill:{AZUL}">venas cavas</text>')

    p.append(texto(120, 214, "CIRCULACIÓN", "et"))
    p.append(texto(120, 232, "MENOR", "et"))
    p.append(texto(120, 250, "(oxigena)", "pq"))
    p.append(texto(608, 214, "CIRCULACIÓN", "et"))
    p.append(texto(608, 232, "MAYOR", "et"))
    p.append(texto(608, 250, "(reparte)", "pq"))

    p += pie_figura(40, 392, [
        "Las dos excepciones están arriba: una arteria sin oxígeno y unas venas "
        "con él.",
    ])

    escribe("doble-circulacion.svg", documento(
        ancho, alto,
        "La doble circulación sanguínea",
        "Esquema con el corazón en el centro dividido en cuatro cavidades: "
        "aurícula y ventrículo derechos a la izquierda del dibujo y aurícula y "
        "ventrículo izquierdos a la derecha, separados por un tabique. Arriba "
        "están los pulmones y abajo el resto del cuerpo. La circulación menor "
        "sale del ventrículo derecho por la arteria pulmonar llevando sangre "
        "sin oxígeno hasta los pulmones, y vuelve por las venas pulmonares con "
        "sangre ya oxigenada hasta la aurícula izquierda. La circulación mayor "
        "sale del ventrículo izquierdo por la arteria aorta con sangre "
        "oxigenada hacia todo el cuerpo, y regresa por las venas cavas sin "
        "oxígeno a la aurícula derecha. Se destaca que la arteria pulmonar "
        "lleva sangre sin oxígeno y las venas pulmonares con oxígeno.",
        "\n".join(p)), FIGURAS_BG3)


# --- 26. Neurona y arco reflejo -----------------------------------------------

def arco_reflejo() -> None:
    ancho, alto = 720, 400
    p = [flecha_def("ner", CALOR), flecha_def("ner2", SUAVE)]
    p.append(texto(360, 26, "Por qué la mano se aparta antes de que duela", "tt"))

    # --- Arriba: la neurona, con el sentido del impulso.
    p.append(texto(360, 62, "La neurona: el impulso va siempre en un sentido",
                   "et"))
    nx, ny = 190, 118
    for a in range(4):
        ang = math.radians(140 + a * 26)
        p.append(f'  <line x1="{nx}" y1="{ny}" x2="{nx+42*math.cos(ang):.1f}" '
                 f'y2="{ny+42*math.sin(ang):.1f}" stroke="{SOLIDO}" '
                 f'stroke-width="2.4"/>')
    p.append(texto(nx - 52, ny - 34, "dendritas", "pq", "end"))
    p.append(f'  <circle cx="{nx}" cy="{ny}" r="20" fill="{SOLIDO}" '
             f'fill-opacity="0.35" stroke="{SOLIDO}" stroke-width="2"/>')
    p.append(texto(nx, ny + 40, "soma", "pq"))
    p.append(f'  <line x1="{nx+20}" y1="{ny}" x2="{nx+250}" y2="{ny}" '
             f'stroke="{SOLIDO}" stroke-width="5"/>')
    p.append(texto(nx + 130, ny - 14, "axón", "pq"))
    for k in range(4):
        x = nx + 60 + k * 56
        p.append(f'  <ellipse cx="{x}" cy="{ny}" rx="16" ry="9" '
                 f'fill="#ffffff" stroke="{SOLIDO}" stroke-width="1.6"/>')
    p.append(flecha(nx + 34, ny + 30, nx + 240, ny + 30, CALOR, "ner", 2.4))
    p.append(texto(nx + 137, ny + 48, "sentido del impulso", "pq"))
    p.append(f'  <circle cx="{nx+266}" cy="{ny}" r="8" fill="{CALOR}"/>')
    p.append(texto(nx + 296, ny + 4, "sinapsis: aquí el", "pq", "start"))
    p.append(texto(nx + 296, ny + 20, "mensaje es QUÍMICO", "pq", "start"))

    p.append(f'  <line x1="40" y1="188" x2="680" y2="188" stroke="{SUAVE}" '
             f'stroke-width="1" stroke-dasharray="3 4"/>')

    # --- Abajo: el arco reflejo.
    p.append(texto(360, 214, "El arco reflejo: la médula decide sin el cerebro",
                   "et"))

    # Médula (corte) a la derecha; mano y estímulo a la izquierda.
    mx, my = 560, 300
    p.append(f'  <ellipse cx="{mx}" cy="{my}" rx="52" ry="40" fill="#e8e2ef" '
             f'stroke="{BORDE}" stroke-width="2"/>')
    p.append(f'  <path d="M {mx-18} {my-16} q 18 -8 36 0 q 8 18 0 32 '
             f'q -18 8 -36 0 q -8 -14 0 -32 z" fill="#b9a7cc"/>')
    p.append(texto(mx, my + 58, "médula espinal", "pq"))

    # Mano / receptor
    p.append(f'  <circle cx="130" cy="{my}" r="26" fill="#f0d6c4" '
             f'stroke="{BORDE}" stroke-width="2"/>')
    # A la izquierda del círculo, no debajo: debajo está la caja del músculo.
    p.append(texto(96, my - 2, "receptor", "pq", "end"))
    p.append(texto(96, my + 14, "(piel)", "pq", "end"))
    p.append(f'  <path d="M 106 {my-34} l -8 -16 l 16 6 l 4 -18 l 10 16 l 14 -8 '
             f'l -6 18" fill="{CALOR}"/>')
    p.append(texto(130, my - 62, "estímulo", "pq"))

    # Vía sensitiva (entrada) y motora (salida)
    p.append(flecha(160, my - 12, mx - 56, my - 12, CALOR, "ner", 2.4))
    p.append(texto(350, my - 20, "1. neurona sensitiva", "pq"))
    p.append(flecha(mx - 56, my + 14, 160, my + 14, CALOR, "ner", 2.4))
    p.append(texto(350, my + 32, "2. neurona motora", "pq"))
    p.append(f'  <rect x="94" y="{my+34}" width="72" height="26" rx="5" '
             f'fill="{CALOR}" fill-opacity="0.18" stroke="{CALOR}" '
             f'stroke-width="1.6"/>')
    p.append(texto(130, my + 52, "músculo", "pq"))

    # Copia hacia el cerebro: más larga, discontinua.
    # La copia hacia el cerebro sale hacia la DERECHA: hacia la izquierda
    # chocaba con el título de la mitad inferior.
    p.append(f'  <path d="M {mx+30} {my-30} Q {mx+70} 250 {mx+96} 244" '
             f'fill="none" stroke="{SUAVE}" stroke-width="2" '
             f'stroke-dasharray="5 4" marker-end="url(#ner2)"/>')
    p.append(texto(mx + 104, 240, "al cerebro:", "pq", "end"))
    p.append(texto(mx + 130, 256, "llega DESPUÉS", "pq", "end"))

    p += pie_figura(40, 384, [
        "La médula ordena retirar y luego avisa al cerebro: por eso apartas "
        "antes de que duela.",
    ])

    escribe("arco-reflejo.svg", documento(
        ancho, alto,
        "La neurona y el arco reflejo",
        "Arriba, una neurona con sus dendritas ramificadas a la izquierda, el "
        "cuerpo celular en el centro y un axón largo hacia la derecha. Una "
        "flecha indica que el impulso viaja siempre en ese sentido, de "
        "dendritas a axón, y al final del axón se señala la sinapsis, donde el "
        "mensaje pasa a ser químico. Abajo, el arco reflejo: un estímulo actúa "
        "sobre un receptor de la piel de la mano; una neurona sensitiva lleva "
        "la señal hasta la médula espinal; allí conecta con una neurona motora "
        "que vuelve al músculo y provoca la retirada. Una flecha discontinua "
        "muestra que la información sube al cerebro después, y por eso el dolor "
        "se percibe cuando la mano ya se ha apartado.",
        "\n".join(p)), FIGURAS_BG3)


# --- 27. Respuesta inmunitaria primaria y secundaria --------------------------

def respuesta_inmunitaria() -> None:
    """La memoria inmunitaria se entiende de un vistazo en esta gráfica."""
    ancho, alto = 720, 380
    ox, oy, fx, fy = 90, 300, 660, 70
    p = [flecha_def("inm", TINTA)]
    p.append(texto(360, 26, "La memoria inmunitaria, en una gráfica", "tt"))

    p.append(flecha(ox, oy + 10, ox, fy - 10, TINTA, "inm", 1.6))
    p.append(flecha(ox - 10, oy, fx + 10, oy, TINTA, "inm", 1.6))
    p.append(texto(ox - 16, fy - 18, "anticuerpos", "et", "middle"))
    p.append(texto(fx + 6, oy + 28, "tiempo", "et", "end"))

    # Dos exposiciones al mismo antígeno.
    for x, etq in ((190, "1.ª exposición"), (410, "2.ª exposición")):
        p.append(f'  <line x1="{x}" y1="{oy}" x2="{x}" y2="{fy+10}" '
                 f'stroke="{SUAVE}" stroke-width="1.2" stroke-dasharray="4 4"/>')
        p.append(texto(x, fy, etq, "pq"))

    # Respuesta primaria: tardía y baja.
    p.append(f'  <path d="M 190 {oy} C 230 {oy} 236 216 262 214 '
             f'C 296 212 320 {oy-16} 410 {oy-10}" fill="none" '
             f'stroke="{CALOR}" stroke-width="3"/>')
    # Encima de la joroba, no encima de la línea de protección.
    p.append(texto(266, 172, "respuesta primaria", "pq"))
    p.append(texto(266, 188, "lenta y pequeña · enfermas", "pq"))

    # Respuesta secundaria: inmediata y enorme.
    p.append(f'  <path d="M 410 {oy-10} C 424 {oy-10} 430 110 452 104 '
             f'C 486 96 540 150 640 190" fill="none" '
             f'stroke="{CALOR}" stroke-width="3"/>')
    p.append(texto(536, 92, "respuesta secundaria", "pq"))
    p.append(texto(536, 108, "rápida y enorme · no te enteras", "pq"))

    # Marca del nivel de protección.
    p.append(f'  <line x1="{ox}" y1="208" x2="{fx}" y2="208" stroke="{AGUA_B}" '
             f'stroke-width="1.6" stroke-dasharray="6 4"/>')
    p.append(f'  <text x="{ox+8}" y="202" class="pq" text-anchor="start" '
             f'style="fill:{AGUA_B}">nivel que protege</text>')

    p += pie_figura(40, 344, [
        "Una vacuna provoca la primera curva sin la enfermedad. Cuando llega el "
        "patógeno de verdad,",
        "tu cuerpo ya responde con la segunda.",
    ])

    escribe("respuesta-inmunitaria.svg", documento(
        ancho, alto,
        "Respuesta inmunitaria primaria y secundaria",
        "Gráfica de cantidad de anticuerpos frente al tiempo con dos "
        "exposiciones al mismo antígeno. Tras la primera exposición la curva "
        "tarda días en empezar a subir, alcanza un valor bajo y vuelve a "
        "descender: es la respuesta primaria, durante la cual la persona "
        "enferma. Tras la segunda exposición la curva sube casi de inmediato y "
        "alcanza un valor mucho más alto, muy por encima del nivel necesario "
        "para proteger: es la respuesta secundaria, y elimina al patógeno antes "
        "de que aparezcan síntomas. Una vacuna produce la primera curva sin "
        "causar la enfermedad.",
        "\n".join(p)), FIGURAS_BG3)


# --- Orquestador -------------------------------------------------------------

# ============================================================================
# Matemáticas · 1º ESO
# ============================================================================
#
# Las figuras de matemáticas tienen un problema propio: casi todo lo que se
# puede dibujar aquí ya está dibujado en cualquier libro. Por eso ninguna de
# estas ilustra un enunciado; todas explican un porqué que en el texto cuesta
# varias líneas (por qué el factor de superficie es 100, por qué el trapecio
# lleva un :2, por qué dos grupos con la misma media son distintos).


# --- M1. El plano cartesiano ------------------------------------------------

def plano_cartesiano() -> None:
    """Tema 13: que el orden de las coordenadas no es un convenio menor."""
    ancho, alto = 720, 400
    p = [flecha_def("ejecar", TINTA)]
    ox, oy, u = 330, 190, 36

    for i in range(-6, 7):
        x = ox + i * u
        p.append(f'  <line x1="{x}" y1="{oy - 4 * u}" x2="{x}" '
                 f'y2="{oy + 4 * u}" stroke="#e4e7eb" stroke-width="1"/>')
    for j in range(-4, 5):
        y = oy + j * u
        p.append(f'  <line x1="{ox - 6 * u}" y1="{y}" x2="{ox + 6 * u}" '
                 f'y2="{y}" stroke="#e4e7eb" stroke-width="1"/>')

    p.append(flecha(ox - 6 * u - 12, oy, ox + 6 * u + 16, oy,
                    TINTA, "ejecar", 1.8))
    p.append(flecha(ox, oy + 4 * u + 12, ox, oy - 4 * u - 16,
                    TINTA, "ejecar", 1.8))
    p.append(texto(ox + 6 * u + 30, oy + 5, "X", "et"))
    p.append(texto(ox, oy - 4 * u - 26, "Y", "et"))
    p.append(texto(ox - 10, oy + 18, "O", "num", "end"))

    # Las guías de A: leer un punto es contar dos veces, y en este orden.
    ax, ay = ox + 3 * u, oy - 2 * u
    p.append(f'  <line x1="{ox}" y1="{oy}" x2="{ax}" y2="{oy}" '
             f'stroke="{AGUA_B}" stroke-width="2.4" stroke-dasharray="5 3"/>')
    p.append(f'  <line x1="{ax}" y1="{oy}" x2="{ax}" y2="{ay}" '
             f'stroke="{CALOR}" stroke-width="2.4" stroke-dasharray="5 3"/>')
    # Anclada al inicio y por debajo del eje: centrada se montaba sobre el eje Y.
    p.append(texto(ox + 10, oy + 32, "1.º: 3 a la derecha", "pq", "start",
                   f' fill="{AGUA_B}"'))
    p.append(texto(ax + 10, oy - 34, "2.º: 2 arriba", "pq", "start",
                   f' fill="{CALOR}"'))

    puntos = [("A (3, 2)", 3, 2), ("B (−2, 3)", -2, 3),
              ("C (−3, −1)", -3, -1), ("D (4, −2)", 4, -2)]
    for et, i, j in puntos:
        x, y = ox + i * u, oy - j * u
        p.append(f'  <circle cx="{x}" cy="{y}" r="5" fill="{TINTA}"/>')
        dx = 12 if i >= 0 else -12
        anc = "start" if i >= 0 else "end"
        p.append(texto(x + dx, y - 10, et, "et", anc))

    for et, i, j in [("1.er cuadrante", 5, 3.6), ("2.º cuadrante", -5, 3.6),
                     ("3.er cuadrante", -5, -3.7), ("4.º cuadrante", 5, -3.7)]:
        p.append(texto(ox + i * u, oy - j * u, et, "pq"))

    p += pie_figura(60, 378, [
        "Primero la abscisa y después la ordenada: (3, 2) y (2, 3) son dos "
        "puntos distintos.",
    ])

    escribe("plano-cartesiano.svg", documento(
        ancho, alto,
        "El plano cartesiano y el orden de las coordenadas",
        "Dos ejes perpendiculares sobre una cuadrícula, con el origen "
        "marcado con la letra O donde se cortan. El eje horizontal es el X y "
        "el vertical el Y, y dividen el plano en cuatro cuadrantes numerados "
        "en sentido contrario a las agujas del reloj empezando por el de "
        "arriba a la derecha. Hay cuatro puntos señalados, uno en cada "
        "cuadrante: A en el tres y el dos, B en el menos dos y el tres, C en "
        "el menos tres y el menos uno, y D en el cuatro y el menos dos. Desde "
        "el origen hasta el punto A se han trazado dos líneas de puntos: una "
        "horizontal que avanza tres unidades a la derecha, marcada como primer "
        "paso, y otra vertical que sube dos unidades, marcada como segundo "
        "paso. Ese orden es el que distingue el punto tres coma dos del punto "
        "dos coma tres.",
        "\n".join(p)), FIGURAS_MAT)


# --- M2. Todas las áreas salen del rectángulo -------------------------------

def areas_del_rectangulo() -> None:
    """Tema 12: por qué tantas fórmulas de área llevan un ':2'."""
    ancho, alto = 720, 330
    p = []

    def panel(ox, titulo, formula, cuerpo):
        q = [texto(ox + 100, 34, titulo, "tt")]
        q += cuerpo
        q.append(texto(ox + 100, 258, formula, "et"))
        return q

    # --- Triángulo: dos iguales forman un romboide.
    ox = 20
    base, alt_f = 130, 90
    x0, y0 = ox + 30, 220
    p += panel(ox, "Triángulo", "A = b · h : 2", [
        f'  <path d="M {x0} {y0} L {x0 + base} {y0} L {x0 + 45} {y0 - alt_f} z" '
        f'fill="{AGUA_R}" stroke="{BORDE}" stroke-width="1.8"/>',
        f'  <path d="M {x0 + base} {y0} L {x0 + base + 45} {y0 - alt_f} '
        f'L {x0 + 45} {y0 - alt_f} z" fill="#f0f2f4" stroke="{SUAVE}" '
        f'stroke-width="1.5" stroke-dasharray="5 3"/>',
        f'  <line x1="{x0 + 45}" y1="{y0}" x2="{x0 + 45}" y2="{y0 - alt_f}" '
        f'stroke="{CALOR}" stroke-width="1.6" stroke-dasharray="3 3"/>',
        texto(x0 + 38, y0 - 40, "h", "pq", "end", f' fill="{CALOR}"'),
        texto(x0 + 65, y0 + 18, "b", "pq"),
        texto(ox + 100, 282, "una copia girada lo completa", "pq"),
    ])

    # --- Rombo: la mitad del rectángulo que lo encierra.
    ox = 250
    x0, y0 = ox + 25, 130
    an, al = 150, 90
    p += panel(ox, "Rombo", "A = D · d : 2", [
        f'  <rect x="{x0}" y="{y0}" width="{an}" height="{al}" fill="none" '
        f'stroke="{SUAVE}" stroke-width="1.5" stroke-dasharray="5 3"/>',
        f'  <path d="M {x0} {y0 + al // 2} L {x0 + an // 2} {y0} '
        f'L {x0 + an} {y0 + al // 2} L {x0 + an // 2} {y0 + al} z" '
        f'fill="{AGUA_R}" stroke="{BORDE}" stroke-width="1.8"/>',
        f'  <line x1="{x0}" y1="{y0 + al // 2}" x2="{x0 + an}" '
        f'y2="{y0 + al // 2}" stroke="{CALOR}" stroke-width="1.5"/>',
        f'  <line x1="{x0 + an // 2}" y1="{y0}" x2="{x0 + an // 2}" '
        f'y2="{y0 + al}" stroke="{CALOR}" stroke-width="1.5"/>',
        texto(x0 + 38, y0 + al // 2 - 8, "D", "pq", "middle",
              f' fill="{CALOR}"'),
        texto(x0 + an // 2 + 12, y0 + 28, "d", "pq", "start",
              f' fill="{CALOR}"'),
        texto(ox + 100, 282, "ocupa medio rectángulo", "pq"),
    ])

    # --- Trapecio: dos iguales forman un romboide de base B + b.
    ox = 480
    x0, y0 = ox + 20, 220
    p += panel(ox, "Trapecio", "A = (B + b) · h : 2", [
        f'  <path d="M {x0} {y0} L {x0 + 150} {y0} L {x0 + 115} {y0 - 90} '
        f'L {x0 + 40} {y0 - 90} z" fill="{AGUA_R}" stroke="{BORDE}" '
        f'stroke-width="1.8"/>',
        f'  <path d="M {x0 + 150} {y0} L {x0 + 190} {y0 - 90} '
        f'L {x0 + 115} {y0 - 90} z" fill="#f0f2f4" stroke="{SUAVE}" '
        f'stroke-width="1.5" stroke-dasharray="5 3"/>',
        texto(x0 + 75, y0 + 18, "B", "pq"),
        texto(x0 + 78, y0 - 98, "b", "pq"),
        texto(ox + 100, 282, "la copia aporta la otra base", "pq"),
    ])

    p += pie_figura(60, 312, [
        "Ninguna es una fórmula nueva: todas se reconstruyen desde b · h.",
    ])

    escribe("areas-del-rectangulo.svg", documento(
        ancho, alto,
        "De dónde salen las fórmulas del área",
        "Tres paneles que muestran cómo se deduce cada fórmula de área. En el "
        "primero, un triángulo sombreado y, junto a él, una copia suya girada "
        "media vuelta y dibujada con línea discontinua: entre los dos forman "
        "un romboide, así que el triángulo es la mitad de base por altura. La "
        "altura aparece marcada como un segmento perpendicular a la base, no "
        "como el lado inclinado. En el segundo, un rombo sombreado inscrito en "
        "el rectángulo que lo encierra justo, dibujado con línea discontinua; "
        "los lados de ese rectángulo miden lo mismo que las dos diagonales del "
        "rombo, y el rombo ocupa exactamente la mitad. En el tercero, un "
        "trapecio sombreado y una copia girada que lo completa hasta formar un "
        "romboide cuya base es la suma de las dos bases del trapecio.",
        "\n".join(p)), FIGURAS_MAT)


# --- M3. Por qué la superficie va de 100 en 100 -----------------------------

def factores_superficie_volumen() -> None:
    """Tema 10: el error más repetido, explicado contando cuadraditos."""
    ancho, alto = 720, 390
    p = []

    # --- Izquierda: el metro cuadrado partido en decímetros cuadrados.
    ox, oy, lado = 60, 70, 200
    p.append(texto(ox + lado // 2, 40, "1 m² por dentro", "tt"))
    p.append(f'  <rect x="{ox}" y="{oy}" width="{lado}" height="{lado}" '
             f'fill="{AGUA_R}" stroke="{BORDE}" stroke-width="2"/>')
    for k in range(1, 10):
        d = ox + k * lado // 10
        p.append(f'  <line x1="{d}" y1="{oy}" x2="{d}" y2="{oy + lado}" '
                 f'stroke="{AGUA_B}" stroke-width="0.8"/>')
        e = oy + k * lado // 10
        p.append(f'  <line x1="{ox}" y1="{e}" x2="{ox + lado}" y2="{e}" '
                 f'stroke="{AGUA_B}" stroke-width="0.8"/>')
    p.append(f'  <rect x="{ox}" y="{oy}" width="{lado // 10}" '
             f'height="{lado // 10}" fill="{ORO}" stroke="{BORDE}" '
             f'stroke-width="1.4"/>')
    p.append(texto(ox + 30, oy - 8, "1 dm²", "pq", "start"))
    p.append(texto(ox + lado // 2, oy + lado + 24, "10 filas × 10 columnas",
                   "et"))
    p.append(texto(ox + lado // 2, oy + lado + 46, "= 100 dm²", "et"))
    # El cubo se dibuja más abajo que el cuadrado: su cara superior sube 30 px
    # en perspectiva y, si no, se come el título del panel.

    # --- Derecha: el mismo razonamiento con una dimensión más.
    ox = 400
    p.append(texto(ox + 130, 40, "Y con tres dimensiones", "tt"))
    dx, dy = 46, -30
    x0, y0, l3 = ox + 30, 232, 150
    caras = [
        (f"M {x0} {y0} h {l3} v {-l3} h {-l3} z", "#ffffff"),
        (f"M {x0} {y0 - l3} l {dx} {dy} h {l3} l {-dx} {-dy} z", AGUA_R),
        (f"M {x0 + l3} {y0} l {dx} {dy} v {-l3} l {-dx} {-dy} z", "#e3edf4"),
    ]
    for d, relleno in caras:
        p.append(f'  <path d="{d}" fill="{relleno}" stroke="{BORDE}" '
                 f'stroke-width="2"/>')
    for k in range(1, 10):
        d = x0 + k * l3 // 10
        p.append(f'  <line x1="{d}" y1="{y0}" x2="{d}" y2="{y0 - l3}" '
                 f'stroke="{AGUA_B}" stroke-width="0.7"/>')
        e = y0 - k * l3 // 10
        p.append(f'  <line x1="{x0}" y1="{e}" x2="{x0 + l3}" y2="{e}" '
                 f'stroke="{AGUA_B}" stroke-width="0.7"/>')
    p.append(texto(ox + 130, y0 + 44, "10 × 10 × 10", "et"))
    p.append(texto(ox + 130, y0 + 66, "= 1 000 dm³", "et"))

    p += pie_figura(60, 348, [
        "El factor no se memoriza: lo dice el exponente de la unidad.",
        "Al cuadrado, 10² = 100. Al cubo, 10³ = 1 000.",
    ])

    escribe("factores-superficie-volumen.svg", documento(
        ancho, alto,
        "Por qué la superficie cambia de 100 en 100 y el volumen de 1 000",
        "A la izquierda, un cuadrado de un metro de lado dividido en una "
        "cuadrícula de diez filas por diez columnas. Uno de esos cuadraditos "
        "aparece resaltado en otro color y etiquetado como un decímetro "
        "cuadrado. Contando la cuadrícula salen cien, y por eso un metro "
        "cuadrado son cien decímetros cuadrados y no diez. A la derecha, el "
        "mismo razonamiento con un cubo de un metro de arista dibujado en "
        "perspectiva, con la cara frontal dividida en la misma cuadrícula de "
        "diez por diez. Al haber además diez capas de profundidad, el total es "
        "diez por diez por diez, es decir mil decímetros cúbicos.",
        "\n".join(p)), FIGURAS_MAT)


# --- M4. Elementos de la circunferencia -------------------------------------

def elementos_circunferencia() -> None:
    """Temas 11 y 12: la línea y la superficie no son lo mismo."""
    ancho, alto = 720, 372
    p = []
    cx, cy, r = 200, 170, 110

    p.append(texto(cx, 40, "La circunferencia: la línea", "tt"))
    p.append(f'  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
             f'stroke="{BORDE}" stroke-width="2.4"/>')
    p.append(f'  <circle cx="{cx}" cy="{cy}" r="4" fill="{TINTA}"/>')
    p.append(texto(cx - 8, cy + 20, "centro", "pq", "end"))

    # Diámetro horizontal y radio inclinado.
    p.append(f'  <line x1="{cx - r}" y1="{cy}" x2="{cx + r}" y2="{cy}" '
             f'stroke="{AGUA_B}" stroke-width="2.4"/>')
    p.append(texto(cx - 46, cy - 10, "diámetro", "pq", "middle",
                   f' fill="{AGUA_B}"'))
    rx, ry = cx + int(r * 0.63), cy - int(r * 0.78)
    p.append(f'  <line x1="{cx}" y1="{cy}" x2="{rx}" y2="{ry}" '
             f'stroke="{CALOR}" stroke-width="2.4"/>')
    p.append(texto(cx + 20, cy - 62, "radio", "pq", "middle",
                   f' fill="{CALOR}"'))

    # Cuerda que no pasa por el centro: el contraste que da sentido al diámetro.
    p.append(f'  <line x1="{cx - 88}" y1="{cy + 66}" x2="{cx + 66}" '
             f'y2="{cy + 88}" stroke="{ORO}" stroke-width="2.4"/>')
    p.append(texto(cx - 6, cy + 100, "cuerda", "pq", "middle",
                   f' fill="{ORO}"'))
    p.append(texto(cx, cy + 132, "el diámetro es la cuerda más larga", "pq"))

    # --- Derecha: el círculo, y el sector como fracción de él.
    cx2, cy2, r2 = 530, 170, 100
    p.append(texto(cx2, 40, "El círculo: la superficie", "tt"))
    p.append(f'  <circle cx="{cx2}" cy="{cy2}" r="{r2}" fill="{AGUA_R}" '
             f'stroke="{BORDE}" stroke-width="2.4"/>')
    p.append(f'  <path d="M {cx2} {cy2} L {cx2 + r2} {cy2} '
             f'A {r2} {r2} 0 0 0 {cx2} {cy2 - r2} z" fill="{ORO}" '
             f'stroke="{BORDE}" stroke-width="1.8"/>')
    # Fuera del círculo: en gris sobre el ocre no había contraste suficiente.
    p.append(texto(cx2 + 108, cy2 - 58, "sector", "pq", "start"))
    p.append(texto(cx2, cy2 + 132, "un sector de 90° es 90/360 del total",
                   "pq"))

    p += pie_figura(60, 330, [
        "La circunferencia se recorre con el dedo y se mide en cm.",
        "El círculo se pinta, y se mide en cm².",
    ])

    escribe("elementos-circunferencia.svg", documento(
        ancho, alto,
        "Circunferencia y círculo: la línea y la superficie",
        "A la izquierda, una circunferencia dibujada solo como línea, sin "
        "relleno, con su centro marcado por un punto. Desde el centro sale un "
        "radio inclinado hacia arriba a la derecha. Un diámetro la atraviesa "
        "horizontalmente de lado a lado pasando por el centro. Más abajo, una "
        "cuerda une dos puntos de la circunferencia sin pasar por el centro, y "
        "se ve claramente que es más corta que el diámetro. A la derecha, un "
        "círculo relleno, es decir, la superficie que la circunferencia "
        "encierra. Una porción de un cuarto de ese círculo, la comprendida "
        "entre dos radios perpendiculares, aparece coloreada de forma distinta "
        "para señalar el sector circular, que es la fracción noventa entre "
        "trescientos sesenta del círculo entero.",
        "\n".join(p)), FIGURAS_MAT)


# --- M5. Proporcional o solo recta ------------------------------------------

def proporcional_o_no() -> None:
    """Tema 13: la diferencia entre y = 2x e y = 2x + 3 en una imagen."""
    ancho, alto = 720, 340
    p = [flecha_def("ejeprop", TINTA)]

    def ejes(ox, oy, largo_x, largo_y):
        return [flecha(ox, oy + 8, ox, oy - largo_y - 14, TINTA, "ejeprop", 1.6),
                flecha(ox - 8, oy, ox + largo_x + 14, oy, TINTA, "ejeprop", 1.6),
                texto(ox - 8, oy - largo_y - 22, "y", "et", "end"),
                texto(ox + largo_x + 12, oy - 12, "x", "et", "end")]

    u = 34
    # --- Izquierda: pasa por el origen.
    ox, oy = 90, 250
    p.append(texto(ox + 150, 34, "y = 2x", "tt"))
    p += ejes(ox, oy, 200, 180)
    p.append(f'  <line x1="{ox}" y1="{oy}" x2="{ox + 90}" '
             f'y2="{oy - 180}" stroke="{AGUA_B}" stroke-width="3"/>')
    p.append(f'  <circle cx="{ox}" cy="{oy}" r="6" fill="{AGUA_B}"/>')
    p.append(texto(ox + 14, oy + 22, "pasa por el origen", "pq", "start",
                   f' fill="{AGUA_B}"'))
    p.append(texto(ox + 100, 300, "SÍ es proporcional", "et"))
    p.append(texto(ox + 100, 320, "el doble de x da el doble de y", "pq"))

    # --- Derecha: la misma pendiente, levantada.
    ox = 430
    p.append(texto(ox + 150, 34, "y = 2x + 3", "tt"))
    p += ejes(ox, oy, 200, 180)
    # Se corta a la altura de la punta del eje: más arriba se saldría del área
    # dibujada y se comería el título.
    p.append(f'  <line x1="{ox}" y1="{oy - 3 * u}" x2="{ox + 46}" '
             f'y2="{oy - 3 * u - 92}" stroke="{CALOR}" stroke-width="3"/>')
    p.append(f'  <circle cx="{ox}" cy="{oy - 3 * u}" r="6" fill="{CALOR}"/>')
    p.append(f'  <line x1="{ox}" y1="{oy}" x2="{ox}" y2="{oy - 3 * u}" '
             f'stroke="{SUAVE}" stroke-width="2" stroke-dasharray="4 3"/>')
    p.append(texto(ox + 14, oy - 3 * u + 4, "en x = 0 ya vale 3", "pq",
                   "start", f' fill="{CALOR}"'))
    p.append(texto(ox + 100, 300, "NO es proporcional", "et"))
    p.append(texto(ox + 100, 320, "de x = 1 a x = 2, y pasa de 5 a 7", "pq"))

    escribe("proporcional-o-no.svg", documento(
        ancho, alto,
        "Las dos son rectas, pero solo una es proporcionalidad directa",
        "Dos gráficas con los mismos ejes. La de la izquierda representa y "
        "igual a dos x: una recta que arranca exactamente en el origen, "
        "marcado con un punto grueso. Al duplicar el valor de x, el de y "
        "también se duplica, así que es una proporcionalidad directa. La de la "
        "derecha representa y igual a dos x más tres: tiene la misma "
        "inclinación, pero arranca tres unidades por encima del origen, y una "
        "línea de puntos señala ese hueco. Cuando x vale cero, y ya vale tres. "
        "Al pasar x de uno a dos, y pasa de cinco a siete, que no es el doble. "
        "Por eso no es proporcionalidad directa aunque también sea una recta.",
        "\n".join(p)), FIGURAS_MAT)


# --- M6. La media no basta --------------------------------------------------

def media_y_dispersion() -> None:
    """Tema 14: dos conjuntos con la misma media y situaciones opuestas."""
    ancho, alto = 720, 360
    p = []
    ox, largo = 120, 480
    u = largo // 10

    def escala(oy, etiqueta, datos, color):
        q = [texto(ox - 24, oy + 5, etiqueta, "tt", "end"),
             f'  <line x1="{ox}" y1="{oy}" x2="{ox + largo}" y2="{oy}" '
             f'stroke="{TINTA}" stroke-width="1.6"/>']
        for v in range(0, 11):
            x = ox + v * u
            q.append(f'  <line x1="{x}" y1="{oy}" x2="{x}" y2="{oy + 6}" '
                     f'stroke="{SUAVE}" stroke-width="1.2"/>')
            q.append(texto(x, oy + 22, str(v), "num"))
        vistos: dict[int, int] = {}
        for v in datos:
            n = vistos.get(v, 0)
            vistos[v] = n + 1
            q.append(f'  <circle cx="{ox + v * u}" cy="{oy - 12 - n * 16}" '
                     f'r="6" fill="{color}"/>')
        return q

    p.append(texto(360, 32, "Los dos grupos tienen media 5", "tt"))
    # Una sola marca de media, atravesando las dos escalas: es lo que hace
    # visible que el centro coincide y el reparto no.
    p.append(f'  <line x1="{ox + 5 * u}" y1="64" x2="{ox + 5 * u}" '
             f'y2="302" stroke="{CALOR}" stroke-width="2" '
             f'stroke-dasharray="5 3"/>')
    p.append(texto(ox + 5 * u, 56, "media = 5", "pq", "middle",
                   f' fill="{CALOR}"'))
    p += escala(170, "A", [5, 5, 5, 5, 5], AGUA_B)
    p.append(texto(ox + largo + 16, 175, "rango 0", "pq", "start"))
    p += escala(290, "B", [1, 3, 5, 7, 9], ORO)
    p.append(texto(ox + largo + 16, 295, "rango 8", "pq", "start"))

    escribe("media-y-dispersion.svg", documento(
        ancho, alto,
        "Por qué la media sola no describe un conjunto de datos",
        "Dos escalas numeradas del cero al diez, una encima de la otra. En la "
        "de arriba, llamada grupo A, los cinco datos son todos un cinco y se "
        "apilan en una única columna justo sobre ese valor; su rango es cero. "
        "En la de abajo, llamada grupo B, los cinco datos son uno, tres, "
        "cinco, siete y nueve, repartidos por toda la escala; su rango es "
        "ocho. Una línea vertical de puntos marca la media en las dos "
        "escalas, y en las dos cae exactamente sobre el cinco. Es decir: los "
        "dos grupos tienen la misma media y describen situaciones "
        "completamente distintas, y solo la dispersión lo revela.",
        "\n".join(p)), FIGURAS_MAT)


# --- M7. El patrón de las cerillas ------------------------------------------

def patron_cerillas() -> None:
    """Tema 8: de contar casos a escribir la regla."""
    ancho, alto = 720, 290
    p = []
    lado = 62

    def cuadrados(ox, oy, n):
        q = []
        for k in range(n):
            x = ox + k * lado
            q.append(f'  <line x1="{x}" y1="{oy}" x2="{x + lado}" y2="{oy}" '
                     f'stroke="{ORO}" stroke-width="4" stroke-linecap="round"/>')
            q.append(f'  <line x1="{x}" y1="{oy + lado}" x2="{x + lado}" '
                     f'y2="{oy + lado}" stroke="{ORO}" stroke-width="4" '
                     f'stroke-linecap="round"/>')
            q.append(f'  <line x1="{x}" y1="{oy}" x2="{x}" y2="{oy + lado}" '
                     f'stroke="{ORO}" stroke-width="4" stroke-linecap="round"/>')
        x = ox + n * lado
        q.append(f'  <line x1="{x}" y1="{oy}" x2="{x}" y2="{oy + lado}" '
                 f'stroke="{ORO}" stroke-width="4" stroke-linecap="round"/>')
        return q

    p.append(texto(360, 34, "Cuadrados pegados en fila", "tt"))
    for n, ox in [(1, 70), (2, 250), (3, 490)]:
        p += cuadrados(ox, 70, n)
        p.append(texto(ox + n * lado // 2, 158, f"{n} cuadrado"
                       + ("s" if n > 1 else ""), "et"))
        p.append(texto(ox + n * lado // 2, 180, f"{3 * n + 1} cerillas", "pq"))

    p.append(texto(360, 224, "cada cuadrado nuevo añade 3, y el primero "
                   "necesitó 4", "et"))
    p.append(texto(360, 254, "n cuadrados → 3n + 1 cerillas", "tt"))

    p += pie_figura(60, 280, [
        "Con la regla, 100 cuadrados salen a 301 cerillas sin dibujar "
        "ninguna.",
    ])

    escribe("patron-cerillas.svg", documento(
        ancho, alto,
        "De contar cerillas a escribir la regla del patrón",
        "Tres construcciones hechas con cerillas, cada una con un cuadrado "
        "más que la anterior. La primera es un cuadrado suelto y necesita "
        "cuatro cerillas. La segunda son dos cuadrados pegados que comparten "
        "un lado, y necesita siete. La tercera son tres cuadrados en fila y "
        "necesita diez. Al pegarse, cada cuadrado nuevo aprovecha el lado "
        "vertical del anterior y solo añade tres cerillas: la de arriba, la de "
        "abajo y la de la derecha. Por eso el total para n cuadrados es tres "
        "por n más uno, donde el uno corresponde al lado vertical del "
        "principio.",
        "\n".join(p)), FIGURAS_MAT)


# --- M8. La familia de los cuadriláteros ------------------------------------

def familia_cuadrilateros() -> None:
    """Tema 11: un cuadrado es rectángulo y rombo a la vez."""
    ancho, alto = 720, 340
    p = [flecha_def("ejefam", SUAVE)]

    def caja(x, y, an, al, titulo, sub=""):
        q = [f'  <rect x="{x}" y="{y}" width="{an}" height="{al}" rx="6" '
             f'class="caja"/>',
             texto(x + an // 2, y + (24 if sub else 26), titulo, "et")]
        if sub:
            q.append(texto(x + an // 2, y + 42, sub, "pq"))
        return q

    p.append(texto(360, 32, "Cuadriláteros", "tt"))
    p += caja(280, 48, 160, 40, "Cuatro lados")

    for x, tit, sub in [(60, "Trapezoides", "ningún lado paralelo"),
                        (270, "Trapecios", "un par paralelo"),
                        (480, "Paralelogramos", "dos pares paralelos")]:
        p += caja(x, 130, 180, 56, tit, sub)
        p.append(flecha(360, 92, x + 90, 126, SUAVE, "ejefam", 1.4))

    p += caja(400, 224, 130, 44, "Rectángulo", "4 ángulos rectos")
    p += caja(560, 224, 130, 44, "Rombo", "4 lados iguales")
    p.append(flecha(560, 190, 465, 220, SUAVE, "ejefam", 1.4))
    p.append(flecha(580, 190, 625, 220, SUAVE, "ejefam", 1.4))

    p += caja(465, 288, 160, 40, "Cuadrado")
    p.append(flecha(465, 276, 520, 284, SUAVE, "ejefam", 1.4))
    p.append(flecha(625, 276, 570, 284, SUAVE, "ejefam", 1.4))

    p += pie_figura(50, 250, [
        "El cuadrado cuelga",
        "de los dos: es",
        "rectángulo Y rombo",
        "a la vez, no una",
        "figura aparte.",
    ], 17)

    escribe("familia-cuadrilateros.svg", documento(
        ancho, alto,
        "La clasificación de los cuadriláteros, con el cuadrado como caso doble",
        "Un esquema en forma de árbol. Arriba, la casilla de los "
        "cuadriláteros, es decir, los polígonos de cuatro lados. De ella "
        "salen tres ramas según cuántos pares de lados paralelos tengan: los "
        "trapezoides, que no tienen ninguno; los trapecios, que tienen un par; "
        "y los paralelogramos, que tienen dos pares. De la casilla de los "
        "paralelogramos bajan a su vez dos ramas: el rectángulo, definido por "
        "tener los cuatro ángulos rectos, y el rombo, definido por tener los "
        "cuatro lados iguales. Y de esas dos casillas, de las dos a la vez, "
        "baja una sola: la del cuadrado. El cuadrado no es una figura "
        "independiente, sino la que cumple las dos condiciones al mismo "
        "tiempo.",
        "\n".join(p)), FIGURAS_MAT)


# --- Física y Química · 3º ESO -----------------------------------------------

def ley_boyle() -> None:
    """A T constante, menos volumen es más presión: mismas partículas, más choques."""
    ancho, alto = 720, 400
    p = [flecha_def("boyle", CALOR)]
    p.append(texto(360, 26, "Ley de Boyle-Mariotte: menos volumen, más presión", "tt"))

    rnd = random.Random(11)
    y_top, y_bottom = 110, 290
    w = 130

    def cilindro(cx, y_piston, etiqueta_vol, valor_atm, n_particulas):
        q = []
        x0 = cx - w / 2
        q.append(f'  <rect x="{x0}" y="{y_top}" width="{w}" height="{y_bottom-y_top}" '
                 f'fill="none" stroke="{BORDE}" stroke-width="2"/>')
        q.append(f'  <rect x="{x0+3}" y="{y_piston}" width="{w-6}" '
                 f'height="{y_bottom-y_piston-3}" fill="{GAS}" fill-opacity="0.35"/>')
        for _ in range(n_particulas):
            px = x0 + 14 + rnd.random() * (w - 28)
            py = y_piston + 10 + rnd.random() * (y_bottom - y_piston - 20)
            q.append(f'  <circle cx="{px:.1f}" cy="{py:.1f}" r="6" fill="{SOLIDO}"/>')
        q.append(f'  <rect x="{x0-4}" y="{y_piston-8}" width="{w+8}" height="8" '
                 f'fill="{BORDE}"/>')
        # Manómetro esquemático: una barra que sube con la presión.
        alto_barra, ancho_barra = 40, 14
        frac = min(valor_atm / 5, 1)
        hb = alto_barra * frac
        my_base = y_top - 15
        q.append(f'  <rect x="{cx-ancho_barra/2}" y="{my_base-alto_barra}" '
                 f'width="{ancho_barra}" height="{alto_barra}" fill="none" '
                 f'stroke="{BORDE}" stroke-width="1.4"/>')
        q.append(f'  <rect x="{cx-ancho_barra/2+2}" y="{my_base-hb}" '
                 f'width="{ancho_barra-4}" height="{hb}" fill="{CALOR}"/>')
        q.append(texto(cx, my_base + 16, f"{valor_atm} atm", "pq"))
        q.append(texto(cx, y_bottom + 22, etiqueta_vol, "et"))
        return q

    p += cilindro(190, 170, "V = 2 L", 1, 10)
    p += cilindro(530, 260, "V = 0,5 L", 4, 10)

    p.append(flecha(280, 200, 420, 200, CALOR, "boyle", 2.2))
    p.append(texto(350, 190, "se comprime", "et"))
    p.append(texto(350, 214, "(misma T)", "pq"))

    p += pie_figura(60, 372, [
        "Diez partículas en los dos recipientes. Al bajar el volumen quedan más",
        "juntas: chocan más veces por segundo contra las paredes, y eso es la presión.",
    ])

    escribe("ley-boyle.svg", documento(
        ancho, alto,
        "La ley de Boyle-Mariotte: el mismo gas, menos volumen, más presión",
        "Dos recipientes cerrados con émbolo, a la misma temperatura y con las "
        "mismas diez partículas de gas dentro. En el de la izquierda el émbolo "
        "está poco hundido, el gas ocupa 2 litros y las partículas están "
        "separadas; un manómetro esquemático marca 1 atmósfera. En el de la "
        "derecha el émbolo está mucho más hundido, el gas ocupa solo 0,5 "
        "litros y las mismas diez partículas están muy juntas; el manómetro "
        "marca 4 atmósferas, cuatro veces más. Al reducir el volumen a la "
        "cuarta parte, la presión se multiplica por cuatro: el producto "
        "presión por volumen se mantiene constante.",
        "\n".join(p)), FIGURAS_FQ3)


def concentracion_disolucion() -> None:
    """Mismo disolvente, distinto soluto: la concentración es esa proporción."""
    ancho, alto = 720, 340
    p = [flecha_def("conc", AGUA_B)]
    p.append(texto(360, 26, "La concentración: mismo disolvente, distinto soluto", "tt"))

    rnd = random.Random(7)

    def vaso(cx, n_puntos, etiqueta_masa, etiqueta_c):
        q = []
        x0, x1 = cx - 70, cx + 70
        y_top, y_bottom = 90, 260
        # Vaso en trapecio: más estrecho abajo.
        q.append(f'  <path d="M {x0} {y_top} L {x1} {y_top} L {x1-10} {y_bottom} '
                 f'L {x0+10} {y_bottom} Z" fill="{AGUA_R}" fill-opacity="0.55" '
                 f'stroke="{BORDE}" stroke-width="1.8"/>')
        for _ in range(n_puntos):
            frac_y = rnd.random()
            px = (x0 + 14) + rnd.random() * ((x1 - 14) - (x0 + 14))
            py = y_top + 12 + frac_y * (y_bottom - y_top - 24)
            # Estrechar el punto conforme baja, como el propio vaso.
            q.append(f'  <circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="{ORO}"/>')
        q.append(texto(cx, y_bottom + 26, etiqueta_masa, "pq"))
        q.append(texto(cx, y_bottom + 44, etiqueta_c, "et"))
        return q

    p += vaso(190, 5, "5 g de soluto en 500 mL", "c = 10 g/L")
    p += vaso(530, 20, "20 g de soluto en 500 mL", "c = 40 g/L")

    p.append(texto(190, 78, "Disolución diluida", "et"))
    p.append(texto(530, 78, "Disolución concentrada", "et"))

    p += pie_figura(60, 306, [
        "El mismo medio litro de disolvente en los dos vasos: lo que cambia es",
        "cuánto soluto lleva disuelto cada uno.",
    ])
    p += pie_figura(60, 326, [
        "c = masa de soluto (g) / volumen de disolución (L)",
    ])

    escribe("concentracion-disolucion.svg", documento(
        ancho, alto,
        "La concentración de una disolución: mismo disolvente, distinto soluto",
        "Dos vasos con el mismo volumen de disolución, medio litro, "
        "representado con la misma cantidad de agua. A la izquierda hay "
        "pocos puntos dorados, que representan 5 gramos de soluto disuelto: "
        "es una disolución diluida, con una concentración de 10 gramos por "
        "litro. A la derecha hay muchos más puntos, 20 gramos de soluto en "
        "el mismo medio litro: es una disolución concentrada, con 40 gramos "
        "por litro, el cuádruple. Debajo se recuerda la fórmula: la "
        "concentración es la masa de soluto dividida entre el volumen total "
        "de la disolución.",
        "\n".join(p)), FIGURAS_FQ3)


def atomo_isotopos() -> None:
    """Mismo Z (protones), distinto A (neutrones): eso son los isótopos."""
    ancho, alto = 720, 360
    p = [flecha_def("iso", TINTA)]
    p.append(texto(360, 26, "Isótopos: mismos protones, distintos neutrones", "tt"))

    rnd = random.Random(3)

    def atomo(cx, cy, n_protones, n_neutrones, n_electrones_capas, etiqueta):
        q = []
        # Núcleo: protones y neutrones mezclados en un racimo.
        nucleo = []
        for i in range(n_protones):
            nucleo.append(("p", CALOR))
        for i in range(n_neutrones):
            nucleo.append(("n", SUAVE))
        rnd.shuffle(nucleo)
        radio_nuc = 5.5
        for i, (tipo, color) in enumerate(nucleo):
            a = i * (2 * math.pi / len(nucleo))
            d = 13 + (i % 3) * 4
            px = cx + d * math.cos(a)
            py = cy + d * math.sin(a)
            q.append(f'  <circle cx="{px:.1f}" cy="{py:.1f}" r="{radio_nuc}" '
                     f'fill="{color}"/>')
        # Capas electrónicas y sus electrones.
        radios = [50, 78]
        for r in radios:
            q.append(f'  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
                     f'stroke="{SUAVE}" stroke-width="1.2" stroke-dasharray="3 4"/>')
        for capa_i, n_e in enumerate(n_electrones_capas):
            r = radios[capa_i]
            for i in range(n_e):
                a = i * (2 * math.pi / n_e) + capa_i * 0.4
                ex = cx + r * math.cos(a)
                ey = cy + r * math.sin(a)
                q.append(f'  <circle cx="{ex:.1f}" cy="{ey:.1f}" r="4.5" '
                         f'fill="{AGUA_B}"/>')
        q.append(texto(cx, cy + 78 + 34, etiqueta, "tt"))
        return q

    p += atomo(190, 172, 6, 6, [2, 4], "Carbono-12")
    p.append(texto(190, 172 + 78 + 54, "6 protones, 6 neutrones", "pq"))
    p.append(texto(190, 172 + 78 + 70, "Z = 6   A = 12", "pq"))

    p += atomo(530, 172, 6, 8, [2, 4], "Carbono-14")
    p.append(texto(530, 172 + 78 + 54, "6 protones, 8 neutrones", "pq"))
    p.append(texto(530, 172 + 78 + 70, "Z = 6   A = 14", "pq"))

    # Leyenda de colores del núcleo.
    p.append(f'  <circle cx="330" cy="56" r="6" fill="{CALOR}"/>')
    p.append(texto(342, 60, "protón", "pq", "start"))
    p.append(f'  <circle cx="400" cy="56" r="6" fill="{SUAVE}"/>')
    p.append(texto(412, 60, "neutrón", "pq", "start"))

    escribe("atomo-isotopos.svg", documento(
        ancho, alto,
        "Dos isótopos del carbono: el mismo número atómico, distinto número másico",
        "Dos átomos de carbono, cada uno con su núcleo central y dos capas de "
        "electrones alrededor, dos y cuatro respectivamente. A la izquierda, "
        "el carbono-12: en el núcleo hay 6 protones, en naranja, y 6 "
        "neutrones, en gris, así que Z vale 6 y A vale 12. A la derecha, el "
        "carbono-14: el mismo número de protones, 6, pero 8 neutrones en vez "
        "de 6, así que Z sigue siendo 6 pero A sube a 14. Tienen el mismo "
        "número atómico porque son el mismo elemento, y distinto número "
        "másico porque llevan distinto número de neutrones: esa es "
        "exactamente la definición de isótopo.",
        "\n".join(p)), FIGURAS_FQ3)


def enlace_ionico_covalente() -> None:
    """Transferir electrones (iónico) frente a compartirlos (covalente)."""
    ancho, alto = 720, 340
    p = [flecha_def("enl", CALOR)]
    p.append(texto(360, 26, "Dos formas de llegar al octeto: transferir o compartir", "tt"))

    # --- Izquierda: enlace iónico Na -> Cl.
    p.append(texto(190, 54, "Enlace iónico: Na y Cl", "et"))
    nax, nay = 110, 170
    clx, cly = 270, 170
    p.append(f'  <circle cx="{nax}" cy="{nay}" r="30" fill="{CALOR}" '
             f'fill-opacity="0.20" stroke="{CALOR}" stroke-width="2"/>')
    p.append(texto(nax, nay + 5, "Na", "et"))
    p.append(texto(nax, nay - 42, "2, 8, 1", "pq"))
    p.append(f'  <circle cx="{clx}" cy="{cly}" r="30" fill="{AGUA_B}" '
             f'fill-opacity="0.20" stroke="{AGUA_B}" stroke-width="2"/>')
    p.append(texto(clx, cly + 5, "Cl", "et"))
    p.append(texto(clx, cly - 42, "2, 8, 7", "pq"))
    # El electrón que salta de uno a otro.
    p.append(f'  <path d="M {nax+26} {nay-14} Q {(nax+clx)/2} {nay-60} '
             f'{clx-26} {cly-14}" fill="none" stroke="{ORO}" stroke-width="2" '
             f'marker-end="url(#enl)"/>')
    p.append(f'  <circle cx="{(nax+clx)/2:.0f}" cy="{nay-46}" r="4" fill="{ORO}"/>')
    p.append(texto((nax + clx) / 2, nay - 66, "1 electrón", "pq"))
    # Después: iones que se atraen.
    p.append(texto(70, 250, "Na", "et"))
    p.append(texto(80, 240, "+", "pq", "start"))
    p.append(texto(310, 250, "Cl", "et"))
    p.append(texto(300, 240, "−", "pq", "start"))
    p.append(flecha(110, 250, 150, 250, TINTA, "enl", 1.6))
    p.append(flecha(270, 250, 230, 250, TINTA, "enl", 1.6))
    p.append(texto(190, 264, "se atraen: Na⁺Cl⁻", "pq"))

    p.append(f'  <line x1="380" y1="60" x2="380" y2="300" stroke="{SUAVE}" '
             f'stroke-width="1" stroke-dasharray="3 4"/>')

    # --- Derecha: enlace covalente H-H.
    p.append(texto(550, 54, "Enlace covalente: H y H", "et"))
    h1x, h2x, hy = 480, 620, 170
    p.append(f'  <circle cx="{h1x}" cy="{hy}" r="26" fill="{SOLIDO}" '
             f'fill-opacity="0.20" stroke="{SOLIDO}" stroke-width="2"/>')
    p.append(texto(h1x, hy + 5, "H", "et"))
    p.append(f'  <circle cx="{h2x}" cy="{hy}" r="26" fill="{SOLIDO}" '
             f'fill-opacity="0.20" stroke="{SOLIDO}" stroke-width="2"/>')
    p.append(texto(h2x, hy + 5, "H", "et"))
    # El par compartido, a medio camino entre los dos núcleos.
    midx = (h1x + h2x) / 2
    p.append(f'  <circle cx="{midx-6:.0f}" cy="{hy}" r="4.5" fill="{ORO}"/>')
    p.append(f'  <circle cx="{midx+6:.0f}" cy="{hy}" r="4.5" fill="{ORO}"/>')
    p.append(texto(midx, hy - 40, "par compartido", "pq"))
    p.append(texto(midx, hy + 62, "los dos átomos cuentan", "pq"))
    p.append(texto(midx, hy + 78, "el par como propio", "pq"))

    escribe("enlace-ionico-covalente.svg", documento(
        ancho, alto,
        "El enlace iónico y el enlace covalente, comparados",
        "Dos paneles. A la izquierda, el enlace iónico entre sodio y cloro: "
        "el sodio, con un electrón de sobra en su última capa, se lo cede "
        "por completo al cloro, que tiene un hueco; el electrón viaja de un "
        "átomo a otro por una flecha curva. El resultado son un ion sodio "
        "positivo y un ion cloro negativo que se atraen eléctricamente. A "
        "la derecha, el enlace covalente entre dos átomos de hidrógeno: "
        "ninguno cede el electrón, sino que ambos comparten un par de "
        "electrones a medio camino entre los dos núcleos, y los dos cuentan "
        "ese par como propio. En el iónico hay transferencia completa; en "
        "el covalente, reparto.",
        "\n".join(p)), FIGURAS_FQ3)


def ecuacion_quimica_ajustada() -> None:
    """El mismo recuento de átomos a los dos lados: la masa no se crea ni se destruye."""
    ancho, alto = 720, 320
    p = [flecha_def("eca", CALOR)]
    p.append(texto(360, 26,
                    "Una ecuación ajustada: los mismos átomos, reagrupados", "tt"))

    C, H, O = SOLIDO, GAS, AGUA_B

    def atomo_pt(cx, cy, color, letra, r=13):
        return [f'  <circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}" '
                f'stroke="{BORDE}" stroke-width="1"/>',
                texto(cx, cy + 4, letra, "pq")]

    def molecula_ch4(cx, cy):
        q = []
        q += atomo_pt(cx, cy, C, "C")
        offsets = [(-26, -22), (26, -22), (-26, 22), (26, 22)]
        for dx, dy in offsets:
            q += atomo_pt(cx + dx, cy + dy, H, "H", 9)
        q.append(texto(cx, cy + 48, "CH₄", "pq"))
        return q

    def molecula_o2(cx, cy):
        q = []
        q += atomo_pt(cx - 12, cy, O, "O", 11)
        q += atomo_pt(cx + 12, cy, O, "O", 11)
        q.append(texto(cx, cy + 30, "O₂", "pq"))
        return q

    def molecula_co2(cx, cy):
        q = []
        q += atomo_pt(cx, cy, C, "C")
        q += atomo_pt(cx - 26, cy, O, "O", 11)
        q += atomo_pt(cx + 26, cy, O, "O", 11)
        q.append(texto(cx, cy + 30, "CO₂", "pq"))
        return q

    def molecula_h2o(cx, cy):
        q = []
        q += atomo_pt(cx, cy, O, "O", 11)
        q += atomo_pt(cx - 16, cy + 18, H, "H", 9)
        q += atomo_pt(cx + 16, cy + 18, H, "H", 9)
        q.append(texto(cx, cy + 42, "H₂O", "pq"))
        return q

    # --- Reactivos: CH4 + 2 O2.
    p.append(texto(150, 78, "Reactivos", "et"))
    p += molecula_ch4(110, 150)
    p.append(texto(190, 150, "+", "tt"))
    p += molecula_o2(240, 150)
    p += molecula_o2(240, 210)

    p.append(flecha(320, 160, 400, 160, CALOR, "eca", 2.6))

    # --- Productos: CO2 + 2 H2O.
    p.append(texto(570, 78, "Productos", "et"))
    p += molecula_co2(480, 150)
    p.append(texto(560, 150, "+", "tt"))
    p += molecula_h2o(620, 130)
    p += molecula_h2o(620, 210)

    p.append(texto(360, 290, "CH₄ + 2 O₂ ⟶ CO₂ + 2 H₂O", "et"))

    p += pie_figura(60, 254, [
        "Recuento de átomos, igual a los dos lados: 1 C, 4 H, 4 O.",
        "Ningún átomo se crea ni se destruye: solo cambian de pareja.",
    ])

    escribe("ecuacion-quimica-ajustada.svg", documento(
        ancho, alto,
        "La combustión del metano, ajustada y contada átomo a átomo",
        "A la izquierda, los reactivos: una molécula de metano, con un "
        "átomo de carbono central rodeado de cuatro de hidrógeno, y dos "
        "moléculas de oxígeno, cada una con dos átomos. A la derecha, tras "
        "una flecha de reacción, los productos: una molécula de dióxido de "
        "carbono, con un carbono entre dos oxígenos, y dos moléculas de "
        "agua, cada una con un oxígeno y dos hidrógenos. Contando los "
        "átomos de cada color a los dos lados de la flecha salen los mismos "
        "números: un carbono, cuatro hidrógenos y cuatro oxígenos. Los "
        "átomos que entran son los mismos que salen, solo que agrupados de "
        "otra manera: es la ley de conservación de la masa hecha dibujo.",
        "\n".join(p)), FIGURAS_FQ3)


def factores_velocidad_reaccion() -> None:
    """Concentración de reactivo frente al tiempo: dos velocidades distintas."""
    ancho, alto = 720, 360
    p = [flecha_def("fvr", TINTA)]
    p.append(texto(360, 28,
                    "Dos reacciones iguales, dos velocidades distintas", "tt"))

    ox, oy = 90, 290
    ancho_ej, alto_ej = 560, 220
    p.append(flecha(ox, oy + 8, ox, oy - alto_ej - 14, TINTA, "fvr", 1.6))
    p.append(flecha(ox - 8, oy, ox + ancho_ej + 14, oy, TINTA, "fvr", 1.6))
    p.append(texto(ox - 10, oy - alto_ej - 20, "concentración", "et", "end"))
    p.append(texto(ox - 10, oy - alto_ej - 4, "de reactivo", "et", "end"))
    p.append(texto(ox + ancho_ej + 10, oy - 10, "t (s)", "et", "end"))

    # Curva rápida: cae a cero pronto (con catalizador o más temperatura).
    p.append(f'  <path d="M {ox} {oy-alto_ej} '
             f'C {ox+40} {oy-alto_ej*0.35}, {ox+90} {oy-8}, {ox+160} {oy}" '
             f'fill="none" stroke="{CALOR}" stroke-width="3"/>')
    p.append(texto(ox + 175, oy - 30, "con catalizador", "pq", "start"))
    p.append(texto(ox + 175, oy - 14, "(o más temperatura)", "pq", "start"))

    # Curva lenta: tarda mucho más en llegar a cero.
    p.append(f'  <path d="M {ox} {oy-alto_ej} '
             f'C {ox+220} {oy-alto_ej*0.55}, {ox+420} {oy-alto_ej*0.12}, '
             f'{ox+ancho_ej} {oy}" fill="none" stroke="{AGUA_B}" stroke-width="3"/>')
    p.append(texto(ox + 420, oy - 60, "sin catalizador", "pq", "start"))

    p.append(f'  <line x1="{ox+160}" y1="{oy}" x2="{ox+160}" y2="{oy+10}" '
             f'stroke="{CALOR}" stroke-width="1.6"/>')
    p.append(texto(ox + 160, oy + 26, "acaba antes", "pq"))
    p.append(f'  <line x1="{ox+ancho_ej}" y1="{oy}" x2="{ox+ancho_ej}" '
             f'y2="{oy+10}" stroke="{AGUA_B}" stroke-width="1.6"/>')
    p.append(texto(ox + ancho_ej, oy + 26, "acaba mucho después", "pq"))

    p += pie_figura(60, 336, [
        "Los mismos reactivos y el mismo punto de partida: la curva que baja",
        "más deprisa corresponde a la reacción más rápida, no a otra distinta.",
    ])

    escribe("factores-velocidad-reaccion.svg", documento(
        ancho, alto,
        "Cómo cambia con el tiempo la concentración de reactivo en dos "
        "reacciones de distinta velocidad",
        "Una gráfica de concentración de reactivo frente al tiempo, con dos "
        "curvas que parten del mismo punto. La curva roja baja muy deprisa "
        "y llega a concentración cero enseguida: representa la reacción con "
        "catalizador, o a mayor temperatura. La curva azul baja mucho más "
        "despacio y tarda bastante más en llegar a cero: representa la "
        "misma reacción sin catalizador, o a menor temperatura. Las dos "
        "reacciones consumen el mismo reactivo hasta agotarlo, pero una lo "
        "hace mucho antes que la otra: eso es lo que significa que una "
        "reacción sea más rápida que otra.",
        "\n".join(p)), FIGURAS_FQ3)


def graficas_mrua() -> None:
    """MRUA: espacio-tiempo curvo, velocidad-tiempo con pendiente = aceleración."""
    ancho, alto = 720, 340
    p = [flecha_def("mrua", TINTA)]

    def ejes(ox, oy, ancho_ej, alto_ej, etiqueta_y, valores_y):
        q = [flecha(ox, oy + 8, ox, oy - alto_ej - 14, TINTA, "mrua", 1.6),
             flecha(ox - 8, oy, ox + ancho_ej + 14, oy, TINTA, "mrua", 1.6)]
        q.append(texto(ox - 6, oy - alto_ej - 22, etiqueta_y, "et"))
        q.append(texto(ox + ancho_ej + 12, oy - 10, "t (s)", "et", "end"))
        for v, alt in valores_y:
            q.append(f'  <line x1="{ox-5}" y1="{oy-alt}" x2="{ox}" '
                     f'y2="{oy-alt}" stroke="{TINTA}" stroke-width="1.3"/>')
            q.append(texto(ox - 11, oy - alt + 5, v, "num", "end"))
        return q

    # --- Izquierda: espacio-tiempo. Curva cada vez más inclinada.
    ox, oy = 90, 250
    p.append(texto(190, 34, "Espacio – tiempo", "tt"))
    p += ejes(ox, oy, 200, 170, "e (m)", [("0", 0), ("10", 68), ("20", 136)])
    p.append(f'  <path d="M {ox} {oy} Q {ox+120} {oy-30}, {ox+180} {oy-160}" '
             f'fill="none" stroke="{CALOR}" stroke-width="3"/>')
    p.append(texto(190, 288, "La curva se empina cada vez más", "et"))
    p.append(texto(190, 306, "porque la velocidad va aumentando", "pq"))

    # --- Derecha: velocidad-tiempo. Recta inclinada: la pendiente ES a.
    ox = 470
    p.append(texto(570, 34, "Velocidad – tiempo", "tt"))
    p += ejes(ox, oy, 200, 170, "v (m/s)", [("0", 0), ("5", 68), ("10", 136)])
    p.append(f'  <line x1="{ox}" y1="{oy}" x2="{ox+180}" y2="{oy-153}" '
             f'stroke="{CALOR}" stroke-width="3"/>')
    # El triángulo de la pendiente: eso ES la aceleración.
    p.append(f'  <path d="M {ox+90} {oy-76.5} H {ox+180} V {oy-153}" '
             f'fill="none" stroke="{AGUA_B}" stroke-width="2" '
             f'stroke-dasharray="4 3"/>')
    p.append(texto(ox + 135, oy - 62, "Δt", "pq"))
    p.append(texto(ox + 198, oy - 116, "Δv", "pq"))
    p.append(texto(570, 288, "La pendiente ES la aceleración", "et"))
    p.append(texto(570, 306, "recta que sube = cada vez más rápido", "pq"))

    p += pie_figura(60, 332, [
        "Compara con el MRU: allí la posición era una recta y la velocidad,",
        "horizontal. Aquí ambas cambian porque la velocidad va aumentando.",
    ])

    escribe("graficas-mrua.svg", documento(
        ancho, alto,
        "Las dos gráficas de un movimiento rectilíneo uniformemente acelerado",
        "A la izquierda, la gráfica espacio-tiempo de un cuerpo que acelera: "
        "no es una recta, sino una curva que empieza casi plana y se va "
        "empinando cada vez más, porque cada segundo se recorre más espacio "
        "que el anterior. A la derecha, la gráfica velocidad-tiempo del "
        "mismo movimiento: aquí sí es una recta, pero inclinada hacia "
        "arriba, no horizontal, con un triángulo punteado que marca el "
        "incremento de tiempo y el de velocidad, porque la pendiente de esa "
        "recta es la aceleración. A diferencia del movimiento a velocidad "
        "constante, aquí ninguna de las dos gráficas es una línea "
        "horizontal.",
        "\n".join(p)), FIGURAS_FQ3)


def leyes_de_newton() -> None:
    """Tres paneles: inercia, F = m·a, y acción-reacción."""
    ancho, alto = 720, 360
    p = [flecha_def("f1", CALOR), flecha_def("f2", AGUA_B)]

    # --- Panel 1: primera ley, la inercia.
    p.append(texto(120, 30, "1.ª ley: inercia", "tt"))
    p.append(f'  <rect x="70" y="130" width="46" height="34" rx="4" '
             f'fill="{SUAVE}" fill-opacity="0.3" stroke="{BORDE}" '
             f'stroke-width="1.6"/>')
    p.append(flecha(120, 147, 220, 147, TINTA, "f1", 2))
    p.append(texto(170, 130, "v constante", "pq"))
    p.append(texto(120, 200, "Sin fuerza resultante,", "pq"))
    p.append(texto(120, 216, "sigue igual: en línea", "pq"))
    p.append(texto(120, 232, "recta y sin cambiar", "pq"))
    p.append(texto(120, 248, "de velocidad.", "pq"))

    p.append(f'  <line x1="240" y1="40" x2="240" y2="320" stroke="{SUAVE}" '
             f'stroke-width="1" stroke-dasharray="3 4"/>')

    # --- Panel 2: segunda ley, F = m·a.
    p.append(texto(360, 30, "2.ª ley: F = m·a", "tt"))
    p.append(f'  <rect x="335" y="130" width="46" height="34" rx="4" '
             f'fill="{SUAVE}" fill-opacity="0.3" stroke="{BORDE}" '
             f'stroke-width="1.6"/>')
    p.append(flecha(381, 147, 460, 147, CALOR, "f1", 2.4))
    p.append(texto(420, 132, "F", "et"))
    p.append(flecha(358, 180, 358, 220, AGUA_B, "f2", 2))
    p.append(texto(374, 210, "a", "et", "start"))
    p.append(texto(360, 260, "Más fuerza, más", "pq"))
    p.append(texto(360, 276, "aceleración; más masa,", "pq"))
    p.append(texto(360, 292, "menos aceleración.", "pq"))

    p.append(f'  <line x1="480" y1="40" x2="480" y2="320" stroke="{SUAVE}" '
             f'stroke-width="1" stroke-dasharray="3 4"/>')

    # --- Panel 3: tercera ley, acción y reacción.
    p.append(texto(600, 30, "3.ª ley: acción-reacción", "tt"))
    p.append(f'  <rect x="530" y="130" width="40" height="34" rx="4" '
             f'fill="{SUAVE}" fill-opacity="0.3" stroke="{BORDE}" '
             f'stroke-width="1.6"/>')
    p.append(f'  <rect x="640" y="130" width="40" height="34" rx="4" '
             f'fill="{SUAVE}" fill-opacity="0.3" stroke="{BORDE}" '
             f'stroke-width="1.6"/>')
    p.append(flecha(570, 138, 636, 138, CALOR, "f1", 2.2))
    p.append(flecha(640, 158, 574, 158, AGUA_B, "f2", 2.2))
    p.append(texto(603, 128, "acción", "pq"))
    p.append(texto(603, 172, "reacción", "pq"))
    p.append(texto(600, 240, "Dos flechas iguales", "pq"))
    p.append(texto(600, 256, "y opuestas, sobre", "pq"))
    p.append(texto(600, 272, "cuerpos distintos.", "pq"))

    escribe("leyes-de-newton.svg", documento(
        ancho, alto,
        "Las tres leyes de Newton, una junto a otra",
        "Tres paneles. En el primero, un bloque con una flecha que indica "
        "velocidad constante en línea recta: es la primera ley, la "
        "inercia, que dice que sin fuerza resultante un cuerpo no cambia "
        "su movimiento. En el segundo, un bloque con una flecha roja de "
        "fuerza aplicada horizontalmente y una flecha azul más corta de "
        "aceleración resultante hacia abajo del bloque, junto a la fórmula "
        "F igual a m por a: es la segunda ley, que relaciona fuerza, masa "
        "y aceleración. En el tercero, dos bloques con una flecha roja que "
        "va de uno a otro, la acción, y una flecha azul de igual longitud "
        "que va en sentido contrario, la reacción: son iguales, opuestas y "
        "actúan sobre cuerpos distintos, por eso no se anulan.",
        "\n".join(p)), FIGURAS_FQ3)


def campo_magnetico_electroiman() -> None:
    """Una bobina con corriente crea un campo magnético: el electroimán."""
    ancho, alto = 720, 340
    p = [flecha_def("cme", TINTA)]
    p.append(texto(360, 26,
                    "El electroimán: una corriente que crea un campo magnético", "tt"))

    cx, cy = 360, 190
    nucleo_w, nucleo_h = 200, 30
    # Núcleo de hierro.
    p.append(f'  <rect x="{cx-nucleo_w/2}" y="{cy-nucleo_h/2}" '
             f'width="{nucleo_w}" height="{nucleo_h}" rx="4" fill="{SUAVE}" '
             f'fill-opacity="0.4" stroke="{BORDE}" stroke-width="1.6"/>')
    p.append(texto(cx, cy + 5, "núcleo de hierro", "pq"))

    # Bobina: espiras alrededor del núcleo.
    n_espiras = 7
    x0 = cx - 70
    for i in range(n_espiras):
        ex = x0 + i * 20
        p.append(f'  <ellipse cx="{ex}" cy="{cy}" rx="9" ry="26" fill="none" '
                 f'stroke="{CALOR}" stroke-width="2.4"/>')

    # Cables a la pila.
    p.append(f'  <line x1="{x0}" y1="{cy-26}" x2="{x0-60}" y2="{cy-90}" '
             f'stroke="{CALOR}" stroke-width="2"/>')
    p.append(f'  <line x1="{x0+n_espiras*20-20}" y1="{cy-26}" '
             f'x2="{x0+n_espiras*20+40}" y2="{cy-90}" stroke="{CALOR}" '
             f'stroke-width="2"/>')
    # Pila (dos barras, larga y corta).
    pila_x = x0 - 60
    p.append(f'  <line x1="{pila_x-14}" y1="{cy-110}" x2="{pila_x-14}" '
             f'y2="{cy-70}" stroke="{TINTA}" stroke-width="4"/>')
    p.append(f'  <line x1="{pila_x+14}" y1="{cy-102}" x2="{pila_x+14}" '
             f'y2="{cy-78}" stroke="{TINTA}" stroke-width="2"/>')
    p.append(f'  <line x1="{pila_x-14}" y1="{cy-90}" x2="{pila_x+14}" '
             f'y2="{cy-90}" stroke="{CALOR}" stroke-width="2"/>')
    p.append(texto(pila_x, cy - 120, "pila", "pq"))

    # Polos y líneas de campo, saliendo de un polo y entrando por el otro.
    px_izq, px_der = cx - nucleo_w / 2, cx + nucleo_w / 2
    p.append(texto(px_izq - 14, cy + 60, "N", "et"))
    p.append(texto(px_der + 14, cy + 60, "S", "et"))
    for r in (40, 60, 80):
        p.append(f'  <path d="M {px_der} {cy-8} '
                 f'C {px_der+r+40} {cy-r}, {px_izq-r-40} {cy-r}, '
                 f'{px_izq} {cy-8}" fill="none" stroke="{AGUA_B}" '
                 f'stroke-width="1.4" marker-end="url(#cme)"/>')
        p.append(f'  <path d="M {px_izq} {cy+8} '
                 f'C {px_izq-r-40} {cy+r}, {px_der+r+40} {cy+r}, '
                 f'{px_der} {cy+8}" fill="none" stroke="{AGUA_B}" '
                 f'stroke-width="1.4" stroke-dasharray="5 4"/>')

    p += pie_figura(60, 300, [
        "Las líneas de campo salen del polo norte, rodean la bobina y",
        "entran por el polo sur, igual que en un imán normal.",
    ])

    escribe("campo-magnetico-electroiman.svg", documento(
        ancho, alto,
        "Un electroimán: una bobina con corriente alrededor de un núcleo de hierro",
        "Un núcleo de hierro rodeado por una bobina de cable, dibujada como "
        "una serie de espiras, conectada a una pila mediante dos cables. Al "
        "circular la corriente por la bobina aparece un campo magnético, "
        "representado con líneas curvas azules que salen de un extremo del "
        "núcleo, marcado como polo norte, rodean el conjunto por fuera y "
        "entran por el otro extremo, marcado como polo sur, igual que "
        "ocurriría con un imán corriente. La diferencia es que este campo "
        "solo existe mientras hay corriente: apagar la pila apaga el "
        "imán.",
        "\n".join(p)), FIGURAS_FQ3)


# --- Matemáticas · 2º ESO -----------------------------------------------

def discriminante_soluciones() -> None:
    """Muestra cómo el signo del discriminante determina el número de soluciones de una ecuación de segundo grado."""
    ancho, alto = 720, 340
    p = []
    p.append(flecha_def("ejecar", TINTA))
    p.append(texto(360, 18, "Δ = b² − 4ac", "pq", "middle"))

    # Panel 1: Delta > 0
    p.append(texto(120, 38, "Δ &gt; 0", "tt", "middle"))
    p.append(flecha(10, 215, 235, 215, TINTA, "ejecar", 1.8))
    p.append(texto(241, 219, "X", "et", "start"))
    p.append(f'  <path d="M 20 90 Q 120 440 220 90" fill="none" stroke="{BORDE}" stroke-width="2.4"/>')
    p.append(f'  <circle cx="66.6" cy="215" r="4.5" fill="{AGUA_B}"/>')
    p.append(f'  <circle cx="173.4" cy="215" r="4.5" fill="{AGUA_B}"/>')
    p.append(texto(120, 300, "dos soluciones reales distintas", "pq", "middle"))

    # Panel 2: Delta = 0
    p.append(texto(350, 38, "Δ = 0", "tt", "middle"))
    p.append(flecha(240, 215, 465, 215, TINTA, "ejecar", 1.8))
    p.append(texto(471, 219, "X", "et", "start"))
    p.append(f'  <path d="M 250 90 Q 350 340 450 90" fill="none" stroke="{BORDE}" stroke-width="2.4"/>')
    p.append(f'  <circle cx="350" cy="215" r="4.5" fill="{ORO}"/>')
    p.append(texto(350, 300, "una solución (doble)", "pq", "middle"))

    # Panel 3: Delta < 0
    p.append(texto(580, 38, "Δ &lt; 0", "tt", "middle"))
    p.append(flecha(470, 215, 695, 215, TINTA, "ejecar", 1.8))
    p.append(texto(701, 219, "X", "et", "end"))
    p.append(f'  <path d="M 480 15 Q 580 315 680 15" fill="none" stroke="{BORDE}" stroke-width="2.4"/>')
    p.append(f'  <circle cx="580" cy="165" r="4.5" fill="{CALOR}"/>')
    p.append(texto(586, 150, "no toca al eje", "pq", "start", f' fill="{CALOR}"'))
    p.append(texto(580, 300, "ninguna solución real", "pq", "middle"))

    escribe("discriminante-soluciones.svg", documento(
        ancho, alto,
        "El discriminante y el número de soluciones",
        "Tres parábolas, una junto a otra, muestran los tres casos posibles según el signo del discriminante de una ecuación de segundo grado ax al cuadrado más bx más c igual a cero. En el panel izquierdo, con discriminante mayor que cero, la parábola corta al eje X en dos puntos distintos, cada uno marcado con un punto: hay dos soluciones reales diferentes. En el panel central, con discriminante igual a cero, la parábola es tangente al eje X, lo toca en un único punto marcado con un punto de otro color: es la solución doble. En el panel derecho, con discriminante menor que cero, la parábola entera queda por encima del eje X sin tocarlo en ningún punto: la ecuación no tiene ninguna solución real.",
        "\n".join(p)), FIGURAS_MAT2)


def sistemas_dos_rectas() -> None:
    """Compara sistemas de dos ecuaciones lineales según sus rectas sean secantes, paralelas o coincidentes."""
    ancho, alto = 720, 340
    p = []
    p.append(flecha_def("ejecar", TINTA))

    # Panel A: secantes
    p.append(texto(120, 30, "Secantes", "tt", "middle"))
    p.append(texto(120, 48, "compatible determinado", "pq", "middle"))
    p.append(f'  <line x1="30" y1="160" x2="210" y2="160" stroke="#e4e7eb" stroke-width="1.4"/>')
    p.append(f'  <line x1="120" y1="70" x2="120" y2="260" stroke="#e4e7eb" stroke-width="1.4"/>')
    p.append(f'  <line x1="20" y1="230" x2="180" y2="90" stroke="{AGUA_B}" stroke-width="2.4"/>')
    p.append(f'  <line x1="20" y1="90" x2="180" y2="230" stroke="{CALOR}" stroke-width="2.4"/>')
    p.append(f'  <circle cx="100" cy="160" r="5" fill="{TINTA}"/>')
    p.append(texto(108, 152, "P", "et", "start"))
    p.append(texto(120, 300, "1 solución", "pq", "middle"))

    # Panel B: paralelas
    p.append(texto(350, 30, "Paralelas", "tt", "middle"))
    p.append(texto(350, 48, "incompatible", "pq", "middle"))
    p.append(f'  <line x1="260" y1="160" x2="440" y2="160" stroke="#e4e7eb" stroke-width="1.4"/>')
    p.append(f'  <line x1="350" y1="70" x2="350" y2="260" stroke="#e4e7eb" stroke-width="1.4"/>')
    p.append(f'  <line x1="250" y1="220" x2="410" y2="80" stroke="{AGUA_B}" stroke-width="2.4"/>')
    p.append(f'  <line x1="250" y1="250" x2="410" y2="110" stroke="{CALOR}" stroke-width="2.4"/>')
    p.append(texto(350, 300, "sin solución", "pq", "middle"))

    # Panel C: coincidentes
    p.append(texto(580, 30, "Coincidentes", "tt", "middle"))
    p.append(texto(580, 48, "compatible indeterminado", "pq", "middle"))
    p.append(f'  <line x1="490" y1="160" x2="670" y2="160" stroke="#e4e7eb" stroke-width="1.4"/>')
    p.append(f'  <line x1="580" y1="70" x2="580" y2="260" stroke="#e4e7eb" stroke-width="1.4"/>')
    p.append(f'  <line x1="480" y1="220" x2="640" y2="80" stroke="{AGUA_B}" stroke-width="2.6"/>')
    p.append(f'  <line x1="480" y1="226" x2="640" y2="86" stroke="{CALOR}" stroke-width="2.2" stroke-dasharray="6 4"/>')
    p.append(texto(580, 285, "misma recta, dibujada", "pq", "middle"))
    p.append(texto(580, 300, "con un pequeño desvío para verlas", "pq", "middle"))

    escribe("sistemas-dos-rectas.svg", documento(
        ancho, alto,
        "Los tres tipos de sistemas según sus dos rectas",
        "Tres paneles, cada uno con dos rectas representando las dos ecuaciones de un sistema. En el panel izquierdo, las dos rectas son secantes: se cruzan en un único punto, marcado y llamado solución; es un sistema compatible determinado, con una sola solución. En el panel central, las dos rectas son paralelas: tienen la misma inclinación y nunca se cruzan por más que se prolonguen; es un sistema incompatible, sin ninguna solución. En el panel derecho, las dos rectas son coincidentes, es decir, la misma recta dibujada dos veces con un pequeño desplazamiento para poder distinguirlas: es un sistema compatible indeterminado, con infinitas soluciones, todos los puntos de esa recta.",
        "\n".join(p)), FIGURAS_MAT2)


def pendiente_ordenada() -> None:
    """Ilustra cómo leer la pendiente y la ordenada en el origen de una recta y = mx + n en el plano cartesiano."""
    ancho, alto = 700, 400
    p = []
    p.append(flecha_def("ejecar", TINTA))

    p.append(texto(350, 26, "y = mx + n", "tt", "middle"))

    # rejilla ligera
    for x in (40, 100, 160, 220, 280, 340, 400, 460):
        p.append(f'  <line x1="{x}" y1="20" x2="{x}" y2="360" stroke="#e4e7eb" stroke-width="1"/>')
    for y in (40, 100, 160, 220, 280, 340):
        p.append(f'  <line x1="20" y1="{y}" x2="620" y2="{y}" stroke="#e4e7eb" stroke-width="1"/>')

    # ejes
    p.append(flecha(20, 340, 640, 340, TINTA, "ejecar", 1.8))
    p.append(flecha(100, 380, 100, 20, TINTA, "ejecar", 1.8))
    p.append(texto(650, 345, "X", "et", "start"))
    p.append(texto(100, 14, "Y", "et", "middle"))
    p.append(texto(90, 356, "O", "num", "end"))

    # recta
    p.append(f'  <line x1="40" y1="260" x2="400" y2="20" stroke="{TINTA}" stroke-width="2.6"/>')

    # triángulo de la pendiente
    p.append(f'  <line x1="100" y1="220" x2="280" y2="220" stroke="{AGUA_B}" stroke-width="2.4" stroke-dasharray="5 3"/>')
    p.append(f'  <line x1="280" y1="220" x2="280" y2="100" stroke="{CALOR}" stroke-width="2.4" stroke-dasharray="5 3"/>')
    p.append(texto(190, 238, "avanza 3", "pq", "middle", f' fill="{AGUA_B}"'))
    p.append(texto(296, 164, "sube 2", "pq", "start", f' fill="{CALOR}"'))
    p.append(texto(470, 150, "m = 2/3", "et", "start"))

    # ordenada en el origen
    p.append(f'  <circle cx="100" cy="220" r="5" fill="{TINTA}"/>')
    p.append(texto(20, 205, "(0, n) = (0, 2)", "et", "start"))
    p.append(texto(20, 185, "ordenada en el origen", "pq", "start"))

    escribe("pendiente-ordenada.svg", documento(
        ancho, alto,
        "La pendiente y la ordenada en el origen de una recta",
        "Un plano cartesiano con una recta de ecuación y igual a dos tercios de x más dos. La recta corta al eje Y en el punto cero, dos, marcado con un punto y etiquetado como la ordenada en el origen, n. Desde ese punto se traza un triángulo con catetos punteados: uno horizontal, que avanza tres unidades hacia la derecha, y uno vertical, que sube dos unidades, hasta volver a tocar la recta. El cociente entre lo que sube y lo que avanza, dos entre tres, es la pendiente m de la recta.",
        "\n".join(p)), FIGURAS_MAT2)


def teorema_de_tales() -> None:
    """Explica la proporcionalidad de segmentos que genera una paralela al cortar dos rectas secantes."""
    ancho, alto = 700, 400
    p = []

    p.append(texto(350, 26, "Rectas secantes cortadas por paralelas", "tt", "middle"))

    # rectas secantes AB y AC
    p.append(f'  <line x1="350" y1="50" x2="150" y2="320" stroke="{AGUA_B}" stroke-width="2.4"/>')
    p.append(f'  <line x1="350" y1="50" x2="550" y2="320" stroke="{CALOR}" stroke-width="2.4"/>')

    # paralela DE
    p.append(f'  <line x1="230" y1="208" x2="470" y2="208" stroke="{ORO}" stroke-width="2.4" stroke-dasharray="7 4"/>')
    # marcas de paralelismo
    p.append(f'  <path d="M 225 200 l 10 8 m -6 -12 l 10 8" stroke="{SUAVE}" stroke-width="1.4" fill="none"/>')
    p.append(f'  <path d="M 140 300 l 10 8 m -6 -12 l 10 8" stroke="{SUAVE}" stroke-width="1.4" fill="none"/>')

    # base BC
    p.append(f'  <line x1="150" y1="320" x2="550" y2="320" stroke="{BORDE}" stroke-width="2.4"/>')
    p.append(f'  <path d="M 465 312 l 10 8 m -6 -12 l 10 8" stroke="{SUAVE}" stroke-width="1.4" fill="none"/>')
    p.append(f'  <path d="M 555 312 l 10 8 m -6 -12 l 10 8" stroke="{SUAVE}" stroke-width="1.4" fill="none"/>')

    # puntos
    p.append(f'  <circle cx="350" cy="50" r="4.5" fill="{TINTA}"/>')
    p.append(texto(350, 38, "A", "et", "middle"))

    p.append(f'  <circle cx="230" cy="208" r="4.5" fill="{TINTA}"/>')
    p.append(texto(200, 210, "D", "et", "end"))

    p.append(f'  <circle cx="470" cy="208" r="4.5" fill="{TINTA}"/>')
    p.append(texto(500, 210, "E", "et", "start"))

    p.append(f'  <circle cx="150" cy="320" r="4.5" fill="{TINTA}"/>')
    p.append(texto(128, 336, "B", "et", "middle"))

    p.append(f'  <circle cx="550" cy="320" r="4.5" fill="{TINTA}"/>')
    p.append(texto(572, 336, "C", "et", "middle"))

    # etiquetas de segmentos
    p.append(texto(270, 140, "AD = 3", "pq", "middle", f' fill="{AGUA_B}"'))
    p.append(texto(230, 272, "DB = 2", "pq", "middle", f' fill="{AGUA_B}"'))
    p.append(texto(430, 140, "AE = 6", "pq", "middle", f' fill="{CALOR}"'))
    p.append(texto(480, 272, "EC = 4", "pq", "middle", f' fill="{CALOR}"'))

    p.append(texto(350, 368, "AD/AB = AE/AC  ⟹  3/5 = 6/10", "et", "middle"))

    escribe("teorema-de-tales.svg", documento(
        ancho, alto,
        "El teorema de Tales aplicado a un triángulo",
        "Dos rectas secantes parten de un mismo punto A, formando un triángulo con los puntos B y C. Una recta paralela al lado BC corta a la primera recta secante en el punto D y a la segunda en el punto E. Sobre la recta que va de A a B quedan dos segmentos: AD, que mide 3, y DB, que mide 2, sumando un total AB de 5. Sobre la recta que va de A a C quedan otros dos segmentos en la misma proporción: AE, que mide 6, y EC, que mide 4, sumando un total AC de 10. El cociente entre AD y AB es tres quintos, exactamente igual que el cociente entre AE y AC, también tres quintos: esa es la relación de proporcionalidad del teorema de Tales.",
        "\n".join(p)), FIGURAS_MAT2)


def desarrollo_prisma_piramide() -> None:
    """Muestra el desarrollo plano de un prisma triangular y de una pirámide de base cuadrada antes de plegarlos."""
    ancho, alto = 720, 400
    p = []

    # Panel izquierdo: prisma triangular
    p.append(texto(130, 30, "Desarrollo de un prisma triangular", "tt", "middle"))

    p.append(f'  <polygon class="caja" points="30,110 90,110 90,230 30,230"/>')
    p.append(f'  <polygon class="caja" points="90,110 150,110 150,230 90,230"/>')
    p.append(f'  <polygon class="caja" points="150,110 210,110 210,230 150,230"/>')
    p.append(f'  <polygon points="30,110 90,110 60,60" fill="{AGUA_R}" stroke="{BORDE}" stroke-width="1.6"/>')
    p.append(f'  <polygon points="30,230 90,230 60,280" fill="#f3e3c3" stroke="{BORDE}" stroke-width="1.6"/>')

    p.append(texto(60, 175, "cara 1", "pq", "middle"))
    p.append(texto(120, 175, "cara 2", "pq", "middle"))
    p.append(texto(180, 175, "cara 3", "pq", "middle"))
    p.append(texto(60, 88, "base", "pq", "middle"))
    p.append(texto(60, 260, "base", "pq", "middle"))

    p.append(texto(120, 360, "3 rectángulos + 2 triángulos", "et", "middle"))

    # Panel derecho: piramide de base cuadrada
    p.append(texto(530, 30, "Desarrollo de una pirámide cuadrada", "tt", "middle"))

    p.append(f'  <polygon class="caja" points="480,150 580,150 580,250 480,250"/>')
    p.append(f'  <polygon points="480,150 580,150 530,90" fill="{AGUA_R}" stroke="{BORDE}" stroke-width="1.6"/>')
    p.append(f'  <polygon points="480,250 580,250 530,310" fill="#f3e3c3" stroke="{BORDE}" stroke-width="1.6"/>')
    p.append(f'  <polygon points="480,150 480,250 410,200" fill="#e3d3ee" stroke="{BORDE}" stroke-width="1.6"/>')
    p.append(f'  <polygon points="580,150 580,250 650,200" fill="#f5d0c5" stroke="{BORDE}" stroke-width="1.6"/>')

    p.append(texto(530, 204, "base", "pq", "middle"))
    p.append(texto(530, 120, "cara", "pq", "middle"))
    p.append(texto(530, 290, "cara", "pq", "middle"))
    p.append(texto(445, 204, "cara", "pq", "middle"))
    p.append(texto(618, 204, "cara", "pq", "middle"))

    p.append(texto(530, 345, "1 cuadrado + 4 triángulos", "et", "middle"))

    escribe("desarrollo-prisma-piramide.svg", documento(
        ancho, alto,
        "El desarrollo plano de un prisma y de una pirámide",
        "A la izquierda, el desarrollo de un prisma triangular: tres rectángulos iguales colocados en fila, que son las caras laterales, y dos triángulos, uno pegado al borde superior del primer rectángulo y otro pegado a su borde inferior, que son las dos bases triangulares. Al plegar los rectángulos y levantar los triángulos, se forma el prisma. A la derecha, el desarrollo de una pirámide de base cuadrada: un cuadrado central, que es la base, con un triángulo pegado a cada uno de sus cuatro lados. Al plegar los cuatro triángulos hacia arriba hasta que sus vértices se junten en un punto, se forma la pirámide.",
        "\n".join(p)), FIGURAS_MAT2)


def traslacion_giro_simetria() -> None:
    """Compara los tres movimientos del plano (traslación, giro y simetría axial) aplicados a un mismo triángulo."""
    ancho, alto = 720, 360
    p = []
    p.append(flecha_def("flecha", TINTA))

    # Panel A: Traslacion
    p.append(texto(120, 28, "Traslación", "tt", "middle"))
    p.append(texto(120, 46, "según un vector", "pq", "middle"))
    p.append(f'  <polygon points="70,220 140,230 90,150" fill="none" stroke="{TINTA}" stroke-width="2.2"/>')
    p.append(f'  <polygon points="130,180 200,190 150,110" fill="{AGUA_R}" stroke="{AGUA_B}" stroke-width="2.2"/>')
    p.append(flecha(90, 150, 150, 110, TINTA, "flecha", 1.8, "4 3"))
    p.append(texto(128, 122, "vector", "pq", "middle"))
    p.append(texto(120, 300, "original (gris) y trasladado (azul)", "pq", "middle"))

    # Panel B: Giro
    p.append(texto(350, 28, "Giro", "tt", "middle"))
    p.append(texto(350, 46, "centro O, 90°", "pq", "middle"))
    p.append(f'  <polygon points="290,240 360,250 330,170" fill="none" stroke="{TINTA}" stroke-width="2.2"/>')
    p.append(f'  <polygon points="330,160 320,230 400,200" fill="#f5d0c5" stroke="{CALOR}" stroke-width="2.2"/>')
    p.append(f'  <path d="M 320 220 A 60 60 0 0 0 340 155" fill="none" stroke="{SUAVE}" stroke-width="1.4"/>')
    p.append(f'  <circle cx="350" cy="220" r="4" fill="{TINTA}"/>')
    p.append(texto(358, 216, "O", "pq", "start"))
    p.append(texto(365, 185, "90°", "pq", "start"))
    p.append(texto(350, 300, "original (gris) y girado (naranja)", "pq", "middle"))

    # Panel C: Simetria axial
    p.append(texto(580, 28, "Simetría axial", "tt", "middle"))
    p.append(texto(580, 46, "eje de simetría", "pq", "middle"))
    p.append(f'  <line x1="580" y1="90" x2="580" y2="280" stroke="{BORDE}" stroke-width="2" stroke-dasharray="6 4"/>')
    p.append(f'  <polygon points="510,260 560,270 530,190" fill="none" stroke="{TINTA}" stroke-width="2.2"/>')
    p.append(f'  <polygon points="650,260 600,270 630,190" fill="#f3e3c3" stroke="{ORO}" stroke-width="2.2"/>')
    p.append(f'  <line x1="510" y1="260" x2="650" y2="260" stroke="#e4e7eb" stroke-width="1.2" stroke-dasharray="2 3"/>')
    p.append(f'  <line x1="530" y1="190" x2="630" y2="190" stroke="#e4e7eb" stroke-width="1.2" stroke-dasharray="2 3"/>')
    p.append(texto(580, 300, "original (gris) y reflejado (dorado)", "pq", "middle"))

    escribe("traslacion-giro-simetria.svg", documento(
        ancho, alto,
        "Traslación, giro y simetría axial de un mismo triángulo",
        "Tres paneles, cada uno con un triángulo escaleno en color oscuro y una copia transformada en un color distinto. En el panel izquierdo, la copia azul está desplazada respecto al triángulo original según un vector, dibujado como una flecha entre ambos: es una traslación. En el panel central, la copia naranja está girada 90 grados alrededor de un punto marcado como centro, con un arco que señala el ángulo de giro. En el panel derecho hay una recta vertical discontinua que actúa de eje de simetría, y la copia dorada es el reflejo especular del triángulo original al otro lado de esa recta, como en un espejo.",
        "\n".join(p)), FIGURAS_MAT2)


def diagrama_caja_bigotes() -> None:
    """Presenta un diagrama de caja y bigotes horizontal con el mínimo, los cuartiles, la mediana y el máximo."""
    ancho, alto = 700, 280
    p = []

    p.append(texto(350, 30, "Diagrama de caja y bigotes", "tt", "middle"))

    # bigote izquierdo
    p.append(f'  <line x1="150" y1="160" x2="285" y2="160" stroke="{BORDE}" stroke-width="2"/>')
    p.append(f'  <line x1="150" y1="145" x2="150" y2="175" stroke="{BORDE}" stroke-width="2"/>')

    # caja (RIC)
    p.append(f'  <rect x="285" y="130" width="180" height="60" class="caja"/>')
    p.append(f'  <line x1="375" y1="130" x2="375" y2="190" stroke="{CALOR}" stroke-width="3"/>')

    # bigote derecho
    p.append(f'  <line x1="465" y1="160" x2="600" y2="160" stroke="{BORDE}" stroke-width="2"/>')
    p.append(f'  <line x1="600" y1="145" x2="600" y2="175" stroke="{BORDE}" stroke-width="2"/>')

    # anotaciones bigotes
    p.append(texto(210, 115, "bigote izquierdo", "pq", "middle"))
    p.append(f'  <line x1="210" y1="120" x2="210" y2="158" stroke="{SUAVE}" stroke-width="1" stroke-dasharray="2 2"/>')
    p.append(texto(535, 115, "bigote derecho", "pq", "middle"))
    p.append(f'  <line x1="535" y1="120" x2="535" y2="158" stroke="{SUAVE}" stroke-width="1" stroke-dasharray="2 2"/>')
    p.append(texto(375, 95, "caja (rango intercuartílico)", "pq", "middle"))
    p.append(f'  <line x1="375" y1="100" x2="375" y2="128" stroke="{SUAVE}" stroke-width="1" stroke-dasharray="2 2"/>')

    # etiquetas de valores
    p.append(texto(150, 220, "Mínimo", "et", "middle"))
    p.append(texto(150, 238, "2", "num", "middle"))

    p.append(texto(285, 220, "Q1", "et", "middle"))
    p.append(texto(285, 238, "5", "num", "middle"))

    p.append(texto(375, 220, "Mediana", "et", "middle"))
    p.append(texto(375, 238, "7", "num", "middle"))

    p.append(texto(465, 220, "Q3", "et", "middle"))
    p.append(texto(465, 238, "9", "num", "middle"))

    p.append(texto(600, 220, "Máximo", "et", "middle"))
    p.append(texto(600, 238, "12", "num", "middle"))

    # lineas guia hasta los valores
    p.append(f'  <line x1="150" y1="175" x2="150" y2="200" stroke="{SUAVE}" stroke-width="1"/>')
    p.append(f'  <line x1="285" y1="190" x2="285" y2="200" stroke="{SUAVE}" stroke-width="1"/>')
    p.append(f'  <line x1="375" y1="190" x2="375" y2="200" stroke="{SUAVE}" stroke-width="1"/>')
    p.append(f'  <line x1="465" y1="190" x2="465" y2="200" stroke="{SUAVE}" stroke-width="1"/>')
    p.append(f'  <line x1="600" y1="175" x2="600" y2="200" stroke="{SUAVE}" stroke-width="1"/>')

    p.append(texto(350, 266, "El 50 % central de los datos queda dentro de la caja, entre Q1 y Q3.", "pq", "middle"))

    escribe("diagrama-caja-bigotes.svg", documento(
        ancho, alto,
        "Diagrama de caja y bigotes",
        "Un diagrama de caja y bigotes horizontal para un conjunto de datos. De izquierda a derecha aparecen cinco valores marcados sobre una misma línea: el mínimo, con valor 2; el primer cuartil o Q1, con valor 5; la mediana, con valor 7; el tercer cuartil o Q3, con valor 9; y el máximo, con valor 12. Entre Q1 y Q3 se dibuja una caja rectangular, que representa el rango intercuartílico, con una línea vertical marcada en la mediana dentro de la caja. A cada lado de la caja sale un segmento horizontal, llamado bigote, que llega hasta el mínimo por la izquierda y hasta el máximo por la derecha, cada uno rematado con una pequeña marca vertical.",
        "\n".join(p)), FIGURAS_MAT2)


def diagrama_de_arbol() -> None:
    """Despliega un diagrama de árbol de dos extracciones con reposición y comprueba que las probabilidades finales suman 1."""
    ancho, alto = 720, 420
    p = []

    p.append(texto(360, 24, "Dos extracciones con reposición: 3 bolas rojas y 2 azules", "tt", "middle"))
    p.append(texto(260, 46, "1.ª extracción", "pq", "middle"))
    p.append(texto(480, 46, "2.ª extracción", "pq", "middle"))
    p.append(texto(640, 46, "Resultado", "pq", "middle"))

    # nodo inicial
    p.append(f'  <circle cx="50" cy="210" r="4" fill="{TINTA}"/>')

    # primera etapa
    p.append(f'  <line x1="50" y1="210" x2="260" y2="110" stroke="{AGUA_B}" stroke-width="2.2"/>')
    p.append(f'  <line x1="50" y1="210" x2="260" y2="310" stroke="{CALOR}" stroke-width="2.2"/>')
    p.append(texto(145, 150, "3/5", "et", "middle", f' fill="{AGUA_B}"'))
    p.append(texto(145, 285, "2/5", "et", "middle", f' fill="{CALOR}"'))
    p.append(f'  <circle cx="260" cy="110" r="4" fill="{AGUA_B}"/>')
    p.append(f'  <circle cx="260" cy="310" r="4" fill="{CALOR}"/>')
    p.append(texto(272, 105, "roja", "pq", "middle"))
    p.append(texto(272, 325, "azul", "pq", "middle"))

    # segunda etapa, desde roja
    p.append(f'  <line x1="260" y1="110" x2="480" y2="50" stroke="{AGUA_B}" stroke-width="2.2"/>')
    p.append(f'  <line x1="260" y1="110" x2="480" y2="170" stroke="{CALOR}" stroke-width="2.2"/>')
    p.append(texto(360, 70, "3/5", "et", "middle", f' fill="{AGUA_B}"'))
    p.append(texto(360, 150, "2/5", "et", "middle", f' fill="{CALOR}"'))
    p.append(f'  <circle cx="480" cy="50" r="4" fill="{AGUA_B}"/>')
    p.append(f'  <circle cx="480" cy="170" r="4" fill="{CALOR}"/>')

    # segunda etapa, desde azul
    p.append(f'  <line x1="260" y1="310" x2="480" y2="250" stroke="{AGUA_B}" stroke-width="2.2"/>')
    p.append(f'  <line x1="260" y1="310" x2="480" y2="370" stroke="{CALOR}" stroke-width="2.2"/>')
    p.append(texto(360, 270, "3/5", "et", "middle", f' fill="{AGUA_B}"'))
    p.append(texto(360, 350, "2/5", "et", "middle", f' fill="{CALOR}"'))
    p.append(f'  <circle cx="480" cy="250" r="4" fill="{AGUA_B}"/>')
    p.append(f'  <circle cx="480" cy="370" r="4" fill="{CALOR}"/>')

    # extremos y resultados
    p.append(f'  <line x1="480" y1="50" x2="560" y2="50" stroke="{SUAVE}" stroke-width="1.4"/>')
    p.append(f'  <line x1="480" y1="170" x2="560" y2="170" stroke="{SUAVE}" stroke-width="1.4"/>')
    p.append(f'  <line x1="480" y1="250" x2="560" y2="250" stroke="{SUAVE}" stroke-width="1.4"/>')
    p.append(f'  <line x1="480" y1="370" x2="560" y2="370" stroke="{SUAVE}" stroke-width="1.4"/>')

    p.append(texto(568, 46, "RR", "et", "start"))
    p.append(texto(568, 62, "P = 9/25", "pq", "start"))

    p.append(texto(568, 166, "RA", "et", "start"))
    p.append(texto(568, 182, "P = 6/25", "pq", "start"))

    p.append(texto(568, 246, "AR", "et", "start"))
    p.append(texto(568, 262, "P = 6/25", "pq", "start"))

    p.append(texto(568, 366, "AA", "et", "start"))
    p.append(texto(568, 382, "P = 4/25", "pq", "start"))

    p.append(texto(360, 405, "La suma de las cuatro probabilidades finales es 1: 9/25 + 6/25 + 6/25 + 4/25 = 25/25", "pq", "middle"))

    escribe("diagrama-de-arbol.svg", documento(
        ancho, alto,
        "Diagrama de árbol de un experimento compuesto",
        "Diagrama de árbol para el experimento de extraer dos bolas, con reposición, de una bolsa con tres bolas rojas y dos azules. En la primera extracción hay dos ramas desde el punto de inicio: una hacia arriba, roja, con probabilidad tres quintos, y otra hacia abajo, azul, con probabilidad dos quintos. Como la bola se devuelve a la bolsa, en la segunda extracción, desde cada uno de esos dos resultados, vuelven a salir las mismas dos ramas con las mismas probabilidades, tres quintos para roja y dos quintos para azul. En total hay cuatro resultados finales en el extremo derecho: roja-roja con probabilidad nueve veinticincoavos, roja-azul con probabilidad seis veinticincoavos, azul-roja con probabilidad seis veinticincoavos y azul-azul con probabilidad cuatro veinticincoavos. Las cuatro probabilidades finales suman exactamente uno.",
        "\n".join(p)), FIGURAS_MAT2)


# --- Matemáticas · 3º ESO -----------------------------------------------

def interes_simple_vs_compuesto() -> None:
    """Compara el crecimiento lineal del interés simple con el exponencial del compuesto."""
    ancho, alto = 720, 400
    p = []
    p.append(flecha_def("ejeic", TINTA))
    p.append(texto(360, 26, "Capital de 1 000 € al 5 % anual, durante 5 años", "tt"))

    # rejilla horizontal
    for y in (350, 303.3, 256.7, 210, 163.3, 116.7, 70):
        p.append(f'  <line x1="100" y1="{y}" x2="640" y2="{y}" stroke="#e4e7eb" stroke-width="1"/>')
    # rejilla vertical
    for x in (100, 208, 316, 424, 532, 640):
        p.append(f'  <line x1="{x}" y1="70" x2="{x}" y2="350" stroke="#e4e7eb" stroke-width="1"/>')

    # ejes
    p.append(flecha(90, 350, 662, 350, TINTA, "ejeic", 1.8))
    p.append(flecha(100, 360, 100, 52, TINTA, "ejeic", 1.8))
    p.append(texto(670, 355, "Años", "et", "start"))
    p.append(texto(30, 205, "Capital (€)", "et", "middle", ' transform="rotate(-90 30 205)"'))

    # etiquetas eje X
    for x, n in ((100, "0"), (208, "1"), (316, "2"), (424, "3"), (532, "4"), (640, "5")):
        p.append(texto(x, 372, n, "num", "middle"))

    # etiquetas eje Y
    for y, n in ((354, "1000"), (260.7, "1100"), (167.3, "1200"), (74, "1300")):
        p.append(texto(90, y, n, "num", "end"))

    # interés simple: recta
    p.append(f'  <polyline points="100,350 208,303.3 316,256.7 424,210 532,163.3 640,116.7" '
              f'fill="none" stroke="{AGUA_B}" stroke-width="2.6" stroke-dasharray="7 4"/>')
    for x, y in ((100, 350), (208, 303.3), (316, 256.7), (424, 210), (532, 163.3), (640, 116.7)):
        p.append(f'  <circle cx="{x}" cy="{y}" r="4" fill="{AGUA_B}"/>')
    p.append(texto(646, 120, "1 250 €", "pq", "start", f' fill="{AGUA_B}"'))

    # interés compuesto: curva que se acelera
    p.append(f'  <polyline points="100,350 208,303.3 316,254.3 424,202.9 532,148.9 640,92.1" '
              f'fill="none" stroke="{CALOR}" stroke-width="2.6"/>')
    for x, y in ((100, 350), (208, 303.3), (316, 254.3), (424, 202.9), (532, 148.9), (640, 92.1)):
        p.append(f'  <circle cx="{x}" cy="{y}" r="4" fill="{CALOR}"/>')
    p.append(texto(646, 90, "1 276,28 €", "pq", "start", f' fill="{CALOR}"'))

    # coincidencia en el año 1
    p.append(f'  <circle cx="208" cy="303.3" r="7" fill="none" stroke="{SUAVE}" stroke-width="1.4"/>')
    p.append(texto(220, 330, "Coinciden en el año 1", "pq", "start"))

    # leyenda
    p.append('  <rect x="470" y="185" width="170" height="60" rx="6" class="caja"/>')
    p.append(f'  <line x1="482" y1="204" x2="512" y2="204" stroke="{AGUA_B}" stroke-width="2.6" stroke-dasharray="7 4"/>')
    p.append(texto(518, 208, "Interés simple (recta)", "pq", "start"))
    p.append(f'  <line x1="482" y1="228" x2="512" y2="228" stroke="{CALOR}" stroke-width="2.6"/>')
    p.append(texto(518, 232, "Interés compuesto (se acelera)", "pq", "start"))

    escribe("interes-simple-vs-compuesto.svg", documento(
        ancho, alto,
        "Interés simple frente a interés compuesto: 1 000 € al 5 % anual",
        "Una gráfica con los años en el eje horizontal, del 0 al 5, y el capital en euros en el eje vertical, de 1000 a 1300. Dos líneas parten del mismo punto, 1000 euros en el año 0. La línea del interés simple, en azul y discontinua, es una recta que sube siempre la misma cantidad cada año: 1000, 1050, 1100, 1150, 1200 y 1250 euros. La línea del interés compuesto, en naranja, empieza igual pero se va curvando hacia arriba cada vez más deprisa: 1000, 1050, 1102 con 5, 1157 con 63, 1215 con 51 y 1276 con 28 euros. En el año 1 ambas líneas coinciden exactamente en 1050 euros; a partir de ahí la naranja se separa cada vez más por encima de la azul, mostrando que el interés compuesto termina superando claramente al simple.",
        "\n".join(p)), FIGURAS_MAT3)


def progresion_aritmetica_geometrica() -> None:
    """Contrasta el crecimiento en línea recta de una progresión aritmética con el disparo de una geométrica."""
    ancho, alto = 720, 380
    p = []
    p.append(texto(360, 24, "Cinco primeros términos, empezando los dos en 2", "tt"))

    # divisor central
    p.append('  <line x1="360" y1="46" x2="360" y2="336" stroke="#e4e7eb" stroke-width="1.4"/>')

    # panel izquierdo: aritmética
    p.append(texto(190, 52, "Progresión aritmética", "et"))
    p.append(texto(190, 68, "a₁ = 2,  d = 3 (se suma 3 cada vez)", "pq"))
    p.append(f'  <line x1="55" y1="320" x2="330" y2="320" stroke="{TINTA}" stroke-width="1.6"/>')
    p.append(f'  <line x1="55" y1="320" x2="55" y2="80" stroke="{TINTA}" stroke-width="1.6"/>')

    for x, y, h in ((55, 287.5, 32.5), (115, 238.75, 81.25), (175, 190, 130),
                     (235, 141.25, 178.75), (295, 92.5, 227.5)):
        p.append(f'  <rect x="{x}" y="{y}" width="34" height="{h}" fill="{AGUA_B}"/>')

    p.append(f'  <polyline points="72,287.5 132,238.75 192,190 252,141.25 312,92.5" '
              f'fill="none" stroke="{TINTA}" stroke-width="1.4" stroke-dasharray="4 3"/>')

    for x, y, n in ((72, 280, "2"), (132, 231, "5"), (192, 182, "8"), (252, 133, "11"), (312, 85, "14")):
        p.append(texto(x, y, n, "num", "middle"))

    for x, n in ((72, "n=1"), (132, "n=2"), (192, "n=3"), (252, "n=4"), (312, "n=5")):
        p.append(texto(x, 335, n, "pq", "middle"))

    p.append(texto(190, 358, "Crece en línea recta: +3 siempre", "pq"))

    # panel derecho: geométrica
    p.append(texto(530, 52, "Progresión geométrica", "et"))
    p.append(texto(530, 68, "a₁ = 2,  r = 3 (se multiplica por 3 cada vez)", "pq"))
    p.append(f'  <line x1="395" y1="320" x2="670" y2="320" stroke="{TINTA}" stroke-width="1.6"/>')
    p.append(f'  <line x1="395" y1="320" x2="395" y2="80" stroke="{TINTA}" stroke-width="1.6"/>')

    for x, y, h in ((395, 316.94, 3.06), (455, 310.82, 9.18), (515, 292.47, 27.53),
                     (575, 237.41, 82.59), (635, 72.24, 247.76)):
        p.append(f'  <rect x="{x}" y="{y}" width="34" height="{h}" fill="{CALOR}"/>')

    p.append(f'  <polyline points="412,316.94 472,310.82 532,292.47 592,237.41 652,72.24" '
              f'fill="none" stroke="{TINTA}" stroke-width="1.4" stroke-dasharray="4 3"/>')

    for x, y, n in ((412, 312, "2"), (472, 305, "6"), (532, 287, "18"), (592, 232, "54"), (652, 65, "162")):
        p.append(texto(x, y, n, "num", "middle"))

    for x, n in ((412, "n=1"), (472, "n=2"), (532, "n=3"), (592, "n=4"), (652, "n=5")):
        p.append(texto(x, 335, n, "pq", "middle"))

    p.append(texto(530, 358, "Se dispara: ×3 cada vez", "pq"))

    escribe("progresion-aritmetica-geometrica.svg", documento(
        ancho, alto,
        "Progresión aritmética frente a progresión geométrica",
        "Dos paneles con barras, uno junto al otro, representando los cinco primeros términos de dos sucesiones que empiezan las dos en 2. En el panel izquierdo, la progresión aritmética con diferencia 3, las barras suben de una en una la misma altura: 2, 5, 8, 11 y 14; las puntas de las barras quedan alineadas en línea recta. En el panel derecho, la progresión geométrica con razón 3, las barras crecen multiplicando por 3 cada vez: 2, 6, 18, 54 y 162; las tres primeras barras son pequeñas y casi iguales entre sí, y la última se dispara muy por encima de las demás, mostrando una curva que se acelera en vez de una línea recta.",
        "\n".join(p)), FIGURAS_MAT3)


def parabola_vertice_elementos() -> None:
    """Sitúa el vértice, el eje de simetría y los cortes con los ejes de una parábola."""
    ancho, alto = 700, 420
    p = []
    p.append(flecha_def("ejepar", TINTA))
    p.append(texto(350, 24, "y = x² − 4x + 3", "tt"))

    # rejilla vertical
    for x in (100, 180, 260, 340, 420, 500, 580):
        p.append(f'  <line x1="{x}" y1="40" x2="{x}" y2="380" stroke="#e4e7eb" stroke-width="1"/>')
    # rejilla horizontal
    for y in (90, 130, 170, 210, 250, 330, 370):
        p.append(f'  <line x1="90" y1="{y}" x2="600" y2="{y}" stroke="#e4e7eb" stroke-width="1"/>')

    # ejes
    p.append(flecha(90, 290, 612, 290, TINTA, "ejepar", 1.8))
    p.append(flecha(180, 392, 180, 38, TINTA, "ejepar", 1.8))
    p.append(texto(622, 295, "X", "et", "start"))
    p.append(texto(180, 26, "Y", "et", "middle"))
    p.append(texto(170, 304, "O", "num", "end"))

    # etiquetas eje X
    for x, n in ((100, "−1"), (260, "1"), (340, "2"), (420, "3"), (500, "4"), (580, "5")):
        p.append(texto(x, 308, n, "num", "middle"))

    # eje de simetría
    p.append(f'  <line x1="340" y1="330" x2="340" y2="50" stroke="{ORO}" stroke-width="2" stroke-dasharray="6 4"/>')
    p.append(texto(348, 60, "eje de simetría: x = 2", "pq", "start", f' fill="{ORO}"'))

    # parábola
    p.append(f'  <polyline points="140,80 180,170 220,240 260,290 300,320 340,330 380,320 420,290 460,240 500,170 540,80" '
              f'fill="none" stroke="{TINTA}" stroke-width="2.6"/>')

    # vértice
    p.append(f'  <circle cx="340" cy="330" r="5.5" fill="{AGUA_B}"/>')
    p.append(texto(352, 352, "Vértice (2, −1)", "et", "start", f' fill="{AGUA_B}"'))

    # cortes con el eje X
    p.append(f'  <circle cx="260" cy="290" r="5.5" fill="{CALOR}"/>')
    p.append(texto(260, 272, "(1, 0)", "pq", "middle", f' fill="{CALOR}"'))
    p.append(f'  <circle cx="420" cy="290" r="5.5" fill="{CALOR}"/>')
    p.append(texto(420, 272, "(3, 0)", "pq", "middle", f' fill="{CALOR}"'))

    # corte con el eje Y
    p.append(f'  <circle cx="180" cy="170" r="5.5" fill="{CALOR}"/>')
    p.append(texto(150, 166, "(0, 3)", "pq", "end", f' fill="{CALOR}"'))

    escribe("parabola-vertice-elementos.svg", documento(
        ancho, alto,
        "Vértice, eje de simetría y cortes con los ejes de una parábola",
        "Unos ejes cartesianos con la parábola de ecuación y igual a x al cuadrado menos 4x más 3. La curva baja desde la izquierda, alcanza su punto más bajo, el vértice, en el punto (2, -1), y vuelve a subir hacia la derecha, con forma simétrica de cubo o de U. Por el vértice pasa una línea vertical discontinua, el eje de simetría, en x igual a 2, que refleja la mitad izquierda de la parábola sobre la mitad derecha. La parábola corta al eje X en dos puntos, (1, 0) y (3, 0), uno a cada lado del eje de simetría y a la misma distancia de él. Corta al eje Y en un único punto, (0, 3).",
        "\n".join(p)), FIGURAS_MAT3)


def triangulo_rectangulo_razones() -> None:
    """Muestra el seno, coseno y tangente del ángulo agudo en un triángulo rectángulo 3-4-5."""
    ancho, alto = 700, 400
    p = []
    p.append(texto(350, 26, "Triángulo rectángulo 3-4-5 y las razones del ángulo α", "tt"))

    # triángulo
    p.append(f'  <polygon points="100,320 340,140 340,320" fill="#ffffff" stroke="{TINTA}" stroke-width="2.4"/>')

    # ángulo recto en C
    p.append(f'  <polyline points="322,320 322,302 340,302" fill="none" stroke="{TINTA}" stroke-width="1.6"/>')

    # ángulo alfa en A
    p.append(f'  <path d="M 140,320 A 40,40 0 0,0 132,296" fill="none" stroke="{ORO}" stroke-width="2"/>')
    p.append(texto(148, 306, "α", "et", "start", f' fill="{ORO}"'))

    # vértices
    p.append(texto(88, 336, "A", "et", "end"))
    p.append(texto(340, 124, "B", "et", "middle"))
    p.append(texto(354, 336, "C", "et", "start"))

    # lados
    p.append(texto(220, 346, "cateto adyacente = 4", "pq", "middle"))
    p.append(texto(366, 234, "cateto opuesto = 3", "pq", "start"))
    p.append(texto(185, 212, "hipotenusa = 5", "pq", "middle", f' fill="{AGUA_B}"'))

    # caja de fórmulas
    p.append('  <rect x="420" y="150" width="250" height="190" rx="8" class="caja"/>')
    p.append(texto(545, 178, "Razones de α", "et", "middle"))

    p.append(texto(440, 212, "sen α = opuesto / hipotenusa", "pq", "start"))
    p.append(texto(440, 230, "= 3/5 = 0,6", "et", "start", f' fill="{AGUA_B}"'))

    p.append(texto(440, 260, "cos α = adyacente / hipotenusa", "pq", "start"))
    p.append(texto(440, 278, "= 4/5 = 0,8", "et", "start", f' fill="{CALOR}"'))

    p.append(texto(440, 308, "tan α = opuesto / adyacente", "pq", "start"))
    p.append(texto(440, 326, "= 3/4 = 0,75", "et", "start", f' fill="{ORO}"'))

    escribe("triangulo-rectangulo-razones.svg", documento(
        ancho, alto,
        "Las razones trigonométricas en un triángulo rectángulo 3-4-5",
        "Un triángulo rectángulo con vértices A, B y C. El ángulo recto está en C, marcado con un pequeño cuadrado, y el ángulo agudo alfa está en A, marcado con un arco. El lado AC, horizontal en la base, mide 4 unidades y es el cateto adyacente al ángulo alfa. El lado CB, vertical a la derecha, mide 3 unidades y es el cateto opuesto al ángulo alfa. El lado AB, la hipotenusa, une A con B en diagonal y mide 5 unidades, el más largo de los tres. A la derecha del triángulo aparecen escritas las tres razones trigonométricas del ángulo alfa: el seno es el cateto opuesto entre la hipotenusa, tres quintos, cero coma seis; el coseno es el cateto adyacente entre la hipotenusa, cuatro quintos, cero coma ocho; y la tangente es el cateto opuesto entre el cateto adyacente, tres cuartos, cero coma setenta y cinco.",
        "\n".join(p)), FIGURAS_MAT3)


def poliedro_euler() -> None:
    """Cuenta vértices, aristas y caras de un prisma pentagonal para comprobar la fórmula de Euler."""
    ancho, alto = 700, 420
    p = []
    p.append(texto(350, 24, "Prisma pentagonal: V, A y C se pueden contar", "tt"))

    # cara lateral resaltada
    p.append(f'  <polygon points="230,175 310.8,233.7 460.8,123.7 380,65" fill="{CALOR}" fill-opacity="0.22" stroke="none"/>')

    # pentágono trasero (discontinuo)
    p.append(f'  <polygon points="380,65 460.8,123.7 430,218.8 330,218.8 299.2,123.7" '
              f'fill="none" stroke="{SUAVE}" stroke-width="1.8" stroke-dasharray="6 4"/>')

    # aristas laterales
    for x1, y1, x2, y2 in ((230, 175, 380, 65), (310.8, 233.7, 460.8, 123.7),
                            (280, 328.8, 430, 218.8), (180, 328.8, 330, 218.8),
                            (149.2, 233.7, 299.2, 123.7)):
        p.append(f'  <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{TINTA}" stroke-width="2"/>')

    # pentágono delantero
    p.append(f'  <polygon points="230,175 310.8,233.7 280,328.8 180,328.8 149.2,233.7" '
              f'fill="{AGUA_B}" fill-opacity="0.18" stroke="{TINTA}" stroke-width="2.4"/>')

    # vértices
    for x, y in ((230, 175), (310.8, 233.7), (280, 328.8), (180, 328.8), (149.2, 233.7)):
        p.append(f'  <circle cx="{x}" cy="{y}" r="4.5" fill="{TINTA}"/>')
    for x, y in ((380, 65), (460.8, 123.7), (430, 218.8), (330, 218.8), (299.2, 123.7)):
        p.append(f'  <circle cx="{x}" cy="{y}" r="4.5" fill="{BORDE}"/>')

    # etiquetas de caras
    p.append(texto(215, 262, "cara pentagonal", "pq"))
    p.append(texto(215, 276, "(delantera)", "pq"))
    p.append(f'  <line x1="470" y1="95" x2="510" y2="70" stroke="{SUAVE}" stroke-width="1.2"/>')
    p.append(texto(514, 70, "cara pentagonal (trasera)", "pq", "start", f' fill="{SUAVE}"'))
    p.append(f'  <line x1="345" y1="149" x2="380" y2="180" stroke="{CALOR}" stroke-width="1.2"/>')
    p.append(texto(384, 188, "cara rectangular (hay 5)", "pq", "start", f' fill="{CALOR}"'))

    # caja de recuento y fórmula
    p.append('  <rect x="470" y="220" width="205" height="165" rx="8" class="caja"/>')
    p.append(texto(572, 246, "Recuento", "et", "middle"))
    p.append(texto(490, 270, "V = 10 vértices", "pq", "start"))
    p.append(texto(490, 290, "A = 15 aristas", "pq", "start"))
    p.append(texto(490, 310, "C = 7 caras (2 + 5)", "pq", "start"))
    p.append(texto(572, 340, "V − A + C = 2", "et", "middle"))
    p.append(texto(572, 364, "10 − 15 + 7 = 2 ✓", "et", "middle", f' fill="{AGUA_B}"'))

    escribe("poliedro-euler.svg", documento(
        ancho, alto,
        "Un prisma pentagonal y el teorema de Euler",
        "Un prisma pentagonal dibujado en perspectiva, formado por dos pentágonos, uno delante y otro detrás, unidos por cinco aristas laterales. El pentágono delantero se dibuja con relleno azul claro y línea continua; el pentágono trasero, más pequeño en apariencia por la perspectiva, se dibuja con línea discontinua gris para indicar que queda detrás. Cada una de las cinco caras laterales que unen ambos pentágonos es un rectángulo; una de ellas se resalta en naranja como ejemplo. Se han marcado con puntos los diez vértices del prisma: cinco en el pentágono delantero y cinco en el trasero. En total el prisma tiene 10 vértices, 15 aristas (5 en cada pentágono más 5 laterales) y 7 caras (2 pentagonales más 5 rectangulares). A la derecha se escribe el teorema de Euler, V menos A más C igual a 2, con los valores sustituidos: 10 menos 15 más 7 igual a 2.",
        "\n".join(p)), FIGURAS_MAT3)


def composicion_de_movimientos() -> None:
    """Encadena una traslación y un giro de 90° sobre un triángulo para mostrar la composición de movimientos."""
    ancho, alto = 700, 400
    p = []
    p.append(flecha_def("ejecomp", TINTA))
    p.append(texto(350, 24, "Traslación seguida de un giro de 90°", "tt"))

    # figura original
    p.append(f'  <polygon points="100,300 160,300 130,240" fill="none" stroke="{TINTA}" stroke-width="2.4"/>')
    p.append(f'  <circle cx="100" cy="300" r="4" fill="{TINTA}"/>')
    p.append(f'  <circle cx="160" cy="300" r="4" fill="{TINTA}"/>')
    p.append(f'  <circle cx="130" cy="240" r="4" fill="{TINTA}"/>')
    p.append(texto(92, 320, "A", "et", "end"))
    p.append(texto(168, 320, "B", "et", "start"))
    p.append(texto(130, 224, "C", "et", "middle"))
    p.append(texto(130, 336, "1. Figura original", "pq"))

    # vector de traslación
    p.append(flecha(112, 288, 242, 220, AGUA_B, "ejecomp", 2))
    p.append(texto(175, 240, "2. Traslación", "pq", "middle", f' fill="{AGUA_B}"'))

    # figura intermedia
    p.append(f'  <polygon points="250,220 310,220 280,160" fill="{AGUA_B}" fill-opacity="0.15" '
              f'stroke="{AGUA_B}" stroke-width="2.2" stroke-dasharray="6 4"/>')
    p.append(f'  <circle cx="250" cy="220" r="4" fill="{AGUA_B}"/>')
    p.append(f'  <circle cx="310" cy="220" r="4" fill="{AGUA_B}"/>')
    p.append(f'  <circle cx="280" cy="160" r="4" fill="{AGUA_B}"/>')
    p.append(texto(250, 206, "A′", "et", "middle", f' fill="{AGUA_B}"'))
    p.append(texto(322, 224, "B′", "et", "start", f' fill="{AGUA_B}"'))
    p.append(texto(272, 150, "C′", "et", "end", f' fill="{AGUA_B}"'))
    p.append(texto(280, 256, "3. Posición intermedia", "pq", "middle", f' fill="{AGUA_B}"'))

    # arco de giro
    p.append(f'  <path d="M264.4,191.3 A35,35 0 0,0 248.7,144.4" fill="none" stroke="{ORO}" stroke-width="2"/>')
    p.append(texto(215, 180, "4. Giro de 90° en O", "pq", "end", f' fill="{ORO}"'))
    p.append(f'  <line x1="285" y1="155" x2="330" y2="140" stroke="{SUAVE}" stroke-width="1.2"/>')
    p.append(texto(334, 140, "O = C′ = C″ (centro de giro)", "pq", "start", f' fill="{SUAVE}"'))

    # figura final
    p.append(f'  <polygon points="220,130 220,190 280,160" fill="{CALOR}" fill-opacity="0.18" stroke="{CALOR}" stroke-width="2.4"/>')
    p.append(f'  <circle cx="220" cy="130" r="4" fill="{CALOR}"/>')
    p.append(f'  <circle cx="220" cy="190" r="4" fill="{CALOR}"/>')
    p.append(f'  <circle cx="280" cy="160" r="4" fill="{CALOR}"/>')
    p.append(texto(206, 126, "A″", "et", "end", f' fill="{CALOR}"'))
    p.append(texto(206, 196, "B″", "et", "end", f' fill="{CALOR}"'))
    p.append(texto(220, 108, "5. Posición final", "pq", "middle", f' fill="{CALOR}"'))

    # leyenda
    p.append('  <rect x="460" y="220" width="215" height="120" rx="8" class="caja"/>')
    p.append(f'  <line x1="478" y1="244" x2="510" y2="244" stroke="{TINTA}" stroke-width="2.4"/>')
    p.append(texto(518, 248, "Original", "pq", "start"))
    p.append(f'  <line x1="478" y1="272" x2="510" y2="272" stroke="{AGUA_B}" stroke-width="2.2" stroke-dasharray="6 4"/>')
    p.append(texto(518, 276, "Tras la traslación", "pq", "start"))
    p.append(f'  <line x1="478" y1="300" x2="510" y2="300" stroke="{CALOR}" stroke-width="2.4"/>')
    p.append(texto(518, 304, "Tras el giro (resultado final)", "pq", "start"))
    p.append(texto(567, 326, "La composición equivale", "pq", "middle"))
    p.append(texto(567, 338, "a un único movimiento.", "pq", "middle"))

    escribe("composicion-de-movimientos.svg", documento(
        ancho, alto,
        "Composición de una traslación y un giro sobre un triángulo",
        "Un triángulo ABC en tres posiciones sucesivas, cada una en un color distinto. La primera, en negro con trazo continuo, es la figura original, con vértices A, B y C. Una flecha indica el primer movimiento, una traslación, que lleva la figura hasta una segunda posición, dibujada en azul con trazo discontinuo, con vértices A', B' y C'; el vértice C' pasa a ser, además, el centro del segundo movimiento. El segundo movimiento es un giro de 90 grados alrededor de ese punto, marcado con un pequeño arco, que lleva la figura azul hasta una tercera posición, dibujada en naranja con trazo continuo, con vértices A'', B'' y C''. El vértice C'' coincide exactamente con el centro de giro, por lo que no se desplaza en este segundo paso. El resultado final, el triángulo naranja, es la composición de los dos movimientos aplicados uno detrás del otro sobre la figura original en negro.",
        "\n".join(p)), FIGURAS_MAT3)


def histograma_variable_continua() -> None:
    """Dibuja un histograma sin huecos entre barras para representar una variable continua agrupada en intervalos."""
    ancho, alto = 700, 380
    p = []
    p.append(flecha_def("ejehist", TINTA))
    p.append(texto(350, 24, "Alturas de 20 plantas, agrupadas en intervalos de 10 cm", "tt"))

    # rejilla horizontal
    for y in (255, 190, 125, 60):
        p.append(f'  <line x1="100" y1="{y}" x2="580" y2="{y}" stroke="#e4e7eb" stroke-width="1"/>')

    # barras contiguas
    for x, y, h in ((100, 222.5, 97.5), (220, 125, 195), (340, 92.5, 227.5), (460, 190, 130)):
        p.append(f'  <rect x="{x}" y="{y}" width="120" height="{h}" fill="{AGUA_B}" fill-opacity="0.75" '
                  f'stroke="{TINTA}" stroke-width="1.8"/>')

    # valores sobre las barras
    for x, y, n in ((160, 214, "3"), (280, 117, "6"), (400, 84.5, "7"), (520, 182, "4")):
        p.append(texto(x, y, n, "num", "middle"))

    # ejes
    p.append(flecha(90, 320, 600, 320, TINTA, "ejehist", 1.8))
    p.append(flecha(100, 330, 100, 45, TINTA, "ejehist", 1.8))
    p.append(texto(610, 325, "Altura (cm)", "et", "start"))
    p.append(texto(35, 185, "Frecuencia", "et", "middle", ' transform="rotate(-90 35 185)"'))

    # etiquetas eje X: extremos de los intervalos
    for x, n in ((100, "140"), (220, "150"), (340, "160"), (460, "170"), (580, "180")):
        p.append(texto(x, 338, n, "num", "middle"))

    # etiquetas eje Y
    for y, n in ((324, "0"), (259, "2"), (194, "4"), (129, "6"), (64, "8")):
        p.append(texto(90, y, n, "num", "end"))

    p.append(texto(350, 362, "Sin huecos entre barras: la variable es continua, no discreta.", "pq"))

    escribe("histograma-variable-continua.svg", documento(
        ancho, alto,
        "Histograma de una variable continua agrupada en intervalos",
        "Un histograma con la altura en centímetros en el eje horizontal, dividido en cuatro intervalos de la misma amplitud, diez centímetros cada uno: de 140 a 150, de 150 a 160, de 160 a 170 y de 170 a 180. El eje vertical mide la frecuencia, de 0 a 8. Sobre cada intervalo se levanta una barra cuya altura es la frecuencia de ese intervalo, y las barras están pegadas unas a otras, sin ningún hueco entre ellas, porque la variable es continua. Las alturas de las barras son 3, 6, 7 y 4 plantas respectivamente, así que la barra más alta corresponde al intervalo de 160 a 170 centímetros.",
        "\n".join(p)), FIGURAS_MAT3)


def arbol_combinatoria() -> None:
    """Cuenta con un diagrama de árbol las variaciones de 3 elementos tomados de 2 en 2, con orden y sin repetir."""
    ancho, alto = 700, 400
    p = []
    p.append(texto(350, 22, "Elegir 2 de 3 elementos {A, B, C}, con orden y sin repetir", "tt"))

    # encabezados de nivel
    p.append(texto(260, 42, "1.ª elección: 3 posibilidades", "pq"))
    p.append(texto(480, 42, "2.ª elección: solo 2 (no se repite la 1.ª)", "pq"))

    # raíz
    p.append(f'  <circle cx="60" cy="200" r="4.5" fill="{TINTA}"/>')
    p.append(texto(45, 204, "Inicio", "pq", "end"))

    # nivel 1
    p.append(f'  <line x1="60" y1="200" x2="260" y2="80" stroke="{AGUA_B}" stroke-width="2"/>')
    p.append(f'  <line x1="60" y1="200" x2="260" y2="200" stroke="{CALOR}" stroke-width="2"/>')
    p.append(f'  <line x1="60" y1="200" x2="260" y2="320" stroke="{ORO}" stroke-width="2"/>')

    p.append(f'  <circle cx="260" cy="80" r="14" fill="{AGUA_B}" fill-opacity="0.2" stroke="{AGUA_B}" stroke-width="1.8"/>')
    p.append(texto(260, 85, "A", "et", "middle", f' fill="{AGUA_B}"'))
    p.append(f'  <circle cx="260" cy="200" r="14" fill="{CALOR}" fill-opacity="0.2" stroke="{CALOR}" stroke-width="1.8"/>')
    p.append(texto(260, 205, "B", "et", "middle", f' fill="{CALOR}"'))
    p.append(f'  <circle cx="260" cy="320" r="14" fill="{ORO}" fill-opacity="0.2" stroke="{ORO}" stroke-width="1.8"/>')
    p.append(texto(260, 325, "C", "et", "middle", f' fill="{ORO}"'))

    # nivel 2, desde A
    p.append(f'  <line x1="274" y1="80" x2="480" y2="50" stroke="{AGUA_B}" stroke-width="1.8"/>')
    p.append(f'  <line x1="274" y1="80" x2="480" y2="110" stroke="{AGUA_B}" stroke-width="1.8"/>')
    p.append(texto(480, 46, "B", "et", "middle", f' fill="{AGUA_B}"'))
    p.append(texto(480, 106, "C", "et", "middle", f' fill="{AGUA_B}"'))
    p.append(texto(565, 46, "(A, B)", "pq", "start"))
    p.append(texto(565, 106, "(A, C)", "pq", "start"))

    # nivel 2, desde B
    p.append(f'  <line x1="274" y1="200" x2="480" y2="170" stroke="{CALOR}" stroke-width="1.8"/>')
    p.append(f'  <line x1="274" y1="200" x2="480" y2="230" stroke="{CALOR}" stroke-width="1.8"/>')
    p.append(texto(480, 166, "A", "et", "middle", f' fill="{CALOR}"'))
    p.append(texto(480, 226, "C", "et", "middle", f' fill="{CALOR}"'))
    p.append(texto(565, 166, "(B, A)", "pq", "start"))
    p.append(texto(565, 226, "(B, C)", "pq", "start"))

    # nivel 2, desde C
    p.append(f'  <line x1="274" y1="320" x2="480" y2="290" stroke="{ORO}" stroke-width="1.8"/>')
    p.append(f'  <line x1="274" y1="320" x2="480" y2="350" stroke="{ORO}" stroke-width="1.8"/>')
    p.append(texto(480, 286, "A", "et", "middle", f' fill="{ORO}"'))
    p.append(texto(480, 346, "B", "et", "middle", f' fill="{ORO}"'))
    p.append(texto(565, 286, "(C, A)", "pq", "start"))
    p.append(texto(565, 346, "(C, B)", "pq", "start"))

    p.append(texto(350, 384, "6 caminos en total: V₃,₂ = 3 × 2 = 6", "et"))

    escribe("arbol-combinatoria.svg", documento(
        ancho, alto,
        "Diagrama de árbol para elegir 2 de 3 elementos, con orden y sin repetir",
        "Un diagrama de árbol que cuenta las formas de elegir dos elementos, con orden, de un conjunto de tres letras: A, B y C, sin poder repetir ninguna. Desde el punto de inicio salen tres ramas, una por cada letra posible en primer lugar: A, B y C. Desde cada una de esas tres ramas salen solo dos ramas más, correspondientes a las dos letras que quedan disponibles para el segundo lugar, porque la letra ya elegida en el primer nivel no puede repetirse. Así, desde A salen ramas hacia B y hacia C; desde B salen ramas hacia A y hacia C; y desde C salen ramas hacia A y hacia B. Cada uno de los seis caminos completos del árbol termina en una pareja ordenada distinta: (A,B), (A,C), (B,A), (B,C), (C,A) y (C,B). En total hay 3 por 2 igual a 6 caminos, que es el resultado de la variación de 3 elementos tomados de 2 en 2.",
        "\n".join(p)), FIGURAS_MAT3)


# --- Matemáticas · 4º ESO (opción A) --------------------------------------

def recta_real_intervalos_4a() -> None:
    """Cuatro intervalos numéricos (cerrado, abierto, semiabierto y semirrecta) representados sobre la recta real."""
    ancho, alto = 720, 320
    p = []
    p.append(flecha_def("flecharecta", TINTA))
    p.append(flecha_def("flechaD", AGUA_B))

    # recta real
    p.append(f'  <line x1="30" y1="250" x2="690" y2="250" stroke="{TINTA}" stroke-width="1.8"\n'
              f'        marker-start="url(#flecharecta)" marker-end="url(#flecharecta)"/>')

    # marcas y numeros
    marcas = [
        (60, "−6"), (110, "−5"), (160, "−4"), (210, "−3"), (260, "−2"),
        (310, "−1"), (360, "0"), (410, "1"), (460, "2"), (510, "3"),
        (560, "4"), (610, "5"), (660, "6"),
    ]
    for x, etiqueta in marcas:
        p.append(f'  <line x1="{x}" y1="245" x2="{x}" y2="255" stroke="{TINTA}" stroke-width="1.4"/>')
        p.append(texto(x, 272, etiqueta, "num"))

    # A: cerrado [-4,-1]
    p.append(f'  <line x1="160" y1="210" x2="310" y2="210" stroke="{AGUA_B}" stroke-width="4"/>')
    p.append(f'  <circle cx="160" cy="210" r="6" fill="{AGUA_B}"/>')
    p.append(f'  <circle cx="310" cy="210" r="6" fill="{AGUA_B}"/>')
    p.append(texto(235, 198, "A = [−4, −1]", extra=f' fill="{AGUA_B}"'))

    # B: abierto (-1,2)
    p.append(f'  <line x1="310" y1="170" x2="460" y2="170" stroke="{CALOR}" stroke-width="4"/>')
    p.append(f'  <circle cx="310" cy="170" r="6" fill="#ffffff" stroke="{CALOR}" stroke-width="2.4"/>')
    p.append(f'  <circle cx="460" cy="170" r="6" fill="#ffffff" stroke="{CALOR}" stroke-width="2.4"/>')
    p.append(texto(385, 158, "B = (−1, 2)", extra=f' fill="{CALOR}"'))

    # C: semiabierto [0,4)
    p.append(f'  <line x1="360" y1="130" x2="560" y2="130" stroke="{ORO}" stroke-width="4"/>')
    p.append(f'  <circle cx="360" cy="130" r="6" fill="{ORO}"/>')
    p.append(f'  <circle cx="560" cy="130" r="6" fill="#ffffff" stroke="{ORO}" stroke-width="2.4"/>')
    p.append(texto(460, 118, "C = [0, 4)", extra=f' fill="{ORO}"'))

    # D: semirrecta [3, +infinito)
    p.append(flecha(510, 90, 670, 90, AGUA_B, "flechaD", 4, "6 4"))
    p.append(f'  <circle cx="510" cy="90" r="6" fill="{AGUA_B}"/>')
    p.append(texto(585, 78, "D = [3, +∞)", extra=f' fill="{AGUA_B}"'))

    p.extend(pie_figura(360, 300, [
        "Círculo relleno: el extremo se incluye. Círculo vacío: el extremo no se incluye.",
    ]))

    escribe("recta-real-intervalos.svg", documento(
        ancho, alto,
        "Cuatro intervalos representados sobre la recta real",
        "Una recta numérica horizontal graduada de menos seis a seis, con una flecha en cada extremo. Sobre ella, "
        "a distintas alturas y colores, se representan cuatro intervalos. El intervalo A, en azul, va de menos "
        "cuatro a menos uno con un segmento y un círculo relleno en cada extremo: es el intervalo cerrado A igual "
        "a corchete menos cuatro, menos uno, corchete, que incluye ambos extremos. El intervalo B, en naranja, va "
        "de menos uno a dos con círculos vacíos en ambos extremos: es el intervalo abierto B igual a paréntesis "
        "menos uno, dos, paréntesis, que no incluye ninguno de los dos extremos. El intervalo C, en dorado, va de "
        "cero a cuatro con un círculo relleno en el cero y un círculo vacío en el cuatro: es el intervalo "
        "semiabierto C igual a corchete cero, cuatro, paréntesis, que incluye el cero pero no el cuatro. El "
        "intervalo D, en azul con trazo discontinuo, empieza en el tres con un círculo relleno y continúa con una "
        "flecha hacia la derecha sin final: es la semirrecta D igual a corchete tres, más infinito, paréntesis, "
        "que incluye el tres y continúa indefinidamente. Al pie se explica que un círculo relleno indica que ese "
        "extremo se incluye en el intervalo, y un círculo vacío indica que no se incluye.",
        "\n".join(p)), FIGURAS_MAT4A)


def sistema_inecuaciones_dos_variables() -> None:
    """Solución gráfica de un sistema de dos inecuaciones lineales con dos variables como intersección de semiplanos."""
    ancho, alto = 720, 490
    p = []
    p.append(flecha_def("flechasist", TINTA))

    # rejilla
    p.append('  <g stroke="#e4e7eb" stroke-width="1">\n'
              '    <line x1="46" y1="24" x2="46" y2="444"/>\n'
              '    <line x1="88" y1="24" x2="88" y2="444"/>\n'
              '    <line x1="130" y1="24" x2="130" y2="444"/>\n'
              '    <line x1="172" y1="24" x2="172" y2="444"/>\n'
              '    <line x1="214" y1="24" x2="214" y2="444"/>\n'
              '    <line x1="256" y1="24" x2="256" y2="444"/>\n'
              '    <line x1="298" y1="24" x2="298" y2="444"/>\n'
              '    <line x1="340" y1="24" x2="340" y2="444"/>\n'
              '    <line x1="382" y1="24" x2="382" y2="444"/>\n'
              '    <line x1="424" y1="24" x2="424" y2="444"/>\n'
              '    <line x1="466" y1="24" x2="466" y2="444"/>\n'
              '    <line x1="508" y1="24" x2="508" y2="444"/>\n'
              '    <line x1="550" y1="24" x2="550" y2="444"/>\n'
              '    <line x1="46" y1="24" x2="550" y2="24"/>\n'
              '    <line x1="46" y1="66" x2="550" y2="66"/>\n'
              '    <line x1="46" y1="108" x2="550" y2="108"/>\n'
              '    <line x1="46" y1="150" x2="550" y2="150"/>\n'
              '    <line x1="46" y1="192" x2="550" y2="192"/>\n'
              '    <line x1="46" y1="234" x2="550" y2="234"/>\n'
              '    <line x1="46" y1="276" x2="550" y2="276"/>\n'
              '    <line x1="46" y1="318" x2="550" y2="318"/>\n'
              '    <line x1="46" y1="360" x2="550" y2="360"/>\n'
              '    <line x1="46" y1="402" x2="550" y2="402"/>\n'
              '    <line x1="46" y1="444" x2="550" y2="444"/>\n'
              '  </g>')

    # semiplano 1: x+y<=8 (contiene el origen)
    p.append(f'  <polygon points="46,24 130,24 550,444 46,444" fill="{AGUA_B}" fill-opacity="0.22"/>')
    # semiplano 2: y>=2x-10 (contiene el origen)
    p.append(f'  <polygon points="46,24 508,24 298,444 46,444" fill="{CALOR}" fill-opacity="0.22"/>')

    # contorno grueso de la solucion del sistema (interseccion)
    p.append(f'  <polygon points="46,24 130,24 382,276 298,444 46,444"\n'
              f'           fill="none" stroke="{ORO}" stroke-width="3.6" stroke-linejoin="round"/>')

    # rectas frontera
    p.append(f'  <line x1="130" y1="24" x2="550" y2="444" stroke="{AGUA_B}" stroke-width="3"/>')
    p.append(f'  <line x1="298" y1="444" x2="508" y2="24" stroke="{CALOR}" stroke-width="3"/>')

    # ejes
    p.append(flecha(36, 360, 600, 360, TINTA, "flechasist", 1.8))
    p.append(flecha(130, 454, 130, 14, TINTA, "flechasist", 1.8))
    p.append(texto(612, 365, "X"))
    p.append(texto(130, 8, "Y"))
    p.append(texto(120, 376, "O", "num", "end"))

    # numeros en los ejes (cada 2 unidades)
    p.append(texto(46, 378, "−2", "num"))
    p.append(texto(214, 378, "2", "num"))
    p.append(texto(298, 378, "4", "num"))
    p.append(texto(382, 378, "6", "num"))
    p.append(texto(466, 378, "8", "num"))
    p.append(texto(550, 378, "10", "num"))
    p.append(texto(115, 448, "−2", "num", "end"))
    p.append(texto(115, 322, "2", "num", "end"))
    p.append(texto(115, 238, "4", "num", "end"))
    p.append(texto(115, 154, "6", "num", "end"))
    p.append(texto(115, 70, "8", "num", "end"))

    # punto de corte
    p.append(f'  <circle cx="382" cy="276" r="5" fill="{TINTA}"/>')
    p.append(texto(392, 270, "(6, 2)", "pq", "start"))

    # etiquetas de las rectas
    p.append(texto(240, 100, "x + y = 8", "et", "start", f' fill="{AGUA_B}"'))
    p.append(texto(470, 100, "y = 2x − 10", "et", "end", f' fill="{CALOR}"'))

    # etiquetas de los semiplanos
    p.append(texto(466, 396, "x + y ≤ 8", "pq", extra=f' fill="{AGUA_B}"'))
    p.append(texto(214, 60, "y ≥ 2x − 10", "pq", extra=f' fill="{CALOR}"'))

    # etiqueta de la solucion del sistema
    p.append(texto(214, 336, "Solución del", "tt", extra=f' fill="{ORO}"'))
    p.append(texto(214, 356, "sistema", "tt", extra=f' fill="{ORO}"'))

    p.extend(pie_figura(360, 476, [
        "La zona con contorno dorado grueso cumple las dos inecuaciones a la vez.",
    ]))

    escribe("sistema-inecuaciones-dos-variables.svg", documento(
        ancho, alto,
        "La solución de un sistema de dos inecuaciones con dos variables",
        "Un plano cartesiano con dos rectas frontera. La recta azul es x más y igual a 8, y su semiplano solución "
        "(x más y menor o igual que 8) es el que contiene el origen, sombreado en azul translúcido: ocupa la "
        "parte inferior izquierda del plano. La recta naranja es y igual a dos x menos diez, y su semiplano "
        "solución (y mayor o igual que dos x menos diez) también contiene el origen, sombreado en naranja "
        "translúcido: ocupa la parte superior izquierda. Ambas rectas se cortan en el punto (6, 2). La zona donde "
        "se superponen los dos sombreados, con un contorno dorado grueso, es la solución del sistema formado por "
        "las dos inecuaciones a la vez: una región en forma de cuña que contiene el origen, limitada arriba por "
        "un tramo de la recta azul, a la derecha por el punto de corte de las dos rectas, abajo por un tramo de "
        "la recta naranja, y a la izquierda se extiende sin límite. Fuera de esa zona común, cada color aparece "
        "por separado allí donde solo se cumple una de las dos inecuaciones.",
        "\n".join(p)), FIGURAS_MAT4A)


def tipos_discontinuidad() -> None:
    """Los tres tipos de discontinuidad de una función en un punto: evitable, de salto finito y de salto infinito."""
    ancho, alto = 760, 300
    p = []
    p.append(flecha_def("flechadisc", TINTA))

    # PANEL 1: evitable
    p.append('  <g transform="translate(20,30)">')
    p.append(texto(100, 10, "Evitable", "tt", extra=f' fill="{AGUA_B}"'))
    p.append(flecha(10, 210, 190, 210, TINTA, "flechadisc", 1.6))
    p.append(f'    <line x1="100" y1="22" x2="100" y2="215" stroke="{BORDE}" stroke-width="1.4" stroke-dasharray="4 3"/>')
    p.append(texto(100, 228, "a", "num"))
    p.append(f'    <path d="M 15,180 Q 55,100 95,65" fill="none" stroke="{AGUA_B}" stroke-width="2.6"/>')
    p.append(f'    <path d="M 105,65 Q 145,100 185,180" fill="none" stroke="{AGUA_B}" stroke-width="2.6"/>')
    p.append(f'    <line x1="100" y1="70" x2="100" y2="135" stroke="{AGUA_B}" stroke-width="1.4" stroke-dasharray="3 3"/>')
    p.append(f'    <circle cx="100" cy="60" r="5.5" fill="#ffffff" stroke="{AGUA_B}" stroke-width="2.4"/>')
    p.append(f'    <circle cx="100" cy="140" r="5.5" fill="{AGUA_B}"/>')
    p.append(texto(112, 52, "límite", "pq", "start", f' fill="{AGUA_B}"'))
    p.append(texto(112, 144, "f(a)", "pq", "start", f' fill="{AGUA_B}"'))
    p.append(texto(100, 250, "el límite existe; f(a) vale otra cosa", "pq"))
    p.append('  </g>')

    # PANEL 2: salto finito
    p.append('  <g transform="translate(280,30)">')
    p.append(texto(100, 10, "Salto finito", "tt", extra=f' fill="{CALOR}"'))
    p.append(flecha(10, 210, 190, 210, TINTA, "flechadisc", 1.6))
    p.append(f'    <line x1="100" y1="22" x2="100" y2="215" stroke="{BORDE}" stroke-width="1.4" stroke-dasharray="4 3"/>')
    p.append(texto(100, 228, "a", "num"))
    p.append(f'    <path d="M 15,190 Q 55,150 95,125" fill="none" stroke="{CALOR}" stroke-width="2.6"/>')
    p.append(f'    <path d="M 105,55 Q 145,45 185,30" fill="none" stroke="{CALOR}" stroke-width="2.6"/>')
    p.append(f'    <circle cx="100" cy="122" r="5.5" fill="#ffffff" stroke="{CALOR}" stroke-width="2.4"/>')
    p.append(f'    <circle cx="100" cy="55" r="5.5" fill="{CALOR}"/>')
    p.append(texto(30, 140, "límite − ", "pq", "start", f' fill="{CALOR}"'))
    p.append(texto(112, 48, "límite +", "pq", "start", f' fill="{CALOR}"'))
    p.append(texto(100, 250, "límites laterales finitos, pero distintos", "pq"))
    p.append('  </g>')

    # PANEL 3: salto infinito
    p.append('  <g transform="translate(540,30)">')
    p.append(texto(100, 10, "Salto infinito", "tt", extra=f' fill="{ORO}"'))
    p.append(flecha(10, 210, 190, 210, TINTA, "flechadisc", 1.6))
    p.append(f'    <line x1="100" y1="14" x2="100" y2="218" stroke="{ORO}" stroke-width="1.6" stroke-dasharray="4 3"/>')
    p.append(texto(100, 228, "a", "num"))
    p.append(f'    <path d="M 15,110 Q 60,130 96,208" fill="none" stroke="{ORO}" stroke-width="2.6"/>')
    p.append(f'    <path d="M 104,20 Q 140,60 185,140" fill="none" stroke="{ORO}" stroke-width="2.6"/>')
    p.append(texto(108, 26, "+∞", "pq", "start", f' fill="{ORO}"'))
    p.append(texto(55, 204, "−∞", "pq", extra=f' fill="{ORO}"'))
    p.append(texto(100, 250, "un límite lateral es infinito: asíntota", "pq"))
    p.append('  </g>')

    escribe("tipos-discontinuidad.svg", documento(
        ancho, alto,
        "Los tres tipos de discontinuidad en un punto x = a",
        "Tres gráficas pequeñas, una junto a otra, cada una centrada en un punto x igual a a marcado con una "
        "línea vertical de puntos. La primera, en azul, muestra una discontinuidad evitable: la curva se acerca "
        "por ambos lados a un mismo valor, marcado con un círculo hueco porque ahí falta o difiere el valor real "
        "de la función, mientras que un círculo relleno más abajo, en la misma vertical, señala el valor que "
        "realmente toma f en a. La segunda, en naranja, muestra una discontinuidad de salto finito: la curva de "
        "la izquierda se acerca a un valor con un círculo hueco, y la curva de la derecha arranca en un valor "
        "claramente más alto con un círculo relleno; hay un salto entre ambos, pero los dos valores son finitos. "
        "La tercera, en dorado, muestra una discontinuidad de salto infinito: la línea vertical de puntos es "
        "ahora una asíntota vertical, la rama de la izquierda se hunde hacia abajo sin límite (menos infinito) al "
        "acercarse a a, y la rama de la derecha sale disparada hacia arriba sin límite (más infinito) justo "
        "después de a.",
        "\n".join(p)), FIGURAS_MAT4A)


def funcion_a_trozos() -> None:
    """Una función definida a trozos con un tramo recto y un tramo curvo que cambian en x = 2."""
    ancho, alto = 620, 520
    p = []
    p.append(flecha_def("flechatrozos", TINTA))

    # rejilla
    p.append('  <g stroke="#e4e7eb" stroke-width="1">\n'
              '    <line x1="20" y1="10" x2="20" y2="460"/>\n'
              '    <line x1="65" y1="10" x2="65" y2="460"/>\n'
              '    <line x1="110" y1="10" x2="110" y2="460"/>\n'
              '    <line x1="155" y1="10" x2="155" y2="460"/>\n'
              '    <line x1="200" y1="10" x2="200" y2="460"/>\n'
              '    <line x1="245" y1="10" x2="245" y2="460"/>\n'
              '    <line x1="290" y1="10" x2="290" y2="460"/>\n'
              '    <line x1="335" y1="10" x2="335" y2="460"/>\n'
              '    <line x1="380" y1="10" x2="380" y2="460"/>\n'
              '    <line x1="425" y1="10" x2="425" y2="460"/>\n'
              '    <line x1="470" y1="10" x2="470" y2="460"/>\n'
              '    <line x1="515" y1="10" x2="515" y2="460"/>\n'
              '    <line x1="20" y1="10" x2="515" y2="10"/>\n'
              '    <line x1="20" y1="55" x2="515" y2="55"/>\n'
              '    <line x1="20" y1="100" x2="515" y2="100"/>\n'
              '    <line x1="20" y1="145" x2="515" y2="145"/>\n'
              '    <line x1="20" y1="190" x2="515" y2="190"/>\n'
              '    <line x1="20" y1="235" x2="515" y2="235"/>\n'
              '    <line x1="20" y1="280" x2="515" y2="280"/>\n'
              '    <line x1="20" y1="325" x2="515" y2="325"/>\n'
              '    <line x1="20" y1="370" x2="515" y2="370"/>\n'
              '    <line x1="20" y1="415" x2="515" y2="415"/>\n'
              '    <line x1="20" y1="460" x2="515" y2="460"/>\n'
              '  </g>')

    # linea de cambio de tramo
    p.append(f'  <line x1="290" y1="10" x2="290" y2="460" stroke="{BORDE}" stroke-width="1.6" stroke-dasharray="5 4"/>')

    # ejes
    p.append(flecha(10, 280, 545, 280, TINTA, "flechatrozos", 1.8))
    p.append(flecha(200, 475, 200, 5, TINTA, "flechatrozos", 1.8))
    p.append(texto(557, 285, "X"))
    p.append(texto(200, 0, "Y", extra=' dy="12"'))
    p.append(texto(190, 296, "O", "num", "end"))

    # numeros clave
    p.append(texto(20, 298, "−4", "num"))
    p.append(texto(290, 298, "2", "num"))
    p.append(texto(470, 298, "6", "num"))
    p.append(texto(185, 330, "−1", "num", "end"))
    p.append(texto(185, 150, "3", "num", "end"))
    p.append(texto(185, 60, "5", "num", "end"))
    p.append(texto(185, 420, "−3", "num", "end"))

    # tramo 1: recto, x<=2
    p.append(f'  <path d="M 20,325 L 290,55" fill="none" stroke="{AGUA_B}" stroke-width="3.2"/>')

    # tramo 2: curvo, x>2
    p.append(f'  <path d="M 290,55 Q 420,55 470,415" fill="none" stroke="{CALOR}" stroke-width="3.2"/>')

    # punto de cambio: pertenece al tramo 1
    p.append(f'  <circle cx="290" cy="55" r="6" fill="{AGUA_B}"/>')

    p.append(texto(290, 480, "x = 2", "num"))

    # etiquetas de los tramos
    p.append(texto(60, 240, "tramo 1: x ≤ 2", "et", "start", f' fill="{AGUA_B}"'))
    p.append(texto(360, 185, "tramo 2: x &gt; 2", "et", "start", f' fill="{CALOR}"'))

    p.extend(pie_figura(310, 500, [
        "La fórmula cambia justo en x = 2: antes es una recta, después una curva.",
    ]))

    escribe("funcion-a-trozos.svg", documento(
        ancho, alto,
        "Una función definida a trozos, con un tramo recto y un tramo curvo",
        "Un plano cartesiano con la gráfica de una función a trozos. Para x menor o igual que 2, en azul, la "
        "gráfica es un tramo recto (una línea) que sube desde el punto menos cuatro, menos uno, hasta el punto "
        "dos, cinco. En ese punto (2, 5), marcado con un círculo relleno porque x igual a 2 pertenece a este "
        "primer tramo, la fórmula cambia. Para x mayor que 2, en naranja, la gráfica es un tramo curvo (una "
        "parábola que se abre hacia abajo) que baja desde ese mismo punto hasta, aproximadamente, el punto seis, "
        "menos tres. Una línea vertical de puntos en x igual a 2 marca el punto exacto donde la fórmula deja de "
        "ser la recta y pasa a ser la curva. Debajo del eje X se indica el intervalo de validez de cada tramo: "
        "\"tramo 1: x menor o igual que 2\" en azul, y \"tramo 2: x mayor que 2\" en naranja.",
        "\n".join(p)), FIGURAS_MAT4A)


def pendiente_como_tangente() -> None:
    """La pendiente de una recta como cociente de catetos, igual a la tangente del ángulo de inclinación."""
    ancho, alto = 620, 460
    p = []
    p.append(flecha_def("flechapte", TINTA))

    # rejilla
    p.append('  <g stroke="#e4e7eb" stroke-width="1">\n'
              '    <line x1="50" y1="10" x2="50" y2="410"/>\n'
              '    <line x1="90" y1="10" x2="90" y2="410"/>\n'
              '    <line x1="130" y1="10" x2="130" y2="410"/>\n'
              '    <line x1="170" y1="10" x2="170" y2="410"/>\n'
              '    <line x1="210" y1="10" x2="210" y2="410"/>\n'
              '    <line x1="250" y1="10" x2="250" y2="410"/>\n'
              '    <line x1="290" y1="10" x2="290" y2="410"/>\n'
              '    <line x1="330" y1="10" x2="330" y2="410"/>\n'
              '    <line x1="370" y1="10" x2="370" y2="410"/>\n'
              '    <line x1="50" y1="10" x2="370" y2="10"/>\n'
              '    <line x1="50" y1="50" x2="370" y2="50"/>\n'
              '    <line x1="50" y1="90" x2="370" y2="90"/>\n'
              '    <line x1="50" y1="130" x2="370" y2="130"/>\n'
              '    <line x1="50" y1="170" x2="370" y2="170"/>\n'
              '    <line x1="50" y1="210" x2="370" y2="210"/>\n'
              '    <line x1="50" y1="250" x2="370" y2="250"/>\n'
              '    <line x1="50" y1="290" x2="370" y2="290"/>\n'
              '    <line x1="50" y1="330" x2="370" y2="330"/>\n'
              '    <line x1="50" y1="370" x2="370" y2="370"/>\n'
              '    <line x1="50" y1="410" x2="370" y2="410"/>\n'
              '  </g>')

    # ejes
    p.append(flecha(40, 330, 410, 330, TINTA, "flechapte", 1.8))
    p.append(flecha(170, 425, 170, 5, TINTA, "flechapte", 1.8))
    p.append(texto(422, 335, "X"))
    p.append(texto(170, 0, "Y", extra=' dy="12"'))
    p.append(texto(160, 345, "O", "num", "end"))

    # recta y = 2x + 3
    p.append(f'  <line x1="70" y1="410" x2="270" y2="10" stroke="{AGUA_B}" stroke-width="3.2"/>')
    p.append(texto(280, 30, "y = 2x + 3", "et", "start", f' fill="{AGUA_B}"'))

    # triangulo de catetos punteados sobre la recta
    p.append(f'  <line x1="170" y1="210" x2="210" y2="210" stroke="{CALOR}" stroke-width="2.2" stroke-dasharray="5 4"/>')
    p.append(f'  <line x1="210" y1="210" x2="210" y2="130" stroke="{CALOR}" stroke-width="2.2" stroke-dasharray="5 4"/>')
    p.append(texto(190, 228, "1", "pq", extra=f' fill="{CALOR}"'))
    p.append(texto(224, 174, "2", "pq", "start", f' fill="{CALOR}"'))
    p.append(f'  <rect x="203" y="203" width="7" height="7" fill="none" stroke="{CALOR}" stroke-width="1.4"/>')

    # arco del angulo alfa en el corte con el eje X
    p.append(f'  <path d="M 150,330 A 40 40 0 0 0 128,294" fill="none" stroke="{ORO}" stroke-width="2.2"/>')
    p.append(texto(147, 308, "α", "et", "start", f' fill="{ORO}"'))
    p.append(f'  <circle cx="110" cy="330" r="3.6" fill="{TINTA}"/>')

    # numeros clave
    p.append(texto(50, 343, "−3", "num"))
    p.append(texto(110, 343, "−1,5", "num"))
    p.append(texto(210, 343, "1", "num"))
    p.append(texto(155, 215, "3", "num", "end"))
    p.append(texto(155, 135, "5", "num", "end"))

    p.append(texto(410, 90, "m = tan α = 2", "tt", "end", f' fill="{TINTA}"'))
    p.extend(pie_figura(310, 440, [
        "El cociente entre los dos catetos (2 entre 1) es la pendiente, y también la tangente de α.",
    ]))

    escribe("pendiente-como-tangente.svg", documento(
        ancho, alto,
        "La pendiente de una recta es la tangente de su ángulo de inclinación",
        "Un plano cartesiano con la recta y igual a dos x más tres, que corta al eje X en el punto menos uno coma "
        "cinco. En ese punto se marca, con un arco, el ángulo alfa que la recta forma con el sentido positivo del "
        "eje X. Apoyado sobre la propia recta, entre los puntos (0, 3) y (1, 5), hay un triángulo rectángulo de "
        "catetos punteados: el cateto horizontal, de longitud 1, va de (0, 3) a (1, 3); el cateto vertical, de "
        "longitud 2, va de (1, 3) a (1, 5); la hipotenusa de ese triángulo es el propio tramo de la recta entre "
        "esos dos puntos. El cociente entre el cateto vertical y el horizontal, dos entre uno, es la pendiente de "
        "la recta, y coincide exactamente con la tangente del ángulo alfa marcado en el eje X: m es igual a la "
        "tangente de alfa, igual a dos.",
        "\n".join(p)), FIGURAS_MAT4A)


def diagrama_dispersion_recta_regresion() -> None:
    """Nube de puntos con su recta de regresión, distinguiendo interpolación fiable de extrapolación no fiable."""
    ancho, alto = 660, 460
    p = []
    p.append(flecha_def("flechadisp", TINTA))

    # zonas de fondo
    p.append(f'  <rect x="80" y="40" width="45" height="360" fill="{CALOR}" fill-opacity="0.12"/>')
    p.append(f'  <rect x="125" y="40" width="225" height="360" fill="{AGUA_B}" fill-opacity="0.12"/>')
    p.append(f'  <rect x="350" y="40" width="270" height="360" fill="{CALOR}" fill-opacity="0.12"/>')

    # limites del rango observado
    p.append(f'  <line x1="125" y1="40" x2="125" y2="400" stroke="{BORDE}" stroke-width="1.4" stroke-dasharray="5 4"/>')
    p.append(f'  <line x1="350" y1="40" x2="350" y2="400" stroke="{BORDE}" stroke-width="1.4" stroke-dasharray="5 4"/>')

    # rejilla
    p.append('  <g stroke="#e4e7eb" stroke-width="1">\n'
              '    <line x1="170" y1="40" x2="170" y2="400"/>\n'
              '    <line x1="260" y1="40" x2="260" y2="400"/>\n'
              '    <line x1="440" y1="40" x2="440" y2="400"/>\n'
              '    <line x1="530" y1="40" x2="530" y2="400"/>\n'
              '    <line x1="80" y1="340" x2="620" y2="340"/>\n'
              '    <line x1="80" y1="280" x2="620" y2="280"/>\n'
              '    <line x1="80" y1="220" x2="620" y2="220"/>\n'
              '    <line x1="80" y1="160" x2="620" y2="160"/>\n'
              '    <line x1="80" y1="100" x2="620" y2="100"/>\n'
              '  </g>')

    # ejes
    p.append(flecha(70, 400, 635, 400, TINTA, "flechadisp", 1.8))
    p.append(flecha(80, 415, 80, 25, TINTA, "flechadisp", 1.8))
    p.append(texto(647, 405, "x"))
    p.append(texto(80, 16, "y"))
    p.append(texto(70, 413, "O", "num", "end"))

    # numeros de los ejes
    p.append(texto(80, 418, "0", "num"))
    p.append(texto(170, 418, "2", "num"))
    p.append(texto(260, 418, "4", "num"))
    p.append(texto(350, 418, "6", "num"))
    p.append(texto(440, 418, "8", "num"))
    p.append(texto(530, 418, "10", "num"))
    p.append(texto(620, 418, "12", "num"))
    p.append(texto(70, 404, "0", "num", "end"))
    p.append(texto(70, 344, "3", "num", "end"))
    p.append(texto(70, 284, "6", "num", "end"))
    p.append(texto(70, 224, "9", "num", "end"))
    p.append(texto(70, 164, "12", "num", "end"))
    p.append(texto(70, 104, "15", "num", "end"))
    p.append(texto(70, 44, "18", "num", "end"))

    # recta de regresion
    p.append(f'  <line x1="80" y1="360" x2="620" y2="72" stroke="{ORO}" stroke-width="3"/>')
    p.append(texto(470, 150, "y = 1,2x + 2", "et", "start", f' fill="{ORO}"'))

    # nube de puntos
    p.append(f'  <circle cx="125" cy="340" r="6.5" fill="{AGUA_B}"/>')
    p.append(f'  <circle cx="170" cy="320" r="6.5" fill="{AGUA_B}"/>')
    p.append(f'  <circle cx="215" cy="300" r="6.5" fill="{AGUA_B}"/>')
    p.append(f'  <circle cx="260" cy="280" r="6.5" fill="{AGUA_B}"/>')
    p.append(f'  <circle cx="305" cy="260" r="6.5" fill="{AGUA_B}"/>')
    p.append(f'  <circle cx="350" cy="220" r="6.5" fill="{AGUA_B}"/>')

    # prediccion fiable (interpolacion), x=3
    p.append(f'  <circle cx="215" cy="288" r="6" fill="#ffffff" stroke="{ORO}" stroke-width="2.4"/>')
    p.append(texto(228, 284, "predicción a 3 h: 5,6 (fiable)", "pq", "start", f' fill="{ORO}"'))

    # prediccion no fiable (extrapolacion), x=12
    p.append(f'  <circle cx="597" cy="84" r="6" fill="#ffffff" stroke="{ORO}" stroke-width="2.4"/>')
    p.append(texto(588, 72, "predicción a 12 h: 16,4", "pq", "end", f' fill="{ORO}"'))
    p.append(texto(588, 58, "(no fiable)", "pq", "end", f' fill="{ORO}"'))

    # etiquetas de zona
    p.append(texto(237, 382, "datos observados", "et", extra=f' fill="{AGUA_B}"'))
    p.append(texto(237, 398, "(interpolación)", "pq", extra=f' fill="{AGUA_B}"'))
    p.append(texto(485, 382, "extrapolación", "et", extra=f' fill="{CALOR}"'))

    p.extend(pie_figura(330, 440, [
        "x: horas de estudio semanales · y: nota del examen",
    ]))

    escribe("diagrama-dispersion-recta-regresion.svg", documento(
        ancho, alto,
        "Nube de puntos, recta de regresión, interpolación y extrapolación",
        "Un diagrama de dispersión con seis puntos que muestran una tendencia claramente creciente: las parejas "
        "(1,3), (2,4), (3,5), (4,6), (5,7) y (6,9), donde el eje X son las horas de estudio semanales y el eje Y "
        "es la nota del examen. Sobre la nube se ha dibujado, en dorado, la recta de regresión y igual a uno coma "
        "dos x más dos. El fondo del gráfico está dividido en dos zonas: una zona azul clara, entre x igual a 1 y "
        "x igual a 6, que cubre el rango de los datos observados y está etiquetada \"datos observados "
        "(interpolación)\"; y una zona naranja clara, fuera de ese rango (incluido el tramo de x igual a 6 en "
        "adelante), etiquetada \"extrapolación\". Dentro de la zona de interpolación se marca con un círculo "
        "hueco dorado la predicción de la recta para tres horas de estudio (nota 5,6), muy cercana al dato real "
        "de nota 5, señalada como predicción fiable. En la zona de extrapolación, mucho más allá de los datos, se "
        "marca con otro círculo hueco dorado la predicción de la recta para doce horas de estudio (nota 16,4), "
        "señalada como predicción no fiable, ya que se aleja mucho del rango observado y da una nota que ni "
        "siquiera es posible.",
        "\n".join(p)), FIGURAS_MAT4A)


def diagrama_venn_sucesos() -> None:
    """Diagrama de Venn de dos sucesos al lanzar un dado, con su intersección, unión y complementario."""
    ancho, alto = 660, 460
    p = []

    p.append('  <clipPath id="clipCirculoA">\n'
              '    <circle cx="250" cy="200" r="130"/>\n'
              '  </clipPath>')

    # espacio muestral E
    p.append(f'  <rect x="50" y="60" width="560" height="280" fill="#ffffff" stroke="{BORDE}" stroke-width="1.8"/>')
    p.append(texto(70, 85, "E", "tt", "start"))

    # circulo A: numero par
    p.append(f'  <circle cx="250" cy="200" r="130" fill="{AGUA_B}" fill-opacity="0.22" stroke="{AGUA_B}" stroke-width="2.4"/>')
    # circulo B: mayor que 3
    p.append(f'  <circle cx="410" cy="200" r="130" fill="{CALOR}" fill-opacity="0.22" stroke="{CALOR}" stroke-width="2.4"/>')
    # interseccion resaltada en dorado
    p.append(f'  <circle cx="410" cy="200" r="130" fill="{ORO}" fill-opacity="0.55" clip-path="url(#clipCirculoA)"/>')

    # etiquetas de los sucesos
    p.append(texto(175, 112, "A", "tt", extra=f' fill="{AGUA_B}"'))
    p.append(texto(175, 130, "(número par)", "pq", extra=f' fill="{AGUA_B}"'))
    p.append(texto(485, 112, "B", "tt", extra=f' fill="{CALOR}"'))
    p.append(texto(485, 130, "(mayor que 3)", "pq", extra=f' fill="{CALOR}"'))

    # elementos (estilo inline: la clase "elem" no forma parte del <style> fijo de documento())
    p.append(f'  <text x="170" y="207" text-anchor="middle" fill="{TINTA}" style="font-size:17px;font-weight:600;">2</text>')
    p.append(f'  <text x="490" y="207" text-anchor="middle" fill="{TINTA}" style="font-size:17px;font-weight:600;">5</text>')
    p.append(f'  <text x="300" y="187" text-anchor="middle" fill="{TINTA}" style="font-size:17px;font-weight:600;">4</text>')
    p.append(f'  <text x="340" y="227" text-anchor="middle" fill="{TINTA}" style="font-size:17px;font-weight:600;">6</text>')
    p.append(f'  <text x="90" y="107" text-anchor="middle" fill="{TINTA}" style="font-size:17px;font-weight:600;">1</text>')
    p.append(f'  <text x="90" y="307" text-anchor="middle" fill="{TINTA}" style="font-size:17px;font-weight:600;">3</text>')

    # pie explicativo
    p.append(texto(330, 368, "A ∩ B = {4, 6} — sombreado en dorado", "et", extra=f' fill="{ORO}"'))
    p.append(texto(330, 392, "A ∪ B = {2, 4, 5, 6} — toda la zona cubierta por los dos círculos", "et"))
    p.append(texto(330, 416, "A' = {1, 3, 5} — todo lo que queda fuera del círculo azul", "et"))

    escribe("diagrama-venn-sucesos.svg", documento(
        ancho, alto,
        "Diagrama de Venn de los sucesos A y B al lanzar un dado",
        "Un rectángulo representa el espacio muestral E, formado por los resultados de lanzar un dado: 1, 2, 3, "
        "4, 5 y 6. Dentro del rectángulo hay dos círculos superpuestos: el círculo A, en azul, representa el "
        "suceso \"número par\" y contiene los números 2, 4 y 6; el círculo B, en naranja, representa el suceso "
        "\"número mayor que 3\" y contiene los números 4, 5 y 6. La zona donde ambos círculos se superponen está "
        "sombreada en dorado y contiene los números 4 y 6: es la intersección A intersección B, igual a 4 y 6, "
        "los números que son pares y mayores que 3 a la vez. Los números 1 y 3 quedan fuera de los dos círculos, "
        "dentro del rectángulo: no son ni pares ni mayores que 3. Debajo del diagrama se indica que la unión A "
        "unión B, igual a 2, 4, 5 y 6, es toda la zona cubierta por al menos uno de los dos círculos, y que el "
        "complementario de A, igual a 1, 3 y 5, es todo lo que queda fuera del círculo azul.",
        "\n".join(p)), FIGURAS_MAT4A)


# --- Matemáticas · 4º ESO (opción B) --------------------------------------

def recta_real_intervalos_4b() -> None:
    """Los cuatro tipos de intervalo (abierto, cerrado, semiabierto, semirrecta) sobre la recta real."""
    ancho, alto = 720, 340
    p = []
    p.append(flecha_def("ejeflecha", TINTA))
    p.append(texto(360, 30, "Intervalos y semirrectas sobre la recta real", "tt"))

    p.append("  <!-- eje principal -->")
    p.append(f'  <line x1="30" y1="270" x2="650" y2="270" stroke="{TINTA}" stroke-width="1.8"\n'
             f'        marker-start="url(#ejeflecha)" marker-end="url(#ejeflecha)"/>')

    p.append("  <!-- marcas y números: val -6..8, x = 60 + (val+6)*40 -->")
    p.append(f"""  <g stroke="{BORDE}" stroke-width="1.2">
    <line x1="60" y1="265" x2="60" y2="275"/>
    <line x1="100" y1="265" x2="100" y2="275"/>
    <line x1="140" y1="265" x2="140" y2="275"/>
    <line x1="180" y1="265" x2="180" y2="275"/>
    <line x1="220" y1="265" x2="220" y2="275"/>
    <line x1="260" y1="265" x2="260" y2="275"/>
    <line x1="300" y1="265" x2="300" y2="275"/>
    <line x1="340" y1="265" x2="340" y2="275"/>
    <line x1="380" y1="265" x2="380" y2="275"/>
    <line x1="420" y1="265" x2="420" y2="275"/>
    <line x1="460" y1="265" x2="460" y2="275"/>
    <line x1="500" y1="265" x2="500" y2="275"/>
    <line x1="540" y1="265" x2="540" y2="275"/>
    <line x1="580" y1="265" x2="580" y2="275"/>
    <line x1="620" y1="265" x2="620" y2="275"/>
  </g>""")
    p.append("""  <g class="num" text-anchor="middle">
    <text x="60" y="292">−6</text>
    <text x="100" y="292">−5</text>
    <text x="140" y="292">−4</text>
    <text x="180" y="292">−3</text>
    <text x="220" y="292">−2</text>
    <text x="260" y="292">−1</text>
    <text x="300" y="292">0</text>
    <text x="340" y="292">1</text>
    <text x="380" y="292">2</text>
    <text x="420" y="292">3</text>
    <text x="460" y="292">4</text>
    <text x="500" y="292">5</text>
    <text x="540" y="292">6</text>
    <text x="580" y="292">7</text>
    <text x="620" y="292">8</text>
  </g>""")

    p.append("  <!-- Fila 1: (-4,-1) abierto -->")
    p.append(f'  <line x1="140" y1="222" x2="260" y2="222" stroke="{CALOR}" stroke-width="3.2"/>')
    p.append(f'  <circle cx="140" cy="222" r="5.5" fill="#ffffff" stroke="{CALOR}" stroke-width="2.4"/>')
    p.append(f'  <circle cx="260" cy="222" r="5.5" fill="#ffffff" stroke="{CALOR}" stroke-width="2.4"/>')
    p.append(texto(200, 210, "(−4, −1) — abierto", "pq", "middle", f' fill="{CALOR}"'))

    p.append("  <!-- Fila 2: [0,3] cerrado -->")
    p.append(f'  <line x1="300" y1="182" x2="420" y2="182" stroke="{AGUA_B}" stroke-width="3.2"/>')
    p.append(f'  <circle cx="300" cy="182" r="5.5" fill="{AGUA_B}" stroke="{AGUA_B}" stroke-width="2.4"/>')
    p.append(f'  <circle cx="420" cy="182" r="5.5" fill="{AGUA_B}" stroke="{AGUA_B}" stroke-width="2.4"/>')
    p.append(texto(360, 170, "[0, 3] — cerrado", "pq", "middle", f' fill="{AGUA_B}"'))

    p.append("  <!-- Fila 3: (4,6] semiabierto -->")
    p.append(f'  <line x1="460" y1="142" x2="540" y2="142" stroke="{ORO}" stroke-width="3.2"/>')
    p.append(f'  <circle cx="460" cy="142" r="5.5" fill="#ffffff" stroke="{ORO}" stroke-width="2.4"/>')
    p.append(f'  <circle cx="540" cy="142" r="5.5" fill="{ORO}" stroke="{ORO}" stroke-width="2.4"/>')
    p.append(texto(500, 130, "(4, 6] — semiabierto", "pq", "middle", f' fill="{ORO}"'))

    p.append("  <!-- Fila 4: [7,+inf) semirrecta -->")
    p.append(flecha(580, 102, 640, 102, TINTA, "ejeflecha", 3.2))
    p.append(f'  <circle cx="580" cy="102" r="5.5" fill="{TINTA}" stroke="{TINTA}" stroke-width="2.4"/>')
    p.append(texto(580, 90, "[7, +∞) — semirrecta", "pq", "middle"))

    p += pie_figura(30, 320, [
        "Círculo relleno: el extremo pertenece al intervalo. Círculo vacío: el extremo no pertenece.",
    ])

    escribe("recta-real-intervalos.svg", documento(
        ancho, alto,
        "Cuatro tipos de intervalo sobre la recta real",
        "Una recta numérica horizontal graduada de menos seis a ocho, con una flecha en cada extremo "
        "indicando que continúa indefinidamente. Encima de la recta se han dibujado cuatro segmentos a "
        "distinta altura, cada uno representando un tipo de intervalo. El primero, en color teja, va de "
        "menos cuatro a menos uno con un círculo vacío en cada extremo: es el intervalo abierto (menos "
        "cuatro, menos uno), que no incluye ni el menos cuatro ni el menos uno. El segundo, en color azul, "
        "va de cero a tres con un círculo relleno en cada extremo: es el intervalo cerrado [cero, tres], "
        "que incluye ambos extremos. El tercero, en color dorado, va de cuatro a seis con un círculo vacío "
        "en el cuatro y un círculo relleno en el seis: es el intervalo semiabierto (cuatro, seis], que no "
        "incluye el cuatro pero sí incluye el seis. El cuarto, en gris oscuro, empieza en el siete con un "
        "círculo relleno y continúa con una flecha hacia la derecha sin límite: es la semirrecta [siete, "
        "más infinito), que incluye el siete y todos los números mayores. Una nota final aclara que el "
        "círculo relleno significa que el extremo pertenece al intervalo, y el círculo vacío que no "
        "pertenece.",
        "\n".join(p)), FIGURAS_MAT4B)


def recta_parabola_circunferencia() -> None:
    """Resolver un sistema no lineal es encontrar los puntos donde dos curvas se cruzan."""
    ancho, alto = 720, 400
    p = []
    p.append(flecha_def("ejeflecha2", TINTA))

    p.append(f'  <line x1="360" y1="20" x2="360" y2="380" stroke="#e4e7eb" stroke-width="1.4"/>')

    p.append("  <!-- PANEL A: recta y parabola -->")
    p.append(texto(140, 30, "Recta y parábola", "tt"))
    p.append(flecha(20, 330, 246, 330, TINTA, "ejeflecha2", 1.6))
    p.append(flecha(110, 350, 110, 60, TINTA, "ejeflecha2", 1.6))
    p.append(texto(252, 335, "X", "num", "start"))
    p.append(texto(110, 52, "Y", "num", "middle"))
    p.append(texto(101, 345, "O", "num", "end"))

    p.append(f'  <path d="M 26 78 L 40 155 L 54 218 L 68 267 L 82 302 L 96 323 L 110 330 L 124 323 L 138 302 '
             f'L 152 267 L 166 218 L 180 155 L 194 78"\n'
             f'        fill="none" stroke="{AGUA_B}" stroke-width="2.6"/>')
    p.append(texto(200, 66, "y = x²", "pq", "start", f' fill="{AGUA_B}"'))

    p.append(f'  <line x1="93" y1="364" x2="191" y2="168" stroke="{CALOR}" stroke-width="2.6"/>')
    p.append(texto(196, 164, "y = 2x", "pq", "start", f' fill="{CALOR}"'))

    p.append(f'  <circle cx="110" cy="330" r="5.5" fill="{TINTA}"/>')
    p.append(texto(100, 322, "(0, 0)", "num", "end"))
    p.append(f'  <circle cx="166" cy="218" r="5.5" fill="{TINTA}"/>')
    p.append(texto(176, 212, "(2, 4)", "num", "start"))

    p.append(texto(140, 390, "Sustituyendo, x² = 2x tiene dos soluciones: x = 0 y x = 2.", "pq", "middle"))

    p.append("  <!-- PANEL B: recta y circunferencia -->")
    p.append(texto(540, 30, "Recta y circunferencia", "tt"))
    p.append(flecha(408, 230, 679, 230, TINTA, "ejeflecha2", 1.6))
    p.append(flecha(540, 362, 540, 91, TINTA, "ejeflecha2", 1.6))
    p.append(texto(685, 235, "X", "num", "start"))
    p.append(texto(540, 83, "Y", "num", "middle"))
    p.append(texto(531, 245, "O", "num", "end"))

    p.append(f'  <circle cx="540" cy="230" r="110" fill="none" stroke="{AGUA_B}" stroke-width="2.6"/>')
    p.append(texto(540, 112, "x² + y² = 25", "pq", "middle", f' fill="{AGUA_B}"'))

    p.append(f'  <line x1="452" y1="340" x2="661" y2="131" stroke="{CALOR}" stroke-width="2.6"/>')
    p.append(texto(620, 150, "y = x − 1", "pq", "start", f' fill="{CALOR}"'))

    p.append(f'  <circle cx="628" cy="164" r="5.5" fill="{TINTA}"/>')
    p.append(texto(636, 158, "(4, 3)", "num", "start"))
    p.append(f'  <circle cx="474" cy="318" r="5.5" fill="{TINTA}"/>')
    p.append(texto(464, 332, "(−3, −4)", "num", "end"))

    p.append(texto(540, 390, "Sustituyendo, x² − x − 12 = 0 tiene dos soluciones: x = 4 y x = −3.", "pq", "middle"))

    escribe("recta-parabola-circunferencia.svg", documento(
        ancho, alto,
        "Sistemas no lineales: recta con parábola y recta con circunferencia",
        "Dos paneles con ejes de coordenadas. En el panel izquierdo se representa la parábola y igual a x "
        "al cuadrado, en azul, y la recta y igual a dos x, en color teja. Ambas curvas se cortan en dos "
        "puntos, marcados con un punto grueso: el origen (cero, cero) y el punto (dos, cuatro). Resolver "
        "el sistema algebraicamente da exactamente esos dos puntos de corte. En el panel derecho se "
        "representa la circunferencia de centro el origen y radio cinco, es decir, x al cuadrado más y al "
        "cuadrado igual a veinticinco, junto con la recta y igual a x menos uno, en color teja. La recta "
        "corta a la circunferencia en dos puntos, marcados igualmente con un punto grueso: (cuatro, tres) "
        "y (menos tres, menos cuatro), que son las soluciones del sistema recta-circunferencia obtenidas "
        "por sustitución.",
        "\n".join(p)), FIGURAS_MAT4B)


def sistema_inecuaciones_b() -> None:
    """La solución de un sistema de inecuaciones es la región común a todos los semiplanos."""
    ancho, alto = 640, 420
    p = []
    p.append(flecha_def("ejeflecha3", TINTA))
    p.append(texto(320, 26, "Sistema x + y ≤ 6,  x ≥ 0,  y ≥ 0", "tt"))

    p.append("  <!-- cuadricula -->")
    p.append("""  <g stroke="#e4e7eb" stroke-width="1">
    <line x1="126" y1="25" x2="126" y2="380"/>
    <line x1="164" y1="25" x2="164" y2="380"/>
    <line x1="202" y1="25" x2="202" y2="380"/>
    <line x1="240" y1="25" x2="240" y2="380"/>
    <line x1="278" y1="25" x2="278" y2="380"/>
    <line x1="316" y1="25" x2="316" y2="380"/>
    <line x1="354" y1="25" x2="354" y2="380"/>
    <line x1="392" y1="25" x2="392" y2="380"/>
    <line x1="50" y1="304" x2="403" y2="304"/>
    <line x1="50" y1="266" x2="403" y2="266"/>
    <line x1="50" y1="228" x2="403" y2="228"/>
    <line x1="50" y1="190" x2="403" y2="190"/>
    <line x1="50" y1="152" x2="403" y2="152"/>
    <line x1="50" y1="114" x2="403" y2="114"/>
    <line x1="50" y1="76" x2="403" y2="76"/>
    <line x1="50" y1="38" x2="403" y2="38"/>
  </g>""")

    p.append("  <!-- region solucion -->")
    p.append(f'  <path d="M 88 342 L 316 342 L 88 114 Z" fill="{AGUA_B}" fill-opacity="0.28"/>')

    p.append("  <!-- ejes -->")
    p.append(flecha(50, 342, 410, 342, TINTA, "ejeflecha3", 1.8))
    p.append(flecha(88, 380, 88, 20, TINTA, "ejeflecha3", 1.8))
    p.append(texto(418, 347, "X", "et", "start"))
    p.append(texto(88, 12, "Y", "et", "middle"))
    p.append(texto(79, 358, "O", "num", "end"))

    p.append("  <!-- fronteras resaltadas de x>=0 e y>=0 -->")
    p.append(f'  <line x1="88" y1="342" x2="88" y2="114" stroke="{AGUA_B}" stroke-width="4"/>')
    p.append(f'  <line x1="88" y1="342" x2="316" y2="342" stroke="{ORO}" stroke-width="4"/>')

    p.append("  <!-- recta frontera x+y=6 -->")
    p.append(f'  <line x1="316" y1="342" x2="88" y2="114" stroke="{CALOR}" stroke-width="2.8"/>')
    p.append(texto(235, 212, "x + y = 6", "pq", "middle", f' fill="{CALOR}"'))

    p.append(texto(60, 230, "x ≥ 0", "pq", "end", f' fill="{AGUA_B}"'))
    p.append(texto(200, 360, "y ≥ 0", "pq", "middle", f' fill="{ORO}"'))

    p.append("  <!-- vertices -->")
    p.append(f'  <circle cx="88" cy="342" r="5" fill="{TINTA}"/>')
    p.append(texto(78, 360, "(0, 0)", "num", "end"))
    p.append(f'  <circle cx="316" cy="342" r="5" fill="{TINTA}"/>')
    p.append(texto(316, 360, "(6, 0)", "num", "middle"))
    p.append(f'  <circle cx="88" cy="114" r="5" fill="{TINTA}"/>')
    p.append(texto(70, 110, "(0, 6)", "num", "end"))

    p.append(texto(320, 400, "Región sombreada: intersección de los tres semiplanos (incluidos los bordes).",
                   "pq", "middle"))

    escribe("sistema-inecuaciones-b.svg", documento(
        ancho, alto,
        "Región solución de un sistema de inecuaciones con dos variables",
        "Un plano cartesiano con cuadrícula muestra el sistema formado por las inecuaciones x más y menor "
        "o igual que seis, x mayor o igual que cero, e y mayor o igual que cero. La recta frontera x más "
        "y igual a seis, en color teja, pasa por los puntos (seis, cero) y (cero, seis). El eje vertical, "
        "resaltado en azul entre el cero y el seis, es la frontera de x mayor o igual que cero. El eje "
        "horizontal, resaltado en dorado entre el cero y el seis, es la frontera de y mayor o igual que "
        "cero. La región donde se cumplen las tres condiciones a la vez —la intersección de los tres "
        "semiplanos— es el triángulo de vértices (cero, cero), (seis, cero) y (cero, seis), sombreado en "
        "azul claro, incluidos sus tres lados.",
        "\n".join(p)), FIGURAS_MAT4B)


def circunferencia_trigonometrica() -> None:
    """El signo de seno y coseno depende solo del cuadrante en el que cae el ángulo."""
    ancho, alto = 640, 440
    p = []
    p.append(flecha_def("ejeflecha4", TINTA))
    p.append(texto(320, 26, "Circunferencia trigonométrica (radio 1)", "tt"))

    p.append(f'  <circle cx="320" cy="240" r="150" fill="none" stroke="{BORDE}" stroke-width="2.4"/>')
    p.append(flecha(130, 240, 510, 240, TINTA, "ejeflecha4", 1.6))
    p.append(flecha(320, 430, 320, 50, TINTA, "ejeflecha4", 1.6))
    p.append(texto(518, 245, "X", "et", "start"))
    p.append(texto(320, 42, "Y", "et", "middle"))
    p.append(texto(311, 256, "O", "num", "end"))

    p.append("  <!-- signos por cuadrante -->")
    p.append(texto(420, 150, "I", "et", "middle"))
    p.append(texto(420, 168, "sen +, cos +", "pq", "middle"))
    p.append(texto(220, 150, "II", "et", "middle"))
    p.append(texto(220, 168, "sen +, cos −", "pq", "middle"))
    p.append(texto(220, 330, "III", "et", "middle"))
    p.append(texto(220, 348, "sen −, cos −", "pq", "middle"))
    p.append(texto(420, 330, "IV", "et", "middle"))
    p.append(texto(420, 348, "sen −, cos +", "pq", "middle"))

    p.append("  <!-- arco del angulo -->")
    p.append(f'  <path d="M 365 240 L 363.5 228.4 L 359 217.5 L 351.8 208.2 L 342.5 201 L 331.6 196.5 '
             f'L 320 195 L 308.4 196.5 L 297.5 201 L 288.2 208.2 L 281 217.5"\n'
             f'        fill="none" stroke="{ORO}" stroke-width="2.2"/>')
    p.append(texto(270, 197, "α = 150°", "pq", "end", f' fill="{ORO}"'))

    p.append("  <!-- radio hasta P -->")
    p.append(f'  <line x1="320" y1="240" x2="190.1" y2="165" stroke="{TINTA}" stroke-width="2"/>')
    p.append(f'  <circle cx="190.1" cy="165" r="5" fill="{TINTA}"/>')
    p.append(texto(182, 153, "P (cos α, sen α)", "et", "end"))

    p.append("  <!-- proyecciones -->")
    p.append(f'  <line x1="190.1" y1="165" x2="190.1" y2="240" stroke="{AGUA_B}" stroke-width="2.2" '
             f'stroke-dasharray="5 3"/>')
    p.append(texto(182, 255, "cos α &lt; 0", "pq", "end", f' fill="{AGUA_B}"'))
    p.append(f'  <line x1="190.1" y1="165" x2="320" y2="165" stroke="{CALOR}" stroke-width="2.2" '
             f'stroke-dasharray="5 3"/>')
    p.append(texto(255, 158, "sen α &gt; 0", "pq", "middle", f' fill="{CALOR}"'))

    p.append(texto(320, 415, "Un ángulo de 150° cae en el segundo cuadrante: seno positivo, coseno negativo.",
                   "pq", "middle"))

    escribe("circunferencia-trigonometrica.svg", documento(
        ancho, alto,
        "La circunferencia trigonométrica y el signo de seno y coseno",
        "Una circunferencia de radio uno centrada en el origen, con los ejes X e Y atravesándola y "
        "dividiéndola en cuatro cuadrantes. Un ángulo alfa de ciento cincuenta grados se ha marcado con un "
        "pequeño arco dorado que arranca del eje X positivo y gira en sentido contrario a las agujas del "
        "reloj. El lado final del ángulo llega a un punto P sobre la circunferencia, en el segundo "
        "cuadrante, de coordenadas (coseno de alfa, seno de alfa). Una línea de puntos azul, vertical, baja "
        "desde P hasta el eje X y señala que el coseno de ciento cincuenta grados es negativo, porque el "
        "punto queda a la izquierda del origen. Una línea de puntos teja, horizontal, va desde P hasta el "
        "eje Y y señala que el seno de ciento cincuenta grados es positivo, porque el punto queda por "
        "encima del origen. Cada uno de los cuatro cuadrantes lleva su número romano y el signo del seno y "
        "del coseno en esa zona: el cuadrante primero tiene seno positivo y coseno positivo; el segundo, "
        "seno positivo y coseno negativo; el tercero, seno negativo y coseno negativo; el cuarto, seno "
        "negativo y coseno positivo.",
        "\n".join(p)), FIGURAS_MAT4B)


def triangulo_cualquiera_seno_coseno() -> None:
    """En un triángulo cualquiera, cada lado minúsculo es el opuesto al ángulo de su misma letra."""
    ancho, alto = 640, 400
    p = []
    p.append(texto(320, 28, "Triángulo cualquiera: lados y ángulos opuestos", "tt"))

    p.append(f'  <polygon points="150,320 480,320 340,90" fill="#ffffff" stroke="{TINTA}" stroke-width="2.4"/>')

    p.append("  <!-- arcos de angulo -->")
    p.append(f'  <path d="M175,320 Q172.6,309.35 165.9,300.7" fill="none" stroke="{CALOR}" stroke-width="2"/>')
    p.append(f'  <path d="M455,320 Q458.2,307.75 467,298.65" fill="none" stroke="{AGUA_B}" stroke-width="2"/>')
    p.append(f'  <path d="M324.1,109.3 Q338.2,114.95 353,111.35" fill="none" stroke="{ORO}" stroke-width="2"/>')

    p.append("  <!-- etiquetas de angulo -->")
    p.append(texto(188, 298, "Â", "et", "middle", f' fill="{CALOR}"'))
    p.append(texto(440, 298, "B̂", "et", "middle", f' fill="{AGUA_B}"'))
    p.append(texto(338, 138, "Ĉ", "et", "middle", f' fill="{ORO}"'))

    p.append("  <!-- vertices -->")
    p.append(f'  <circle cx="150" cy="320" r="4.5" fill="{TINTA}"/>')
    p.append(f'  <circle cx="480" cy="320" r="4.5" fill="{TINTA}"/>')
    p.append(f'  <circle cx="340" cy="90" r="4.5" fill="{TINTA}"/>')
    p.append(texto(128, 338, "A", "tt", "middle"))
    p.append(texto(502, 338, "B", "tt", "middle"))
    p.append(texto(340, 72, "C", "tt", "middle"))

    p.append("  <!-- etiquetas de lado -->")
    p.append(texto(432, 212, "a", "et", "middle", f' fill="{TINTA}"'))
    p.append(texto(220, 212, "b", "et", "middle", f' fill="{TINTA}"'))
    p.append(texto(315, 345, "c", "et", "middle", f' fill="{TINTA}"'))

    p.append(texto(320, 380, "El lado a es opuesto al ángulo A; el lado b, al ángulo B; el lado c, al ángulo C.",
                   "pq", "middle"))

    escribe("triangulo-cualquiera-seno-coseno.svg", documento(
        ancho, alto,
        "Un triángulo cualquiera: lados y ángulos opuestos",
        "Un triángulo escaleno, sin ningún ángulo recto, con sus tres vértices marcados A, B y C. El lado "
        "que une B con C, opuesto al vértice A, está etiquetado con la letra minúscula a. El lado que une "
        "A con C, opuesto al vértice B, está etiquetado con la letra minúscula b. El lado que une A con B, "
        "opuesto al vértice C, está etiquetado con la letra minúscula c. En cada vértice se ha dibujado un "
        "pequeño arco que señala el ángulo interior, rotulado con la letra del vértice y un acento "
        "circunflejo: Â, B̂ y Ĉ. Esta es la disposición estándar sobre la que se aplican el teorema del "
        "seno y el teorema del coseno: cada lado minúsculo es siempre el opuesto al ángulo de su misma "
        "letra en mayúscula.",
        "\n".join(p)), FIGURAS_MAT4B)


def vector_en_el_plano() -> None:
    """Las componentes de un vector son las diferencias de coordenadas entre su extremo y su origen."""
    ancho, alto = 640, 400
    p = []
    p.append(flecha_def("ejeflecha5", TINTA))
    p.append(f"""  <marker id="vecflecha" viewBox="0 0 10 10" refX="8" refY="5"
          markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M 0 0 L 10 5 L 0 10 z" fill="{TINTA}"/>
  </marker>""")
    p.append(texto(320, 26, "El vector AB y sus componentes", "tt"))

    p.append("  <!-- cuadricula -->")
    p.append("""  <g stroke="#e4e7eb" stroke-width="1">
    <line x1="145" y1="15" x2="145" y2="340"/>
    <line x1="210" y1="15" x2="210" y2="340"/>
    <line x1="275" y1="15" x2="275" y2="340"/>
    <line x1="340" y1="15" x2="340" y2="340"/>
    <line x1="405" y1="15" x2="405" y2="340"/>
    <line x1="470" y1="15" x2="470" y2="340"/>
    <line x1="535" y1="15" x2="535" y2="340"/>
    <line x1="80" y1="275" x2="560" y2="275"/>
    <line x1="80" y1="210" x2="560" y2="210"/>
    <line x1="80" y1="145" x2="560" y2="145"/>
    <line x1="80" y1="80" x2="560" y2="80"/>
    <line x1="80" y1="15" x2="560" y2="15"/>
  </g>""")

    p.append("  <!-- ejes -->")
    p.append(flecha(60, 340, 565, 340, TINTA, "ejeflecha5", 1.8))
    p.append(flecha(80, 358, 80, 6, TINTA, "ejeflecha5", 1.8))
    p.append(texto(573, 345, "X", "et", "start"))
    p.append(texto(80, 14, "Y", "et", "middle"))
    p.append(texto(71, 352, "O", "num", "end"))

    p.append("  <!-- componentes -->")
    p.append(f'  <line x1="145" y1="275" x2="405" y2="275" stroke="{AGUA_B}" stroke-width="2.2" '
             f'stroke-dasharray="5 3"/>')
    p.append(texto(275, 292, "Δx = 5 − 1 = 4", "pq", "middle", f' fill="{AGUA_B}"'))
    p.append(f'  <line x1="405" y1="275" x2="405" y2="80" stroke="{CALOR}" stroke-width="2.2" '
             f'stroke-dasharray="5 3"/>')
    p.append(texto(413, 180, "Δy = 4 − 1 = 3", "pq", "start", f' fill="{CALOR}"'))

    p.append("  <!-- vector AB -->")
    p.append(flecha(145, 275, 399, 86, TINTA, "vecflecha", 2.8))

    p.append("  <!-- puntos -->")
    p.append(f'  <circle cx="145" cy="275" r="5.5" fill="{TINTA}"/>')
    p.append(texto(130, 295, "A (1, 1)", "et", "middle"))
    p.append(f'  <circle cx="405" cy="80" r="5.5" fill="{TINTA}"/>')
    p.append(texto(420, 65, "B (5, 4)", "et", "start"))

    p.append(texto(320, 380, "Componentes del vector AB: (5 − 1, 4 − 1) = (4, 3).", "pq", "middle"))

    escribe("vector-en-el-plano.svg", documento(
        ancho, alto,
        "El vector AB y sus componentes en el plano",
        "Un plano cartesiano con cuadrícula muestra el punto A en (uno, uno) y el punto B en (cinco, "
        "cuatro). Una flecha va de A a B: es el vector AB. Una línea de puntos azul horizontal, desde A "
        "hasta la vertical de B, mide cuatro unidades y representa la primera componente del vector, la "
        "diferencia de abscisas cinco menos uno. Una línea de puntos teja vertical, desde ese punto hasta "
        "B, mide tres unidades y representa la segunda componente del vector, la diferencia de ordenadas "
        "cuatro menos uno. El vector AB tiene por tanto de componentes (cuatro, tres).",
        "\n".join(p)), FIGURAS_MAT4B)


def teorema_altura_cateto() -> None:
    """La altura sobre la hipotenusa y los catetos se relacionan con las proyecciones que dejan sobre ella."""
    ancho, alto = 640, 400
    p = []
    p.append(texto(320, 28, "Altura sobre la hipotenusa", "tt"))

    p.append(f'  <polygon points="100,320 208,176 400,320" fill="#ffffff" stroke="{TINTA}" stroke-width="2.4"/>')
    p.append(f'  <line x1="208" y1="176" x2="208" y2="320" stroke="{AGUA_B}" stroke-width="2.4"/>')

    p.append("  <!-- angulos rectos -->")
    p.append(f'  <path d="M202,184 L210,190 L216,182" fill="none" stroke="{TINTA}" stroke-width="1.4"/>')
    p.append(f'  <path d="M198,320 L198,310 L208,310" fill="none" stroke="{TINTA}" stroke-width="1.4"/>')

    p.append("  <!-- vertices -->")
    p.append(f'  <circle cx="100" cy="320" r="4.5" fill="{TINTA}"/>')
    p.append(f'  <circle cx="400" cy="320" r="4.5" fill="{TINTA}"/>')
    p.append(f'  <circle cx="208" cy="176" r="4.5" fill="{TINTA}"/>')
    p.append(f'  <circle cx="208" cy="320" r="4.5" fill="{TINTA}"/>')

    p.append("  <!-- etiquetas de segmentos de la hipotenusa -->")
    p.append(texto(154, 342, "m", "et", "middle"))
    p.append(texto(304, 342, "n", "et", "middle"))
    p.append(texto(250, 365, "a = m + n", "pq", "middle"))

    p.append("  <!-- etiqueta de la altura -->")
    p.append(texto(222, 252, "h", "et", "start", f' fill="{AGUA_B}"'))

    p.append("  <!-- etiquetas de los catetos -->")
    p.append(texto(133, 240, "b", "et", "middle"))
    p.append(texto(322, 240, "c", "et", "middle"))

    p.append(texto(320, 390, "h² = m·n     b² = a·m     c² = a·n", "pq", "middle"))

    escribe("teorema-altura-cateto.svg", documento(
        ancho, alto,
        "Teorema de la altura y del cateto en un triángulo rectángulo",
        "Un triángulo rectángulo con el ángulo recto en el vértice superior. Desde ese vértice se traza la "
        "altura sobre la hipotenusa, que llega perpendicularmente a un punto de la hipotenusa y la divide "
        "en dos segmentos: uno de longitud m, junto al extremo izquierdo, y otro de longitud n, junto al "
        "extremo derecho. La propia altura se etiqueta con la letra h. Los dos catetos del triángulo, que "
        "van del vértice superior a cada extremo de la hipotenusa, están etiquetados b (el de la "
        "izquierda) y c (el de la derecha). Pequeños cuadrados marcan el ángulo recto en el vértice "
        "superior y el ángulo recto que forma la altura con la hipotenusa. Con los valores del ejemplo "
        "resuelto del apunte, m mide 9 cm, n mide 16 cm, h mide 12 cm, b mide 15 cm, c mide 20 cm y la "
        "hipotenusa completa, a, mide 25 cm.",
        "\n".join(p)), FIGURAS_MAT4B)


def funcion_par_impar() -> None:
    """Una función par es simétrica respecto al eje Y; una impar, respecto al origen."""
    ancho, alto = 720, 440
    p = []
    p.append(flecha_def("ejeflecha6", TINTA))

    p.append(texto(360, 26, "Simetría de funciones: par e impar", "tt"))
    p.append(f'  <line x1="360" y1="45" x2="360" y2="410" stroke="#e4e7eb" stroke-width="1.4"/>')

    p.append('  <g transform="translate(0,25)">')
    p.append("    <!-- PANEL A: funcion par -->")
    p.append(texto(170, 30, "f(x) = x² − 3  (par)", "et", "middle", f' fill="{AGUA_B}"'))
    p.append(flecha(40, 220, 300, 220, TINTA, "ejeflecha6", 1.6))
    p.append(flecha(170, 380, 170, 45, TINTA, "ejeflecha6", 1.6))
    p.append(texto(306, 225, "X", "num", "start"))
    p.append(texto(170, 38, "Y", "num", "middle"))

    p.append(f'    <path d="M 57.5 73.75 L 80 175 L 102.5 253.75 L 125 310 L 147.5 343.75 L 170 355 '
             f'L 192.5 343.75 L 215 310 L 237.5 253.75 L 260 175 L 282.5 73.75"\n'
             f'          fill="none" stroke="{AGUA_B}" stroke-width="2.6"/>')

    p.append(f'    <line x1="125" y1="310" x2="215" y2="310" stroke="{ORO}" stroke-width="2" '
             f'stroke-dasharray="5 3"/>')
    p.append(f'    <circle cx="125" cy="310" r="4.5" fill="{TINTA}"/>')
    p.append(f'    <circle cx="215" cy="310" r="4.5" fill="{TINTA}"/>')
    p.append(texto(170, 328, "f(−1) = f(1) = −2", "pq", "middle", f' fill="{ORO}"'))

    p.append(f'    <circle cx="170" cy="355" r="4.5" fill="{TINTA}"/>')
    p.append(texto(180, 372, "vértice (0, −3)", "num", "start"))

    p.append(texto(176, 60, "eje de simetría", "pq", "start", f' fill="{SUAVE}"'))
    p.append(texto(170, 405, "Simétrica respecto al eje Y: f(−x) = f(x)", "pq", "middle"))
    p.append('  </g>')

    p.append('  <g transform="translate(0,25)">')
    p.append("    <!-- PANEL B: funcion impar -->")
    p.append(texto(540, 30, "g(x) = x³ − 2x  (impar)", "et", "middle", f' fill="{CALOR}"'))
    p.append(flecha(420, 220, 660, 220, TINTA, "ejeflecha6", 1.6))
    p.append(flecha(540, 335, 540, 85, TINTA, "ejeflecha6", 1.6))
    p.append(texto(666, 225, "X", "num", "start"))
    p.append(texto(540, 78, "Y", "num", "middle"))

    p.append(f'    <path d="M 459 320.4 L 472.5 236.9 L 486 189.8 L 495 175 L 503 171 L 517.5 180.6 '
             f'L 540 220 L 562.5 259.4 L 577 269 L 585 265 L 594 250.2 L 607.5 203.1 L 621 119.6"\n'
             f'          fill="none" stroke="{CALOR}" stroke-width="2.6"/>')

    p.append(f'    <line x1="495" y1="175" x2="585" y2="265" stroke="{ORO}" stroke-width="2" '
             f'stroke-dasharray="5 3"/>')
    p.append(f'    <circle cx="495" cy="175" r="4.5" fill="{TINTA}"/>')
    p.append(f'    <circle cx="585" cy="265" r="4.5" fill="{TINTA}"/>')
    p.append(f'    <circle cx="540" cy="220" r="5" fill="{TINTA}"/>')
    p.append(texto(480, 165, "(−1, 1)", "num", "end"))
    p.append(texto(595, 278, "(1, −1)", "num", "start"))
    p.append(texto(550, 238, "centro de simetría (0, 0)", "pq", "start"))

    p.append(texto(540, 405, "Simétrica respecto al origen: g(−x) = −g(x)", "pq", "middle"))
    p.append('  </g>')

    escribe("funcion-par-impar.svg", documento(
        ancho, alto,
        "Simetría de funciones: función par y función impar",
        "Dos paneles con gráficas de funciones sobre ejes de coordenadas. En el panel izquierdo, la "
        "parábola f(x) igual a x al cuadrado menos tres, con vértice en (cero, menos tres), es simétrica "
        "respecto al eje Y: los puntos (menos uno, menos dos) y (uno, menos dos) están a la misma altura, "
        "unidos por una línea de puntos dorada que muestra que f(menos uno) es igual a f(uno). En el panel "
        "derecho, la curva cúbica g(x) igual a x al cubo menos dos x pasa por el origen y es simétrica "
        "respecto a él: los puntos (menos uno, uno) y (uno, menos uno) están alineados con el origen, que "
        "actúa como centro de simetría, y una línea de puntos dorada que pasa exactamente por el origen "
        "los une, mostrando que g(menos uno) es igual a menos g(uno).",
        "\n".join(p)), FIGURAS_MAT4B)


def exponencial_logaritmica_inversas() -> None:
    """La exponencial y la logarítmica son funciones inversas: sus gráficas son reflejo una de otra en y = x."""
    ancho, alto = 640, 460
    p = []
    p.append(flecha_def("ejeflecha7", TINTA))
    p.append(texto(320, 26, "Exponencial y logarítmica: funciones inversas", "tt"))

    p.append("  <!-- ejes -->")
    p.append(flecha(110, 280, 530, 280, TINTA, "ejeflecha7", 1.6))
    p.append(flecha(260, 430, 260, 30, TINTA, "ejeflecha7", 1.6))
    p.append(texto(537, 285, "X", "et", "start"))
    p.append(texto(260, 22, "Y", "et", "middle"))
    p.append(texto(251, 292, "O", "num", "end"))

    p.append("  <!-- recta y = x -->")
    p.append(f'  <line x1="134" y1="406" x2="470" y2="70" stroke="{SUAVE}" stroke-width="1.8" '
             f'stroke-dasharray="6 4"/>')
    p.append(texto(440, 88, "y = x", "pq", "start", f' fill="{SUAVE}"'))

    p.append("  <!-- exponencial y = 2^x -->")
    p.append(f'  <path d="M 134 274.75 L 176 269.5 L 218 259 L 239 250.3 L 260 238 L 281 220.6 L 302 196 '
             f'L 323 161.2 L 344 112 L 357.4 70"\n'
             f'        fill="none" stroke="{AGUA_B}" stroke-width="2.6"/>')
    p.append(texto(330, 62, "y = 2ˣ", "pq", "start", f' fill="{AGUA_B}"'))

    p.append("  <!-- logaritmica y = log2 x -->")
    p.append(f'  <path d="M 265.25 406 L 270.5 364 L 281 322 L 289.7 301 L 302 280 L 319.4 259 L 344 238 '
             f'L 378.8 217 L 428 196 L 470 182.6"\n'
             f'        fill="none" stroke="{CALOR}" stroke-width="2.6"/>')
    p.append(texto(478, 180, "y = log₂x", "pq", "start", f' fill="{CALOR}"'))

    p.append("  <!-- puntos simetricos -->")
    p.append(f'  <line x1="302" y1="196" x2="344" y2="238" stroke="{ORO}" stroke-width="1.8" '
             f'stroke-dasharray="4 3"/>')
    p.append(f'  <circle cx="302" cy="196" r="5" fill="{TINTA}"/>')
    p.append(texto(292, 186, "(1, 2)", "num", "end"))
    p.append(f'  <circle cx="344" cy="238" r="5" fill="{TINTA}"/>')
    p.append(texto(354, 252, "(2, 1)", "num", "start"))

    p.append(texto(320, 450, "Cada punto (a, b) de la exponencial tiene su reflejo (b, a) en la logarítmica.",
                   "pq", "middle"))

    escribe("exponencial-logaritmica-inversas.svg", documento(
        ancho, alto,
        "Función exponencial y su inversa logarítmica, reflejadas en la recta y = x",
        "Un plano cartesiano muestra tres curvas. En azul, la función exponencial y igual a dos elevado a "
        "x, que pasa por (0, 1) y (1, 2) y crece cada vez más deprisa hacia la derecha, acercándose al eje "
        "X por la izquierda sin tocarlo nunca. En color teja, la función logarítmica y igual a logaritmo "
        "en base dos de x, que pasa por (1, 0) y (2, 1) y crece cada vez más despacio hacia la derecha, "
        "acercándose al eje Y por abajo sin tocarlo nunca. Una línea de puntos gris representa la recta y "
        "igual a x. Las dos curvas son reflejo exacto una de otra respecto a esa recta: el punto (1, 2) de "
        "la exponencial y el punto (2, 1) de la logarítmica, unidos por una línea de puntos dorada, son "
        "simétricos respecto a la recta y = x, igual que ocurre con cualquier otro par de puntos de ambas "
        "gráficas.",
        "\n".join(p)), FIGURAS_MAT4B)


def dispersion_correlacion() -> None:
    """Una recta de regresión resume la tendencia de una nube de puntos con correlación fuerte."""
    ancho, alto = 640, 420
    p = []
    p.append(flecha_def("ejeflecha8", TINTA))
    p.append(texto(320, 26, "Entrenamiento y tiempo de carrera: correlación negativa", "tt"))

    p.append("  <!-- cuadricula -->")
    p.append("""  <g stroke="#e4e7eb" stroke-width="1">
    <line x1="190" y1="40" x2="190" y2="350"/>
    <line x1="290" y1="40" x2="290" y2="350"/>
    <line x1="390" y1="40" x2="390" y2="350"/>
    <line x1="490" y1="40" x2="490" y2="350"/>
    <line x1="70" y1="275" x2="560" y2="275"/>
    <line x1="70" y1="200" x2="560" y2="200"/>
    <line x1="70" y1="125" x2="560" y2="125"/>
    <line x1="70" y1="50" x2="560" y2="50"/>
  </g>""")

    p.append("  <!-- ejes -->")
    p.append(flecha(70, 350, 560, 350, TINTA, "ejeflecha8", 1.6))
    p.append(flecha(90, 370, 90, 40, TINTA, "ejeflecha8", 1.6))
    p.append(texto(320, 392, "Horas de entrenamiento semanales", "et", "middle"))
    p.append(texto(30, 205, "Tiempo en 5 km (min)", "et", "middle", ' transform="rotate(-90 30 205)"'))

    p.append("""  <g class="num" text-anchor="middle">
    <text x="90" y="366">0</text>
    <text x="190" y="366">2</text>
    <text x="290" y="366">4</text>
    <text x="390" y="366">6</text>
    <text x="490" y="366">8</text>
  </g>""")
    p.append("""  <g class="num" text-anchor="end">
    <text x="82" y="354">15</text>
    <text x="82" y="279">20</text>
    <text x="82" y="204">25</text>
    <text x="82" y="129">30</text>
    <text x="82" y="54">35</text>
  </g>""")

    p.append("  <!-- recta de regresion -->")
    p.append(f'  <line x1="140" y1="69.5" x2="540" y2="321.5" stroke="{CALOR}" stroke-width="2.6"/>')
    p.append(texto(420, 240, "y = −2,1x + 35,8", "pq", "start", f' fill="{CALOR}"'))

    p.append("  <!-- puntos -->")
    p.append(f"""  <g fill="{AGUA_B}" stroke="{TINTA}" stroke-width="1">
    <circle cx="190" cy="95" r="5.5"/>
    <circle cx="240" cy="125" r="5.5"/>
    <circle cx="290" cy="170" r="5.5"/>
    <circle cx="340" cy="200" r="5.5"/>
    <circle cx="390" cy="230" r="5.5"/>
    <circle cx="490" cy="275" r="5.5"/>
  </g>""")

    p.append(texto(320, 410, "r = −0,97: relación negativa muy fuerte, los puntos casi alineados sobre la recta.",
                   "pq", "middle"))

    escribe("dispersion-correlacion.svg", documento(
        ancho, alto,
        "Diagrama de dispersión con correlación negativa y su recta de regresión",
        "Un diagrama de dispersión con el eje horizontal para las horas de entrenamiento semanales y el "
        "eje vertical para el tiempo en una carrera de 5 kilómetros, en minutos. Seis puntos representan a "
        "seis corredores: (2, 32), (3, 30), (4, 27), (5, 25), (6, 23) y (8, 20). A medida que aumentan las "
        "horas de entrenamiento, el tiempo de carrera disminuye de forma clara: es una tendencia negativa. "
        "Una recta de regresión, de ecuación y igual a menos dos coma uno x más treinta y cinco coma ocho, "
        "atraviesa la nube de puntos ajustándose muy bien a ellos, coherente con un coeficiente de "
        "correlación de menos cero coma noventa y siete, una relación negativa muy fuerte.",
        "\n".join(p)), FIGURAS_MAT4B)


def arbol_sin_reposicion() -> None:
    """Sin reposición, las probabilidades del segundo nivel del árbol cambian según lo que salió antes."""
    ancho, alto = 720, 420
    p = []
    p.append(texto(360, 24, "Extracción de 2 bolas sin reposición (4 verdes + 6 blancas)", "tt"))

    p.append("  <!-- inicio -->")
    p.append(f'  <circle cx="50" cy="210" r="4.5" fill="{TINTA}"/>')

    p.append("  <!-- nivel 1 -->")
    p.append(f'  <line x1="50" y1="210" x2="250" y2="110" stroke="{AGUA_B}" stroke-width="2.4"/>')
    p.append(f'  <line x1="50" y1="210" x2="250" y2="310" stroke="{ORO}" stroke-width="2.4"/>')
    p.append(texto(140, 150, "4/10", "pq", "middle", f' fill="{AGUA_B}"'))
    p.append(texto(140, 278, "6/10", "pq", "middle", f' fill="{ORO}"'))

    p.append(f'  <circle cx="250" cy="110" r="4.5" fill="{TINTA}"/>')
    p.append(f'  <circle cx="250" cy="310" r="4.5" fill="{TINTA}"/>')
    p.append(texto(256, 100, "1ª: Verde", "et", "start", f' fill="{AGUA_B}"'))
    p.append(texto(256, 330, "1ª: Blanca", "et", "start", f' fill="{ORO}"'))

    p.append("  <!-- nivel 2, desde Verde -->")
    p.append(f'  <line x1="250" y1="110" x2="470" y2="60" stroke="{AGUA_B}" stroke-width="2.4"/>')
    p.append(f'  <line x1="250" y1="110" x2="470" y2="160" stroke="{ORO}" stroke-width="2.4"/>')
    p.append(texto(360, 76, "3/9", "pq", "middle", f' fill="{AGUA_B}"'))
    p.append(texto(360, 144, "6/9", "pq", "middle", f' fill="{ORO}"'))

    p.append("  <!-- nivel 2, desde Blanca -->")
    p.append(f'  <line x1="250" y1="310" x2="470" y2="260" stroke="{AGUA_B}" stroke-width="2.4"/>')
    p.append(f'  <line x1="250" y1="310" x2="470" y2="360" stroke="{ORO}" stroke-width="2.4"/>')
    p.append(texto(360, 276, "4/9", "pq", "middle", f' fill="{AGUA_B}"'))
    p.append(texto(360, 344, "5/9", "pq", "middle", f' fill="{ORO}"'))

    p.append("  <!-- hojas -->")
    p.append(f'  <circle cx="470" cy="60" r="4" fill="{TINTA}"/>')
    p.append(f'  <circle cx="470" cy="160" r="4" fill="{TINTA}"/>')
    p.append(f'  <circle cx="470" cy="260" r="4" fill="{TINTA}"/>')
    p.append(f'  <circle cx="470" cy="360" r="4" fill="{TINTA}"/>')

    p.append(texto(480, 56, "V-V: 4/10 · 3/9 = 2/15", "num", "start"))
    p.append(texto(480, 156, "V-B: 4/10 · 6/9 = 4/15", "num", "start"))
    p.append(texto(480, 256, "B-V: 6/10 · 4/9 = 4/15", "num", "start"))
    p.append(texto(480, 356, "B-B: 6/10 · 5/9 = 1/3", "num", "start"))

    p.append(texto(360, 400, "Sin reposición, 3/9 ≠ 4/9: la probabilidad del 2.º nivel depende de la 1.ª "
                   "bola extraída.", "pq", "middle"))

    escribe("arbol-sin-reposicion.svg", documento(
        ancho, alto,
        "Diagrama de árbol de una extracción sin reposición",
        "Un diagrama de árbol de dos niveles para la extracción de dos bolas, sin devolver la primera, de "
        "una bolsa con cuatro bolas verdes y seis blancas (diez en total). En el primer nivel, dos ramas "
        "salen del inicio: una hacia «primera bola verde», con probabilidad cuatro décimos, y otra hacia "
        "«primera bola blanca», con probabilidad seis décimos. Del nodo «primera verde» salen dos ramas de "
        "segundo nivel: «segunda verde», con probabilidad tres novenos, porque ya solo quedan tres verdes "
        "de nueve bolas, y «segunda blanca», con probabilidad seis novenos. Del nodo «primera blanca» "
        "salen otras dos ramas de segundo nivel, con probabilidades distintas: «segunda verde», con "
        "probabilidad cuatro novenos, porque las cuatro verdes originales siguen todas en la bolsa, y "
        "«segunda blanca», con probabilidad cinco novenos, porque ya solo quedan cinco blancas de nueve. "
        "La figura señala que, al no haber reposición, las probabilidades del segundo nivel dependen de "
        "qué bola salió primero: tres novenos y cuatro novenos son distintas, mientras que en una "
        "extracción con reposición ambas ramas de «segunda verde» valdrían siempre cuatro décimos.",
        "\n".join(p)), FIGURAS_MAT4B)


# --- Física y Química · 4º ESO ----------------------------------------------

def graficas_mru_mrua_4eso() -> None:
    """MRU frente a MRUA: velocidad-tiempo y espacio-tiempo, uno junto al otro."""
    ancho, alto = 720, 360
    p = [flecha_def("mru4", TINTA)]

    def ejes(ox, oy, ancho_ej, alto_ej, etiqueta_y):
        q = [flecha(ox, oy + 8, ox, oy - alto_ej - 14, TINTA, "mru4", 1.6),
             flecha(ox - 8, oy, ox + ancho_ej + 14, oy, TINTA, "mru4", 1.6)]
        q.append(texto(ox - 6, oy - alto_ej - 22, etiqueta_y, "et", "end"))
        q.append(texto(ox + ancho_ej + 12, oy - 10, "t (s)", "et", "end"))
        return q

    p.append(texto(190, 28, "Velocidad – tiempo", "tt"))
    ox, oy = 90, 190
    p += ejes(ox, oy, 200, 140, "v (m/s)")
    p.append(f'  <line x1="{ox}" y1="{oy-70}" x2="{ox+200}" y2="{oy-70}" '
             f'stroke="{FRIO}" stroke-width="3"/>')
    p.append(texto(ox + 205, oy - 78, "MRU", "et", "start"))
    p.append(f'  <line x1="{ox}" y1="{oy}" x2="{ox+180}" y2="{oy-130}" '
             f'stroke="{CALOR}" stroke-width="3"/>')
    p.append(texto(ox + 184, oy - 138, "MRUA", "et", "start"))
    p += pie_figura(60, 232, [
        "MRU: recta horizontal, la velocidad no cambia.",
        "MRUA: recta inclinada, la velocidad crece a ritmo constante.",
    ])

    p.append(texto(570, 28, "Espacio – tiempo", "tt"))
    ox = 470
    p += ejes(ox, oy, 200, 140, "e (m)")
    p.append(f'  <line x1="{ox}" y1="{oy}" x2="{ox+200}" y2="{oy-140}" '
             f'stroke="{FRIO}" stroke-width="3"/>')
    p.append(texto(ox + 150, oy - 155, "MRU", "et"))
    p.append(f'  <path d="M {ox} {oy} Q {ox+120} {oy-20}, {ox+180} {oy-140}" '
             f'fill="none" stroke="{CALOR}" stroke-width="3"/>')
    p.append(texto(ox + 60, oy - 8, "MRUA", "et"))
    p += pie_figura(440, 232, [
        "MRU: recta, avanza igual cada segundo.",
        "MRUA: curva, avanza cada vez más.",
    ])

    p += pie_figura(60, 320, [
        "Comparación directa: en el MRU las dos gráficas son rectas (una",
        "horizontal, otra inclinada); en el MRUA ninguna de las dos lo es.",
    ])

    escribe("graficas-mru-mrua.svg", documento(
        ancho, alto,
        "Comparación de las gráficas de un MRU y un MRUA",
        "Dos pares de gráficas. A la izquierda, velocidad frente a tiempo: "
        "una recta horizontal azul para el movimiento rectilíneo uniforme, "
        "porque la velocidad no cambia, y una recta roja inclinada hacia "
        "arriba para el movimiento uniformemente acelerado, porque la "
        "velocidad crece a ritmo constante. A la derecha, espacio frente a "
        "tiempo: una recta azul para el MRU, porque se avanza la misma "
        "distancia cada segundo, y una curva roja cada vez más inclinada "
        "para el MRUA, porque cada segundo se recorre más distancia que el "
        "anterior.",
        "\n".join(p)), FIGURAS_FQ4)


def arbol_nomenclatura_inorganica() -> None:
    """De metal/no metal a óxido, hidróxido, oxoácido y sal ternaria."""
    ancho, alto = 720, 320
    p = [flecha_def("nom", BORDE)]

    def caja(x, y, w, h, titulo, sub=""):
        q = [f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" '
             f'class="caja"/>']
        q.append(texto(x + w / 2, y + h / 2 - (4 if sub else -5), titulo, "et"))
        if sub:
            q.append(texto(x + w / 2, y + h / 2 + 15, sub, "pq"))
        return q

    p += caja(20, 40, 150, 50, "Metal + O₂", "óxido metálico")
    p += caja(20, 190, 150, 50, "No metal + O₂", "óxido no metálico")
    p += caja(290, 40, 150, 50, "Hidróxido", "óxido metálico + H₂O")
    p += caja(290, 190, 150, 50, "Oxoácido", "óxido no metálico + H₂O")
    p += caja(560, 115, 150, 50, "Sal ternaria", "oxoácido − H⁺ + metal")

    p.append(flecha(170, 65, 288, 65, BORDE, "nom", 2))
    p.append(flecha(170, 215, 288, 215, BORDE, "nom", 2))
    p.append(flecha(440, 215, 558, 150, BORDE, "nom", 2))
    p.append(texto(500, 175, "+ metal, − H⁺", "pq"))

    p += pie_figura(20, 285, [
        "Dos caminos paralelos —metal y no metal— que solo se cruzan al",
        "final, cuando el oxoácido cede un H⁺ y lo sustituye un metal.",
    ])

    escribe("arbol-nomenclatura-inorganica.svg", documento(
        ancho, alto,
        "De metales y no metales a óxidos, hidróxidos, oxoácidos y sales",
        "Un diagrama de flujo con dos caminos que empiezan separados y "
        "convergen al final. El camino superior parte de «metal más "
        "oxígeno», que da un óxido metálico, y con agua se convierte en un "
        "hidróxido. El camino inferior parte de «no metal más oxígeno», que "
        "da un óxido no metálico, y con agua se convierte en un oxoácido. "
        "Una flecha final conecta el oxoácido con una caja de «sal "
        "ternaria», etiquetada «más metal, menos H+», mostrando que la sal "
        "se forma cuando el oxoácido cede un hidrógeno y lo ocupa un metal "
        "procedente del primer camino.",
        "\n".join(p)), FIGURAS_FQ4)


def historia_modelos_atomicos() -> None:
    """Cuatro modelos en fila: cada uno resuelve lo que el anterior no explicaba."""
    ancho, alto = 720, 320
    p = [flecha_def("hist4", TINTA)]
    p.append(texto(360, 26,
                    "Una cadena de modelos, cada uno más ajustado que el anterior", "tt"))

    centros = [110, 280, 450, 620]

    # Thomson: esfera positiva con electrones incrustados, «pudin de pasas».
    cx = centros[0]
    p.append(f'  <circle cx="{cx}" cy="140" r="46" fill="{ORO}" '
              f'fill-opacity="0.28" stroke="{BORDE}" stroke-width="1.6"/>')
    rnd = random.Random(1)
    for _ in range(9):
        ang = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(6, 36)
        ex = cx + d * math.cos(ang)
        ey = 140 + d * math.sin(ang)
        p.append(f'  <circle cx="{ex:.1f}" cy="{ey:.1f}" r="4" fill="{AGUA_B}"/>')
    p.append(texto(cx, 202, "Thomson (1904)", "et"))
    p.append(texto(cx, 218, "pudin de pasas", "pq"))

    # Rutherford: núcleo diminuto y un electrón en una órbita cualquiera.
    cx = centros[1]
    p.append(f'  <circle cx="{cx}" cy="140" r="46" fill="none" '
              f'stroke="{SUAVE}" stroke-width="1.2" stroke-dasharray="3 4"/>')
    p.append(f'  <circle cx="{cx}" cy="140" r="6" fill="{CALOR}"/>')
    p.append(f'  <circle cx="{cx+46}" cy="140" r="5" fill="{AGUA_B}"/>')
    p.append(texto(cx, 202, "Rutherford (1911)", "et"))
    p.append(texto(cx, 218, "núcleo, órbita libre", "pq"))

    # Bohr: unas pocas órbitas fijas y numeradas.
    cx = centros[2]
    p.append(f'  <circle cx="{cx}" cy="140" r="5" fill="{CALOR}"/>')
    for r in (22, 40):
        p.append(f'  <circle cx="{cx}" cy="140" r="{r}" fill="none" '
                  f'stroke="{SUAVE}" stroke-width="1.2"/>')
    p.append(f'  <circle cx="{cx+40}" cy="140" r="5" fill="{AGUA_B}"/>')
    p.append(texto(cx, 202, "Bohr (1913)", "et"))
    p.append(texto(cx, 218, "pocas órbitas fijas", "pq"))

    # Bohr-Sommerfeld: añade órbitas elípticas a las circulares.
    cx = centros[3]
    p.append(f'  <circle cx="{cx}" cy="140" r="5" fill="{CALOR}"/>')
    p.append(f'  <circle cx="{cx}" cy="140" r="22" fill="none" '
              f'stroke="{SUAVE}" stroke-width="1.2"/>')
    p.append(f'  <ellipse cx="{cx}" cy="140" rx="40" ry="22" fill="none" '
              f'stroke="{SUAVE}" stroke-width="1.2" '
              f'transform="rotate(30 {cx} 140)"/>')
    p.append(f'  <circle cx="{cx+22}" cy="140" r="5" fill="{AGUA_B}"/>')
    p.append(texto(cx, 202, "Bohr-Sommerfeld (1916)", "et"))
    p.append(texto(cx, 218, "+ órbitas elípticas", "pq"))

    for x1, x2 in zip(centros, centros[1:]):
        p.append(flecha(x1 + 50, 140, x2 - 50, 140, TINTA, "hist4", 1.8))

    p += pie_figura(20, 260, [
        "Cada modelo explicaba todo lo conocido hasta entonces y cayó al",
        "aparecer un dato nuevo que no encajaba: así avanza la ciencia.",
    ])

    escribe("historia-modelos-atomicos.svg", documento(
        ancho, alto,
        "La cadena de modelos atómicos, de Thomson a Bohr-Sommerfeld",
        "Cuatro modelos atómicos en fila, unidos por flechas que indican el "
        "orden histórico. El de Thomson, de 1904, es una esfera positiva "
        "con electrones incrustados como pasas en un pudin. El de "
        "Rutherford, de 1911, tiene un núcleo diminuto rodeado de un "
        "electrón que puede estar en cualquier órbita. El de Bohr, de "
        "1913, restringe el electrón a unas pocas órbitas circulares fijas "
        "y numeradas. El de Bohr-Sommerfeld, de 1916, añade también "
        "órbitas elípticas a las circulares. La secuencia deja ver que "
        "cada modelo resuelve un problema del anterior sin descartarlo del "
        "todo.",
        "\n".join(p)), FIGURAS_FQ4)


def grupos_funcionales() -> None:
    """Los cuatro grupos funcionales de la unidad, en paralelo, con su ejemplo."""
    ancho, alto = 720, 300
    p = []
    p.append(texto(360, 26,
                    "Los grupos funcionales cambian el comportamiento de la molécula", "tt"))

    def caja(x, y, w, h, formula, familia, detalle, color):
        q = [f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" '
             f'fill="{color}" fill-opacity="0.14" stroke="{color}" '
             f'stroke-width="1.8"/>']
        q.append(texto(x + w / 2, y + 36, formula, "tt"))
        q.append(texto(x + w / 2, y + 60, familia, "et"))
        q.append(texto(x + w / 2, y + 80, detalle, "pq"))
        return q

    grupos = [
        (30, "R—OH", "Alcohol", "hidroxilo", SOLIDO),
        (200, "R—CO—R'", "Aldehído / cetona", "carbonilo", CALOR),
        (370, "R—COOH", "Ácido carboxílico", "carboxilo", ORO),
        (540, "R—NH₂", "Amina", "amino", AGUA_B),
    ]
    w, h, y = 150, 100, 90
    for x, formula, familia, detalle, color in grupos:
        p += caja(x, y, w, h, formula, familia, detalle, color)

    p += pie_figura(20, 230, [
        "En los cuatro, «R» representa el resto de la cadena de carbono, sin",
        "cambios; lo que varía es el pequeño grupo de átomos añadido.",
    ])

    escribe("grupos-funcionales.svg", documento(
        ancho, alto,
        "Los cuatro grupos funcionales de la unidad, comparados en paralelo",
        "Cuatro recuadros en fila, cada uno con la fórmula abreviada de un "
        "grupo funcional unido a R, que representa el resto de la cadena "
        "de carbono. De izquierda a derecha: R-OH, el grupo hidroxilo, de "
        "los alcoholes; R-CO-R prima, el grupo carbonilo, de aldehídos y "
        "cetonas; R-COOH, el grupo carboxilo, de los ácidos carboxílicos; "
        "y R-NH2, el grupo amino, de las aminas. La comparación deja ver "
        "que los cuatro comparten la misma cadena de carbono y solo cambia "
        "el pequeño grupo de átomos añadido al final.",
        "\n".join(p)), FIGURAS_FQ4)


def empuje_arquimedes_casos() -> None:
    """Tres cuerpos, tres relaciones E-P: flota, equilibrio y se hunde."""
    ancho, alto = 720, 360
    p = [flecha_def("emp4", AGUA_B), flecha_def("pes4", CALOR)]
    p.append(texto(360, 26, "El empuje frente al peso: tres desenlaces posibles", "tt"))

    paneles = [
        (10, "Flota", "E > P", "flota"),
        (250, "Equilibrio", "E = P", "suspendido"),
        (490, "Se hunde", "E < P", "fondo"),
    ]
    cuba_w, cuba_h = 210, 160
    cuba_y = 90
    y_agua = cuba_y + 34
    lado = 50

    for x0, titulo, relacion, caso in paneles:
        p.append(texto(x0 + cuba_w / 2, 54, titulo, "tt"))
        p.append(f'  <rect x="{x0}" y="{y_agua}" width="{cuba_w}" '
                  f'height="{cuba_y + cuba_h - y_agua}" fill="{AGUA_R}"/>')
        p.append(f'  <path d="M {x0} {cuba_y} L {x0} {cuba_y + cuba_h} '
                  f'L {x0 + cuba_w} {cuba_y + cuba_h} L {x0 + cuba_w} {cuba_y}" '
                  f'fill="none" stroke="{BORDE}" stroke-width="2"/>')
        cx = x0 + cuba_w / 2
        if caso == "flota":
            y_obj = y_agua - lado * 0.4
            l_emp, l_pes = 54, 30
        elif caso == "fondo":
            y_obj = cuba_y + cuba_h - lado - 2
            l_emp, l_pes = 26, 40
        else:
            y_obj = y_agua + 30
            l_emp, l_pes = 42, 42
        p.append(f'  <rect x="{cx - lado / 2}" y="{y_obj:.1f}" width="{lado}" '
                  f'height="{lado}" rx="4" fill="{SUAVE}" stroke="{BORDE}" '
                  f'stroke-width="1.6"/>')
        centro_y = y_obj + lado / 2
        p.append(flecha(cx - 16, centro_y, cx - 16, centro_y - l_emp,
                         AGUA_B, "emp4", 2.2))
        p.append(texto(cx - 16, centro_y - l_emp - 8, "E", "et"))
        p.append(flecha(cx + 16, centro_y, cx + 16, centro_y + l_pes,
                         CALOR, "pes4", 2.2))
        p.append(texto(cx + 16, centro_y + l_pes + 18, "P", "et"))
        p.append(texto(cx, cuba_y + cuba_h + 64, relacion, "et"))

    p += pie_figura(10, 334, [
        "La longitud de cada flecha refleja la magnitud relativa de esa fuerza.",
    ])

    escribe("empuje-arquimedes-casos.svg", documento(
        ancho, alto,
        "Los tres desenlaces posibles al comparar empuje y peso",
        "Tres cubetas con agua, cada una con un cuerpo sumergido y dos "
        "flechas: el empuje, hacia arriba, y el peso, hacia abajo. En el "
        "primer panel, «flota», el empuje es mayor que el peso, se dibuja "
        "más largo, y el cuerpo asoma sobre la superficie. En el segundo, "
        "«equilibrio», el empuje y el peso son iguales, las dos flechas "
        "miden lo mismo, y el cuerpo queda suspendido en mitad del agua "
        "sin tocar el fondo. En el tercero, «se hunde», el peso es mayor "
        "que el empuje, se dibuja más largo, y el cuerpo, sumergido del "
        "todo, descansa en el fondo de la cubeta.",
        "\n".join(p)), FIGURAS_FQ4)


# --- Biología y Geología · 4º ESO --------------------------------------------

def fases_mitosis() -> None:
    """Cuatro paneles esquemáticos: profase, metafase, anafase, telofase."""
    ancho, alto = 720, 260
    p = []
    paneles = [
        (0, "Profase", ["se condensan y", "se hacen visibles"]),
        (180, "Metafase", ["se alinean en el", "ecuador de la célula"]),
        (360, "Anafase", ["las cromátidas se", "separan a los polos"]),
        (540, "Telofase", ["se forman dos", "núcleos, uno por polo"]),
    ]
    for x0, nombre, pie in paneles:
        cx = x0 + 90
        p.append(texto(cx, 26, nombre, "tt"))
        p.append(f'  <ellipse cx="{cx}" cy="120" rx="70" ry="85" '
                  f'fill="none" stroke="{BORDE}" stroke-width="1.6"/>')
        p += pie_figura(x0 + 6, 216, pie)

    # Profase: cromosomas condensados dispersos por el núcleo.
    for ang, r in ((30, 22), (150, 26), (250, 20), (330, 18)):
        cx = 90 + r * math.cos(math.radians(ang)) * 0.6
        cy = 120 + r * math.sin(math.radians(ang)) * 0.6
        p.append(f'  <rect x="{cx-10:.0f}" y="{cy-4:.0f}" width="20" '
                  f'height="8" rx="4" fill="{CALOR}" '
                  f'transform="rotate({ang} {cx:.0f} {cy:.0f})"/>')

    # Metafase: cromosomas alineados en el ecuador (línea central).
    p.append(f'  <line x1="{180+30}" y1="120" x2="{180+150}" y2="120" '
              f'stroke="{SUAVE}" stroke-width="1" stroke-dasharray="3 3"/>')
    for i in range(4):
        cx = 180 + 55 + i * 20
        p.append(f'  <rect x="{cx-4}" y="105" width="8" height="30" rx="3" '
                  f'fill="{CALOR}"/>')
        p.append(f'  <line x1="{cx}" y1="105" x2="{cx}" y2="135" '
                  f'stroke="{TINTA}" stroke-width="0.8"/>')

    # Anafase: cromátidas separándose hacia cada polo.
    p.append(flecha_def("mit", CALOR))
    for i in range(4):
        cx = 360 + 90
        dx = -25 + i * 17
        p.append(f'  <rect x="{cx+dx-4}" y="60" width="8" height="14" rx="3" '
                  f'fill="{CALOR}"/>')
        p.append(f'  <rect x="{cx+dx-4}" y="186" width="8" height="14" rx="3" '
                  f'fill="{CALOR}"/>')
    p.append(flecha(cx, 95, cx, 75, CALOR, "mit", 1.6))
    p.append(flecha(cx, 145, cx, 165, CALOR, "mit", 1.6))

    # Telofase: dos núcleos separados, cada uno con su lote de cromosomas.
    for signo in (-1, 1):
        ncx = 540 + 90 + signo * 40
        p.append(f'  <circle cx="{ncx}" cy="120" r="30" fill="none" '
                  f'stroke="{FRIO}" stroke-width="1.6" stroke-dasharray="4 3"/>')
        for i in range(3):
            p.append(f'  <rect x="{ncx-16+i*14}" y="110" width="8" '
                      f'height="20" rx="3" fill="{CALOR}"/>')

    escribe("fases-mitosis.svg", documento(
        ancho, alto,
        "Las cuatro fases de la mitosis",
        "Cuatro paneles con un óvalo representando la célula en cada uno. "
        "En profase, los cromosomas —dibujados como barras rojas cortas— "
        "aparecen dispersos y condensados por todo el interior. En "
        "metafase, los cromosomas se alinean en una línea discontinua "
        "central, el ecuador de la célula. En anafase, las cromátidas "
        "hermanas se separan y se desplazan hacia polos opuestos, "
        "señalado con flechas. En telofase, aparecen dos núcleos "
        "diferenciados, cada uno rodeado de una envoltura punteada y con "
        "su propio lote de cromosomas, uno en cada polo de la célula "
        "original.",
        "\n".join(p)), FIGURAS_BG4)


def capas_geosfera_composicion_mecanica() -> None:
    """Dos columnas de capas concéntricas: por composición y por mecánica."""
    ancho, alto = 720, 420
    p = []
    p.append(texto(190, 28, "Por composición", "tt"))
    p.append(texto(530, 28, "Por comportamiento mecánico", "tt"))

    y0 = 55  # profundidad 0 (superficie); +300 px = "centro" del esquema

    capas_izq = [
        ("Corteza", SOLIDO, 0, 20),
        ("Manto", LIQUIDO, 20, 180),
        ("Núcleo", ORO, 200, 100),
    ]
    ox = 190
    for nombre, color, y1, alto_capa in capas_izq:
        p.append(f'  <rect x="{ox-90}" y="{y0+y1}" width="180" '
                  f'height="{alto_capa}" fill="{color}" fill-opacity="0.55" '
                  f'stroke="{BORDE}" stroke-width="1.2"/>')
        p.append(texto(ox, y0 + y1 + alto_capa / 2 + 5, nombre, "et"))

    capas_der = [
        ("Litosfera", SOLIDO, 0, 25),
        ("Astenosfera", LIQUIDO, 25, 35),
        ("Mesosfera", SOLIDO, 60, 140),
        ("Núcleo externo", GAS, 200, 80),
        ("Núcleo interno", ORO, 280, 20),
    ]
    ox = 530
    for nombre, color, y1, alto_capa in capas_der:
        p.append(f'  <rect x="{ox-90}" y="{y0+y1}" width="180" '
                  f'height="{alto_capa}" fill="{color}" fill-opacity="0.55" '
                  f'stroke="{BORDE}" stroke-width="1.2"/>')
        clase = "pq" if alto_capa < 25 else "et"
        p.append(texto(ox, y0 + y1 + alto_capa / 2 + (4 if clase == "pq" else 5),
                        nombre, clase))

    # Única línea de alineación real: el límite manto/núcleo (por composición)
    # coincide exactamente con el límite mesosfera/núcleo externo (por
    # mecánica), porque el núcleo -sea cual sea el criterio- empieza ahí.
    p.append(f'  <line x1="280" y1="{y0+200}" x2="440" y2="{y0+200}" '
              f'stroke="{SUAVE}" stroke-width="1.3" stroke-dasharray="4 3"/>')
    # El límite corteza/manto, en cambio, NO coincide con ningún límite
    # mecánico: cae dentro de la litosfera, que se traga la corteza entera
    # más un trozo de manto. Se marca igual, para que se vea que no alinea.
    p.append(f'  <line x1="280" y1="{y0+20}" x2="440" y2="{y0+20}" '
              f'stroke="{SUAVE}" stroke-width="1" stroke-dasharray="2 4"/>')

    p += pie_figura(20, 380, [
        "El límite manto-núcleo SÍ coincide con el límite mesosfera-núcleo",
        "externo. El límite corteza-manto NO coincide con ningún límite",
        "mecánico: cae dentro de la litosfera, que incluye parte del manto.",
    ])

    escribe("capas-geosfera-composicion-mecanica.svg", documento(
        ancho, alto,
        "Las capas de la geosfera según composición y según mecánica",
        "Dos columnas de rectángulos apilados que representan cortes de la "
        "geosfera, de la superficie arriba al centro abajo. La columna "
        "izquierda muestra la división por composición: corteza, manto y "
        "núcleo, tres franjas gruesas. La columna derecha muestra la "
        "división por comportamiento mecánico: litosfera, muy fina; "
        "astenosfera; mesosfera; núcleo externo; y núcleo interno, cinco "
        "franjas de distinto grosor. Líneas discontinuas horizontales "
        "conectan ambas columnas a la misma profundidad, mostrando que la "
        "litosfera ocupa la corteza entera más la parte más superficial "
        "del manto, y que el límite entre mesosfera y núcleo externo "
        "coincide con el límite entre manto y núcleo.",
        "\n".join(p)), FIGURAS_BG4)


def corte_geologico_principios() -> None:
    """Corte esquemático con capas horizontales, una falla y una intrusión."""
    ancho, alto = 720, 340
    p = []
    p.append(texto(360, 26, "Corte geológico esquemático", "tt"))

    # Capas horizontales sedimentarias, de más antigua (abajo) a más moderna.
    capas = [
        ("Capa 1 (la más antigua)", 240, 40, "#c9dce8"),
        ("Capa 2", 200, 40, "#a9c9dd"),
        ("Capa 3", 160, 40, "#89b6d2"),
        ("Capa 4 (la más moderna)", 120, 40, "#6aa3c7"),
    ]
    ox, ancho_capa = 60, 420
    for nombre, y, h, color in capas:
        p.append(f'  <rect x="{ox}" y="{y}" width="{ancho_capa}" height="{h}" '
                  f'fill="{color}" stroke="{BORDE}" stroke-width="1.2"/>')
        p.append(texto(ox + ancho_capa + 10, y + h / 2 + 5, nombre, "pq",
                        "start"))

    # Falla que corta todas las capas: es más reciente que ellas.
    p.append(f'  <path d="M {ox+180} 120 L {ox+230} 280" fill="none" '
              f'stroke="{TINTA}" stroke-width="3"/>')
    p.append(texto(ox + 245, 200, "Falla", "et", "start"))

    # Intrusión ígnea que atraviesa las capas y la falla: es la más reciente.
    p.append(f'  <path d="M {ox+320} 280 C {ox+300} 200, {ox+340} 160, '
              f'{ox+330} 120" fill="none" stroke="{CALOR}" stroke-width="10" '
              f'stroke-linecap="round"/>')
    p.append(texto(ox + 260, 100, "Intrusión ígnea", "et", "start"))

    p += pie_figura(20, 315, [
        "Orden de formación (superposición e intersección): capa 1 → capa 2",
        "→ capa 3 → capa 4 → falla (corta las capas) → intrusión (corta todo).",
    ])

    escribe("corte-geologico-principios.svg", documento(
        ancho, alto,
        "Corte geológico esquemático para aplicar los principios de datación relativa",
        "Un bloque diagrama con cuatro capas horizontales apiladas, "
        "etiquetadas de la 1, abajo y más antigua, a la 4, arriba y más "
        "moderna, siguiendo el principio de superposición. Una falla, "
        "dibujada como una línea oscura diagonal, atraviesa las cuatro "
        "capas de lado a lado, lo que indica que es posterior a todas "
        "ellas según el principio de intersección. Una intrusión ígnea, "
        "dibujada como una franja roja sinuosa, atraviesa tanto las capas "
        "como la propia falla, lo que indica que es la estructura más "
        "reciente de todo el corte.",
        "\n".join(p)), FIGURAS_BG4)


def transcripcion_traduccion() -> None:
    """El dogma central en dibujo: ADN → ARNm en el núcleo, ARNm → proteína en el ribosoma."""
    ancho, alto = 720, 340
    p = [flecha_def("tt4", TINTA)]
    p.append(texto(360, 26, "Del ADN a la proteína: transcripción y traducción", "tt"))

    # Zonas: núcleo (izquierda) y citoplasma (derecha), separadas por la
    # envoltura nuclear (el hueco entre los dos recuadros discontinuos).
    p.append(f'  <rect x="20" y="50" width="330" height="250" rx="10" '
              f'fill="none" stroke="{SUAVE}" stroke-width="1.4" '
              f'stroke-dasharray="5 4"/>')
    p.append(texto(185, 74, "NÚCLEO", "tt"))
    p.append(f'  <rect x="370" y="50" width="330" height="250" rx="10" '
              f'fill="none" stroke="{SUAVE}" stroke-width="1.4" '
              f'stroke-dasharray="5 4"/>')
    p.append(texto(535, 74, "CITOPLASMA", "tt"))

    # ADN: doble cadena con peldaños de color, dentro del núcleo.
    adn_x1, adn_x2, adn_y1, adn_y2 = 55, 245, 110, 132
    p.append(f'  <line x1="{adn_x1}" y1="{adn_y1}" x2="{adn_x2}" y2="{adn_y1}" '
              f'stroke="{TINTA}" stroke-width="2.4"/>')
    p.append(f'  <line x1="{adn_x1}" y1="{adn_y2}" x2="{adn_x2}" y2="{adn_y2}" '
              f'stroke="{TINTA}" stroke-width="2.4"/>')
    for i in range(7):
        x = adn_x1 + i * (adn_x2 - adn_x1) / 6
        p.append(f'  <line x1="{x:.0f}" y1="{adn_y1}" x2="{x:.0f}" y2="{adn_y2}" '
                  f'stroke="{CALOR}" stroke-width="2.4"/>')
    p.append(texto(150, 98, "ADN (molde)", "et"))

    p.append(flecha(150, 140, 150, 172, TINTA, "tt4", 1.8))
    p.append(texto(168, 160, "transcripción", "pq", "start"))

    # ARNm recién formado, todavía dentro del núcleo.
    arnm_y = 190
    p.append(f'  <line x1="{adn_x1}" y1="{arnm_y}" x2="300" y2="{arnm_y}" '
              f'stroke="{AGUA_B}" stroke-width="2.6"/>')
    p.append(texto(150, arnm_y + 20, "ARNm", "et"))

    # Cruce de la envoltura nuclear hacia el citoplasma.
    p.append(flecha(300, arnm_y, 400, arnm_y, TINTA, "tt4", 1.8))
    p.append(texto(350, arnm_y - 10, "sale del núcleo", "pq"))

    # Ribosoma en el citoplasma: dos óvalos solapados, con el ARNm cruzando.
    p.append(f'  <line x1="400" y1="{arnm_y}" x2="650" y2="{arnm_y}" '
              f'stroke="{AGUA_B}" stroke-width="2.6"/>')
    p.append(f'  <ellipse cx="470" cy="{arnm_y}" rx="46" ry="26" '
              f'fill="{SUAVE}" fill-opacity="0.30" stroke="{BORDE}" '
              f'stroke-width="1.6"/>')
    p.append(f'  <ellipse cx="470" cy="{arnm_y + 20}" rx="34" ry="18" '
              f'fill="{SUAVE}" fill-opacity="0.45" stroke="{BORDE}" '
              f'stroke-width="1.6"/>')
    p.append(texto(470, arnm_y - 40, "ribosoma", "et"))

    p.append(flecha(470, arnm_y + 44, 470, arnm_y + 74, TINTA, "tt4", 1.8))
    p.append(texto(490, arnm_y + 62, "traducción", "pq", "start"))

    # Cadena de aminoácidos (proteína), cada uno de un color distinto.
    colores = [CALOR, ORO, SOLIDO, AGUA_B, CALOR]
    cy = arnm_y + 96
    for i, color in enumerate(colores):
        cx = 420 + i * 32
        p.append(f'  <circle cx="{cx}" cy="{cy}" r="13" fill="{color}"/>')
        if i > 0:
            p.append(f'  <line x1="{cx - 32 + 13}" y1="{cy}" x2="{cx - 13}" '
                      f'y2="{cy}" stroke="{TINTA}" stroke-width="1.6"/>')
    p.append(texto(420 + 2 * 32, cy + 26, "proteína (aminoácidos)", "et"))

    p += pie_figura(20, 320, [
        "La transcripción ocurre en el núcleo (ADN → ARNm); la traducción, en",
        "el citoplasma, sobre el ribosoma (ARNm → proteína).",
    ])

    escribe("transcripcion-traduccion.svg", documento(
        ancho, alto,
        "El dogma central en dibujo: transcripción y traducción",
        "Dos zonas separadas por una línea discontinua vertical que "
        "representa la envoltura nuclear. A la izquierda, el núcleo: una "
        "doble cadena de ADN, con peldaños de color entre las dos hebras, "
        "etiquetada molde, con una flecha hacia abajo etiquetada "
        "transcripción que lleva a una única hebra de ARN mensajero. Una "
        "flecha horizontal cruza la envoltura nuclear etiquetada sale del "
        "núcleo. A la derecha, el citoplasma: el ARN mensajero atraviesa "
        "un ribosoma, dibujado como dos óvalos solapados, y una flecha "
        "hacia abajo etiquetada traducción lleva a una cadena de cinco "
        "círculos de colores distintos conectados entre sí, representando "
        "los aminoácidos de la proteína recién formada.",
        "\n".join(p)), FIGURAS_BG4)


def cuadro_punnett_periquito() -> None:
    """Cruce Gg × Gg: los cuatro genotipos del cuadro, coloreados por fenotipo."""
    ancho, alto = 720, 360
    VERDE = "#4f8f5b"
    p = []
    p.append(texto(360, 26, "El cuadro de Punnett: cruce Gg × Gg", "tt"))

    def periquito(cx, cy, color):
        q = [f'  <ellipse cx="{cx}" cy="{cy + 6}" rx="16" ry="12" '
             f'fill="{color}"/>']
        q.append(f'  <circle cx="{cx - 14}" cy="{cy - 6}" r="9" fill="{color}"/>')
        q.append(f'  <path d="M {cx - 22} {cy - 6} L {cx - 32} {cy - 2} '
                  f'L {cx - 22} {cy + 2} z" fill="{ORO}"/>')
        return q

    gx0, gy0, w, h = 280, 110, 120, 100
    p.append(texto(gx0 + w, gy0 - 34, "Gametos del padre", "pq"))
    p.append(texto(gx0 + w / 2, gy0 - 14, "G", "et"))
    p.append(texto(gx0 + w * 1.5, gy0 - 14, "g", "et"))
    p.append(texto(gx0 - 46, gy0 + h, "Gametos", "pq"))
    p.append(texto(gx0 - 46, gy0 + h + 16, "de la madre", "pq"))
    p.append(texto(gx0 - 20, gy0 + h / 2, "G", "et"))
    p.append(texto(gx0 - 20, gy0 + h * 1.5, "g", "et"))

    celdas = [
        (gx0, gy0, "GG", VERDE),
        (gx0 + w, gy0, "Gg", VERDE),
        (gx0, gy0 + h, "Gg", VERDE),
        (gx0 + w, gy0 + h, "gg", AGUA_B),
    ]
    for x, y, genotipo, color in celdas:
        p.append(f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" '
                  f'class="caja"/>')
        p.append(texto(x + w / 2, y + 22, genotipo, "et"))
        p += periquito(x + w / 2, y + 62, color)

    p += pie_figura(20, 300, [
        "Cada progenitor Gg aporta gametos G o g a partes iguales; el cuadro",
        "combina las cuatro parejas posibles.",
    ])

    # Barra de proporción fenotípica: 3 verdes de cada 4 celdas, 1 azul.
    bx, by, bw, bh = 220, 332, 280, 20
    p.append(f'  <rect x="{bx}" y="{by}" width="{bw * 3 / 4}" height="{bh}" '
              f'fill="{VERDE}"/>')
    p.append(f'  <rect x="{bx + bw * 3 / 4}" y="{by}" width="{bw / 4}" '
              f'height="{bh}" fill="{AGUA_B}"/>')
    p.append(texto(bx + bw / 2, by - 8,
                    "3 verdes : 1 azul (proporción fenotípica)", "pq"))

    escribe("cuadro-punnett-periquito.svg", documento(
        ancho, alto,
        "Cuadro de Punnett del cruce Gg por Gg: tres periquitos verdes por cada azul",
        "Un cuadro de Punnett de dos por dos. En la fila y columna de "
        "cabecera, los gametos G y g que aporta cada progenitor Gg. "
        "Dentro, las cuatro combinaciones: GG, Gg, Gg y gg, cada una con "
        "un pequeño periquito de color. Los tres genotipos con al menos "
        "una G llevan un periquito verde, porque el verde es dominante; "
        "el genotipo gg lleva un periquito azul. Debajo, una barra "
        "horizontal dividida en cuatro partes iguales, tres verdes y una "
        "azul, resume visualmente la proporción fenotípica tres a uno.",
        "\n".join(p)), FIGURAS_BG4)


def arbol_hominizacion() -> None:
    """Un tronco con dos ramas finales: no hay una línea recta hacia nosotros."""
    ancho, alto = 720, 440
    p = [flecha_def("hom4", TINTA)]
    p.append(texto(360, 26,
                    "El árbol de la hominización: ramas, no una línea recta", "tt"))

    eje_x = 260
    nodos = [
        (340, "Australopithecus afarensis", "hace 3,5 Ma"),
        (280, "Homo habilis", "hace 2,3 Ma"),
        (220, "Homo erectus", "hace 1,8 Ma"),
    ]
    p.append(f'  <line x1="{eje_x}" y1="380" x2="{eje_x}" y2="{nodos[-1][0]}" '
              f'stroke="{TINTA}" stroke-width="2.4"/>')
    for y, nombre, fecha in nodos:
        p.append(f'  <circle cx="{eje_x}" cy="{y}" r="6" fill="{TINTA}"/>')
        p.append(texto(eje_x + 16, y + 5, nombre, "et", "start"))
        p.append(texto(eje_x - 16, y + 5, fecha, "pq", "end"))

    # La rama se bifurca en Homo erectus: dos caminos, no uno.
    p.append(f'  <path d="M {eje_x} {nodos[-1][0]} L 160 120" fill="none" '
              f'stroke="{TINTA}" stroke-width="2.4"/>')
    p.append(f'  <path d="M {eje_x} {nodos[-1][0]} L 380 100" fill="none" '
              f'stroke="{TINTA}" stroke-width="2.4"/>')

    # Rama de Homo neanderthalensis: se corta, está extinguida.
    p.append(f'  <circle cx="160" cy="120" r="6" fill="{CALOR}"/>')
    p.append(texto(176, 118, "Homo neanderthalensis", "et", "start"))
    p.append(texto(176, 136, "hace 400 000 años", "pq", "start"))
    p.append(f'  <line x1="150" y1="130" x2="170" y2="110" stroke="{CALOR}" '
              f'stroke-width="2.4"/>')
    p.append(f'  <line x1="150" y1="110" x2="170" y2="130" stroke="{CALOR}" '
              f'stroke-width="2.4"/>')
    p.append(texto(160, 160, "(extinguida)", "pq"))

    # Rama de Homo sapiens: continúa hasta hoy.
    p.append(f'  <circle cx="380" cy="100" r="6" fill="{FRIO}"/>')
    p.append(f'  <line x1="380" y1="100" x2="380" y2="50" stroke="{FRIO}" '
              f'stroke-width="2.4" marker-end="url(#hom4)"/>')
    p.append(texto(396, 98, "Homo sapiens", "et", "start"))
    p.append(texto(396, 116, "hace 300 000 años", "pq", "start"))
    p.append(texto(396, 48, "actualidad", "pq", "start"))

    p += pie_figura(20, 396, [
        "El eje no está a escala. Lo importante es la forma: un tronco común",
        "que se ramifica; una rama se extingue (neanderthal), otra continúa",
        "hasta nosotros (sapiens).",
    ])

    escribe("arbol-hominizacion.svg", documento(
        ancho, alto,
        "El árbol de la hominización: un tronco que se ramifica, no una línea recta",
        "Un eje temporal vertical con un tronco común: Australopithecus "
        "afarensis, hace 3,5 millones de años, en la base; luego Homo "
        "habilis, hace 2,3 millones de años; luego Homo erectus, hace 1,8 "
        "millones de años. En Homo erectus el tronco se bifurca en dos "
        "ramas. Una rama lleva a Homo neanderthalensis, hace 400 000 años, "
        "marcada con una cruz porque esa rama se extinguió. La otra rama "
        "lleva a Homo sapiens, hace 300 000 años, y continúa con una "
        "flecha abierta hasta la actualidad, la única rama de las dos que "
        "sigue viva hoy.",
        "\n".join(p)), FIGURAS_BG4)


# ===========================================================================
# Física y Química · 2º ESO — Cuadernos de ejercicios
# ===========================================================================
# Apoyo visual para ejercicios concretos (no para el apunte): un dato que el
# enunciado ya da en texto, pero que se lee mejor en un dibujo (probeta,
# vectores, circuito...). Van a ejercicios/figuras/, aparte de las del apunte.

def probeta_ejercicio_densidad() -> None:
    """Tema 3, ejercicio de reto: desplazamiento de agua con otros números."""
    ancho, alto = 720, 340
    p = [flecha_def("paso3", CALOR)]
    p.append(texto(360, 30, "Un cuerpo irregular en la probeta", "tt"))

    def probeta(x, nivel_ml, con_piedra, titulo, pie):
        q = []
        top, altura, w = 70, 200, 92
        q.append(texto(x + w / 2, 56, titulo, "et"))
        for ml in range(0, 141, 20):
            y = top + altura - ml * altura / 140
            q.append(f'  <line x1="{x}" y1="{y:.1f}" x2="{x+14}" '
                     f'y2="{y:.1f}" stroke="{BORDE}" stroke-width="1.2"/>')
            q.append(texto(x - 6, y + 5, str(ml), "num", "end"))
        y_agua = top + altura - nivel_ml * altura / 140
        q.append(f'  <rect x="{x}" y="{y_agua:.1f}" width="{w}" '
                 f'height="{top + altura - y_agua:.1f}" fill="{AGUA_R}"/>')
        if con_piedra:
            q.append(f'  <path d="M {x+28} {top+altura-22} l 14 -30 l 24 -4 '
                     f'l 14 24 l -10 20 z" fill="{SUAVE}" stroke="{BORDE}" '
                     f'stroke-width="1.4"/>')
        q.append(f'  <path d="M {x} {top} L {x} {top+altura} L {x+w} '
                 f'{top+altura} L {x+w} {top}" fill="none" stroke="{BORDE}" '
                 f'stroke-width="2"/>')
        q.append(f'  <line x1="{x-4}" y1="{y_agua:.1f}" x2="{x+w+4}" '
                 f'y2="{y_agua:.1f}" stroke="{AGUA_B}" stroke-width="2.4"/>')
        q.append(texto(x + w / 2, top + altura + 26, pie, "et"))
        return q

    p += probeta(96, 80, False, "1. Solo agua", "80 mL")
    p += probeta(316, 120, True, "2. Con el cuerpo dentro", "120 mL")
    p.append(flecha(228, 170, 300, 170, CALOR, "paso3", 2))

    p.append(f'  <rect x="500" y="120" width="184" height="104" rx="8" '
             f'fill="{CALOR}" fill-opacity="0.08" stroke="{CALOR}" '
             f'stroke-width="1.6"/>')
    p.append(texto(592, 148, "3. El dato", "et"))
    p.append(texto(592, 176, "masa = 316 g", "tt"))
    p.append(texto(592, 200, "¿volumen? ¿densidad?", "et"))
    p.append(flecha(452, 170, 492, 170, CALOR, "paso3", 2))

    p += pie_figura(60, 312, [
        "El nivel sube de 80 a 120 mL al sumergir el cuerpo por completo.",
        "Con la masa dada y el volumen que leas aquí, calcula su densidad.",
    ])

    escribe("probeta-ejercicio-densidad.svg", documento(
        ancho, alto,
        "Probeta antes y después de sumergir un cuerpo irregular, para calcular su densidad",
        "Dos probetas graduadas de cero a ciento cuarenta mililitros. En la "
        "primera hay agua hasta la marca de ochenta mililitros. En la "
        "segunda se ha sumergido por completo un cuerpo irregular y el nivel "
        "ha subido hasta ciento veinte. A la derecha, el dato que falta: la "
        "masa del cuerpo es de trescientos dieciséis gramos. Con el volumen "
        "desplazado que se lee en las probetas y esa masa, se puede calcular "
        "la densidad del cuerpo.",
        "\n".join(p)), FIGURAS_FQ2_EJ)


def atomo_capas_fluor() -> None:
    """Tema 5, ejercicio 13: leer Z en el dibujo en vez de darlo en texto."""
    ancho, alto = 720, 344
    p = []
    p.append(texto(360, 28, "¿Qué átomo es este?", "tt"))

    cx, cy = 360, 176
    p.append(f'  <circle cx="{cx}" cy="{cy}" r="10" fill="{CALOR}"/>')
    p.append(texto(cx, cy + 4, "+", "et", extra=' fill="#ffffff"'))

    radios = (48, 88)
    poblacion = (2, 7)
    for r, n in zip(radios, poblacion):
        p.append(f'  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
                 f'stroke="{SUAVE}" stroke-width="1.4" stroke-dasharray="3 5"/>')
        for i in range(n):
            a = (2 * math.pi * i / n) - math.pi / 2
            p.append(f'  <circle cx="{cx + r*math.cos(a):.1f}" '
                     f'cy="{cy + r*math.sin(a):.1f}" r="7" fill="{AGUA_B}"/>')

    p.append(texto(cx, cy - 116, "capa 1: 2 electrones", "pq"))
    p.append(texto(cx, cy - 100, "capa 2: 7 electrones", "pq"))
    p.append(texto(cx, 40, "número másico A = 19 (dato aparte, no está en el dibujo)",
                   "pq"))

    p += pie_figura(60, 272, [
        "En un átomo neutro, electrones = protones = Z.",
        "Cuenta los puntos de las dos capas para saber qué elemento es",
        "antes de calcular sus neutrones.",
    ])

    escribe("atomo-capas-fluor.svg", documento(
        ancho, alto,
        "Diagrama de capas electrónicas de un átomo neutro",
        "Un átomo representado con su núcleo en el centro y dos capas "
        "electrónicas alrededor, dibujadas como círculos discontinuos. En la "
        "primera capa, la más cercana al núcleo, hay dos electrones. En la "
        "segunda, más alejada, hay siete electrones. Se indica aparte que el "
        "número másico de este átomo es diecinueve, como dato adicional que "
        "no se puede leer en el propio dibujo.",
        "\n".join(p)), FIGURAS_FQ2_EJ)


def grafica_movimiento_tramos() -> None:
    """Tema 7, ejercicio 23: leer una gráfica espacio-tiempo por tramos."""
    ancho, alto = 720, 374
    ox, oy = 90, 300
    fx, fy = 660, 60

    def px(t):
        return ox + t * (fx - ox) / 28

    def py(e):
        return oy - e * (oy - fy) / 60

    p = [flecha_def("ejeg", TINTA)]
    p.append(flecha(ox, oy + 10, ox, fy - 10, TINTA, "ejeg", 1.6))
    p.append(flecha(ox - 10, oy, fx + 10, oy, TINTA, "ejeg", 1.6))
    p.append(texto(ox - 14, fy - 10, "e (m)", "et", "middle"))
    p.append(texto(fx + 4, oy + 30, "t (s)", "et", "end"))

    for e in (0, 20, 40, 60):
        p.append(f'  <line x1="{ox-5}" y1="{py(e):.1f}" x2="{ox}" '
                 f'y2="{py(e):.1f}" stroke="{TINTA}" stroke-width="1.3"/>')
        p.append(texto(ox - 11, py(e) + 5, str(e), "num", "end"))
    for t in (0, 10, 18, 28):
        p.append(f'  <line x1="{px(t):.1f}" y1="{oy}" x2="{px(t):.1f}" '
                 f'y2="{oy+5}" stroke="{TINTA}" stroke-width="1.3"/>')
        p.append(texto(px(t), oy + 20, str(t), "num"))

    puntos = [(0, 0), (10, 40), (18, 40), (28, 60)]
    d = " ".join(f"{'M' if i == 0 else 'L'} {px(t):.1f} {py(e):.1f}"
                 for i, (t, e) in enumerate(puntos))
    p.append(f'  <path d="{d}" fill="none" stroke="{CALOR}" stroke-width="3" '
             f'stroke-linejoin="round"/>')

    p.append(texto((px(0) + px(10)) / 2, py(20) - 12, "tramo A", "pq"))
    p.append(texto((px(10) + px(18)) / 2, py(40) - 12, "tramo B", "pq"))
    p.append(texto((px(18) + px(28)) / 2, py(50) - 12, "tramo C", "pq"))

    p += pie_figura(60, 336, [
        "Un ciclista recorre esta gráfica espacio-tiempo. Describe el",
        "tramo A, el B y el C, y di en cuál va más rápido.",
    ])

    escribe("grafica-movimiento-tramos.svg", documento(
        ancho, alto,
        "Gráfica espacio-tiempo de un movimiento en tres tramos",
        "Gráfica de espacio frente a tiempo con tres tramos. El tramo A va "
        "del origen hasta los diez segundos, subiendo de cero a cuarenta "
        "metros en línea recta. El tramo B va de los diez a los dieciocho "
        "segundos y es una línea horizontal a cuarenta metros: el cuerpo no "
        "avanza. El tramo C va de los dieciocho a los veintiocho segundos, "
        "subiendo de cuarenta a sesenta metros en línea recta, con menos "
        "pendiente que el tramo A.",
        "\n".join(p)), FIGURAS_FQ2_EJ)


def vectores_tres_fuerzas() -> None:
    """Tema 8, ejercicio 18: tres perros tirando de un trineo."""
    ancho, alto = 720, 290
    p = [flecha_def("fpos", CALOR), flecha_def("fneg", FRIO)]
    p.append(texto(360, 30, "Tres perros tiran del mismo trineo", "tt"))

    y = 140
    p.append(f'  <rect x="{330}" y="{y-22}" width="60" height="44" rx="5" '
             f'fill="{SUAVE}" fill-opacity="0.25" stroke="{BORDE}" '
             f'stroke-width="1.6"/>')
    p.append(texto(360, y + 5, "trineo", "pq"))

    p.append(flecha(390, y - 30, 520, y - 30, CALOR, "fpos", 2.6))
    p.append(texto(455, y - 42, "50 N", "et"))
    p.append(flecha(390, y + 30, 520, y + 30, CALOR, "fpos", 2.6))
    p.append(texto(455, y + 48, "50 N", "et"))
    p.append(flecha(330, y, 200, y, FRIO, "fneg", 2.6))
    p.append(texto(265, y - 12, "70 N", "et"))

    p += pie_figura(60, 232, [
        "Los dos perros de arriba y abajo tiran hacia la derecha; el de",
        "en medio tira hacia la izquierda.",
        "Calcula la fuerza resultante y di hacia dónde se moverá el trineo.",
    ])

    escribe("vectores-tres-fuerzas.svg", documento(
        ancho, alto,
        "Tres fuerzas sobre un trineo: dos hacia delante y una hacia atrás",
        "Un trineo dibujado como un rectángulo en el centro. Dos flechas "
        "rojas salen de él hacia la derecha, una por encima y otra por "
        "debajo, cada una etiquetada con cincuenta newtons. Una flecha azul "
        "sale hacia la izquierda, etiquetada con setenta newtons. Las tres "
        "fuerzas actúan en la misma línea horizontal, dos en un sentido y una "
        "en el sentido contrario.",
        "\n".join(p)), FIGURAS_FQ2_EJ)


def palanca_ejercicio() -> None:
    """Tema 8, ejercicio 21: fuerza conocida, resistencia por calcular."""
    ancho, alto = 720, 260
    p = [flecha_def("fpal", CALOR), flecha_def("fres", FRIO)]
    p.append(texto(360, 30, "¿Qué resistencia puedes vencer?", "tt"))

    apoyo_x, barra_y = 470, 170
    p.append(f'  <rect x="90" y="{barra_y-6}" width="540" height="12" rx="3" '
             f'fill="{SUAVE}" fill-opacity="0.5" stroke="{BORDE}" '
             f'stroke-width="1.6"/>')
    p.append(f'  <path d="M {apoyo_x} {barra_y+8} l -16 24 h 32 z" '
             f'fill="{BORDE}"/>')
    p.append(texto(apoyo_x, barra_y - 22, "apoyo", "pq"))

    p.append(flecha(120, barra_y - 46, 120, barra_y - 12, CALOR, "fpal", 3))
    p.append(texto(120, barra_y - 56, "F = 60 N", "et"))
    p.append(flecha(590, barra_y - 12, 590, barra_y - 46, FRIO, "fres", 3))
    p.append(texto(590, barra_y - 56, "R = ?", "et"))

    for x1, x2, etiqueta, dy in ((120, apoyo_x, "90 cm", 22),
                                 (apoyo_x, 590, "30 cm", 52)):
        p.append(f'  <path d="M {x1} {barra_y+dy} H {x2}" stroke="{AGUA_B}" '
                 f'stroke-width="1.6"/>')
        p.append(f'  <path d="M {x1} {barra_y+dy-4} v 8 M {x2} '
                 f'{barra_y+dy-4} v 8" stroke="{AGUA_B}" stroke-width="1.6"/>')
        p.append(texto((x1 + x2) / 2, barra_y + dy - 6, etiqueta, "pq"))

    p += pie_figura(60, 232, [
        "Aplicas 60 N a 90 cm del apoyo. Calcula la resistencia máxima",
        "que puedes vencer si está a 30 cm, al otro lado.",
    ])

    escribe("palanca-ejercicio.svg", documento(
        ancho, alto,
        "Palanca con una fuerza conocida y una resistencia por calcular",
        "Una palanca apoyada en un punto de giro. A 90 centímetros del apoyo, "
        "en un extremo, se aplica una fuerza de 60 newtons hacia abajo. En "
        "el otro extremo, a 30 centímetros del apoyo, hay una resistencia "
        "desconocida que se representa con una flecha y un signo de "
        "interrogación, para que se calcule su valor máximo aplicando la ley "
        "de la palanca.",
        "\n".join(p)), FIGURAS_FQ2_EJ)


def curva_calentamiento_ejercicio() -> None:
    """Tema 10, ejercicio 16: otra sustancia, otros tramos planos."""
    ancho, alto = 720, 394
    ox, oy = 90, 320
    fx, fy = 660, 60

    def px(t):
        return ox + t * (fx - ox) / 100

    def py(temp):
        return oy - (temp + 20) * (oy - fy) / 180

    p = [flecha_def("ejec", TINTA)]
    p.append(flecha(ox, oy + 10, ox, fy - 10, TINTA, "ejec", 1.6))
    p.append(flecha(ox - 10, oy, fx + 10, oy, TINTA, "ejec", 1.6))
    p.append(texto(ox - 14, fy - 18, "T (ºC)", "et", "middle"))
    p.append(texto(fx + 4, oy + 30, "tiempo", "et", "end"))

    for t in (-20, 0, 40, 120, 160):
        p.append(f'  <line x1="{ox-5}" y1="{py(t):.1f}" x2="{ox}" '
                 f'y2="{py(t):.1f}" stroke="{TINTA}" stroke-width="1.4"/>')
        p.append(texto(ox - 12, py(t) + 5, str(t), "num", "end"))

    for t in (40, 120):
        p.append(f'  <line x1="{ox}" y1="{py(t):.1f}" x2="{fx}" '
                 f'y2="{py(t):.1f}" stroke="{SUAVE}" stroke-width="1" '
                 f'stroke-dasharray="3 5"/>')

    puntos = [(0, -20), (18, 40), (40, 40), (58, 120), (88, 120), (100, 145)]
    d = " ".join(f"{'M' if i == 0 else 'L'} {px(t):.1f} {py(g):.1f}"
                 for i, (t, g) in enumerate(puntos))
    p.append(f'  <path d="{d}" fill="none" stroke="{CALOR}" stroke-width="3" '
             f'stroke-linejoin="round"/>')

    for t1, t2, temp in ((18, 40, 40), (58, 88, 120)):
        p.append(f'  <line x1="{px(t1):.1f}" y1="{py(temp):.1f}" '
                 f'x2="{px(t2):.1f}" y2="{py(temp):.1f}" stroke="{AGUA_B}" '
                 f'stroke-width="7" stroke-opacity="0.35" '
                 f'stroke-linecap="round"/>')

    p.append(texto(px(28), py(40) + 28, "fusión · 40 ºC", "et"))
    p.append(texto(px(73), py(120) - 30, "ebullición · 120 ºC", "et"))

    p += pie_figura(ox - 30, 356, [
        "Una sustancia distinta del agua, con otros puntos de fusión y",
        "ebullición. En los tramos planos, ¿a qué se dedica la energía?",
    ])

    escribe("curva-calentamiento-ejercicio.svg", documento(
        ancho, alto,
        "Curva de calentamiento de una sustancia con puntos de fusión y ebullición distintos del agua",
        "Gráfica de temperatura frente a tiempo. La línea parte de veinte "
        "grados bajo cero y sube hasta los cuarenta grados, donde se vuelve "
        "horizontal durante un tramo: es la fusión de esta sustancia. Sigue "
        "subiendo hasta los ciento veinte grados, donde aparece un segundo "
        "tramo horizontal, la ebullición. Después vuelve a subir. Los dos "
        "valores, cuarenta y ciento veinte grados, son distintos de los "
        "puntos de fusión y ebullición del agua.",
        "\n".join(p)), FIGURAS_FQ2_EJ)


def circuito_serie_ejercicio() -> None:
    """Tema 11, ejercicio 22: cuatro resistencias iguales en serie."""
    ancho, alto = 720, 280
    p = []
    p.append(texto(360, 28, "Cuatro resistencias en serie", "tt"))

    def pila(x, y):
        return [f'  <rect x="{x-3}" y="{y-7}" width="6" height="14" '
                f'fill="#ffffff"/>',
                f'  <line x1="{x-15}" y1="{y-6}" x2="{x+15}" y2="{y-6}" '
                f'stroke="{TINTA}" stroke-width="2.8"/>',
                f'  <line x1="{x-8}" y1="{y+6}" x2="{x+8}" y2="{y+6}" '
                f'stroke="{TINTA}" stroke-width="2.8"/>',
                texto(x - 30, y - 6, "+", "et"),
                texto(x - 30, y + 14, "−", "et")]

    def resistencia(cx, cy):
        return [f'  <rect x="{cx-20}" y="{cy-11}" width="40" height="22" '
                f'fill="#ffffff" stroke="{TINTA}" stroke-width="2"/>']

    y = 150
    p.append(f'  <path d="M 90 {y} H 630 V 210 H 90 Z" fill="none" '
             f'stroke="{TINTA}" stroke-width="2"/>')
    p += pila(90, 180)
    for i, cx in enumerate((190, 320, 450, 580)):
        p += resistencia(cx, y)
        p.append(texto(cx, y - 20, "6 Ω", "et"))
    p.append(texto(360, 236, "pila: 48 V", "et"))

    p += pie_figura(60, 250, [
        "Las cuatro resistencias son iguales y están una detrás de otra: un "
        "único camino cerrado.",
    ])

    escribe("circuito-serie-ejercicio.svg", documento(
        ancho, alto,
        "Circuito en serie con cuatro resistencias iguales",
        "Un circuito rectangular cerrado con una pila de cuarenta y ocho "
        "voltios y cuatro resistencias de seis ohmios cada una, dibujadas "
        "como rectángulos, todas colocadas una tras otra en el tramo "
        "superior del circuito, formando un único camino.",
        "\n".join(p)), FIGURAS_FQ2_EJ)


FABRICAS = [
    particulas_tres_estados,
    cambios_de_estado,
    curva_calentamiento,
    cubos_densidad,
    desplazamiento_agua,
    flotacion,
    clasificacion_materia,
    homogenea_heterogenea,
    metodos_separacion,
    pictogramas,
    modelos_atomicos,
    cambio_fisico_quimico,
    graficas_mru,
    fuerzas_palanca,
    serie_paralelo,
    # Física y Química · 2º ESO — Cuadernos de ejercicios
    probeta_ejercicio_densidad,
    atomo_capas_fluor,
    grafica_movimiento_tramos,
    vectores_tres_fuerzas,
    palanca_ejercicio,
    curva_calentamiento_ejercicio,
    circuito_serie_ejercicio,
    # Biología y Geología · 1º ESO
    capas_geosfera,
    ciclo_rocas,
    capas_atmosfera,
    ciclo_agua,
    celulas_comparadas,
    red_trofica,
    horizontes_suelo,
    # Biología y Geología · 3º ESO
    bordes_placa,
    aparato_digestivo,
    doble_circulacion,
    arco_reflejo,
    respuesta_inmunitaria,
    # Matemáticas · 1º ESO
    plano_cartesiano,
    areas_del_rectangulo,
    factores_superficie_volumen,
    elementos_circunferencia,
    proporcional_o_no,
    media_y_dispersion,
    patron_cerillas,
    familia_cuadrilateros,
    # Física y Química · 3º ESO
    ley_boyle,
    concentracion_disolucion,
    atomo_isotopos,
    enlace_ionico_covalente,
    ecuacion_quimica_ajustada,
    factores_velocidad_reaccion,
    graficas_mrua,
    leyes_de_newton,
    campo_magnetico_electroiman,
    # Matemáticas · 2º ESO
    discriminante_soluciones,
    sistemas_dos_rectas,
    pendiente_ordenada,
    teorema_de_tales,
    desarrollo_prisma_piramide,
    traslacion_giro_simetria,
    diagrama_caja_bigotes,
    diagrama_de_arbol,
    # Matemáticas · 3º ESO
    interes_simple_vs_compuesto,
    progresion_aritmetica_geometrica,
    parabola_vertice_elementos,
    triangulo_rectangulo_razones,
    poliedro_euler,
    composicion_de_movimientos,
    histograma_variable_continua,
    arbol_combinatoria,
    # Matemáticas · 4º ESO (opción A)
    recta_real_intervalos_4a,
    sistema_inecuaciones_dos_variables,
    tipos_discontinuidad,
    funcion_a_trozos,
    pendiente_como_tangente,
    diagrama_dispersion_recta_regresion,
    diagrama_venn_sucesos,
    # Matemáticas · 4º ESO (opción B)
    recta_real_intervalos_4b,
    recta_parabola_circunferencia,
    sistema_inecuaciones_b,
    circunferencia_trigonometrica,
    triangulo_cualquiera_seno_coseno,
    vector_en_el_plano,
    teorema_altura_cateto,
    funcion_par_impar,
    exponencial_logaritmica_inversas,
    dispersion_correlacion,
    arbol_sin_reposicion,
    # Física y Química · 4º ESO
    graficas_mru_mrua_4eso,
    arbol_nomenclatura_inorganica,
    historia_modelos_atomicos,
    grupos_funcionales,
    empuje_arquimedes_casos,
    # Biología y Geología · 4º ESO
    fases_mitosis,
    capas_geosfera_composicion_mecanica,
    corte_geologico_principios,
    transcripcion_traduccion,
    cuadro_punnett_periquito,
    arbol_hominizacion,
]


def main() -> None:
    print(f"Escribiendo en {FIGURAS.relative_to(RAIZ)}/")
    for fabrica in FABRICAS:
        fabrica()
    print(f"\n{len(FABRICAS)} figuras.")


if __name__ == "__main__":
    main()
