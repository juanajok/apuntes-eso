"""Trazabilidad local y estadísticas separadas de los ensayos sintéticos."""

from contextvars import ContextVar
from datetime import datetime
import hashlib
import json
import math
import re
from pathlib import Path
from statistics import NormalDist
from time import perf_counter

RAIZ = Path(__file__).resolve().parents[1]
TARIFAS = Path.home() / ".config/aula-clara/tarifas.json"
ACTUAL = ContextVar("consulta", default=None)


def json_prompt(datos):
    return json.dumps(datos, ensure_ascii=False, separators=(",", ":"))


def leer_json(respuesta):
    """Admite un único bloque JSON delimitado y conserva la validación estricta."""
    texto = respuesta.strip()
    bloque = re.fullmatch(r"```(?:json)?[ \t]*\r?\n(.*)\n```", texto, re.S | re.I)
    return json.loads(bloque[1] if bloque else texto)


def version():
    h = hashlib.sha256()
    rutas = [*RAIZ.glob("prompts/*.md"), RAIZ / "APUNTES.md", *RAIZ.glob("scripts/*.py")]
    if (RAIZ / "config/limites.json").is_file():
        rutas.append(RAIZ / "config/limites.json")
    for ruta in sorted(rutas):
        h.update(ruta.name.encode())
        h.update(ruta.read_bytes())
    return h.hexdigest()[:16]


def registrar(res):
    """Recoger únicamente metadatos de la respuesta en la consulta en curso."""
    ficha = ACTUAL.get()
    if ficha is None or not isinstance(res, dict):
        return
    modelo = res.get("model") or res.get("modelVersion")
    if isinstance(modelo, str):
        ficha["modelo"] = modelo[:200]
    uso = res.get("usage") or res.get("usageMetadata") or res
    if not isinstance(uso, dict):
        return
    for entrada, salida in [
        ("input_tokens", "output_tokens"),
        ("prompt_tokens", "completion_tokens"),
        ("prompt_eval_count", "eval_count"),
        ("promptTokenCount", "candidatesTokenCount"),
    ]:
        if all(type(uso.get(k)) is int and uso[k] >= 0 for k in (entrada, salida)):
            ficha.update(entrada=uso[entrada], salida=uso[salida])
            if entrada == "promptTokenCount" and type(uso.get("thoughtsTokenCount")) is int:
                ficha["salida"] += uso["thoughtsTokenCount"]
            break


def precio(f):
    if "entrada" not in f or "modelo" not in f:
        return None
    try:
        tarifas = json.loads(TARIFAS.read_text(encoding="utf-8"))
        a, b = tarifas[f["proveedor"] + "/" + f["modelo"]]
        if all(type(x) in (float, int) and math.isfinite(x) and 0 <= x <= 1e6 for x in (a, b)):
            return (f["entrada"] * a + f["salida"] * b) / 1e6
    except (OSError, ValueError, TypeError, KeyError, OverflowError):
        pass
    return None


def etapa(t, nombre, funcion, *args):
    inicio = perf_counter()
    try:
        return funcion(*args)
    finally:
        etapas = t.setdefault("tiempos", {})
        etapas[nombre] = etapas.get(nombre, 0) + round(perf_counter() - inicio, 4)


def llamar(funcion, args, rol, prompt, *adjuntos):
    if not hasattr(args, "consumo"):
        return funcion(args, prompt, *adjuntos)
    f = dict(
        proveedor=args.proveedor,
        rol=rol,
        caracteres=len(prompt),
        imagenes=len(adjuntos[0]) if adjuntos else 0,
        vuelta=getattr(args, "vuelta", 0),
        completada=False,
    )
    inicio = perf_counter()
    token = ACTUAL.set(f)
    try:
        resultado = funcion(args, prompt, *adjuntos)
        f["completada"] = True
        return resultado
    finally:
        ACTUAL.reset(token)
        f["segundos"] = round(perf_counter() - inicio, 4)
        f["euros"] = precio(f)
        args.consumo.append(f)


