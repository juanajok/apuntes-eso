"""Spec 018. Sin argumentos solo prepara los casos. Nunca interviene en la aprobación."""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
from statistics import mean, stdev
from types import SimpleNamespace

import yaml
import curriculos
import jueces
import recomendadas
from validar import RAIZ, parte_front_matter

RUTAS = {
    "A": "apuntes/biologia-geologia/1eso/06-celula.qmd",
    "B": "apuntes/fisica-quimica/3eso/01-trabajo-cientifico-magnitudes.qmd",
    "C": "salida/aula/19c68485e6266f4492a4e995bd46f0bb/tema.qmd",
}
DIMENSIONES = ("Currículo", "Rigor", "Pedagogía", "Accesibilidad", "Evaluación")


def huella(texto):
    return hashlib.sha256(texto.encode()).hexdigest()


def caso(ruta):
    archivo = RAIZ / ruta
    texto = archivo.read_bytes().decode()
    meta = yaml.safe_load(parte_front_matter(texto)[0])
    if ruta.startswith("salida/"):
        informe = json.loads(archivo.with_name("informe.json").read_text())
        if informe["huella"]["tema.qmd"] != huella(texto):
            raise ValueError("El QMD no coincide con el informe.")
        d = informe["datos"]
    else:
        d = dict(grupo="/".join(Path(ruta).parts[1:3]), titulo=meta["title"],
                 sesiones=meta["sesiones_estimadas"], contexto="", materiales="",
                 solo_recomendadas=True)
    curriculo = curriculos.ficha(d["grupo"], d.get("programacion", ""))[0]
    materiales = d["materiales"].strip()
    bloque = jueces.contexto_materiales(materiales, texto, archivo.parent)
    encargos = {}
    for nombre in DIMENSIONES:
        ctx = curriculo if nombre == "Currículo" else ""
        if nombre in ("Pedagogía", "Accesibilidad"):
            ctx = d["contexto"]
        if nombre in ("Currículo", "Pedagogía", "Accesibilidad"):
            ctx += f"\nTema solicitado: {d['titulo']}. Grupo: {d['grupo']}. Sesiones: {d['sesiones']}."
        if d.get("solo_recomendadas"):
            ctx = recomendadas.SIN_BUSQUEDA + "\n" + ctx
            if nombre == "Rigor":
                ctx += "\n" + curriculo + "\n[]"
        encargos[nombre] = ctx + bloque
    return dict(ruta=ruta, sha256=huella(texto), grupo=d["grupo"], sesiones=d["sesiones"],
                titulo=d["titulo"], caracteres_materiales=len(materiales), texto=texto,
                contextos={n: huella(c) for n, c in encargos.items()}, encargos=encargos)


def recuperar(archivo, casos, modelo, rubrica=False):
    previo = json.loads(Path(archivo).read_text())
    if previo.get("rubrica") != (jueces.VERSION_GRAVEDAD if rubrica else None):
        raise ValueError("La tanda anterior usó otra rúbrica. No se puede reanudar.")
    if set(previo["casos"]) != set(casos) or any(
            previo["casos"][k][n] != c[n] for k, c in casos.items() for n in ("sha256", "contextos")):
        raise ValueError("Los casos o sus contextos han cambiado. No se puede reanudar.")
    if any(f.get("modelo") != modelo for j in previo["lecturas"] for f in j["consumo"]):
        raise ValueError("La tanda anterior usó otro modelo. No se puede reanudar.")
    return previo["lecturas"]


def medir(casos, limite, previas=(), rubrica=False):
    if not 0 <= limite <= 60 - sum(len(j["consumo"]) for j in previas):
        raise ValueError("Tope de 60 llamadas.")
    hechas = Counter((j["caso"], j["dimension"]) for j in previas if "error" not in j)
    for vuelta in range(3):
        for codigo, datos in casos.items():
            for nombre, contexto in datos["encargos"].items():
                if hechas[codigo, nombre] > vuelta:
                    continue
                if limite == 0:
                    return
                limite -= 1
                args = SimpleNamespace(proveedor="deepseek", consumo=[], vuelta=vuelta,
                                       sin_coste=False, solo_recomendadas=True, rubrica=rubrica)
                try:
                    j = jueces.evaluar(args, nombre, datos["texto"], contexto)
                except (ValueError, RuntimeError, OSError) as exc:
                    yield dict(caso=codigo, dimension=nombre, error=type(exc).__name__,
                               motivo=" ".join(str(x) for x in (exc, exc.__cause__) if x)[:300], consumo=args.consumo)
                    return
                yield dict(j, caso=codigo, dimension=nombre, consumo=args.consumo)


