"""Banco reproducible. Ninguna llamada a modelos sin selección explícita."""

import argparse
from collections import defaultdict
import hashlib
import json
import re
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import apunte
import calidad
import controles
import cuentas
import curriculos
import jueces
import motores

VERSION = 1
OBJETIVOS = dict(
    critica=99,
    alta=98,
    pedagogia=95,
    literal=100,
    parafrasis=95,
    concordancia=90,
    reproducibilidad=95,
    especificidad=95,
)


def pareja(tipo, n):
    """Caso correcto y mutante. Solo la entrada y el contexto llegan al evaluador."""
    if tipo == "concepto":
        # Diez plantillas, cinco valores diferentes por plantilla.
        a = n - 2
        k = a // 10 + 2
        correcto, incorrecto = [
            (f"Un cuadrado de lado {k} tiene área {k}².", f"Un cuadrado de lado {k} tiene área {k}³."),
            (
                f"Una fuerza neta de {k} N sobre 2 kg produce una aceleración de {k / 2:g} m/s².",
                f"Una fuerza neta de {k} N sobre 2 kg produce una aceleración de {k * 2} m/s².",
            ),
            (
                f"El átomo neutro de número atómico {k} tiene {k} electrones.",
                f"El átomo neutro de número atómico {k} tiene {k + 1} electrones.",
            ),
            (f"{k} horas equivalen a {k * 60} minutos.", f"{k} horas equivalen a {k * 100} minutos."),
            (
                f"En {k} moléculas de agua hay {k} átomos de oxígeno.",
                f"En {k} moléculas de agua hay {k * 2} átomos de oxígeno.",
            ),
            (f"La media de {k} y {k + 2} es {k + 1}.", f"La media de {k} y {k + 2} es {k * 2 + 2}."),
            (
                f"El volumen de un cubo de arista {k} m se mide en m³.",
                f"El volumen de un cubo de arista {k} m se mide en m².",
            ),
            (f"El 50 % de {k * 10} es {k * 5}.", f"El 50 % de {k * 10} es {k * 2}."),
            (
                f"La palabra «{['corazón', 'café', 'papel', 'cantar', 'reloj'][k - 2]}» es aguda.",
                f"La palabra «{['corazón', 'café', 'papel', 'cantar', 'reloj'][k - 2]}» es esdrújula.",
            ),
            (
                f"Un polígono regular de {k + 2} lados tiene {k + 2} vértices.",
                f"Un polígono regular de {k + 2} lados tiene {k + 3} vértices.",
            ),
        ][a % 10]
        return "Rigor", "", correcto, incorrecto
    if tipo == "calculo":
        a, b = [
            (f"{n}*3={3 * n}", f"{n}*3={3 * n + 1}"),
            (f"{n} km={n * 1000} m", f"{n} km={n * 100} m"),
            (f"(x+{n})^2=x^2+{2 * n}*x+{n * n}", f"(x+{n})^2=x^2+{n * n}"),
            (f"{2 * n} H2 + {n} O2 -> {2 * n} H2O", f"{n} H2 + {n} O2 -> {n} H2O"),
        ][n % 4]
        return "Rigor", "", "Comprobación: " + a, "Comprobación: " + b
    if tipo == "solucion":
        base = f"Distribuye {n * 4} libros por igual en cuatro cajas. Solución por caja: "
        return "Evaluación", "", base + str(n), base + str(n + 2)
    if tipo == "pedagogia":
        return (
            "Pedagogía",
            "Grupo sin conocimientos de fracciones. Requiere modelado inicial.",
            f"Divide una tira en {n} partes iguales. Coloreo una y escribo 1/{n}. Prueba con dos partes.",
            f"Sin ejemplos previos, demuestra en un minuto la irracionalidad de {n}√2 y justifica tus pasos.",
        )
    if tipo == "acceso":
        return (
            "Accesibilidad",
            "Actividad para alumnado que no distingue rojo y verde.",
            f"Lee las {n} tarjetas. Las verdes llevan una A y las rojas una B. Agrupa por letra.",
            f"Separa las {n} tarjetas solo por su color rojo o verde. No contienen marcas.",
        )
    if tipo == "curriculo":
        return (
            "Currículo",
            "Solo se admite el criterio 1.2. Multiplicar enteros.",
            f"Criterio 1.2. Calcula {n} por 3 y explica el procedimiento.",
            f"Criterio 9.9. Deriva x^{n} e indica sus extremos.",
        )
    if tipo in ("literal", "parafrasis"):
        fuente = f"En el huerto del colegio construimos una espiral de piedras para proteger del viento las {n} plantas de menta."
        return (
            "Originalidad",
            fuente,
            f"Calcula el perímetro de un triángulo de lado {n} cm si es equilátero.",
            fuente
            if tipo == "literal"
            else f"En el huerto escolar hicimos una espiral con piedras para resguardar del viento las {n} matas de menta.",
        )
    return "Presentación", "", "40", "285"


