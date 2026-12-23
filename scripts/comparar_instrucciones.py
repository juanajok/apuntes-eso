"""Spec 021. Compara dos versiones de las instrucciones de redacción. Sin argumentos no consulta nada."""
import argparse
from datetime import datetime
import hashlib
import html
import json
from pathlib import Path
import secrets
from statistics import median
import subprocess
from types import SimpleNamespace

import yaml

import aula
import brain
import calidad
import controles
import curriculos
import limites
import recomendadas
import redaccion
from validar import DIR_APUNTES, RAIZ, parte_front_matter

ANTERIORES = RAIZ / "auditorias/comparacion-021-b"
DESTINO = RAIZ / "salida/comparacion"
TOPE = 24
BRAZOS = ("anterior", "nueva")
# T1 mostró el fallo en la primera comparación. T2 es ajeno y también pide clasificar.
TEMAS = {
    "T1": dict(grupo="biologia-geologia/1eso", titulo="Clasificación de los seres vivos", sesiones=3),
    "T2": dict(grupo="fisica-quimica/2eso", titulo="Sustancias puras y mezclas", sesiones=3),
}
ETAPAS = ("Diseño didáctico", "Redacción", "Pre-revisión", "Corrección por fragmentos")
# Dólares por millón de tokens sin caché, api-docs.deepseek.com, 23-12-2026.
TARIFA = {"valle": (.15, .6), "punta": (.3, 1.2)}


def instrucciones():
    actuales = {"redactor": redaccion.leer("prompts/redactor.md"), "control": redaccion.leer("prompts/control.md"),
                "planificador": brain.REGLA_PLAN, "materiales-plan": brain.SIN_MATERIALES,
                "materiales-redactor": redaccion.SIN_MATERIALES}
    return {n: (actual, (ANTERIORES / f"{n}.anterior.md").read_text(encoding="utf-8"))
            for n, actual in actuales.items()}


def huellas():
    return {n: [hashlib.sha256(x.encode()).hexdigest() for x in par] for n, par in instrucciones().items()}


def consultor(limite):
    """Única vía de consulta: aplica las instrucciones del brazo y corta al llegar al límite."""
    pares = instrucciones().values()
    restantes = [limite]

    def consultar(args, prompt, imagenes=()):
        if restantes[0] <= 0:
            raise RuntimeError("Límite de llamadas alcanzado. Se puede reanudar.")
        if args.brazo == "anterior":
            for nueva, anterior in pares:
                prompt = prompt.replace(nueva, anterior)
        restantes[0] -= 1
        return redaccion.consultar(args, prompt, imagenes)
    return consultar


def datos_tema(tema):
    datos = aula.configurar(dict(aula.EJEMPLO, **tema, tema="", contexto="", materiales="", proveedor="deepseek",
                                 revisor="deepseek", visual="local", sin_coste=False, solo_recomendadas=True))
    curriculo, fuente, permitidos = curriculos.ficha(datos["grupo"], "")
    if permitidos is None:
        permitidos = redaccion.criterios(curriculo, datos["grupo"].split("/")[1])
    return datos, curriculo, fuente, permitidos


