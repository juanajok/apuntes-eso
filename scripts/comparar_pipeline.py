"""Compara dos lotes de informes de Aula Clara sin volver a consultar a los modelos."""

import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median

OPCIONES_DE_PRUEBA = {"simultaneas", "simultaneas_por_proveedor", "contrastar_originalidad"}


def leer_lote(carpeta):
    lote = {}
    for ruta in sorted(carpeta.rglob("informe.json")):
        trabajo = json.loads(ruta.read_text(encoding="utf-8"))
        if "Total" not in trabajo.get("tiempos", {}) or "gasto" not in trabajo:
            raise ValueError(f"El informe carece de métricas de rendimiento: {ruta}")
        if trabajo.get("anterior"):
            raise ValueError(f"Usa trabajos generados desde el mismo encargo, sin continuar versiones: {ruta}")
        datos = {k: v for k, v in trabajo["datos"].items() if k not in OPCIONES_DE_PRUEBA}
        clave = json.dumps(datos, sort_keys=True, ensure_ascii=False)
        if clave in lote:
            raise ValueError(f"Hay dos informes del mismo encargo en {carpeta}. Usa un informe por encargo.")
        lote[clave] = trabajo
    if not lote:
        raise ValueError(f"No se encontraron informes en {carpeta}.")
    return lote


def resumir(lote):
    trabajos = list(lote.values())
    etapas, bloqueos, tokens, consultas = Counter(), Counter(), Counter(), Counter()
    observaciones = []
    lecturas_visuales_reutilizadas = 0
    for trabajo in trabajos:
        gasto = trabajo["gasto"]
        etapas.update(trabajo["tiempos"])
        bloqueos.update(gasto.get("bloqueos", {}))
        for rol, uso in gasto.get("roles", {}).items():
            tokens[rol] += uso["tokens"]
            consultas[rol] += uso["consultas"]
        informes = [*trabajo.get("historial", [])]
        if not informes or informes[-1]["vuelta"] != trabajo["vuelta"]:
            informes.append(trabajo)
        for informe in informes:
            for juez in informe["jueces"]:
                if juez.get("nombre") == "Presentación":
                    lecturas_visuales_reutilizadas += sum(
                        "reutilizado_de" in lectura for lectura in juez.get("lecturas", [])
                    )
                if "contraste_contexto" in juez and "reutilizado_de" not in juez:
                    observaciones.append(juez["contraste_contexto"])
    return dict(
        trabajos=len(trabajos),
        segundos_mediana=median(t["tiempos"]["Total"] for t in trabajos),
        segundos_por_etapa={k: round(v / len(trabajos), 3) for k, v in etapas.items()},
        aprobados_primera_ronda=sum(t["gasto"]["primera_ronda"] for t in trabajos),
        errores_de_proceso=sum(t["estado"] == "error" for t in trabajos),
        tokens_comunicados_por_rol=dict(tokens),
        consultas_por_rol=dict(consultas),
        consultas_con_medicion=sum(t["gasto"]["medidas"] for t in trabajos),
        euros=(sum(t["gasto"]["euros"] for t in trabajos)
               if all(t["gasto"]["euros"] is not None for t in trabajos) else None),
        rondas_bloqueadas_por_control=dict(bloqueos),
        lecturas_visuales_reutilizadas=lecturas_visuales_reutilizadas,
        versiones=sorted({t.get("version", "") for t in trabajos}),
        modelos_observados=sorted({(f["rol"], f["proveedor"], f.get("modelo", "sin datos"))
                                   for t in trabajos for f in t.get("consumo", [])}),
        originalidad=dict(pruebas=len(observaciones),
                          coincidencias=sum(o.get("coincide") is True for o in observaciones),
                          discrepancias=sum(o.get("coincide") is False for o in observaciones),
                          sin_dictamen=sum("coincide" not in o for o in observaciones),
                          caracteres_omitidos=sum(o["caracteres_completo"] - o["caracteres_reducido"]
                                                 for o in observaciones)),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("variante", type=Path)
    args = parser.parse_args()
    try:
        base, variante = leer_lote(args.base), leer_lote(args.variante)
        if base.keys() != variante.keys():
            raise ValueError("Los lotes deben contener los mismos encargos y las mismas cuentas de revisión.")
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    deltas = [variante[k]["tiempos"]["Total"] - base[k]["tiempos"]["Total"] for k in base]
    print(json.dumps(dict(base=resumir(base), variante=resumir(variante),
                          diferencia_pareada_segundos_mediana=median(deltas)), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
