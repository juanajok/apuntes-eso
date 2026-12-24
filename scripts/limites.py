"""Presupuesto de alcance por etapa, asignatura y grupo.

Los límites son techos configurables: actividades (pasos del plan y anclas
``#act-...``), palabras del cuerpo del QMD y minutos de aula por sesión. Los
valores de ``config/limites.json`` son los iniciales, sujetos a pruebas por
etapa y asignatura. Se aplican en orden: por defecto, etapa, asignatura y grupo.
"""

from pathlib import Path
import json
import re

RAIZ = Path(__file__).resolve().parents[1]
RUTA = RAIZ / "config/limites.json"
POR_DEFECTO = {"actividades": 7, "palabras_min": 5000, "palabras": 6000, "minutos_sesion": 55}
RANGOS = {
    "actividades": (1, 30),
    "palabras_min": (0, 30000),
    "palabras": (500, 30000),
    "minutos_sesion": (20, 240),
}


def etapa_de(grupo):
    nivel = str(grupo).split("/")[-1].lower()
    for etapa in ("primaria", "eso", "bach"):
        if re.search(rf"{etapa}[ab]?$", nivel):
            return etapa
    return "otra"


def asignatura_de(grupo):
    return str(grupo).split("/")[0]


def _validar(valores, origen):
    if not isinstance(valores, dict):
        raise ValueError(f"Los límites de {origen} deben ser un objeto.")
    fuera = {}
    for clave, valor in valores.items():
        if clave not in RANGOS:
            raise ValueError(f"Límite desconocido en {origen}: {clave}.")
        if type(valor) is not int:
            raise ValueError(f"El límite {clave} de {origen} debe ser un entero.")
        minimo, maximo = RANGOS[clave]
        if not minimo <= valor <= maximo:
            raise ValueError(f"El límite {clave} de {origen} debe estar entre {minimo} y {maximo}.")
        fuera[clave] = valor
    return fuera


def cargar(ruta=None):
    """Lee la configuración; si no existe, usa los valores iniciales."""
    ruta = Path(ruta) if ruta is not None else RUTA
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"por_defecto": dict(POR_DEFECTO), "por_etapa": {}, "por_asignatura": {}, "por_grupo": {}}
    except json.JSONDecodeError as exc:
        raise ValueError(f"La configuración de límites no es JSON válido: {exc}") from None
    if not isinstance(datos, dict):
        raise ValueError("La configuración de límites debe ser un objeto.")
    desconocidas = sorted(set(datos) - {"por_defecto", "por_etapa", "por_asignatura", "por_grupo"})
    if desconocidas:
        raise ValueError("Claves desconocidas en la configuración de límites: " + ", ".join(desconocidas))
    base = _validar(datos.get("por_defecto", POR_DEFECTO), "por defecto")
    for nivel in ("por_etapa", "por_asignatura", "por_grupo"):
        mapa = datos.get(nivel, {})
        if not isinstance(mapa, dict):
            raise ValueError(f"{nivel} debe ser un objeto.")
        for clave, valores in mapa.items():
            _validar(valores, f"{nivel}/{clave}")
    def comprobar_rango(valores, origen):
        minimo = valores.get("palabras_min", base.get("palabras_min", 0))
        maximo = valores.get("palabras", base.get("palabras", 6000))
        if minimo > maximo:
            raise ValueError(f"El mínimo de palabras de {origen} supera el máximo.")
    comprobar_rango(base, "por defecto")
    for nivel in ("por_etapa", "por_asignatura", "por_grupo"):
        for clave, valores in (datos.get(nivel) or {}).items():
            comprobar_rango(valores, f"{nivel}/{clave}")
    return dict(datos, por_defecto=base)


def para(grupo, ruta=None):
    """Devuelve los límites efectivos para un grupo como ``materia/curso``."""
    datos = cargar(ruta)
    resultado = dict(POR_DEFECTO)
    resultado.update(datos.get("por_defecto", {}))
    etapa = etapa_de(grupo)
    asignatura = asignatura_de(grupo)
    for nivel, clave in (("por_etapa", etapa), ("por_asignatura", asignatura), ("por_grupo", grupo)):
        valores = (datos.get(nivel) or {}).get(clave)
        if isinstance(valores, dict):
            resultado.update(_validar(valores, f"{nivel}/{clave}"))
    if resultado.get("palabras_min", 0) > resultado["palabras"]:
        raise ValueError(f"El mínimo de palabras de {grupo} supera el máximo.")
    return dict(resultado, grupo=grupo, etapa=etapa, asignatura=asignatura)