def redactar(consultar, args, carpeta, base, plan, ficha, oficiales, fuente, curriculo):
    tope, permitidos = limites.para(args.grupo), list(oficiales)
    t = dict(id=str(carpeta.relative_to(aula.SALIDA)), avisos=[], vuelta=0, consumo=args.consumo)
    comun = (ficha, oficiales, fuente, tope)
    cruda = carpeta / "respuesta-inicial.txt"
    if not cruda.exists():
        cruda.write_text(aula._normalizar_respuesta(calidad.llamar(
            consultar, args, "Redacción", brain.prompt_redaccion(base, plan))), encoding="utf-8")
    respuesta = cruda.read_text(encoding="utf-8")
    try:
        try:
            texto = redaccion.componer(respuesta, ficha, oficiales, fuente, exigir_practica=args.brazo == "nueva")
        except redaccion.ApoyosIncompletos:
            respuesta = aula.completar_apoyos(t, args, respuesta, plan=plan, criterios=permitidos, tope=tope)
            texto = redaccion.componer(respuesta, ficha, oficiales, fuente, exigir_practica=args.brazo == "nueva")
    except (ValueError, yaml.YAMLError) as exc:
        texto, respuesta, _ = aula._corregir_con_reintentos(
            t, args, base, plan, [aula._tarea_por_seccion(str(exc)[:300])], respuesta, *comun,
            criterios=permitidos, fragmentos=False)
    (carpeta / "inicial.qmd").write_text(texto, encoding="utf-8")
    hallazgos = brain.pre_revisar(consultar, args, texto, curriculo, plan, tope, [])
    motivo = ""
    if hallazgos:
        try:
            texto, _, _ = aula._corregir_con_reintentos(
                t, args, base, plan, brain.tareas_pre_revision(hallazgos), respuesta, *comun,
                criterios=permitidos, antes=controles.carga(texto, plan), etapa="pre-revision", carpeta=carpeta)
        except (ValueError, yaml.YAMLError) as exc:
            motivo = str(exc)[:300]
    (carpeta / "resultado.json").write_text(json.dumps(dict(
        hallazgos=hallazgos, correccion_descartada=motivo, carga=controles.carga(texto, plan)),
        ensure_ascii=False, indent=2), encoding="utf-8")
    (carpeta / "final.qmd").write_text(texto, encoding="utf-8")


def generar(carpeta, limite):
    carpeta.mkdir(parents=True, exist_ok=True)
    estado = carpeta / "estado.json"
    previo = json.loads(estado.read_text()) if estado.exists() else dict(
        temas=TEMAS, instrucciones=huellas(), consumo=[])
    if previo["temas"] != TEMAS or previo["instrucciones"] != huellas():
        raise ValueError("Los temas o las instrucciones han cambiado. Empieza otra comparación.")
    consumo = previo["consumo"]
    if not 0 < limite <= TOPE - len(consumo):
        raise ValueError(f"Tope de {TOPE} llamadas, incluidas las ya hechas.")
    consultar = consultor(limite)
    # aula usa estos dos nombres globales. El proceso solo sirve para la comparación.
    aula.SALIDA, aula.consultar = carpeta, consultar
    try:
        for codigo, tema in TEMAS.items():
            datos, curriculo, fuente, permitidos = datos_tema(tema)
            args = SimpleNamespace(**datos, modelo=None, consumo=consumo, vuelta=0, brazo="")
            dossier = brain.recopilar(args, curriculo, fuente, permitidos)
            for brazo in BRAZOS:
                destino = carpeta / codigo / brazo
                if (destino / "final.qmd").exists():
                    continue
                destino.mkdir(parents=True, exist_ok=True)
                args.brazo = brazo
                numero = next(i for i in range(1, 100)
                              if not any((DIR_APUNTES / args.grupo).glob(f"{i:02}-*.qmd")))
                _, plantilla = aula.preparar(args.grupo, numero, args.titulo)
                encargo, ficha, oficiales, referencia = redaccion.preparar_encargo(args, plantilla)
                base = encargo + "\n" + recomendadas.SIN_BUSQUEDA + "\nPÁGINAS RECOMENDADAS\n[]"
                inicio = len(consumo)
                try:
                    archivo = destino / "plan.json"
                    if not archivo.exists():
                        brain.guardar(destino, archivo.name, brain.disenar(consultar, args, dossier))
                    plan = json.loads(archivo.read_text(encoding="utf-8"))
                    redactar(consultar, args, destino, base, plan, ficha, oficiales, referencia, curriculo)
                finally:
                    for fila in consumo[inicio:]:
                        fila.update(tema=codigo, brazo=brazo)
    finally:
        estado.write_text(json.dumps(previo, ensure_ascii=False, indent=2), encoding="utf-8")


def _html(ruta, prefijo):
    cuerpo = parte_front_matter(ruta.read_text(encoding="utf-8"))[1]
    return subprocess.run(["quarto", "pandoc", "-f", "markdown-raw_html", "-t", "html", "--mathml",
                           "--id-prefix", prefijo], input=cuerpo, text=True, capture_output=True, check=True).stdout


