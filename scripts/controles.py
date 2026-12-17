"""Comprobaciones acotadas de aula. No ejecuta expresiones del documento."""

import ast
from collections import Counter
from fractions import Fraction
import math
import re
import subprocess
from xml.etree import ElementTree

from solapamiento import tokeniza, limpia_markdown

# Factores respecto de la unidad base de cada magnitud.
UNIDADES = {
    u: (i, Fraction(str(f)))
    for i, fila in enumerate(
        [
            dict(mm=0.001, cm=0.01, dm=0.1, m=1, km=1000),
            dict(mg=0.001, g=1, kg=1000, t=1000000),
            dict(s=1, min=60, h=3600),
            dict(mL=0.001, L=1, **{"cm3": 0.001, "m3": 1000}),
            dict(J=1, kJ=1000, Wh=3600, kWh=3600000),
            dict(W=1, kW=1000),
            {"m/s": 1, "km/h": Fraction(5, 18)},
            dict(cm2=0.0001, m2=1, km2=1000000),
        ]
    )
    for u, f in fila.items()
}


def polinomio(expresion):
    """Coeficientes racionales exactos para polinomios en x de grado ≤ 12."""

    def operar(n):
        if isinstance(n, ast.Constant) and type(n.value) in (float, int):
            return {0: Fraction(ast.get_source_segment(expresion, n))}
        if isinstance(n, ast.Name) and n.id == "x":
            return {1: Fraction(1)}
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return {k: -v for k, v in operar(n.operand).items()}
        if not isinstance(n, ast.BinOp):
            raise ValueError
        a, b = operar(n.left), operar(n.right)
        if isinstance(n.op, (ast.Add, ast.Sub)):
            return {
                k: a.get(k, 0) + (1 if isinstance(n.op, ast.Add) else -1) * b.get(k, 0)
                for k in a.keys() | b.keys()
            }
        if isinstance(n.op, ast.Div) and set(b) == {0}:
            return {k: v / b[0] for k, v in a.items()}
        if isinstance(n.op, ast.Mult):
            return multiplicar(a, b)
        if (
            isinstance(n.op, ast.Pow)
            and isinstance(n.right, ast.Constant)
            and type(n.right.value) is int
        ):
            if 0 <= n.right.value <= 12:
                r = {0: Fraction(1)}
                for _ in range(n.right.value):
                    r = multiplicar(r, a)
                return r
        raise ValueError

    def multiplicar(a, b):
        r = Counter()
        for i, v in a.items():
            for j, w in b.items():
                if i + j > 12:
                    raise ValueError
                r[i + j] += v * w
                if max(r[i + j].numerator.bit_length(), r[i + j].denominator.bit_length()) > 1024:
                    raise ValueError
        return dict(r)

    expresion = expresion.strip().replace("^", "**")
    if not re.fullmatch(r"[0-9x.+*/() -]+", expresion):
        raise ValueError
    return {i: v for i, v in operar(ast.parse(expresion, mode="eval").body).items() if v}


def atomos(lado):
    total = Counter()
    for termino in lado.split("+"):
        m = re.fullmatch(r"([1-9]\d*)?\s*((?:[A-Z][a-z]?[0-9]*)+)", termino.strip())
        if not m:
            raise ValueError
        for elemento, n in re.findall(r"([A-Z][a-z]?)(\d*)", m[2]):
            if n.startswith("0"):
                raise ValueError
            total[elemento] += int(n or 1) * int(m[1] or 1)
    return total


