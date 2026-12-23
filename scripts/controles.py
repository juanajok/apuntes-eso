"""Comprobaciones acotadas de aula. No ejecuta expresiones del documento."""

import ast
from collections import Counter
from fractions import Fraction
import math
import re
import subprocess
from xml.etree import ElementTree

import yaml

import limites
from solapamiento import tokeniza, limpia_markdown
from validar import parte_front_matter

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
    return _similitud(tokeniza(texto), [tokeniza(m) for m in muestras])


def _similitud(tokens, muestras):
    if not muestras:
        return []
    ventanas = [Counter(tokens[i : i + 70]) for i in range(0, len(tokens), 35)]
    docs = [Counter(m) for m in muestras]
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
    tokens = tokeniza(texto) if muestras else []
    documentos = [tokeniza(m) for m in muestras]
    if documentos and _literal(tokens, documentos, 10):
        errores.append(
            "Se repiten diez palabras consecutivas de una muestra. Revisa la atribución y redacta con tus palabras."
        )
    return dict(
        calculos=verificadas,
        omitidas=omitidas,
        errores=errores,
        avisos=avisos[:10],
        legibilidad=legibilidad(limpia_markdown(texto)),
        similitud=_similitud(tokens, documentos),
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
    return _literal(tokeniza(texto), [tokeniza(muestra)], n)


def _literal(a, documentos, n):
    indice = {tuple(b[i : i + n]) for b in documentos for i in range(len(b) - n + 1)}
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


def _listas_autoevaluacion(cuerpo):
    encabezados = list(re.finditer(r"^(#{1,6})[ \t]+(.+)$", cuerpo, re.M))

    def indices(titulo, desde=0):
        for i, encabezado in enumerate(encabezados):
            patron = r"(?:\d+[.)][ \t]+)?" + titulo + r"(?:[ \t].*|:.*)?"
            if encabezado.start() < desde or not re.fullmatch(patron, encabezado[2], re.I):
                continue
            fin = next((otro.start() for otro in encabezados[i + 1:]
                        if len(otro[1]) <= len(encabezado[1])), len(cuerpo))
            patron_item = re.compile(r"^ {0,2}(\d+)[.)][ \t]+", re.M)
            return list(patron_item.finditer(cuerpo, encabezado.end(), fin)), fin
        return [], len(cuerpo)

    preguntas, fin = indices(r"Autoevaluaci[oó]n")
    soluciones, _ = indices("Soluciones", fin)
    return preguntas, soluciones


def practica(cuerpo):
    """Huecos y ejercicios (●) de cada actividad, o de cada apartado si no lleva identificador."""
    unidades, actual = {}, None
    for linea in cuerpo.splitlines():
        encabezado = re.match(r"(#{1,6})[ \t]+(.+?)[ \t]*$", linea)
        if encabezado:
            titulo = re.sub(r"[ \t]*\{[^}]*\}$", "", encabezado[2])
            ancla = re.search(r"\{#(act-[a-z0-9-]+)\}$", encabezado[2])
            if ancla or len(encabezado[1]) <= 2:
                actual = unidades.setdefault(ancla[1] if ancla else titulo, dict(
                    titulo=titulo, niveles=[], huecos=False, practica=bool(ancla)))
            elif actual and re.match(r"Ejercicios|Ejemplo a medias", titulo):
                actual["practica"] = True
        elif actual:
            nivel = re.match(r"\s*(?:[-*+]|\d+[.)])?\s*\**(●+)", linea)
            if nivel:
                actual["niveles"].append(nivel[1])
            actual["huecos"] |= bool(re.search(r"(?:\\?_){3,}|\\underline\{\\phantom", linea))
    return {k: u for k, u in unidades.items() if u["practica"] and (u["niveles"] or u["huecos"])}


def reparar_numeracion(borrador):
    """Solo una etiqueta duplicada contigua, con la otra lista completa y en orden."""
    preguntas, soluciones = _listas_autoevaluacion(borrador)
    if not 8 <= len(preguntas) == len(soluciones) <= 12:
        return borrador
    fallos = [(lista, i) for lista in (preguntas, soluciones)
              for i, item in enumerate(lista) if item[1] != str(i + 1)]
    if len(fallos) != 1:
        return borrador
    lista, i = fallos[0]
    item = lista[i]
    if not any(abs(i - j) == 1 and otro[1] == item[1] for j, otro in enumerate(lista)):
        return borrador
    return borrador[:item.start(1)] + str(i + 1) + borrador[item.end(1):]


def numeracion_autoevaluacion(cuerpo):
    preguntas, soluciones = _listas_autoevaluacion(cuerpo)
    preguntas = [item[1] for item in preguntas]
    soluciones = [item[1] for item in soluciones]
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


def carga(texto, plan=None):
    """Medición de carga acordada: cuerpo sin ficha, anclas de actividad y pasos del plan."""
    _, cuerpo = parte_front_matter(texto)
    leg = legibilidad(limpia_markdown(cuerpo))
    anclas = sorted(set(re.findall(r"^#{1,6}[ \t]+.*?\{#(act-[a-z0-9-]+)\}[ \t]*$", cuerpo, re.M)))
    pasos = (len(plan.get("secuencia") or [])
             if isinstance(plan, dict) and isinstance(plan.get("secuencia"), list) else None)
    return dict(palabras=leg.get("palabras", 0), actividades=len(anclas), actividades_plan=pasos,
                anclas=anclas, legibilidad=leg)


def minutos_plan(plan):
    """Devuelve las sumas por sesión si todos los pasos declaran minutos; si no, None."""
    pasos = plan.get("secuencia") if isinstance(plan, dict) else None
    if not isinstance(pasos, list) or not pasos:
        return None
    if not all(isinstance(p, dict) and type(p.get("minutos")) is int for p in pasos):
        return None
    sumas = {}
    for p in pasos:
        sumas[p.get("sesion")] = sumas.get(p.get("sesion"), 0) + p["minutos"]
    return dict(sorted((str(k), v) for k, v in sumas.items()))


def minutos_documento(cuerpo, sesiones):
    if type(sesiones) is not int or not 1 <= sesiones <= 100:
        return None
    partes = re.split(r"^#{1,6}[ \t]+[^\n]*\{#(act-[a-z0-9-]+)\}[ \t]*$", cuerpo, flags=re.M)
    if len(set(partes[1::2])) != len(partes[1::2]):
        return None
    sumas = {}
    for bloque in partes[2::2]:
        tiempos = re.findall(r"^\*\*Sesión (\d{1,3}) · (\d{1,3}) min\.\*\*", bloque, re.M)
        if len(tiempos) != 1:
            return None
        sesion, minutos = tiempos[0]
        if not int(minutos):
            return None
        sumas[sesion] = sumas.get(sesion, 0) + int(minutos)
    return sumas if set(sumas) == {str(i + 1) for i in range(sesiones)} else None


def comprobaciones(texto, plan=None, tope=None, *, control=None, informe=None,
                   referencias=None, originalidad=None):
    """Separa lo que las comprobaciones deterministas verifican de lo que queda para los jueces.

    ``referencias``: None sin limitación de fuentes; [] búsqueda recomendada sin páginas;
    lista de páginas recomendadas. ``originalidad``: ``no_comprobada`` o ``pendiente``.
    """
    _, cuerpo = parte_front_matter(texto)
    try:
        meta = yaml.safe_load(parte_front_matter(texto)[0])
    except yaml.YAMLError:
        meta = None
    med = carga(texto, plan)
    excedido = limites.excede(med, tope) if tope else []
    bajo_minimo = limites.bajo_minimo(med, tope) if tope else []
    incidencias, verificadas, pendientes = [], [], []

    if informe is not None:
        if informe.errores:
            incidencias.extend(informe.errores)
        else:
            verificadas.append(dict(nombre="Estructura y ficha",
                                    detalle="YAML, secciones, criterios, trazabilidad, DUA y estructura comprobados."))

    if isinstance(meta, dict) and meta.get("criterios_evaluacion"):
        fallos = referencias_didacticas(meta, cuerpo, plan)
        if fallos:
            incidencias.extend(fallos)
        else:
            verificadas.append(dict(nombre="Criterios y actividades",
                                    detalle=f"{len(meta.get('criterios_evaluacion') or [])} criterios declarados; "
                                            f"{med['actividades']} anclas de actividad; referencias internas existentes "
                                            "y cobertura del plan comprobada."))
    else:
        incidencias.append("No se pudo leer la ficha YAML para comprobar criterios y actividades.")

    preguntas, soluciones = _listas_autoevaluacion(cuerpo)
    if 8 <= len(preguntas) == len(soluciones) <= 12 and numeracion_autoevaluacion(cuerpo) is None:
        verificadas.append(dict(nombre="Autoevaluación",
                                detalle=f"{len(preguntas)} preguntas y {len(soluciones)} soluciones emparejadas."))
    else:
        incidencias.append("La autoevaluación no tiene entre 8 y 12 preguntas emparejadas con soluciones.")

    sin_resolver = practica(cuerpo)
    if re.search(r"^## Soluciones de la práctica[ \t]*$", cuerpo, re.M):
        verificadas.append(dict(nombre="Soluciones de la práctica",
                                detalle=f"{len(sin_resolver)} apartados con huecos o ejercicios; soluciones incluidas."))
    elif sin_resolver:
        pendientes.append(dict(nombre="Soluciones de la práctica",
                               detalle="Los huecos y ejercicios de las actividades no llevan un apartado de soluciones."))

    if control is not None:
        if control.get("calculos"):
            verificadas.append(dict(nombre="Cálculos",
                                    detalle=f"{control['calculos']} igualdades comprobadas automáticamente."))
        if control.get("omitidas"):
            pendientes.append(dict(nombre="Fórmulas no verificables",
                                   detalle=f"{control['omitidas']} fórmulas quedan para revisión humana o de los jueces."))
        if control.get("errores"):
            incidencias.extend(control["errores"])
    else:
        pendientes.append(dict(nombre="Cálculos", detalle="No se ejecutó el control local de igualdades."))

    if tope:
        rango = (f"{tope.get('palabras_min', 0)}-{tope['palabras']}" if tope.get("palabras_min")
                 else f"máximo {tope['palabras']}")
        detalle = (f"{med['palabras']} palabras (rango {rango}); "
                   f"{med['actividades']} actividades (máximo {tope['actividades']}); "
                   f"{med['actividades_plan'] if med['actividades_plan'] is not None else 'sin plan'} pasos de plan.")
        verificadas.append(dict(nombre="Carga", detalle=detalle))

    sumas = minutos_plan(plan)
    if not plan and isinstance(meta, dict):
        sumas = minutos_documento(cuerpo, meta.get("sesiones_estimadas"))
    if sumas is None:
        pendientes.append(dict(nombre="Tiempos por sesión",
                               detalle="Faltan tiempos inequívocos en el plan o en las actividades del apunte."))
    elif tope:
        fuera = [f"sesión {s}: {m} min" for s, m in sumas.items() if int(m) > tope["minutos_sesion"]]
        if fuera:
            incidencias.append("Tiempo por sesión superado: " + ", ".join(fuera) + ".")
        else:
            verificadas.append(dict(nombre="Tiempos por sesión",
                                    detalle=("Según las actividades del apunte, " if not plan else "")
                                            + "; ".join(f"sesión {s}: {m} min" for s, m in sumas.items())
                                            + f" (máximo {tope['minutos_sesion']} min)."))

    if referencias is None:
        verificadas.append(dict(nombre="Fuentes", detalle="Búsqueda sin limitar; se usó el currículo y las muestras locales disponibles."))
    elif not referencias:
        verificadas.append(dict(nombre="Fuentes", detalle="No hay páginas recomendadas para este tema; las referencias deben remitir al currículo o al listado oficial."))
    else:
        verificadas.append(dict(nombre="Fuentes", detalle=f"{len(referencias)} páginas recomendadas disponibles para el contraste."))

    pendientes.extend([
        dict(nombre="Evidencia curricular", detalle="Valoración de los jueces de Currículo."),
        dict(nombre="Rigor y solucionario", detalle="Valoración del juez de Rigor; incluye la atribución y exactitud de fuentes."),
        dict(nombre="Carga cognitiva y adecuación al grupo", detalle="Valoración del juez de Pedagogía; el conteo no decide la calidad."),
        dict(nombre="Accesibilidad y DUA", detalle="Valoración del juez de Accesibilidad."),
        dict(nombre="Evaluación", detalle="Valoración del juez de Evaluación."),
    ])
    if originalidad == "no_comprobada":
        pendientes.append(dict(nombre="Originalidad",
                               detalle="No comprobada: no había fuentes adecuadas para comparar."))
    else:
        pendientes.append(dict(nombre="Originalidad", detalle="Valoración del juez de Originalidad."))
    pendientes.append(dict(nombre="Presentación visual",
                           detalle="Requiere inspección de páginas (IA con visión o revisión docente)."))

    return dict(limites=tope, carga={k: v for k, v in med.items() if k != "legibilidad"},
                excedido=excedido, bajo_minimo=bajo_minimo,
                incidencias=list(dict.fromkeys(incidencias)),
                verificadas=verificadas, pendientes=pendientes)