def coste(lecturas):
    filas = [f for j in lecturas for f in j["consumo"]]
    def sumar(k):
        return sum(f[k] for f in filas) if all(f.get(k) is not None for f in filas) else None
    entrada, salida = sumar("entrada"), sumar("salida")
    return dict(llamadas=len(filas), entrada=entrada, salida=salida,
                tokens=None if None in (entrada, salida) else entrada + salida,
                segundos=sumar("segundos"), euros=sumar("euros"))


def metricas(lecturas):
    notas = [j["puntos"] for j in lecturas]
    a = lecturas[0]
    segunda = abs(a["puntos"] - a["minimo"]) <= jueces.MARGEN_SEGUNDA_LECTURA
    arbitraje = False
    final = a
    if segunda and len(lecturas) >= 2:
        b = lecturas[1]
        veto = any(p["gravedad"] in ("alta", "critica") for j in (a, b) for p in j["problemas"])
        arbitraje = not veto and (a["ok"] != b["ok"] or abs(notas[0] - notas[1]) >= 10)
        final = (lecturas[2] if len(lecturas) == 3 else None) if arbitraje else min(
            (a, b), key=lambda j: (j["ok"], j["puntos"]))
    elif segunda:
        final = None
    return dict(**jueces.estabilidad(lecturas), notas=notas, media=mean(notas),
                desviacion=stdev(notas) if len(notas) > 1 else None,
                aprobados=sum(j["ok"] for j in lecturas),
                gravedad=[Counter(p["gravedad"] for p in j["problemas"]) for j in lecturas],
                actividades=[sorted(set(re.findall(r"(?:#act-|actividad\s+)0*(\d+)",
                             " ".join(p["apartado"] for p in j["problemas"]), re.I))) for j in lecturas],
                segunda=segunda, arbitraje=arbitraje, cambio_estimado=None if final is None else final["ok"] != a["ok"],
                extra=coste(lecturas[1:1+int(segunda)+int(arbitraje)]), coste=coste(lecturas))


def historico(c):
    archivo = RAIZ / "auditorias/repeatability-ux66-2026-12-22.json"
    r = json.loads(archivo.read_text())
    original = RAIZ / r["documento"]
    if original.read_bytes() != c["texto"].encode():
        raise ValueError("El texto histórico difiere del caso C.")
    t = json.loads(original.with_name("informe.json").read_text())
    for j in t["jueces"]:
        n = j["nombre"]
        if n in DIMENSIONES:
            yield dict(j, caso="C", dimension=n, consumo=[f for f in t["consumo"] if f["rol"] == n])
    for ronda in r["repetencias"]:
        for n in DIMENSIONES:
            yield dict(ronda[n], caso="C", dimension=n)


