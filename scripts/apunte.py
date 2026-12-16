"""Crea fichas QMD y publica documentos individuales con Quarto."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unicodedata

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

def renderizar(ruta, centro, formato, destino):
    formatos = ("docx", "pdf") if formato == "ambos" else (formato,)
    with tempfile.TemporaryDirectory() as directorio:
        tmp = Path(directorio)
        opciones = opciones_centro(centro, tmp)
        fm, cuerpo = parte_front_matter(ruta.read_text(encoding="utf-8"))
        meta = yaml.safe_load(fm)
        meta.update(lang="es", format=opciones)
        documento = "---\n" + yaml.safe_dump(meta, allow_unicode=True) + "---" + cuerpo
        (tmp / ruta.name).write_text(documento, encoding="utf-8")
        figuras = ruta.parent / "figuras"
        if figuras.exists():
            shutil.copytree(figuras, tmp / "figuras")
        for ext in formatos:
            motor = "typst" if ext == "pdf" else "docx"
            subprocess.run(["quarto", "render", ruta.name, "--to", motor,
                            "--no-execute", "--quiet"], cwd=tmp, check=True)
            archivo = tmp / f"{ruta.stem}.{ext}"
            if not archivo.stat().st_size:
                raise ValueError(f"Documento vacío: {archivo.name}")
        destino.mkdir(parents=True, exist_ok=True)
        for ext in formatos:
            archivo = tmp / f"{ruta.stem}.{ext}"
            shutil.copyfile(archivo, destino / archivo.name)
            print(destino / archivo.name)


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
