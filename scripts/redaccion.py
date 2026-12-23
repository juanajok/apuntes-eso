"""Redacción y revisión sin conceder al modelo escritura en el catálogo."""
import base64
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import yaml

import calidad
import controles
import curriculos
import limites
import recomendadas

from validar import RAIZ, parte_front_matter, valida


def leer(ruta):
    return (RAIZ / ruta).read_text(encoding="utf-8")


def criterios(texto, nivel):
    def extraer(seccion):
        return {codigo: " ".join(frase.split()) for codigo, frase in re.findall(
            r"^\*\*(\d+\.\d+)\.\*\*\s+(.+?)(?=\n\s*\n|\Z)", seccion, re.M | re.S)}

    if nivel in ("4esoA", "4esoB"):
        a, b = texto.split("## Criterios de evaluación — MATEMÁTICAS B")
        base = extraer(a)
        if nivel == "4esoA":
            return base
        # El currículo de B remite a A para las competencias 9 y 10.
        return {**{k: v for k, v in base.items() if k.startswith(("9.", "10."))},
                **extraer(b)}
    return extraer(texto)


def consultar(args, prompt, imagenes=()):
    if args.proveedor not in ("codex", "claude"):
        import cuentas
        try:
            return cuentas.consultar(args, prompt, imagenes)
        except ValueError as exc:
            # Una incidencia de acceso no se arregla pidiendo otra redacción.
            raise RuntimeError(str(exc)) from exc
    aula = hasattr(args, "sin_coste")
    if aula:
        import cuentas
        if not cuentas.sesion(args.proveedor):
            raise RuntimeError("No se pudo confirmar la suscripción. Comprueba la sesión en Mis cuentas.")
    with tempfile.TemporaryDirectory() as carpeta:
        salida = Path(carpeta) / "respuesta.txt"
        if args.proveedor == "claude":
            cmd = ["claude", "-p", "--tools", "", "--no-session-persistence",
                   "--output-format", "text"]
        else:
            cmd = ["codex", "exec", "--ephemeral", "--skip-git-repo-check",
                   "--sandbox", "read-only", "--output-last-message", str(salida)]
        if aula:
            if args.proveedor == "claude":
                cmd.extend(["--strict-mcp-config", "--disable-slash-commands"])
            else:
                cmd.extend(["--ignore-user-config", "-c", 'forced_login_method="chatgpt"'])
        if imagenes and args.proveedor == "claude":
            cmd.extend(["--input-format", "stream-json"])
            partes = [{"type": "text", "text": prompt}]
            for imagen in imagenes:
                partes.append({"type": "image", "source": {"type": "base64",
                               "media_type": "image/jpeg",
                               "data": base64.b64encode(imagen.read_bytes()).decode()}})
            prompt = json.dumps({"type": "user", "message": {"role": "user", "content": partes}}) + "\n"
        elif imagenes:
            for imagen in imagenes:
                cmd.extend(["--image", str(imagen)])
        if args.modelo:
            cmd.extend(["--model", args.modelo])
        if args.proveedor == "codex":
            cmd.append("-")
        try:
            r = subprocess.run(cmd, input=prompt, text=True, capture_output=True,
                               cwd=carpeta, timeout=600)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(f"{args.proveedor} superó los 600 segundos") from exc
        if r.returncode:
            raise RuntimeError(f"{args.proveedor} falló ({r.returncode}). "
                               "Comprueba la conexión, sesión y modelo del cliente.")
        return salida.read_text(encoding="utf-8") if args.proveedor == "codex" else r.stdout


class Ficha(yaml.SafeDumper):
    """El validador del catálogo requiere listas indentadas y campos de una línea."""
    def increase_indent(self, flow=False, indentless=False):
        return super().increase_indent(flow, False)


def cadena(valor):
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError("Falta texto en la ficha pedagógica.")
    return " ".join(valor.split())


def registros(datos, clave, campos):
    valores = datos.get(clave)
    if not isinstance(valores, list) or not valores or not all(isinstance(v, dict) for v in valores):
        raise ValueError(f"Lista inválida en {clave}")
    return [{k: cadena(v.get(k)) for k in campos} for v in valores]


MARCADO_NO_ADMITIDO = re.compile(
    r"\{\{<|^\s*(?:```|~~~|---\s*$)|!\[|<[/!a-zA-Z]|\{=(?:typst|latex|openxml)", re.M
)