PAGINA = """<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Comparación de apuntes</title><style>
body{font:17px/1.5 system-ui,sans-serif;margin:0;color:#1f2933;background:#f2f5f6}main{max-width:1500px;margin:auto;padding:20px}
.par{display:grid;grid-template-columns:1fr 1fr;gap:16px}article{background:#fff;padding:16px 24px;height:75vh;overflow:auto;border:1px solid #ccd6da}
table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccd6da;padding:6px;text-align:left}fieldset{background:#fff;margin:16px 0 48px;border:1px solid #ccd6da;padding:16px}
label{display:block;margin:6px 0}textarea{width:100%;box-sizing:border-box;font:inherit}button{font:inherit;padding:10px 18px}
.callout-note,.callout-tip,.callout-warning{border-left:4px solid #0b6b5d;padding-left:12px}@media(max-width:900px){.par{grid-template-columns:1fr}article{height:60vh}}
</style><main><h1>¿Qué apunte usarías en clase?</h1><p>Cada tema tiene dos versiones en orden aleatorio. Lee las dos y elige. Las respuestas se guardan en este navegador.</p>
CUERPO<button id="csv">Descargar respuestas CSV</button></main><script>
const clave='CLAVE',campos=[...document.querySelectorAll('input,textarea')];let r={};try{r=JSON.parse(localStorage.getItem(clave))||{}}catch{}
for(const c of campos){if(c.type==='radio')c.checked=r[c.name]===c.value;else c.value=r[c.name]||'';c.oninput=()=>{r[c.name]=c.value;try{localStorage.setItem(clave,JSON.stringify(r))}catch{}}}
document.getElementById('csv').onclick=()=>{const q=v=>'"'+(/^[=+@-]/.test(v)?"'":'')+v.replaceAll('"','""')+'"';
const filas=[['Tema','Elección','Motivo','Errores'],...TEMAS.map(t=>[t,r[t+'-eleccion']||'',r[t+'-motivo']||'',r[t+'-errores']||''])];
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([String.fromCharCode(65279)+filas.map(f=>f.map(q).join(';')).join('\\r\\n')],{type:'text/csv'}));a.download='comparacion-apuntes.csv';a.click()};
</script></html>"""


def hoja(carpeta):
    if (carpeta / "hoja.html").exists():
        raise ValueError("La hoja ya existe. No se cambia el orden de una hoja creada.")
    faltan = [f"{c}/{b}" for c in TEMAS for b in BRAZOS if not (carpeta / c / b / "final.qmd").exists()]
    if faltan:
        raise ValueError("Faltan apuntes: " + ", ".join(faltan))
    consumo = json.loads((carpeta / "estado.json").read_text())["consumo"]
    orden, partes = {}, []
    for codigo, tema in TEMAS.items():
        brazos = list(BRAZOS)
        secrets.SystemRandom().shuffle(brazos)
        orden[codigo] = {str(n): dict(
            instrucciones=b, **json.loads((carpeta / codigo / b / "resultado.json").read_text()),
            tokens=sum(f.get("entrada", 0) + f.get("salida", 0) for f in consumo
                       if (f.get("tema"), f.get("brazo")) == (codigo, b))) for n, b in enumerate(brazos, 1)}
        versiones = "".join(f'<article tabindex="0" aria-label="Versión {n}"><h2>Versión {n}</h2>'
                            + _html(carpeta / codigo / b / "final.qmd", f"{codigo}-{n}-") + "</article>"
                            for n, b in enumerate(brazos, 1))
        opciones = "".join(f'<label><input type="radio" name="{codigo}-eleccion" value="{o}"> {o}</label>' for o in
                           ("Usaría la versión 1", "Usaría la versión 2", "Me sirven igual", "No usaría ninguna sin cambios"))
        partes.append(f'<section><h2>{codigo} · {html.escape(tema["titulo"])}</h2><div class="par">{versiones}</div>'
                      f'<fieldset><legend>{codigo}. ¿Cuál usarías?</legend>{opciones}'
                      f'<label>¿Por qué?<textarea rows="3" name="{codigo}-motivo"></textarea></label>'
                      f'<label>Errores que has visto, indicando la versión (opcional)'
                      f'<textarea rows="3" name="{codigo}-errores"></textarea></label></fieldset></section>')
    pagina = PAGINA.replace("CLAVE", "aula.comparacion." + carpeta.name).replace(
        "TEMAS.map", json.dumps(list(TEMAS)) + ".map").replace("CUERPO", "".join(partes))
    (carpeta / "clave.json").write_text(json.dumps(dict(
        aviso="NO ABRIR antes de responder: indica qué versión es cada una.", orden=orden),
        ensure_ascii=False, indent=2), encoding="utf-8")
    (carpeta / "hoja.html").write_text(pagina, encoding="utf-8")


