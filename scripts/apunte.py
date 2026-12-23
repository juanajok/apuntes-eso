"""Crea fichas QMD y publica documentos individuales con Quarto."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unicodedata
from zipfile import ZipFile

import yaml

from validar import RAIZ, DIR_APUNTES, parte_front_matter, valida

import curriculos

GRUPOS = tuple(curriculos.grupos())
CENTROS = RAIZ / "colegios"


def preparar(grupo, numero, titulo):
    materia, nivel = grupo.split("/")
    curso = curriculos.curso_de(grupo, opcion=False)
    nombre = curriculos.grupos()[grupo]["materia"]
    if nivel in ("4esoA", "4esoB"):
        rama = "aplicadas" if nivel.endswith("A") else "académicas"
        nombre += f" orientadas a las enseñanzas {rama} (4º ESO, opción {nivel[-1]})"
    carpeta = DIR_APUNTES / grupo
    ascii_titulo = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode()
    slug = re.sub("[^a-z0-9]+", "-", ascii_titulo.lower()).strip("-")
    if not slug or not 1 <= numero <= 99:
        raise ValueError("Indica un título descriptivo y un número entre 1 y 99.")
    if any(carpeta.glob(f"{numero:02}-*.qmd")):
        raise ValueError(f"El tema {numero} ya existe en {grupo}.")
    norma = curriculos.grupos()[grupo]
    referencia = (f"curriculo/{materia}-{nivel[:4]}.md"
                  if norma["documento"] is None else norma["url"])
    fm, cuerpo = parte_front_matter((RAIZ / "_plantilla_apunte.qmd").read_text(encoding="utf-8"))
    datos = dict(title=titulo, asignatura=nombre, curso=curso, tema=numero,
                 curriculo=f"{norma['ley']}. {nombre}, {curso}. {referencia}")
    # Mantener el YAML en bloques que lee el validador didáctico.
    legado = norma["documento"] is None
    if materia != "matematicas":
        datos["sentido_matematico"] = "[Bloque del currículo]"
    for clave, valor in datos.items():
        linea = f"{clave}: {json.dumps(valor, ensure_ascii=False)}"
        fm = re.sub(f"^{clave}: .*", lambda _: linea, fm, flags=re.M)
    if not legado:
        fm = fm.replace("sentido_matematico:", "bloque_curricular:")
    elif materia != "matematicas":
        fm = fm.replace("sentido_matematico:", "sentido_cientifico:")
    ruta = carpeta / f"{numero:02}-{slug}.qmd"
    return ruta, f"---{fm}\n---" + cuerpo.replace("{{curso}}", curso)


def guardar(ruta, texto):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("x", encoding="utf-8") as salida:
        salida.write(texto)
    print(ruta.relative_to(RAIZ))


def opciones_centro(centro, tmp):
    opciones = {"docx": {}, "typst": {"papersize": "a4"}}
    if centro != "neutro":
        carpeta = CENTROS / centro
        identidad = yaml.safe_load((carpeta / "identidad.yml").read_text(encoding="utf-8"))["colegio"]
        shutil.copyfile(carpeta / identidad["reference_docx"], tmp / "reference.docx")
        shutil.copyfile(carpeta / identidad["logo"], tmp / "logo.png")
        opciones["docx"]["reference-doc"] = "reference.docx"
        opciones["typst"].update(subtitle=identidad["nombre"], logo={
            "path": "logo.png", "width": "1.2cm", "location": "top+left", "inset": "0.6cm"})
    return opciones


def generar(ruta, centro, formato):
    ruta = ruta.resolve()
    if not ruta.is_relative_to(DIR_APUNTES) or ruta.suffix != ".qmd":
        raise ValueError("Selecciona un .qmd dentro de apuntes/.")
    informe = valida(ruta)
    for aviso in informe.avisos:
        print("Aviso:", aviso)
    if not informe.ok:
        raise ValueError("\n".join(informe.errores))

    # Un directorio aislado evita que Quarto fusione los capítulos del libro.
    destino = RAIZ / "salida" / centro / ruta.relative_to(DIR_APUNTES).parent
    renderizar(ruta, centro, formato, destino)

SALTO_PAGINA = """~~~{=typst}
#pagebreak()
~~~