def montar_autoevaluacion(cuerpo, pares):
    """Genera ambas listas con el mismo orden y conserva el Markdown de los ítems."""
    if not isinstance(pares, list) or not 8 <= len(pares) <= 12:
        raise ValueError("Incluye entre 8 y 12 pares de pregunta y solución en autoevaluacion.")
    ampliar = re.search(r"^##[ \t]+Para ampliar\b", cuerpo, re.M | re.I)
    if ampliar is None:
        raise ValueError("Incluye el apartado Para ampliar después de la autoevaluación.")
    if re.search(r"^##[ \t]+(?:\d+[.)][ \t]+)?(?:Autoevaluaci[oó]n|Soluciones)\b", cuerpo, re.M | re.I):
        raise ValueError("Entrega la autoevaluación en pares YAML. El programa monta Autoevaluación y Soluciones.")

    identificadores = set()
    preguntas, soluciones = [], []
    for numero, par in enumerate(pares, start=1):
        if not isinstance(par, dict) or set(par) != {"id", "pregunta", "solucion"}:
            raise ValueError(f"El par {numero} de autoevaluacion necesita id, pregunta y solucion.")
        id_item = par["id"]
        if (not isinstance(id_item, str) or not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", id_item)
                or id_item in identificadores):
            raise ValueError(f"El par {numero} necesita un identificador de autoevaluación válido y único.")
        identificadores.add(id_item)
        for campo, destino in (("pregunta", preguntas), ("solucion", soluciones)):
            valor = par[campo]
            if not isinstance(valor, str) or not valor.strip():
                raise ValueError(f"Falta {campo} en el ítem de autoevaluación {id_item}.")
            if MARCADO_NO_ADMITIDO.search(valor):
                raise ValueError(f"Hay marcado no admitido en {campo} de {id_item}.")
            lineas = valor.strip().splitlines()
            if re.match(r"\d+[.)][ \t]+", lineas[0]) or any(re.match(r"^\s*#{1,6}[ \t]", l) for l in lineas):
                raise ValueError(f"Escribe {campo} de {id_item} sin número ni encabezados.")
            destino.append("\n".join([f"{numero}. {lineas[0]}", *("    " + l if l else "" for l in lineas[1:])]))

    bloques = ["## Autoevaluación", "\n\n".join(preguntas), "## Soluciones", "\n\n".join(soluciones)]
    return cuerpo[:ampliar.start()].rstrip() + "\n\n" + "\n\n".join(bloques) + "\n\n" + cuerpo[ampliar.start():]


def recolocar_identificadores(cuerpo):
    """Quarto y los controles solo reconocen {#act-...} al final del encabezado."""
    def mover(m):
        antes, ancla, despues = m[2], m[3], m[4]
        espacio = " " if antes and despues[0] not in ".,:;" else ""
        return f"{m[1]}{antes}{espacio}{despues} {ancla}"
    return re.sub(r"^(#{1,6}[ \t]+)([^{}\n]*?)[ \t]*(\{#act-[a-z0-9-]+\})[ \t]*([^{}\s][^{}\n]*?)[ \t]*$",
                  mover, cuerpo, flags=re.M)