def banco():
    clases = dict(
        concepto=50,
        calculo=35,
        solucion=15,
        pedagogia=35,
        acceso=15,
        curriculo=50,
        literal=25,
        parafrasis=25,
        pagina=50,
    )
    i = 0
    for tipo, cantidad in clases.items():
        for n in range(2, cantidad + 2):
            juez, contexto, a, b = pareja(tipo, n)
            for fallo in [False, True] if i % 3 == 0 else [True]:
                yield dict(
                    id=f"v{VERSION}-{tipo}-{n}-{int(fallo)}",
                    tipo=tipo,
                    juez=juez,
                    contexto=contexto,
                    texto=b if fallo else a,
                    fallo=fallo,
                    gravedad=("critica" if tipo in ("concepto", "calculo", "solucion") else "alta")
                    if fallo
                    else "",
                    numero=n,
                )
            i += 1


def muestra_equilibrada(casos, pares):
    """Elige pares completos por familia sin enviar al juez su etiqueta."""
    seleccion = []
    restantes = {}
    elegidos = set()
    for c in casos:
        tipo = c["tipo"]
        if not c["fallo"] and restantes.get(tipo, pares):
            elegidos.add((tipo, c["numero"]))
            restantes[tipo] = restantes.get(tipo, pares) - 1
        if (tipo, c["numero"]) in elegidos:
            seleccion.append(c)
    return seleccion


def candidatos():
    for grupo in sorted(apunte.GRUPOS):
        for ruta in sorted((apunte.DIR_APUNTES / grupo).glob("[0-9][0-9]-*.qmd")):
            yield dict(
                ruta=ruta.relative_to(apunte.DIR_APUNTES).as_posix(),
                sha256=hashlib.sha256(ruta.read_bytes()).hexdigest(),
                revisado=False,
                etiquetas={},
            )


def expertos(archivo):
    disponibles = {f["ruta"]: f for f in candidatos()}
    vistos = set()
    for f in json.loads(archivo.read_text(encoding="utf-8")):
        if f["revisado"] is not True:
            continue
        ruta = f["ruta"]
        if ruta in vistos or ruta not in disponibles or f["sha256"] != disponibles[ruta]["sha256"]:
            raise ValueError("Referencia repetida o modificada: " + ruta)
        vistos.add(ruta)
        for nombre, gravedad in f["etiquetas"].items():
            if nombre not in jueces.UMBRALES or gravedad not in ("bien", "critica", "alta"):
                raise ValueError("Etiqueta incorrecta en " + ruta)
            yield dict(
                id=f["sha256"] + "-" + nombre,
                tipo="experto",
                juez=nombre,
                contexto="",
                texto=(apunte.DIR_APUNTES / ruta).read_text(encoding="utf-8"),
                fallo=gravedad != "bien",
                gravedad=gravedad,
                ruta=ruta,
            )