def texto_presupuesto(limites, sesiones):
    """Instrucción común para plan, redacción, corrección y pre-revisión."""
    return (
        "PRESUPUESTO DE ALCANCE (obligatorio)\n"
        f"- Sesiones: {sesiones}.\n"
        f"- Actividades: como máximo {limites['actividades']} en total. Cada actividad es un paso del plan "
        "con su encabezado identificado como {#act-...} en el QMD; no añadas actividades fuera del plan.\n"
        f"- Extensión orientativa: entre {limites.get('palabras_min', 0)} y {limites['palabras']} palabras "
        "de cuerpo (sin contar la ficha YAML). No superes el máximo. El mínimo es una referencia pedagógica, "
        "no un objetivo que justifique perder claridad o carga de lectura; si te quedas por debajo, se avisará.\n"
        f"- Tiempo: cada paso del plan declara `minutos` enteros y la suma por sesión no supera "
        f"{limites['minutos_sesion']} minutos.\n"
        "- En una corrección no aumentes las palabras, las actividades ni los pasos del plan: si necesitas "
        "añadir algo, recorta o fusiona antes. Es preferible perder una actividad complementaria que "
        "empeorar la carga o la coherencia.\n"
        "- Si no hay fuentes externas adecuadas, cita el currículo o el listado oficial facilitado; si un dato "
        "no consta, indícalo sin inventar enlaces."
    )


def excede(carga, limites):
    """Lista de límites superados a partir de una medición de ``controles.carga``."""
    problemas = []
    if carga.get("palabras", 0) > limites["palabras"]:
        problemas.append(
            f"El texto tiene {carga['palabras']} palabras y el límite es {limites['palabras']}.")
    if carga.get("actividades", 0) > limites["actividades"]:
        problemas.append(
            f"El texto tiene {carga['actividades']} actividades y el límite es {limites['actividades']}.")
    if carga.get("actividades_plan") is not None and carga["actividades_plan"] > limites["actividades"]:
        problemas.append(
            f"El plan tiene {carga['actividades_plan']} pasos y el límite es {limites['actividades']}.")
    return problemas


def bajo_minimo(carga, limites):
    """Lista de mínimos incumplidos (la extensión orientativa es también un suelo)."""
    minimo = limites.get("palabras_min", 0)
    if minimo and carga.get("palabras", 0) < minimo:
        return [f"El texto tiene {carga['palabras']} palabras y el mínimo es {minimo}."]
    return []


MARGEN_CORRECCION = 0.03


def maximo_correccion(anterior, limites=None):
    """Palabras que puede tener una corrección: un 3 % más, sin superar el máximo."""
    margen = int(anterior.get("palabras", 0) * (1 + MARGEN_CORRECCION) + 1e-9)
    return min((limites or {}).get("palabras", margen), margen)


def problemas_correccion(nueva, anterior, limites=None):
    """Comprueba que una corrección no aumente palabras, actividades ni pasos.

    El mínimo de palabras es un aviso, no una barrera. Se permite aumentar
    hasta un 3 % sin superar el máximo; las actividades y los pasos del plan no
    crecen. El máximo se controla como error de presupuesto antes de los jueces.
    """
    problemas = []
    if nueva.get("actividades", 0) > anterior.get("actividades", 0):
        problemas.append(f"actividades: {anterior.get('actividades', 0)} → {nueva.get('actividades', 0)}")
    if (anterior.get("actividades_plan") is not None
            and nueva.get("actividades_plan") is not None
            and nueva["actividades_plan"] > anterior["actividades_plan"]):
        problemas.append(f"pasos del plan: {anterior['actividades_plan']} → {nueva['actividades_plan']}")
    antes = anterior.get("palabras", 0)
    ahora = nueva.get("palabras", 0)
    if ahora > antes:
        permitido = maximo_correccion(anterior, limites)
        if ahora > permitido:
            problemas.append(f"palabras: {antes} → {ahora} (máximo +3 %: {permitido})")
    return problemas


def aumenta(nueva, anterior):
    """Indica si una corrección aumenta palabras, actividades del QMD o pasos del plan."""
    return (
        nueva.get("palabras", 0) > anterior.get("palabras", 0)
        or nueva.get("actividades", 0) > anterior.get("actividades", 0)
        or (anterior.get("actividades_plan") is not None
            and nueva.get("actividades_plan") is not None
            and nueva["actividades_plan"] > anterior["actividades_plan"])
    )


def detalle_aumento(nueva, anterior):
    cambios = []
    for clave, etiqueta in (("palabras", "palabras"), ("actividades", "actividades"),
                            ("actividades_plan", "pasos del plan")):
        if anterior.get(clave) is not None and nueva.get(clave, 0) > anterior.get(clave, 0):
            cambios.append(f"{etiqueta}: {anterior[clave]} → {nueva[clave]}")
    return "; ".join(cambios)
