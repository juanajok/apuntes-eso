"""Redacción y revisión sin conceder al modelo escritura en el catálogo."""
import base64
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import yaml

import curriculos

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


def componer(respuesta, ficha, oficiales, fuente):
    fm, cuerpo = parte_front_matter(respuesta.strip())
    datos = yaml.safe_load(fm)
    if not isinstance(datos, dict) or not cuerpo.strip():
        raise ValueError("Se esperaba una ficha YAML delimitada por --- y un cuerpo Markdown.")
    if re.search(r"\{\{<|^\s*(?:```|~~~|---\s*$)|!\[|<[/!a-zA-Z]|\{=(?:typst|latex|openxml)", cuerpo, re.M):
        raise ValueError("El cuerpo contiene inclusiones, imágenes, código o marcado no admitido.")
    if not re.search(r"^## Ficha de la unidad", cuerpo, re.M) or not re.search(
            r"^## Para ampliar", cuerpo, re.M):
        raise ValueError("Incluye Ficha de la unidad y Para ampliar.")
    if not isinstance(datos.get("objetivos"), list) or not isinstance(datos.get("dua"), dict):
        raise ValueError("Revisa objetivos y DUA.")
    meta = dict(ficha)
    bloque = next(k for k in ("sentido_matematico", "sentido_cientifico", "bloque_curricular") if k in ficha)
    meta[bloque] = cadena(datos.get("bloque"))
    meta["saberes_basicos"] = cadena(datos.get("saberes_basicos"))
    meta["criterios_evaluacion"] = registros(datos, "criterios_evaluacion", ("codigo", "donde"))
    for criterio in meta["criterios_evaluacion"]:
        codigo = criterio["codigo"]
        if codigo not in oficiales:
            raise ValueError(f"Criterio inexistente para este curso: {codigo}")
        criterio["texto"] = oficiales[codigo]
    meta["objetivos"] = [cadena(o) for o in datos["objetivos"]]
    meta["trazabilidad"] = registros(datos, "trazabilidad", ("objetivo", "actividades", "criterio"))
    if sorted(meta["objetivos"]) != sorted(t["objetivo"] for t in meta["trazabilidad"]):
        raise ValueError("Se necesita una entrada de trazabilidad por objetivo.")
    meta["dua"] = {k: cadena(datos["dua"].get(k))
                   for k in ("representacion", "accion_expresion", "implicacion")}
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
    guia = leer("APUNTES.md").split("## Uso de fuentes")[0]
    guia = guia.replace("2-4 recursos fiables (con autoría y licencia)",
                        "dos propuestas originales de ampliación sin recursos externos")
    encargo = (leer("prompts/redactor.md") + "\nAdapta exigencia, lenguaje y autonomía a la etapa, curso y materia de la ficha." + "\nENCARGO\n" + json.dumps(datos, ensure_ascii=False)
               + "\nGUÍA\n" + guia + "\nCURRÍCULO\n" + curriculo
               + "\nCódigos permitidos: " + ", ".join(oficiales))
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
                    resultado = json.loads(revision)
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