def guardar(destino, casos, lecturas, modo, rubrica=False):
    datos = {k: {n: v for n, v in d.items() if n not in ("texto", "encargos")} for k, d in casos.items()}
    resumen = {}
    lineas = ["# Estabilidad transversal", "", modo, "",
              "| Caso | Dimensión | Notas | Rango | Aprobados | Coincidencias literales | Tokens |",
              "|---|---|---|---:|---|---|---:|"]
    for k, d in datos.items():
        d["metricas"] = {}
        for n in DIMENSIONES:
            grupo = [j for j in lecturas if j["caso"] == k and j["dimension"] == n and "error" not in j
                     and j["puntos"] is not None]
            if not grupo:
                continue
            m = metricas(grupo)
            d["metricas"][n] = m
            if len(grupo) == 3:
                resumen[k, n] = m
            coincidencia = (f"{m['coincidentes']}/{m['apartados_gravedad']}"
                            if m["apartados_gravedad"] else "Sin incidencias")
            lineas.append(f"| {k} · {d['grupo']} | {n} | {m['notas']} | {m['rango']} | "
                          f"{m['aprobados']}/{len(grupo)} | {coincidencia} | {m['coste']['tokens']} |")
    total = coste(lecturas)
    estables = [m for m in resumen.values() if m["acuerdo"]]
    conteos = {n: sum(int(m[n]) for m in resumen.values())
               for n in ("segunda", "arbitraje", "cambio_estimado")}
    extra = {}
    for clave in ("tokens", "euros", "llamadas", "segundos"):
        extras = [m["extra"][clave] for m in resumen.values()]
        extra[clave] = None if None in extras else sum(extras)
        for nombre, cantidad in (("lectura", len(lecturas)), ("decision_estable", len(estables))):
            total[clave + "_por_" + nombre] = total[clave] / cantidad if cantidad and total[clave] is not None else None
    lineas += ["", f"Lecturas registradas {len(lecturas)}. Tokens {total['tokens']}. "
               f"Coste en euros {total['euros'] if total['euros'] is not None else 'desconocido'}.",
               "", f"Acuerdo de aprobado en {len(estables)} de {len(resumen)} tríos completos.",
               f"Simulación P2 con {conteos['segunda']} repeticiones y {conteos['arbitraje']} arbitrajes, "
               f"con {conteos['cambio_estimado']} cambios de decisión estimados y {extra['tokens']} tokens adicionales.",
               "", "La tercera lectura ciega aproxima el arbitraje. Los tiempos suman consultas. "
               "La coincidencia literal usa el apartado y la gravedad comunes a las tres lecturas "
               "sobre su unión. Las notas no miden equivalencia semántica ni fiabilidad general."]
    nulas = sum("error" not in j and j["puntos"] is None for j in lecturas)
    if rubrica:
        lineas += ["", f"Rúbrica experimental {jueces.VERSION_GRAVEDAD}. Lecturas no evaluables {nulas}, "
                   "excluidas de las notas y de los tríos."]
    salida = dict(modo=modo, rubrica=jueces.VERSION_GRAVEDAD if rubrica else None, no_evaluables=nulas,
                  casos=datos, lecturas=lecturas, consumo=total, simulacion=conteos,
                  extra=extra, trios=len(resumen), decisiones_estables=len(estables))
    destino.with_suffix(".json").write_text(json.dumps(salida, ensure_ascii=False, indent=2)+"\n")
    destino.with_suffix(".md").write_text("\n".join(lineas)+"\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    opciones = parser.add_mutually_exclusive_group()
    opciones.add_argument("--historico", action="store_true")
    opciones.add_argument("--llamadas", type=int, choices=range(1, 61), metavar="1-60")
    parser.add_argument("--casos", default="A,B,C", help="Casos separados por comas.")
    parser.add_argument("--reanudar", type=Path, metavar="JSON")
    parser.add_argument("--rubrica", action="store_true", help="Rúbrica experimental de gravedad (spec 020).")
    args = parser.parse_args()
    elegidos = args.casos.split(",")
    if not set(elegidos) <= set(RUTAS):
        parser.error("Los casos son A, B y C.")
    if args.reanudar and not args.llamadas:
        parser.error("--reanudar necesita --llamadas.")
    if args.rubrica and not args.llamadas:
        parser.error("--rubrica necesita --llamadas.")
    if args.historico and "C" not in elegidos:
        parser.error("El histórico solo existe para C.")
    casos = {k: caso(p) for k, p in RUTAS.items() if k in elegidos}
    if not args.llamadas and not args.historico:
        for k, d in casos.items():
            print(k, d["grupo"], d["sha256"])
        print(f"{15 * len(casos)} lecturas previstas. Ninguna consulta realizada.")
        return
    destino = RAIZ / "salida" / "estabilidad" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    destino.parent.mkdir(parents=True, exist_ok=True)
    if args.historico:
        guardar(destino, {"C": casos["C"]}, list(historico(casos["C"])),
                "Reanálisis del caso C con datos de UX-66. Sin llamadas nuevas.")
    else:
        import motores
        modelo = motores.credenciales("deepseek")[1]
        if not motores.valido(modelo):
            parser.error("Configura el modelo DeepSeek en Aula Clara.")
        try:
            registros = recuperar(args.reanudar, casos, modelo, args.rubrica) if args.reanudar else []
            if sum(len(j["consumo"]) for j in registros) + args.llamadas > 60:
                raise ValueError("Tope de 60 llamadas, incluidas las de la tanda anterior.")
        except (ValueError, OSError, KeyError) as exc:
            parser.error(str(exc))
        for j in medir(casos, args.llamadas, list(registros), args.rubrica):
            registros.append(j)
            guardar(destino, casos, registros, "Medición primaria con " + modelo, args.rubrica)
            if "error" in j or any(f.get("modelo") != modelo for f in j["consumo"]):
                raise SystemExit(f"Consulta fallida o modelo distinto. {j.get('motivo', '')} Datos parciales en {destino}.json")
    print(destino.with_suffix(".md"))


if __name__ == "__main__":
    main()