def gasto(t):
    filas = t.get("consumo", [])
    coste = sum(f["euros"] for f in filas) if all(f["euros"] is not None for f in filas) else None
    informes = [*t.get("historial", [])]
    if not informes or informes[-1]["vuelta"] != t["vuelta"]:
        informes.append(t)
    hallazgos = sum(len(j["problemas"]) for informe in informes for j in informe["jueces"])
    roles = {}
    for fila in filas:
        rol = roles.setdefault(fila["rol"], {"consultas": 0, "tokens": 0, "medidas": 0, "segundos": 0})
        rol["consultas"] += 1
        rol["tokens"] += fila.get("entrada", 0) + fila.get("salida", 0)
        rol["medidas"] += int("entrada" in fila)
        rol["segundos"] += fila.get("segundos", 0)
    bloqueos = {}
    for informe in informes:
        for juez in informe["jueces"]:
            if not juez.get("ok", True):
                nombre = juez["nombre"]
                bloqueos[nombre] = bloqueos.get(nombre, 0) + 1
        if informe.get("errores") and not any(not j.get("ok", True) for j in informe["jueces"]):
            bloqueos["Controles y archivos"] = bloqueos.get("Controles y archivos", 0) + 1
    return dict(
        consultas=len(filas),
        roles=roles,
        bloqueos=bloqueos,
        primera_ronda=t["vuelta"] == 0 and t.get("estado") == "revision",
        medidas=sum("entrada" in f for f in filas),
        tokens=sum(f.get("entrada", 0) + f.get("salida", 0) for f in filas),
        euros=coste,
        hallazgos=hallazgos,
        por_hallazgo=coste / hallazgos if coste is not None and hallazgos else None,
    )


def auditar(t, d):
    if t["estado"] not in ("revision", "aprobado") or t.get("auditoria"):
        raise ValueError("Esta versión no admite otra revisión docente.")
    resultado, nota = d.get("resultado"), d.get("nota", "")
    if (
        resultado not in ("bien", "menor", "grave")
        or type(d.get("independiente")) is not bool
        or not isinstance(nota, str)
        or len(nota) > 800
        or (resultado != "bien" and not nota.strip())
    ):
        raise ValueError("Indica qué has tenido que corregir y dónde.")
    return dict(
        resultado=resultado,
        nota=nota.strip(),
        independiente=d["independiente"],
        fecha=datetime.now().isoformat(timespec="seconds"),
    )


def primeras(tareas):
    """Versión que representa a cada trabajo en la tasa de calidad.

    Se elige la primera versión aprobada o auditada de la familia. Si todavía
    no hay ninguna, se conserva la primera que superó los siete controles para
    poder contarla como candidata sin revisión. Las revisiones posteriores a la
    primera aprobada o auditada no se cuentan.
    """
    indice = {t["id"]: t for t in tareas}
    familias = {}
    for t in sorted(tareas, key=lambda t: t.get("fecha", "")):
        if t["estado"] not in ("revision", "aprobado", "corregir"):
            continue
        padre = t
        vistos = set()
        while padre.get("anterior") in indice and padre["id"] not in vistos:
            vistos.add(padre["id"])
            padre = indice[padre["anterior"]]
        familias.setdefault(padre["id"], []).append(t)
    elegidas = []
    for versiones in familias.values():
        consolidadas = [v for v in versiones
                        if v.get("auditoria") or v["estado"] in ("aprobado", "corregir")
                        or v.get("aprobado")]
        elegidas.append(consolidadas[0] if consolidadas else versiones[0])
    return elegidas


def resumen(tareas):
    familias = primeras(tareas)
    independientes = [t for t in familias if t.get("auditoria", {}).get("independiente")]
    n = len(independientes)
    graves = sum(t["auditoria"]["resultado"] == "grave" for t in independientes)
    p = (n - graves) / n if n else None
    # Límite unilateral de Wilson. Para cero fallos, límite exacto binomial.
    inferior = None
    if n:
        z = NormalDist().inv_cdf(0.95)
        inferior = (
            0.05 ** (1 / n)
            if not graves
            else max(
                0,
                (p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)))
                / (1 + z * z / n),
            )
        )
    return dict(
        candidatos=len(familias),
        auditados=n,
        graves=graves,
        cobertura=round(100 * n / len(familias), 2) if familias else None,
        objetivo_alcanzado=inferior >= 0.99 if n else None,
        aceptacion=round(100 * p, 3) if n else None,
        inferior=round(100 * inferior, 3) if n else None,
    )


def configuracion(t):
    motores = sorted(
        {
            f["rol"] + "=" + f["proveedor"] + "/" + f.get("modelo", "desconocido")
            for f in t.get("consumo", [])
        }
    )
    return " · ".join([t["datos"]["grupo"], t.get("version", "sin versión"), *motores])


def panel(tareas):
    grupos = {}
    for t in primeras(tareas):
        grupos.setdefault(configuracion(t), []).append(t)
    return dict(total=resumen(tareas), grupos={k: resumen(v) for k, v in grupos.items()})


def ultimo_ensayo(ruta):
    """Solo cifras agregadas del informe generado con esta versión del código."""
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        if datos["version"] != version():
            return None
        return dict(
            origen=datos["origen"],
            proveedor=datos["proveedor"],
            cobertura=datos["cobertura"],
            total=datos["resumen"]["total"],
            repeticion=datos["reproducibilidad"],
        )
    except (ValueError, TypeError, KeyError, OSError):
        return None