def montar_practica(cuerpo, entradas, exigir=True):
    """Soluciones de los huecos y ejercicios de cada actividad, comprobadas contra el cuerpo."""
    unidades = controles.practica(cuerpo)
    if entradas is None and (not exigir or not unidades):
        return ""
    if entradas is not None and not isinstance(entradas, list):
        raise ValueError("Escribe soluciones_actividades como una lista.")

    def texto(valor, lugar):
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f"Falta en soluciones_actividades el texto de {lugar}. Escríbelo entre comillas o con |-.")
        if MARCADO_NO_ADMITIDO.search(valor) or re.search(r"^\s*#{1,6}[ \t]", valor, re.M):
            raise ValueError(f"Hay marcado o encabezados no admitidos en {lugar}, en soluciones_actividades.")
        return valor.strip()

    claves = {**{u["titulo"].casefold(): k for k, u in unidades.items()}, **{k.casefold(): k for k in unidades}}
    resueltas = {}
    for entrada in entradas or []:
        if not isinstance(entrada, dict) or not set(entrada) <= {"actividad", "huecos", "ejercicios"}:
            raise ValueError("Cada entrada de soluciones_actividades lleva solo actividad, huecos y ejercicios.")
        nombre = re.sub(r"[ \t]*\{[^}]*\}$", "", str(entrada.get("actividad") or "")).strip().lstrip("#").strip()
        clave = claves.get(nombre.casefold())
        if clave is None:
            raise ValueError(f"soluciones_actividades cita «{nombre}», que no es una actividad con huecos o ejercicios. "
                             "Disponibles: " + ", ".join(unidades) + ".")
        if clave in resueltas:
            raise ValueError(f"Hay una entrada repetida para «{nombre}» en soluciones_actividades.")
        unidad, partes = unidades[clave], ["### " + unidades[clave]["titulo"]]
        if unidad["huecos"] or entrada.get("huecos"):
            partes.append("**Huecos.** " + texto(entrada.get("huecos"), f"los huecos de «{nombre}»"))
        ejercicios, niveles = entrada.get("ejercicios") or [], unidad["niveles"]
        if not isinstance(ejercicios, list) or niveles and len(ejercicios) != len(niveles):
            cantidad = len(ejercicios) if isinstance(ejercicios, list) else 0
            raise ValueError(f"«{nombre}» tiene {len(niveles)} ejercicios y {cantidad} soluciones en "
                             "soluciones_actividades. Escribe una por ejercicio, en el mismo orden.")
        for i, solucion in enumerate(ejercicios):
            lineas = texto(solucion, f"el ejercicio {i + 1} de «{nombre}»").splitlines()
            lineas[0] = (niveles[i] + " " if niveles else "") + re.sub(r"^(?:[-*+][ \t]+)?●*[ \t]*", "", lineas[0])
            partes.append("- " + "\n".join([lineas[0], *("  " + l if l else "" for l in lineas[1:])]))
        resueltas[clave] = "\n\n".join(partes)
    faltan = [u["titulo"] for k, u in unidades.items() if k not in resueltas]
    if faltan:
        raise ValueError("Añade en soluciones_actividades la solución de los huecos y ejercicios de: "
                         + "; ".join(faltan) + ".")
    return "\n\n".join(["## Soluciones de la práctica", *(resueltas[k] for k in unidades)])


def insertar_pares_autoevaluacion(borrador, respuesta):
    """Incorpora pares al borrador editable, sin cambiar el cuerpo redactado."""
    pares = calidad.leer_json(respuesta)
    fm, cuerpo = parte_front_matter(borrador)
    meta = yaml.safe_load(fm)
    if not isinstance(meta, dict):
        raise ValueError("El borrador no tiene una ficha YAML utilizable.")
    montar_autoevaluacion(cuerpo, pares)
    meta["autoevaluacion"] = pares
    cabecera = yaml.dump(meta, Dumper=Ficha, allow_unicode=True, sort_keys=False, width=100000)
    return "---\n" + cabecera + "---\n" + cuerpo


class ApoyosIncompletos(ValueError):
    """El cuerpo es utilizable pero falta describir sus apoyos."""


def insertar_apoyos(borrador, respuesta):
    fm, cuerpo = parte_front_matter(borrador)
    meta = yaml.safe_load(fm)
    apoyos = calidad.leer_json(respuesta)
    if not isinstance(apoyos, dict) or set(apoyos) != {"representacion", "accion_expresion", "implicacion"}:
        raise ValueError("La respuesta debe contener solo los tres apoyos de la ficha.")
    meta["dua"] = {k: cadena(v) for k, v in apoyos.items()}
    meta.pop("DUA", None)
    return "---\n" + yaml.dump(meta, Dumper=Ficha, allow_unicode=True, sort_keys=False, width=100000) + "---" + cuerpo