~~~{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
~~~

"""


def _negrita(texto):
    return texto if re.fullmatch(r"\*\*[^*]+\*\*", texto) else f"**{texto}**"


def _con_pie(previas, siguientes):
    """Un pie o un identificador necesitan que la tabla siga siendo una tabla."""
    antes = next((l for l in reversed(previas) if l.strip()), "")
    despues = next((l for l in siguientes if l.strip()), "")
    return (any(re.match(r" {0,3}(?::(?!:)|Table:)", l) for l in (antes, despues))
            or bool(re.match(r" {0,3}:{3,}.*#tbl-", antes)))


def _fichas(lineas):
    """Convierte únicamente tablas de texto cuya estructura es inequívoca."""
    if len(lineas) < 3 or any(not l.rstrip().endswith("|") or "\\|" in l for l in lineas):
        return None
    cabecera, separadores, *filas = [
        [v.strip() for v in l.rstrip()[1:-1].split("|")] for l in lineas
    ]
    n = len(cabecera)
    if n < 5 or len(separadores) != n or any(len(f) != n for f in filas):
        return None
    if not all(re.fullmatch(r":?-{3,}:?", s) for s in separadores):
        return None
    if not any(len(c) >= 60 for fila in filas for c in fila):
        return None
    for fila in [cabecera, *filas]:
        for c in fila:
            if (not c or re.search(r"___|[☐☑☒□]|\[[ xX]\]", c)
                    or re.fullmatch(r"[-+−€$\d.,%/\s:()]+", c)):
                return None
    return "\n\n".join(
        f"{_negrita(fila[0])}  \n" + " · ".join(
            f"{_negrita(titulo)} · {valor}" for titulo, valor in zip(cabecera[1:], fila[1:]))
        for fila in filas)


def _maquetar_texto(cuerpo, avisos):
    cuerpo = re.sub(r"^(\|(?:[ \t]*:?-{3,}:?[ \t]*\|)+)\n\n(?=\|[^\n]+\|[ \t]*$)",
                    r"\1\n", cuerpo, flags=re.M)
    lineas = cuerpo.splitlines(keepends=True)
    salida = []
    i = 0
    while i < len(lineas):
        if not lineas[i].startswith("|"):
            salida.append(lineas[i])
            i += 1
            continue
        inicio = i
        while i < len(lineas) and lineas[i].startswith("|"):
            i += 1
        fichas = None if _con_pie(salida, lineas[i:]) else _fichas(lineas[inicio:i])
        if fichas is None:
            salida.extend(lineas[inicio:i])
            continue
        titulo = len(salida) - 1
        while titulo >= 0 and not salida[titulo].strip():
            titulo -= 1
        if titulo >= 0 and salida[titulo].strip().casefold() == "## resumen visual":
            salida.insert(titulo, SALTO_PAGINA)
        salida.append(fichas + ("\n" if lineas[i-1].endswith("\n") else ""))
        avisos.append(f"Una tabla ancha se presenta como {i - inicio - 2} fichas para facilitar la lectura.")
    cuerpo = "".join(salida)
    return re.sub(r"(?<![\w`])___(?![\w`])", "`___`", cuerpo)


def preparar_maquetacion(cuerpo, avisos=None):
    """Preserva las cercas Markdown, incluidos los bloques sin cierre."""
    avisos = [] if avisos is None else avisos
    salida, texto = [], []
    cierre = None
    for linea in cuerpo.splitlines(keepends=True):
        if cierre:
            salida.append(linea)
            if cierre.fullmatch(linea.rstrip()):
                cierre = None
        elif marca := re.match(r"^ {0,3}(`{3,}|~{3,})", linea):
            salida.append(_maquetar_texto("".join(texto), avisos))
            texto.clear()
            salida.append(linea)
            cerca = marca[1]
            cierre = re.compile(r" {0,3}" + cerca[0] + "{%d,}" % len(cerca))
        else:
            texto.append(linea)
    salida.append(_maquetar_texto("".join(texto), avisos))
    return "".join(salida)


def word_a4(archivo):
    copia = archivo.with_suffix(".tmp")
    with ZipFile(archivo) as origen, ZipFile(copia, "w") as destino:
        for info in origen.infolist():
            datos = origen.read(info)
            if info.filename == "word/document.xml" and b"<w:pgSz" not in datos:
                datos = datos.replace(b"</w:sectPr>",
                    b'<w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:bottom="1134" '
                    b'w:left="1134" w:right="1134" w:header="567" w:footer="567" w:gutter="0"/></w:sectPr>')
            destino.writestr(info, datos)
    copia.replace(archivo)


def renderizar(ruta, centro, formato, destino):
    formatos = ("docx", "pdf") if formato == "ambos" else (formato,)
    with tempfile.TemporaryDirectory() as directorio:
        tmp = Path(directorio)
        opciones = opciones_centro(centro, tmp)
        fm, cuerpo = parte_front_matter(ruta.read_text(encoding="utf-8"))
        meta = yaml.safe_load(fm)
        meta.update(lang="es", format=opciones)
        avisos = []
        documento = "---\n" + yaml.safe_dump(meta, allow_unicode=True) + "---" + preparar_maquetacion(cuerpo, avisos)
        (tmp / ruta.name).write_text(documento, encoding="utf-8")
        figuras = ruta.parent / "figuras"
        if figuras.exists():
            shutil.copytree(figuras, tmp / "figuras")
        for ext in formatos:
            motor = "typst" if ext == "pdf" else "docx"
            subprocess.run(["quarto", "render", ruta.name, "--to", motor,
                            "--no-execute", "--quiet"], cwd=tmp, check=True)
            archivo = tmp / f"{ruta.stem}.{ext}"
            if ext == "docx" and centro == "neutro":
                word_a4(archivo)
            if not archivo.stat().st_size:
                raise ValueError(f"Documento vacío: {archivo.name}")
        destino.mkdir(parents=True, exist_ok=True)
        for ext in formatos:
            archivo = tmp / f"{ruta.stem}.{ext}"
            shutil.copyfile(archivo, destino / archivo.name)
            print(destino / archivo.name)
    for aviso in avisos:
        print("Aviso:", aviso)
    return avisos


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    acciones = parser.add_subparsers(dest="accion", required=True)
    nuevo = acciones.add_parser("crear", help="crear un borrador de tema")
    ia = acciones.add_parser("redactar", help="crear un tema con IA y validarlo")
    for comando in (nuevo, ia):
        comando.add_argument("grupo", choices=GRUPOS)
        comando.add_argument("numero", type=int)
        comando.add_argument("titulo")
    ia.add_argument("--proveedor", choices=["claude", "codex", "prompt", "entrada"], required=True)
    ia.add_argument("--modelo")
    ia.add_argument("--programacion", default="", help="criterios de la programación para optativas de centro")
    ia.add_argument("--contexto", default="", help="indicaciones pedagógicas sin datos personales")
    ia.add_argument("--sesiones", type=int, default=3)
    ia.add_argument("--exportar", action="store_true", help="generar documentos tras validar")
    publicar = acciones.add_parser("generar", help="validar y exportar un QMD")
    publicar.add_argument("ruta", type=Path)
    centros = sorted(p.parent.name for p in CENTROS.glob("*/identidad.yml")
                     if not p.parent.name.startswith("_"))
    for comando in (publicar, ia):
        comando.add_argument("--centro", choices=["neutro", *centros], default="neutro")
        comando.add_argument("--formato", choices=["docx", "pdf", "ambos"], default="ambos")
    args = parser.parse_args()
    try:
        if args.accion == "crear":
            guardar(*preparar(args.grupo, args.numero, args.titulo.strip()))
        elif args.accion == "redactar":
            from redaccion import redactar

            ruta, plantilla = preparar(args.grupo, args.numero, args.titulo.strip())
            texto = redactar(args, ruta, plantilla)
            if texto:
                guardar(ruta, texto)
                print("Revisa el contenido y las soluciones antes de usarlo en el aula.")
                if args.exportar:
                    generar(ruta, args.centro, args.formato)
        else:
            generar(args.ruta, args.centro, args.formato)
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError, yaml.YAMLError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