def presupuesto():
    """Consumos reales por etapa, sin contar dos veces los trabajos copiados."""
    vistos = {}
    for archivo in aula.SALIDA.glob("*/informe.json"):
        try:
            filas = json.loads(archivo.read_text(encoding="utf-8")).get("consumo") or []
        except (OSError, ValueError):
            continue
        for f in filas:
            if f.get("modelo") == "deepseek-flash" and f.get("entrada") and f.get("salida"):
                vistos.setdefault(f["rol"], set()).add((f["entrada"], f["salida"]))
    llamadas = {e: len(TEMAS) * len(BRAZOS) for e in ETAPAS}
    if any(e not in vistos for e in llamadas):
        raise ValueError("No hay consumos guardados de todas las etapas.")
    filas = {}
    for nombre, medida in (("previsto", median), ("alto", max)):
        entrada, salida = (sum(n * medida(x[i] for x in vistos[e]) for e, n in llamadas.items()) for i in (0, 1))
        filas[nombre] = dict(llamadas=sum(llamadas.values()), entrada=round(entrada), salida=round(salida))
    # Cota: todas las llamadas del tope con el mayor consumo observado en estas etapas.
    filas["tope"] = dict(llamadas=TOPE, **{k: TOPE * max(x[i] for e in llamadas for x in vistos[e])
                                           for i, k in enumerate(("entrada", "salida"))})
    for f in filas.values():
        f["dolares"] = {k: round((f["entrada"] * a + f["salida"] * b) / 1e6, 2) for k, (a, b) in TARIFA.items()}
    return filas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    accion = parser.add_mutually_exclusive_group()
    accion.add_argument("--llamadas", type=int, metavar="N", help=f"Genera con un máximo de N consultas de pago (tope {TOPE}).")
    accion.add_argument("--hoja", action="store_true", help="Crea la hoja ciega. No consulta nada.")
    parser.add_argument("--carpeta", type=Path, help="Comparación que se reanuda o se convierte en hoja.")
    args = parser.parse_args()
    if args.llamadas is None and not args.hoja:
        for codigo, tema in TEMAS.items():
            print(codigo, tema["grupo"], "·", tema["titulo"], "·", tema["sesiones"], "sesiones")
        for nombre, f in presupuesto().items():
            print(f"{nombre}: {f['llamadas']} llamadas, {f['entrada']} tokens de entrada y {f['salida']} de salida, "
                  f"{f['dolares']['valle']} $ en hora valle y {f['dolares']['punta']} $ en hora punta")
        print("Ninguna consulta realizada.")
        return
    if args.hoja and not args.carpeta:
        parser.error("--hoja necesita --carpeta.")
    carpeta = (args.carpeta or DESTINO / datetime.now().strftime("%Y%m%d-%H%M%S")).resolve()
    try:
        hoja(carpeta) if args.hoja else generar(carpeta, args.llamadas)
    except (ValueError, RuntimeError, OSError) as exc:
        raise SystemExit(f"{exc} Datos en {carpeta}")
    print(carpeta)


if __name__ == "__main__":
    main()