def componer(respuesta, ficha, oficiales, fuente, *, exigir_practica=True):
    fm, cuerpo = parte_front_matter(respuesta.strip())
    datos = yaml.safe_load(fm)
    if not isinstance(datos, dict) or not cuerpo.strip():
        raise ValueError("Se esperaba una ficha YAML delimitada por --- y un cuerpo Markdown.")
    cuerpo = recolocar_identificadores(cuerpo)
    # Solo se exigen con el formato de pares: un apunte ya montado lleva sus soluciones en el cuerpo.
    # Los fallos de ambos campos se comunican juntos para corregirlos en un solo intento.
    original, practica, fallos = cuerpo, "", []
    try:
        if "autoevaluacion" in datos:
            cuerpo = montar_autoevaluacion(original, datos["autoevaluacion"])
    except ValueError as exc:
        fallos.append(str(exc))
    try:
        practica = montar_practica(original, datos.get("soluciones_actividades"),
                                   exigir_practica and "autoevaluacion" in datos)
        if practica and re.search(r"^##[ \t]+Soluciones de la práctica", original, re.M):
            raise ValueError("Entrega las soluciones de la práctica solo en soluciones_actividades.")
    except ValueError as exc:
        fallos.append(str(exc))
    if fallos:
        raise ValueError("\n".join(fallos))
    if practica:
        cuerpo = re.sub(r"^(?=##[ \t]+Para ampliar\b)", lambda _: practica + "\n\n", cuerpo,
                        count=1, flags=re.M | re.I)
    if MARCADO_NO_ADMITIDO.search(cuerpo):
        raise ValueError("El cuerpo contiene inclusiones, imágenes, código o marcado no admitido.")
    if not re.search(r"^## Ficha de la unidad", cuerpo, re.M) or not re.search(
            r"^## Para ampliar", cuerpo, re.M):
        raise ValueError("Incluye Ficha de la unidad y Para ampliar.")
    if datos.get("objetivos") is None:
        datos.pop("objetivos", None)
    if not isinstance(datos.get("objetivos", []), list):
        raise ValueError("Elimina el campo objetivos de la ficha y conserva cada objetivo en trazabilidad.")
    dua = datos.get("dua", datos.get("DUA"))
    # Algunos redactores devuelven un campo por elemento de una lista YAML.
    if isinstance(dua, list) and all(isinstance(item, dict) for item in dua):
        campos = {k: v for item in dua for k, v in item.items()}
        if len(campos) == sum(map(len, dua)):
            dua = campos
    claves_dua = ("representacion", "accion_expresion", "implicacion")
    if not isinstance(dua, dict) or any(
        not isinstance(dua.get(k), str) or not dua[k].strip() for k in claves_dua
    ):
        raise ApoyosIncompletos("En la ficha, escribe dua como un mapa con tres campos de texto "
                         "representacion, accion_expresion e implicacion. Describe los apoyos reales del tema.")
    meta = dict(ficha)
    bloque = next(k for k in ("sentido_matematico", "sentido_cientifico", "bloque_curricular") if k in ficha)
    meta[bloque] = cadena(datos.get("bloque", datos.get(bloque)))
    meta["saberes_basicos"] = cadena(datos.get("saberes_basicos"))
    meta["criterios_evaluacion"] = registros(datos, "criterios_evaluacion", ("codigo", "donde"))
    for criterio in meta["criterios_evaluacion"]:
        codigo = criterio["codigo"]
        if codigo not in oficiales:
            raise ValueError(f"Criterio inexistente para este curso: {codigo}")
        criterio["texto"] = oficiales[codigo]
    trazas = registros(datos, "trazabilidad", ("objetivo", "actividades", "criterio"))
    objetivos = [t["objetivo"] for t in trazas]
    meta["objetivos"] = [cadena(o) for o in datos["objetivos"]] if "objetivos" in datos else objetivos
    meta["trazabilidad"] = trazas
    if sorted(meta["objetivos"]) != sorted(objetivos):
        raise ValueError("Se necesita una entrada de trazabilidad por objetivo.")
    meta["dua"] = {k: cadena(dua[k]) for k in claves_dua}
    meta["fuentes"] = [dict(id="decreto65-2022" if fuente.startswith("curriculo/") else "curriculo-oficial", documento=fuente,
                            uso="Selección de contenidos y criterios de evaluación del curso.")]
    cabecera = yaml.dump(meta, Dumper=Ficha, allow_unicode=True, sort_keys=False, width=100000)
    return "---\n" + cabecera + "---\n\n" + cuerpo.strip() + "\n"


def comprobar(texto, ruta):
    with tempfile.TemporaryDirectory() as directorio:
        candidato = Path(directorio) / ruta.name
        candidato.write_text(texto, encoding="utf-8")
        informe = valida(candidato)
    for aviso in informe.avisos:
        if "preguntas de autoevaluación" in aviso:
            informe.error(aviso)
            continue
        print("Aviso:", aviso, file=sys.stderr)
    if informe.errores:
        raise ValueError("\n".join(informe.errores))