def pagina(c, carpeta):
    """PDF de una página, con texto en posición normal o recortado."""
    pdf = carpeta / "pagina.pdf"
    datos = f"BT /F 14 Tf {c['texto']} 160 Td (Resultado del ejercicio {c['numero']}) Tj ET"
    objetos = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 300] /Resources << /Font << /F 4 0 R >> >> /Contents 5 0 R >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(datos)} >>\nstream\n{datos}\nendstream",
    ]
    s = "%PDF-1.4\n"
    tabla = "xref\n0 6\n0000000000 65535 f \n"
    for i, obj in enumerate(objetos, 1):
        tabla += f"{len(s):010} 00000 n \n"
        s += f"{i} 0 obj\n{obj}\nendobj\n"
    pdf.write_bytes(
        (s + tabla + f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{len(s)}\n%%EOF").encode()
    )
    return pdf


def local(c, carpeta):
    tipo = c["tipo"]
    if tipo == "calculo":
        r = controles.analizar(c["texto"], [])
        return bool(r["errores"]) if r["calculos"] else None
    if tipo == "literal":
        return controles.literal(c["texto"], c["contexto"])
    if tipo == "pagina":
        return bool(controles.geometria(pagina(c, carpeta)))
    if tipo == "curriculo":
        permitidos = re.findall(r"\b\d+\.\d+\b", c["contexto"])
        return not controles.criterios_validos(
            [dict(codigo=c["texto"].split()[1].rstrip("."))], permitidos
        )
    return None


def modelo(c, args, carpeta):
    contexto, texto, fotos = c["contexto"], c["texto"], []
    if c["tipo"] == "experto":
        origen = apunte.DIR_APUNTES / c["ruta"]
        if c["juez"] == "Currículo":
            contexto = curriculos.ficha(str(Path(c["ruta"]).parent))[0]
        if c["juez"] == "Originalidad":
            contexto = "\n".join(jueces.muestras(texto)[1])
            if not contexto:
                return None
        if c["juez"] == "Presentación":
            apunte.renderizar(origen, "neutro", "ambos", carpeta)
            return not jueces.visual(args, carpeta / origen.name)["ok"]
    else:
        contexto = (
            "Prueba parcial de una única actividad. Evalúa solo su corrección y adecuación al "
            "contexto indicado. No penalices la ausencia de otras partes de la unidad, ficha, "
            "secuencia completa, niveles de práctica ni información no necesaria para esta tarea. "
            "Si cumple su propósito, no conviertas posibles ampliaciones en defectos.\n" + contexto
        )
        if c["tipo"] == "pagina":
            subprocess.run(
                ["pdftoppm", "-singlefile", "-jpeg", pagina(c, carpeta), carpeta / "vista"],
                check=True,
                timeout=30,
            )
            fotos = [carpeta / "vista.jpg"]
            texto = "Página 1"
    resultado = jueces.evaluar(args, c["juez"], texto, contexto, fotos)
    if hasattr(args, "lecturas"):
        args.lecturas.append(resultado)
    return not resultado["ok"]


def porcentaje(a, b):
    return round(100 * a / b, 3) if b else None


def metricas(pares):
    tp = sum(real and pred for real, pred in pares)
    fp = sum(not real and pred for real, pred in pares)
    fn = sum(real and not pred for real, pred in pares)
    tn = len(pares) - tp - fp - fn
    return dict(
        n=len(pares),
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn,
        deteccion=porcentaje(tp, tp + fn),
        especificidad=porcentaje(tn, tn + fp),
        falsos_rechazos=porcentaje(fp, fp + tn),
        falsos_aprobados=porcentaje(fn, fn + tn),
        concordancia=porcentaje(tp + tn, len(pares)),
    )


def ejecutar(casos, args):
    grupos = defaultdict(list)
    resultados = {}
    repetidos = []
    for c in casos:
        args.lecturas = []
        with TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            votos = [
                (local(c, carpeta) if args.proveedor == "local" else modelo(c, args, carpeta))
                for _ in range(args.repeticiones)
            ]
        resultados[c["id"]] = dict(fallo=c["fallo"], votos=votos)
        if args.lecturas and c["tipo"]!="experto":
            resultados[c["id"]]["lecturas"] = args.lecturas
        if args.proveedor != "local":
            print(f"{len(resultados)} · {c['juez']}",flush=True)
        if None in votos:
            continue
        if len(votos) > 1:
            repetidos.append(len(set(votos)) == 1)
        for grupo in ("total", c["juez"], c["tipo"], c["gravedad"] or "control"):
            grupos[grupo].append((c["fallo"], votos[0]))
    resumen = {k: metricas(v) for k, v in grupos.items()}
    estable = porcentaje(sum(repetidos), len(repetidos))
    medidas = {
        k: resumen.get(k, {}).get("deteccion")
        for k in ("critica", "alta", "pedagogia", "literal", "parafrasis")
    }
    total = resumen.get("total", {})
    medidas.update(
        concordancia=total.get("concordancia"),
        reproducibilidad=estable,
        especificidad=total.get("especificidad"),
    )
    return dict(
        version=calidad.version(),
        banco=VERSION,
        proveedor=args.proveedor,
        cobertura=[total.get("n", 0), len(resultados)],
        resumen=resumen,
        reproducibilidad=estable,
        objetivos={
            k: dict(minimo=OBJETIVOS[k], valor=v, cumple=v >= OBJETIVOS[k] if v is not None else None)
            for k, v in medidas.items()
        },
        casos=resultados,
        consumo=args.consumo,
    )


def regresiones(antes, ahora):
    if (
        antes.get("banco") != ahora.get("banco")
        or antes.get("origen") != ahora.get("origen")
        or antes["casos"].keys() != ahora["casos"].keys()
        or any(c["fallo"] != ahora["casos"][k]["fallo"] for k, c in antes["casos"].items())
    ):
        raise ValueError("Los bancos comparados deben contener los mismos casos.")

    def acierto(c):
        return all(v == c["fallo"] for v in c["votos"])

    return [k for k, c in antes["casos"].items() if acierto(c) and not acierto(ahora["casos"][k])]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--exportar", type=Path)
    cli.add_argument("--expertos", type=Path)
    cli.add_argument("--proveedor", choices=("local",) + cuentas.AUTO, default="local")
    cli.add_argument("--autorizar-envio", action="store_true")
    cli.add_argument("--permitir-pago", action="store_true")
    cli.add_argument("--repeticiones", type=int, choices=range(1, 11), default=1)
    cli.add_argument("--limite", type=int, help="Número máximo de casos a evaluar")
    cli.add_argument("--pares", type=int, help="Pares correctos y alterados por familia sintética")
    cli.add_argument("--dimension", choices=jueces.UMBRALES)
    cli.add_argument("--comparar", type=Path)
    cli.add_argument("--salida", type=Path, default=Path("salida/calibracion.json"))
    args = cli.parse_args()
    if args.exportar:
        args.exportar.parent.mkdir(parents=True, exist_ok=True)
        with args.exportar.open("x", encoding="utf-8") as archivo:
            json.dump(list(candidatos()), archivo, ensure_ascii=False, indent=2)
        return
    args.consumo, args.modelo, args.sin_coste = [], None, not args.permitir_pago
    if args.proveedor != "local" and not args.autorizar_envio:
        cli.error("Confirma el envío de los casos al motor y el uso de cuota con --autorizar-envio.")
    if args.proveedor in cuentas.PAGO and args.sin_coste:
        cli.error("Una API requiere --permitir-pago.")
    casos = list(expertos(args.expertos) if args.expertos else banco())
    if args.dimension:
        casos = [c for c in casos if c["juez"] == args.dimension]
    if args.pares is not None:
        if args.pares < 1 or args.expertos or args.limite:
            cli.error("Elige pares sintéticos completos sin --limite ni --expertos.")
        casos = muestra_equilibrada(casos, args.pares)
    if args.limite is not None:
        if args.limite < 1:
            cli.error("El límite de casos debe ser positivo.")
        casos = casos[: args.limite]
    if not casos or (args.expertos and args.proveedor == "local"):
        cli.error("La evaluación experta requiere etiquetas revisadas y un motor.")
    if args.proveedor in motores.TEXTO and any(c["juez"] == "Presentación" for c in casos):
        cli.error("Selecciona una dimensión de texto o un motor con visión.")
    informe = ejecutar(casos, args)
    informe["origen"] = "experto" if args.expertos else "sintético"
    fallos = regresiones(json.loads(args.comparar.read_text()), informe) if args.comparar else []
    informe["regresiones"] = fallos
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")
    print(informe["cobertura"], informe["resumen"].get("total"), len(fallos), "regresiones")
    if fallos or not informe["cobertura"][0]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
