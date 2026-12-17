"""Aplicación de escritorio local para preparar, comprobar y revisar materiales."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import re
import secrets
import shutil
import subprocess
from threading import BoundedSemaphore, RLock
from types import SimpleNamespace
import webbrowser

import yaml

from urllib.parse import parse_qsl

import brain
import clientes
import motores
import recomendadas
import cuentas
import curriculos
import calidad
import controles
import jueces
import solapamiento
from apunte import GRUPOS, preparar, renderizar
from redaccion import componer, consultar, criterios, leer, preparar_encargo
from validar import DIR_APUNTES, RAIZ, parte_front_matter, valida

SALIDA = RAIZ / "salida/aula"
EJEMPLO = dict(grupo="biologia-geologia/1eso", tema="06-celula", centro="neutro",
               proveedor="local", sesiones=3, titulo="", contexto="", programacion="")
CENTROS = {"neutro": "Sin membrete", "sangabriel": "Colegio San Gabriel",
           "ieslafortuna": "IES La Fortuna"}
TAREAS = {}
COLA = ThreadPoolExecutor(max_workers=1)
LOCK = RLock()
ACTIVOS = ("cola", "trabajando")


def catalogo():
    grupos = []
    for grupo in sorted(GRUPOS):
        materia, nivel = grupo.split("/")
        temas = []
        for ruta in sorted((DIR_APUNTES / grupo).glob("[0-9][0-9]-*.qmd")):
            ficha = yaml.safe_load(parte_front_matter(leer(ruta))[0])
            temas.append(dict(id=ruta.stem, titulo=ficha["title"], sesiones=ficha["sesiones_estimadas"]))
        numero, etapa, _ = curriculos.nivel_de(grupo)
        grupos.append(dict(id=grupo, materia=curriculos.grupos()[grupo]["materia"],
                           curso=curriculos.curso_de(grupo), numero=int(numero),
                           etapa=etapa, temas=temas, temario=curriculos.temario(grupo),
                           programacion=curriculos.necesita_programacion(grupo)))
    registro = recomendadas.registro()
    return dict(grupos=grupos, centros=CENTROS, jueces=jueces.UMBRALES,
                proveedores=cuentas.AUTO, motores_recomendados=recomendadas.MOTORES,
                sitios_recomendados=registro["sitios"], bancos_docentes=registro.get("bancos_docentes", {}),
                referencias_manuales=registro.get("referencias_manuales", []),
                fuentes=sum(1 for _ in solapamiento.CRUDO.rglob("*.md")))


def configurar(datos, *, edicion=False):
    if not isinstance(datos, dict):
        raise ValueError("Configuración inválida.")
    d = {k: datos.get(k, v) for k, v in EJEMPLO.items()}
    if type(d["sesiones"]) is not int or not 1 <= d["sesiones"] <= 30:
        raise ValueError("Selecciona de 1 a 30 sesiones.")
    if not all(isinstance(v, str) for k, v in d.items() if k != "sesiones"):
        raise ValueError("Revisa los campos del formulario.")
    if (d["grupo"] not in GRUPOS or d["centro"] not in CENTROS
            or d["proveedor"] not in ("local",) + cuentas.AUTO + cuentas.MANUAL):
        raise ValueError("Grupo, centro o proveedor incorrecto.")
    d["titulo"] = d["titulo"].strip()
    if len(d["contexto"]) > 800 or len(d["titulo"]) > 120 or re.search(r'[{}<>\n\r]', d["titulo"]):
        raise ValueError("Revisa el título y las indicaciones.")
    if d["tema"]:
        ruta = DIR_APUNTES / d["grupo"] / (d["tema"] + ".qmd")
        if not re.fullmatch(r"[0-9]{2}-[a-z0-9-]+", d["tema"]) or not ruta.is_file():
            raise ValueError("Tema inexistente.")
        meta = yaml.safe_load(parte_front_matter(leer(ruta))[0])
        d.update(titulo=meta["title"], sesiones=meta["sesiones_estimadas"], contexto="")
    elif d["proveedor"] == "local" or not d["titulo"]:
        raise ValueError("Escribe un título y elige una IA para crear un tema.")
    if len(d["programacion"]) > 16000:
        raise ValueError("La programación supera los 16 000 caracteres.")
    if curriculos.necesita_programacion(d["grupo"]):
        curriculos.ficha(d["grupo"], d["programacion"])
    else:
        d["programacion"] = ""
    proveedor = d["proveedor"]
    d["revisor"] = datos.get("revisor", proveedor if proveedor in cuentas.AUTO else "local")
    d["sin_coste"] = datos.get("sin_coste", True)
    if d["revisor"] not in ("local",) + cuentas.AUTO or type(d["sin_coste"]) is not bool:
        raise ValueError("Revisa el tipo de revisión y el permiso de gasto.")
    if d["tema"] and proveedor in cuentas.MANUAL:
        raise ValueError("El modo asistido solo redacta temas nuevos.")
    d["solo_recomendadas"] = datos.get("solo_recomendadas", False)
    r = d["revisor"]
    d["visual"] = datos.get("visual", "local" if r in motores.TEXTO else r)
    if (d["visual"] not in ("local",) + cuentas.AUTO or d["visual"] in motores.TEXTO
            or (r == "local" and d["visual"] != "local")):
        raise ValueError("Elige una cuenta que pueda revisar las páginas.")
    if type(d["solo_recomendadas"]) is not bool:
        raise ValueError("Revisa la opción de fuentes.")
    d["sitios_recomendados"] = recomendadas.seleccionar(datos.get("sitios_recomendados", [])) if d["solo_recomendadas"] else []
    if d["solo_recomendadas"] and any(p not in recomendadas.MOTORES for p in (r, d["visual"], "local" if edicion else proveedor)):
        raise ValueError("Elige motores compatibles con las fuentes recomendadas para todo el trabajo.")
    if d["sin_coste"] and ((not edicion and proveedor in cuentas.PAGO)
                           or r in cuentas.PAGO or d["visual"] in cuentas.PAGO):
        raise ValueError("Las API de pago están bloqueadas para este trabajo.")
    panel = datos.get("panel", {})
    segundo, arbitro = datos.get("segundo",""), datos.get("arbitro","")
    if not isinstance(panel,dict) or not set(panel) <= set(jueces.UMBRALES)-{"Presentación"}:
        raise ValueError("Revisa el reparto de las revisiones.")
    adicionales = [*panel.values(), segundo, arbitro]
    if (any(p not in ("",)+cuentas.AUTO for p in adicionales) or "" in panel.values()
            or (r=="local" and any(adicionales))
            or (arbitro and (not segundo or arbitro in [segundo,r,*panel.values()]))
            or (segundo and segundo in [r,*panel.values()])):
        raise ValueError("Usa cuentas distintas para la segunda lectura y el desempate.")
    if d["sin_coste"] and any(p in cuentas.PAGO for p in adicionales):
        raise ValueError("Las API de pago están bloqueadas para este trabajo.")
    if d["solo_recomendadas"] and any(p and p not in recomendadas.MOTORES for p in adicionales):
        raise ValueError("Elige revisores compatibles con las fuentes recomendadas.")
    simultaneas = datos.get("simultaneas", brain.JUECES_SIMULTANEOS)
    por_proveedor = datos.get("simultaneas_por_proveedor", {})
    contraste = datos.get("contrastar_originalidad", False)
    if (type(simultaneas) is not int or not 1 <= simultaneas <= brain.JUECES_SIMULTANEOS
            or not isinstance(por_proveedor, dict)
            or any(p not in cuentas.AUTO or type(n) is not int or not 1 <= n <= brain.JUECES_SIMULTANEOS
                   for p, n in por_proveedor.items()) or type(contraste) is not bool):
        raise ValueError("Revisa las opciones de rendimiento.")
    d.update(simultaneas=simultaneas, simultaneas_por_proveedor=por_proveedor,
             contrastar_originalidad=contraste)
    d.update(panel=panel,segundo=segundo,arbitro=arbitro)
    return d


def revision_guardada(padre, solicitud):
    """Recupera el QMD exacto. No se aceptan cambios de contenido ni de alcance."""
    if padre["estado"] in ACTIVOS or "tema.qmd" not in padre["archivos"]:
        raise ValueError("Aún no hay un texto guardado para revisar.")
    ruta = directorio(padre)/"tema.qmd"
    contenido = ruta.read_bytes()
    if padre.get("huella", {}).get("tema.qmd") not in (None, hashlib.sha256(contenido).hexdigest()):
        raise ValueError("El texto ha cambiado en el disco. Guarda una versión nueva antes de revisarlo.")
    motor = solicitud.get("revisor")
    if motor not in cuentas.AUTO or motor in motores.TEXTO:
        raise ValueError("Elige una cuenta que pueda leer el texto y las páginas.")
    datos = dict(padre["datos"], revisor=motor, visual=motor, panel={}, segundo="", arbitro="",
                 sin_coste=solicitud.get("sin_coste", True))
    return configurar(datos, edicion=True), contenido.decode("utf-8")


def validar_edicion(cuerpo, original):
    if not isinstance(cuerpo, str) or not cuerpo.strip() or len(cuerpo) > 160000:
        raise ValueError("El contenido está vacío o es demasiado largo.")
    # Solo se conservan recursos y marcas especiales ya presentes en el tema local.
    patron = r"\{\{<|^\s*(?:---|~~~|```)|!\[|<[/!a-zA-Z]|\{=|\\(?:input|include)|\]\("
    anteriores = set(original.splitlines())
    if any(re.search(patron, linea) and linea not in anteriores for linea in cuerpo.splitlines()):
        raise ValueError("Usa texto y fórmulas. Mantén intactas las líneas de imágenes, enlaces y código.")


def directorio(t):
    return SALIDA / t["id"]


def guardar(t):
    carpeta = directorio(t)
    carpeta.mkdir(parents=True, exist_ok=True)
    temporal = carpeta / "estado.tmp"
    temporal.write_text(json.dumps(t, ensure_ascii=False, indent=2), encoding="utf-8")
    temporal.replace(carpeta / "informe.json")


def actualizar(t, **cambios):
    with LOCK:
        t.update(cambios)
        guardar(t)


def iniciar(datos):
    t = dict(id=secrets.token_hex(16), datos=datos, fecha=datetime.now().isoformat(timespec="seconds"),
             version=calidad.version(), consumo=[], estado="cola", paso="En espera", jueces=[], avisos=[], vuelta=0, historial=[], archivos=[])
    guardar(t)
    return t


def huella(t):
    return {f: hashlib.sha256((directorio(t) / f).read_bytes()).hexdigest()
            for f in ("tema.qmd", "tema.docx", "tema.pdf")}


def auditar(t,datos):
    with LOCK:
        ficha = calidad.auditar(t,datos)
        if huella(t) != t["huella"]:
            raise ValueError("Los documentos han cambiado. Revisa otra versión.")
        cambios = dict(auditoria=ficha)
        if ficha["resultado"]=="grave":
            cambios.update(estado="corregir",paso="Corrección docente necesaria")
        actualizar(t,**cambios)


def aprobar(t):
    if (t["estado"] != "revision" or {j["nombre"] for j in t["jueces"]} != set(jueces.UMBRALES)
            or not all(j["ok"] for j in t["jueces"]) or not t.get("muestras")
            or huella(t) != t["huella"]):
        raise ValueError("Esta versión aún no reúne los requisitos para aprobarse.")
    actualizar(t, estado="aprobado", paso="Aprobado por el docente",
               aprobado=datetime.now().isoformat(timespec="seconds"))


def revisar(t, args, texto, curriculo, ruta, referencias=None):
    actualizar(t, paso="Comprobando estructura y coincidencias literales")
    informe = calidad.etapa(t, "Validación del QMD", valida, ruta)
    for aviso in informe.avisos:
        if "preguntas de autoevaluación" in aviso:
            informe.error(aviso)
    if informe.errores:
        actualizar(t,avisos=informe.avisos,comprobado=False)
        return informe.errores
    total = len(solapamiento.corpus())
    fragmentos = []
    if referencias is not None:
        fragmentos = [f'{f["titulo"]} — {f["fragmento"]}' for f in referencias]
    elif args.proveedor != "local":
        _, fragmentos = jueces.muestras(texto)
    control = calidad.etapa(t, "Controles locales", controles.analizar, texto,
                            [f.partition(" — ")[2] for f in fragmentos])
    avisos = informe.avisos+control["avisos"]
    if any(v>=.8 for v in control["similitud"]):
        avisos.append("Hay vocabulario muy parecido en una muestra. Revisa si corresponde citarla.")
    actualizar(t, avisos=avisos, fuentes=total, controles=control, comprobado=not control["errores"],
               muestras=[f.split(" — ")[0] for f in fragmentos])
    if control["errores"] or args.proveedor=="local":
        return control["errores"]
    encargos = []
    for nombre in jueces.UMBRALES:
        if nombre == "Presentación":
            continue
        contexto = ""
        if nombre == "Currículo":
            contexto = curriculo
        if nombre in ("Pedagogía","Accesibilidad"):
            contexto = args.contexto
        if nombre in ("Currículo","Pedagogía","Accesibilidad"):
            contexto += f"\nTema solicitado: {args.titulo}. Grupo: {args.grupo}. Sesiones: {args.sesiones}."
        if referencias is not None:
            contexto = recomendadas.SIN_BUSQUEDA + "\n" + contexto
            if nombre == "Rigor":
                contexto += "\n" + curriculo + "\n" + json.dumps([f for f in referencias if not f.get("solo_contraste")], ensure_ascii=False)
        if nombre == "Originalidad":
            if not fragmentos:
                actualizar(t, avisos=t["avisos"]+["Sin muestras afines para revisar la originalidad."])
                continue
            contexto += "\n" + "\n".join(fragmentos)
        encargos.append((nombre, contexto))
    actualizar(t, paso="Revisando el contenido en paralelo")
    dictamenes = calidad.etapa(t, "Jueces de contenido", brain.revisar_contenido, args, texto, encargos)
    actualizar(t, jueces=dictamenes)
    return [json.dumps({k: v for k, v in juicio.items() if k != "lecturas"}, ensure_ascii=False)
            for juicio in dictamenes if not juicio["ok"]]


def preparar_nuevo(args):
    numero = next(i for i in range(1, 100) if not any((DIR_APUNTES/args.grupo).glob(f"{i:02}-*.qmd")))
    _, plantilla = preparar(args.grupo, numero, args.titulo)
    return preparar_encargo(args, plantilla)


def encargo_manual(datos):
    if datos["proveedor"] not in cuentas.MANUAL:
        raise ValueError("Elige redacción asistida.")
    prompt = preparar_nuevo(SimpleNamespace(**datos))[0]
    return prompt.replace(", sin envolverlo en un bloque de código", "") + (
        "\nEntrega la respuesta completa en un único bloque de código markdown. "
        "Empieza el contenido con --- y conserva la ficha YAML y todo el cuerpo.")


def importar(datos, respuesta):
    if not isinstance(respuesta, str) or not 0 < len(respuesta) <= 160000:
        raise ValueError("Pega la respuesta completa del asistente.")
    respuesta = re.sub(r"^```\w*\s*\n(.*?)\n```$", r"\1", respuesta.strip(), flags=re.S)
    _, ficha, oficiales, fuente = preparar_nuevo(SimpleNamespace(**datos))
    try:
        componer(respuesta, ficha, oficiales, fuente)
    except yaml.YAMLError:
        raise ValueError("La ficha inicial tiene un formato incorrecto. Pide a la IA que corrija el YAML.") from None
    return respuesta


def procesar(t, edicion=None, manual=None, continuar=None):
    args = SimpleNamespace(**t["datos"], modelo=None, consumo=t["consumo"])
    revision = SimpleNamespace(**vars(args))
    revision.proveedor = args.revisor
    revision.dictamenes_previos = {}
    revision.lotes_visuales = {}
    limites = getattr(args, "simultaneas_por_proveedor", {})
    revision.limites_proveedor = {p: BoundedSemaphore(limites.get(p, getattr(args, "simultaneas", 3)))
                                  for p in cuentas.AUTO}
    carpeta = directorio(t)
    ruta = carpeta / "tema.qmd"
    actualizar(t, estado="trabajando", paso="Preparando la unidad")
    _, nivel = args.grupo.split("/")
    curriculo, referencia_curricular, permitidos = curriculos.ficha(args.grupo, getattr(args, "programacion", ""))
    if permitidos is None:
        permitidos = criterios(curriculo, nivel)
    nuevo = not args.tema and edicion is None
    if args.tema:
        origen = DIR_APUNTES / args.grupo / (args.tema + ".qmd")
        texto = leer(origen)
        if (origen.parent / "figuras").is_dir():
            shutil.copytree(origen.parent / "figuras", carpeta / "figuras")
    if edicion is not None:
        texto = edicion
    if nuevo:
        encargo, ficha, oficiales, fuente = preparar_nuevo(args)
    automatico = nuevo and manual is None
    if automatico:
        brain.guardar(carpeta, "encargo.json", dict(titulo=args.titulo, grupo=args.grupo,
                      sesiones=args.sesiones, contexto=args.contexto, centro=args.centro))
    actualizar(t, paso="Preparando el dossier de fuentes")
    dossier = calidad.etapa(t, "Fuentes", brain.recopilar, args, curriculo, referencia_curricular, permitidos)
    plan, tareas, respuesta = None, [], None
    borrador_apto = continuar is not None
    if continuar is not None:
        respuesta = continuar["texto"]
        tareas = brain.correcciones(continuar["errores"], continuar["jueces"])
        plan = continuar.get("plan")
    # El corpus se comparte dentro de la tarea, nunca entre trabajos.
    solapamiento._CACHE.clear()
    for vuelta in range(1 + brain.MAX_CORRECCIONES if automatico else 1):
        args.vuelta = revision.vuelta = vuelta
        actualizar(t, controles={}, vuelta=vuelta, jueces=[], archivos=[], avisos=[], muestras=[], comprobado=False)
        revisa_fuentes = [p for p in tareas if p["responsable"] == "Collector"]
        if revisa_fuentes:
            actualizar(t, paso="Contrastando las fuentes de los hallazgos de rigor")
            dossier = calidad.etapa(t, "Fuentes", brain.ampliar_dossier, args, dossier, revisa_fuentes)
        referencias = dossier["referencias"]
        if referencias is not None:
            actualizar(t, paginas_consultadas=[{k: v for k, v in f.items() if k != "fragmento"} for f in referencias])
        if automatico:
            if vuelta == 0 or revisa_fuentes:
                brain.guardar(carpeta, f"dossier-{vuelta}.json", dossier)
            cambios_plan = [p for p in tareas if p["responsable"] in ("Architect", "Collector")]
            if (plan is None and continuar is None) or cambios_plan:
                actualizar(t, paso="Diseñando la secuencia didáctica")
                plan = calidad.etapa(t, "Diseño didáctico", brain.disenar, consultar, args, dossier, plan, cambios_plan)
                brain.guardar(carpeta, f"plan-{vuelta}.json", plan)
            base = encargo
            if referencias is not None:
                base += "\n" + recomendadas.SIN_BUSQUEDA + "\nPÁGINAS RECOMENDADAS\n"
                base += json.dumps(brain.fuentes_redaccion(dossier), ensure_ascii=False)
            actualizar(t, paso="Corrigiendo el borrador" if vuelta or continuar else "Redactando el tema")
            borrador = respuesta
            if borrador_apto and tareas and not cambios_plan:
                prompt = brain.prompt_redaccion(base, plan, tareas, borrador, fragmentos=True)
                cambios = calidad.etapa(t, "Redacción", calidad.llamar, consultar, args, "Corrección por fragmentos", prompt)
                try:
                    respuesta = brain.aplicar_fragmentos(borrador, cambios)
                except ValueError:
                    actualizar(t, paso="Solicitando una corrección completa")
                    prompt = brain.prompt_redaccion(base, plan, tareas, borrador)
                    respuesta = calidad.etapa(t, "Redacción", calidad.llamar, consultar, args, "Redacción", prompt)
            else:
                prompt = brain.prompt_redaccion(base, plan, tareas, borrador)
                respuesta = calidad.etapa(t, "Redacción", calidad.llamar, consultar, args, "Redacción", prompt)
            borrador_apto = False
        elif nuevo:
            respuesta = manual
        errores = []
        try:
            if nuevo:
                texto = componer(respuesta, ficha, oficiales, fuente)
                borrador_apto = True
            fm, cuerpo = parte_front_matter(texto)
            meta = yaml.safe_load(fm)
            if not isinstance(meta, dict) or not controles.criterios_validos(meta.get("criterios_evaluacion"),permitidos):
                raise ValueError("Hay criterios que no pertenecen a este curso.")
            ruta.write_text(texto, encoding="utf-8")
            actualizar(t, archivos=["tema.qmd"])
            fallo = controles.numeracion_autoevaluacion(cuerpo) if automatico else None
            errores = controles.referencias_didacticas(meta, cuerpo, plan)
            if fallo:
                errores.append(fallo)
            if not errores:
                errores = revisar(t, revision, texto, curriculo, ruta, referencias)
            if dossier["avisos"]:
                actualizar(t, avisos=t["avisos"] + dossier["avisos"])
            if not errores:
                actualizar(t, paso="Componiendo Word y PDF")
                calidad.etapa(t, "Maquetación", renderizar, ruta, args.centro, "ambos", carpeta)
                cantidad = calidad.etapa(t, "Integridad de archivos", jueces.comprueba_archivos, ruta)
                with ruta.with_suffix(".pdf").open("rb") as pdf:
                    es_pdf = pdf.read(5) == b"%PDF-"
                if es_pdf:
                    margenes = controles.geometria(ruta.with_suffix(".pdf"))
                    actualizar(t,avisos=t["avisos"]+margenes,controles=dict(t["controles"],paginas=cantidad,margenes=margenes))
                actualizar(t, paginas=cantidad, archivos=["tema.qmd", "tema.docx", "tema.pdf"])
                if args.visual != "local":
                    actualizar(t, paso="Inspeccionando las páginas de Word y PDF")
                    paginas = SimpleNamespace(**vars(revision))
                    paginas.proveedor = args.visual
                    visual = calidad.etapa(t, "Presentación", jueces.visual, paginas, ruta)
                    actualizar(t, jueces=t["jueces"]+[visual])
                    if not visual["ok"]:
                        errores.append(json.dumps({k:v for k,v in visual.items() if k!="lecturas"}, ensure_ascii=False))
        except (ValueError, yaml.YAMLError) as exc:
            errores = [str(exc)]
        if not errores:
            completo = len(t["jueces"]) == len(jueces.UMBRALES) and bool(t.get("muestras"))
            actualizar(t, estado="revision" if completo else "borrador", huella=huella(t),
                       paso="Pendiente de tu aprobación" if completo else "Borrador disponible")
            return
        nuevas = brain.correcciones(errores, t["jueces"])
        # Un hallazgo concreto repetido exige cambiar el diagnóstico. Los errores
        # de estructura sin dictamen conservan el presupuesto de reintentos.
        repetidos = [p for p in nuevas if "juez" in p and p in tareas]
        persistente = bool(repetidos and vuelta >= 2)
        registro = dict(vuelta=vuelta, errores=errores, jueces=t["jueces"],
                        controles=t["controles"], correcciones=nuevas)
        actualizar(t, historial=t["historial"] + [registro])
        if not automatico or vuelta == brain.MAX_CORRECCIONES or persistente:
            paso = "Hallazgos persistentes. Revisión docente necesaria" if persistente else "Necesita correcciones"
            actualizar(t, estado="bloqueado", paso=paso, errores=errores)
            return
        tareas = nuevas


def ejecutar(t, edicion=None, manual=None, continuar=None):
    try:
        calidad.etapa(t, "Total", procesar, t, edicion, manual, continuar)
    except Exception as exc:
        mensaje = str(exc)
        if isinstance(exc, subprocess.CalledProcessError):
            mensaje = f"No se pudo completar la operación con {exc.cmd[0]}. Comprueba su instalación."
        actualizar(t, estado="error", paso="Proceso interrumpido", errores=[mensaje[:800]])
    finally:
        actualizar(t,gasto=calidad.gasto(t))


def preparar_borrador(t):
    try:
        actualizar(t, estado="trabajando", paso="Preparando documentos del borrador")
        ruta = directorio(t)/"tema.qmd"
        renderizar(ruta, t["datos"]["centro"], "ambos", directorio(t))
        jueces.comprueba_archivos(ruta)
        actualizar(t, archivos=["tema.qmd", "tema.docx", "tema.pdf"],
                   estado="bloqueado", paso="Borrador disponible con revisiones pendientes")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        actualizar(t, estado="bloqueado", paso="No se pudo preparar el borrador", avisos=t.get("avisos", [])+[str(exc)[:300]])


class Servicio(BaseHTTPRequestHandler):
    def log_request(self, *args, **kwargs):
        # El callback contiene un código OAuth de un solo uso.
        pass

    def responder(self, datos, codigo=200, tipo="application/json", nombre=None):
        contenido = datos if isinstance(datos, bytes) else json.dumps(datos, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(contenido)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
        if nombre:
            self.send_header("Content-Disposition", f'attachment; filename="{nombre}"')
        self.end_headers()
        self.wfile.write(contenido)

    def permitido(self):
        host = f"127.0.0.1:{self.server.server_port}"
        return self.headers.get("Host") == host and self.headers.get("Origin", "http://"+host) == "http://"+host

    def do_GET(self):
        if not self.permitido():
            return self.send_error(403)
        if self.path.startswith("/auth/callback?"):
            try:
                primera = cuentas.completar(dict(parse_qsl(self.path.split("?", 1)[1])))
                destino = "bienvenida" if primera else "conectada"
            except Exception:
                destino = "fallo"
            self.send_response(303)
            self.send_header("Location", "/#"+destino)
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return
        if self.path == "/cuentas":
            return self.responder(cuentas.estado())
        if self.path == "/motores":
            return self.responder(dict(
                servicios={k:dict(nombre=v[0], enlace=v[2]) for k,v in motores.SERVICIOS.items()},
                programas={k:dict(nombre=v[0], instalado=bool(shutil.which(k))) for k,v in clientes.PROGRAMAS.items()},
                guardados=list(motores.leer()), texto=motores.TEXTO))
        if self.path in ("/", "/aula.css", "/aula.js", "/asistente.js", "/ciencia.svg"):
            archivo = RAIZ / "interfaz" / ("index.html" if self.path == "/" else self.path[1:])
            return self.responder(archivo.read_bytes(), tipo=mimetypes.guess_type(archivo)[0])
        if self.path == "/catalogo":
            return self.responder(self.server.catalogo)
        if self.path == "/calidad":
            with LOCK:
                estadisticas = calidad.panel(list(TAREAS.values()))
            estadisticas["ensayo"] = calidad.ultimo_ensayo(SALIDA.parent/"calibracion.json")
            return self.responder(estadisticas)
        if self.path == "/tareas":
            with LOCK:
                resumen = [{k: v for k, v in t.items() if k != "historial"} for t in TAREAS.values()]
            return self.responder(sorted(resumen, key=lambda t: t["fecha"], reverse=True))
        m = re.fullmatch(r"/tareas/([0-9a-f]{32})/(informe.json|tema\.(?:qmd|docx|pdf)|editar)", self.path)
        if not m or m[1] not in TAREAS:
            return self.send_error(404)
        t, nombre = TAREAS[m[1]], m[2]
        if nombre == "editar" and "tema.qmd" in t["archivos"] and t["estado"] not in ACTIVOS:
            return self.responder(parte_front_matter(leer(directorio(t)/"tema.qmd"))[1])
        if nombre != "informe.json" and (nombre not in t["archivos"] or t["estado"] in ACTIVOS):
            return self.send_error(404)
        prefijo = "aprobado" if t["estado"] == "aprobado" else "borrador"
        archivo = directorio(t)/nombre
        titulo = re.sub("[^a-z0-9]+", "-", t["datos"]["titulo"].lower()).strip("-")
        return self.responder(archivo.read_bytes(), tipo=mimetypes.guess_type(nombre)[0] or
                              "application/octet-stream", nombre=f"{prefijo}-{titulo}-{nombre}")

    def do_POST(self):
        if not self.permitido() or self.headers.get("X-Aula") != "1":
            return self.send_error(403)
        try:
            longitud = int(self.headers.get("Content-Length", "0"))
            if not 0 < longitud <= 500000:
                raise ValueError("Tamaño de solicitud inválido.")
            d = json.loads(self.rfile.read(longitud))
            if not isinstance(d, dict):
                raise ValueError("Datos inválidos.")
            if self.path in ("/instalar","/entrar","/modelos","/guardar-api","/borrar-api"):
                p = d.get("proveedor")
                if self.path == "/modelos":
                    return self.responder(motores.modelos(p, d.get("clave")))
                if d.get("confirmar") is not True:
                    raise ValueError("Confirma la operación para continuar.")
                if self.path in ("/instalar","/entrar"):
                    clientes.ejecutar(p, instalar=self.path == "/instalar")
                elif self.path == "/guardar-api":
                    motores.configurar(p, d.get("clave"), d.get("modelo"))
                else:
                    motores.borrar(p)
                return self.responder(cuentas.estado())
            if self.path == "/encargo":
                return self.responder(encargo_manual(configurar(d)))
            if self.path == "/conectar":
                try:
                    return self.responder(cuentas.iniciar(self.server.server_port))
                except ImportError:
                    raise ValueError("Instala las dependencias de Aula Clara para conectar ChatGPT.") from None
            if self.path == "/desconectar":
                try:
                    cuentas.desconectar()
                except ValueError:
                    raise ValueError("Sesión local eliminada. Revisa la revocación en ChatGPT.") from None
                return self.responder(cuentas.estado())
            with LOCK:
                if self.path in ("/aprobar","/auditar"):
                    t = TAREAS[d["id"]]
                    if self.path == "/auditar":
                        auditar(t,d)
                    else:
                        aprobar(t)
                elif self.path == "/borrador":
                    if any(j["estado"] in ACTIVOS for j in TAREAS.values()):
                        raise ValueError("Ya hay un trabajo en curso.")
                    t = TAREAS[d["id"]]
                    if t["estado"] != "bloqueado" or "tema.qmd" not in t["archivos"]:
                        raise ValueError("No hay un borrador disponible para preparar.")
                    actualizar(t, estado="cola", paso="En espera")
                    COLA.submit(preparar_borrador, t)
                elif self.path in ("/crear", "/revisar", "/continuar"):

                    if any(j["estado"] in ACTIVOS for j in TAREAS.values()):
                        raise ValueError("Ya hay un trabajo en curso.")
                    edicion = None
                    continuar = None
                    if self.path == "/continuar":
                        padre = TAREAS[d["id"]]
                        if padre["estado"] != "bloqueado" or "tema.qmd" not in padre["archivos"]:
                            raise ValueError("No hay un borrador bloqueado para corregir.")
                        datos = configurar(dict(padre["datos"], sin_coste=d.get("sin_coste", True)))
                        if datos["tema"] or datos["proveedor"] not in cuentas.AUTO:
                            raise ValueError("Este apunte necesita edición manual para continuar.")
                        continuar = dict(texto=leer(directorio(padre)/"tema.qmd"),
                                         errores=padre.get("errores", []), jueces=padre["jueces"])
                        planes = sorted(directorio(padre).glob("plan-*.json"))
                        if planes:
                            continuar["plan"] = json.loads(planes[-1].read_text(encoding="utf-8"))
                    elif self.path == "/revisar":
                        padre = TAREAS[d["id"]]
                        d, edicion = revision_guardada(padre, d)
                    elif "id" in d:
                        padre = TAREAS[d["id"]]
                        original = leer(directorio(padre)/"tema.qmd")
                        fm, cuerpo = parte_front_matter(original)
                        validar_edicion(d["cuerpo"], cuerpo)
                        edicion = "---"+fm+"\n---\n\n"+d["cuerpo"].strip()+"\n"
                        anterior = padre["datos"]
                        d = dict(anterior, proveedor="local" if anterior["tema"] else anterior["proveedor"],
                                 revisor=anterior.get("revisor", "local"), sin_coste=d.get("sin_coste", True))
                    if self.path != "/continuar":
                        datos = d if self.path == "/revisar" else configurar(d, edicion=edicion is not None)
                    manual = None
                    if edicion is None and datos["proveedor"] in cuentas.MANUAL:
                        manual = importar(datos, d.get("respuesta"))
                    t = iniciar(datos)
                    if edicion is not None or continuar is not None:
                        t["anterior"] = padre["id"]
                    TAREAS[t["id"]] = t
                    COLA.submit(ejecutar, t, edicion, manual, continuar)
                else:
                    return self.send_error(404)
            self.responder({"id": t["id"]})
        except (ValueError, KeyError, TypeError, OSError) as exc:
            self.responder({"error": str(exc)}, 400)


def servidor(puerto):
    http = ThreadingHTTPServer(("127.0.0.1", puerto), Servicio)
    http.catalogo = catalogo()
    for archivo in SALIDA.glob("*/informe.json"):
        t = json.loads(leer(archivo))
        if t["estado"] in ACTIVOS:
            actualizar(t, estado="error", paso="Sesión interrumpida")
        TAREAS[t["id"]] = t
    return http


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--puerto", type=int, default=8741)
    parser.add_argument("--sin-abrir", action="store_true")
    args = parser.parse_args()
    with servidor(args.puerto) as http:
        url = f"http://127.0.0.1:{http.server_port}"
        print(f"Aula Clara · {url} · Ctrl+C para terminar", flush=True)
        if not args.sin_abrir:
            webbrowser.open(url)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