SIN_MATERIALES = (
    "No se han aportado materiales audiovisuales ni fotográficos. No pidas observar imágenes, vídeos o sonidos; "
    "trabaja con texto, tablas y casos conocidos, o declara la limitación.")


def _texto_materiales(args):
    materiales = (getattr(args, "materiales", "") or "").strip()
    if materiales:
        return (materiales + "\nUsa solo estos materiales para los detalles observables; cita su "
                "procedencia y ofrece alternativas accesibles (subtítulos, transcripción, "
                "audiodescripción) para la información visual o sonora.")
    return SIN_MATERIALES


def preparar_encargo(args, plantilla):
    if args.sesiones < 1:
        raise ValueError("Indica al menos una sesión.")
    materia, nivel = args.grupo.split("/")
    curriculo, fuente, oficiales = curriculos.ficha(args.grupo, getattr(args, "programacion", ""))
    if oficiales is None:
        oficiales = criterios(curriculo, nivel)
    ficha = yaml.safe_load(parte_front_matter(plantilla)[0])
    ficha["sesiones_estimadas"] = args.sesiones
    datos = {k: ficha[k] for k in ("title", "asignatura", "curso", "tema", "sesiones_estimadas")}
    datos["contexto"] = args.contexto
    datos["materiales"] = getattr(args, "materiales", "")
    guia = leer("APUNTES.md").split("## Uso de fuentes")[0]
    guia = guia.replace("2-4 recursos fiables (con autoría y licencia)",
                        "dos propuestas originales de ampliación sin recursos externos")
    seleccionados = getattr(args, "criterios", []) or list(oficiales)
    guia_seleccion = ("Códigos permitidos: " + ", ".join(seleccionados)
                      + "\nTrabaja y evalúa solo estos criterios; el resto queda para otras unidades de la programación.")
    encargo = (leer("prompts/redactor.md") + "\nAdapta exigencia, lenguaje y autonomía a la etapa, curso y materia de la ficha." + "\nENCARGO\n" + calidad.json_prompt(datos)
               + "\nGUÍA\n" + guia + "\nCURRÍCULO\n" + curriculo
               + "\n" + guia_seleccion
               + "\nFUENTES\n" + recomendadas.REGLA_FUENTES
               + "\nMATERIALES\n" + _texto_materiales(args)
               + "\n\n" + limites.texto_presupuesto(limites.para(args.grupo), args.sesiones)
               + "\nLa guía describe el apunte publicado. Usa los pares YAML de autoevaluacion "
                 "para entregar al programa las preguntas y soluciones, y soluciones_actividades para las de la práctica.")
    return encargo, ficha, oficiales, fuente


def redactar(args, ruta, plantilla):
    encargo, ficha, oficiales, fuente = preparar_encargo(args, plantilla)
    if args.proveedor == "prompt":
        print(encargo)
        return
    local = args.proveedor == "entrada"
    prompt = encargo
    for intento in range(1 if local else 2):
        respuesta = sys.stdin.read() if local else consultar(args, prompt)
        try:
            texto = componer(respuesta, ficha, oficiales, fuente)
            comprobar(texto, ruta)
            if not local:
                revision = consultar(args, leer("prompts/revisor.md") + "\n" + texto)
                try:
                    resultado = calidad.leer_json(revision)
                except json.JSONDecodeError as exc:
                    raise RuntimeError("El revisor no devolvió JSON válido.") from exc
                errores = resultado.get("errores") if isinstance(resultado, dict) else None
                if not isinstance(errores, list) or not all(isinstance(e, str) for e in errores):
                    raise RuntimeError("Respuesta de revisión inválida.")
                if errores:
                    raise ValueError("\n".join(errores))
            return texto
        except (ValueError, yaml.YAMLError) as exc:
            if local or intento:
                raise
            print("Se solicita una corrección al redactor.", file=sys.stderr)
            prompt = (encargo + "\nCORRECCIÓN. Devuelve el tema completo corrigiendo solo estos "
                      f"defectos:\n{exc}\nRESPUESTA PREVIA\n{respuesta}")