def comprobar(linea):
    if len(linea) > 140:
        return None
    s = linea.strip().replace(",", ".").replace("×", "*").replace("·", "*").replace("→", "->")
    s = s.replace(r"\cdot", "*").replace(r"\times", "*").replace(r"\,", "")
    s = re.sub(r"\^\{(\d+)\}", r"^\1", s)
    try:
        if s.count("->") == 1:
            a, b = s.split("->")
            return atomos(a) == atomos(b)
        a, b = s.split("=")
        medidas = [re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*([a-zA-Z/]+[23]?)", t.strip()) for t in (a, b)]
        if all(medidas) and all(m[2] in UNIDADES for m in medidas):
            pares = [(UNIDADES[m[2]][0], Fraction(m[1]) * UNIDADES[m[2]][1]) for m in medidas]
            return pares[0] == pares[1]
        return polinomio(a) == polinomio(b)
    except (ValueError, SyntaxError, ArithmeticError):
        return None


def legibilidad(texto):
    palabras = re.findall(r"[a-záéíóúüñ]+", texto.lower())
    if not palabras:
        return {}
    silabas = sum(max(1, len(re.findall("[aeiouáéíóúü]+", p))) for p in palabras)
    frases = max(1, len(re.findall(r"[.!?]+(?:\s|$)", texto)))
    n = len(palabras)
    return dict(
        palabras=n,
        fernandez_huerta=round(206.84 - 60 * silabas / n - 1.02 * n / frases, 1),
        szigriszt=round(206.835 - 62.3 * silabas / n - n / frases, 1),
    )


def similitud(texto, muestras):
    """Máximo coseno TF-IDF por ventana. Indicio léxico, sin inferir autoría."""
    tokens = tokeniza(texto)
    ventanas = [Counter(tokens[i : i + 70]) for i in range(0, len(tokens), 35)]
    docs = [Counter(tokeniza(m)) for m in muestras]
    df = Counter(t for d in ventanas + docs for t in d)
    pesos = {t: (1 + math.log((1 + len(ventanas) + len(docs)) / (1 + n))) ** 2 for t, n in df.items()}

    def norma(d):
        return math.sqrt(sum(v * v * pesos[k] for k, v in d.items())) or 1

    longitudes = [norma(v) for v in ventanas]
    resultado = []
    for d in docs:
        n = norma(d)
        resultado.append(
            round(
                max(
                    (
                        sum(v[k] * d[k] * pesos[k] for k in d) / longitud / n
                        for v, longitud in zip(ventanas, longitudes)
                    ),
                    default=0,
                ),
                3,
            )
        )
    return resultado


def analizar(texto, muestras):
    errores, avisos = [], []
    verificadas = omitidas = 0
    for i, linea in enumerate(texto.splitlines(), 1):
        explicita = re.fullmatch(r"\s*Comprobación:\s*(.+)", linea, re.I)
        formulas = re.findall(r"\$([^$\n]{1,140})\$", linea)
        if explicita and not formulas:
            formulas = [explicita[1]]
        for formula in formulas:
            if not any(s in formula for s in ("=", "→", "->")):
                continue
            valor = comprobar(formula.strip(" $."))
            if valor is None:
                omitidas += 1
                if explicita:
                    avisos.append(f"Línea {i}. Comprueba a mano «{formula[:140]}».")
                continue
            verificadas += 1
            if not valor and (explicita or "x" not in formula):
                (errores if explicita else avisos).append(
                    f"Línea {i}. Revisa la igualdad «{formula[:140]}»."
                )
    if any(literal(texto, m) for m in muestras):
        errores.append(
            "Se repiten diez palabras consecutivas de una muestra. Revisa la atribución y redacta con tus palabras."
        )
    return dict(
        calculos=verificadas,
        omitidas=omitidas,
        errores=errores,
        avisos=avisos[:10],
        legibilidad=legibilidad(limpia_markdown(texto)),
        similitud=similitud(texto, muestras),
    )


def geometria(pdf):
    datos = subprocess.check_output(["pdftotext", "-bbox", pdf, "-"], timeout=60)
    paginas = ElementTree.fromstring(datos).findall(".//{*}page")
    avisos = []
    for i, p in enumerate(paginas, 1):
        palabras = p.findall(".//{*}word")
        if not palabras:
            avisos.append(f"Página {i} sin texto extraíble.")
        elif any(
            float(w.get("xMin")) < 2
            or float(w.get("yMin")) < 2
            or float(w.get("xMax")) > float(p.get("width")) - 2
            or float(w.get("yMax")) > float(p.get("height")) - 2
            for w in palabras
        ):
            avisos.append(f"Comprueba el margen de la página {i}.")
    return avisos


def literal(texto, muestra, n=10):
    a, b = tokeniza(texto), tokeniza(muestra)
    indice = {tuple(b[i : i + n]) for i in range(len(b) - n + 1)}
    return any(tuple(a[i : i + n]) in indice for i in range(len(a) - n + 1))


def referencias_didacticas(meta, cuerpo, plan):
    """Comprueba identificadores explícitos y la cobertura declarada del plan."""
    errores = []
    declarados = {str(fila["codigo"]) for fila in meta["criterios_evaluacion"]}
    if plan:
        previstos = {codigo for paso in plan["secuencia"] for codigo in paso["criterios"]}
        faltan = sorted(previstos - declarados)
        if faltan:
            errores.append("Faltan criterios del plan didáctico en el QMD: " + ", ".join(faltan))
    anclas = re.findall(r"^#{1,6}[ \t]+.*?\{#(act-[a-z0-9-]+)\}[ \t]*$", cuerpo, re.M)
    refs = []
    for campo, clave in (("criterios_evaluacion", "donde"), ("trazabilidad", "actividades")):
        for fila in meta.get(campo) or []:
            if isinstance(fila, dict):
                refs.extend(re.findall(r"#(act-[a-z0-9-]+)\b", str(fila.get(clave, ""))))
    ausentes = sorted(set(refs) - set(anclas))
    ambiguas = sorted(ref for ref in set(refs) if anclas.count(ref) > 1)
    if ausentes:
        errores.append("Referencias a actividades sin encabezado: " + ", ".join(ausentes))
    if ambiguas:
        errores.append("Identificadores de actividad duplicados: " + ", ".join(ambiguas))
    return errores


def numeracion_autoevaluacion(cuerpo):
    """Comprueba la correspondencia de las listas principales antes de los jueces."""
    encabezados = list(re.finditer(r"^(#{1,6})[ \t]+(.+)$", cuerpo, re.M))

    def indices(titulo, desde=0):
        for i, encabezado in enumerate(encabezados):
            patron = r"(?:\d+[.)][ \t]+)?" + titulo + r"(?:[ \t].*|:.*)?"
            if encabezado.start() < desde or not re.fullmatch(patron, encabezado[2], re.I):
                continue
            fin = next((otro.start() for otro in encabezados[i + 1:]
                        if len(otro[1]) <= len(encabezado[1])), len(cuerpo))
            bloque = cuerpo[encabezado.end():fin]
            return re.findall(r"^ {0,2}(\d+)[.)][ \t]+", bloque, re.M), fin
        return [], len(cuerpo)

    preguntas, fin = indices(r"Autoevaluaci[oó]n")
    soluciones, _ = indices("Soluciones", fin)
    if preguntas and preguntas != [str(i) for i in range(1, len(preguntas) + 1)]:
        return "Numera las preguntas de Autoevaluación consecutivamente desde 1."
    if preguntas and preguntas != soluciones:
        return ("Soluciones debe tener una entrada por pregunta de Autoevaluación, "
                f"con la misma numeración. Preguntas: {', '.join(preguntas)}. "
                f"Soluciones: {', '.join(soluciones) or 'ninguna'}.")
    return None


def criterios_validos(fichas, permitidos):
    return bool(fichas) and all(
        isinstance(c, dict) and str(c.get("codigo")) in permitidos for c in fichas
    )
