"""Reglas de edición, versiones y calidad para la experiencia docente."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import aula
import calidad
import jueces


def dictamenes_ok():
    return [dict(nombre=n, puntos=100, minimo=m, ok=True, evidencia="Evidencia",
                 problemas=[]) for n, m in jueces.UMBRALES.items()]


def preparar_version(t, texto="---\ntitle: Prueba\n---\n\n## Ficha de la unidad\n\nTexto.\n",
                     estado="revision", anterior=None, fecha="2026-12-18T10:00:00"):
    carpeta = aula.directorio(t)
    carpeta.mkdir(parents=True, exist_ok=True)
    for extension in ("qmd", "docx", "pdf"):
        (carpeta / ("tema." + extension)).write_text(texto, encoding="utf-8")
    t.update(estado=estado, archivos=["tema.qmd", "tema.docx", "tema.pdf"],
             jueces=dictamenes_ok(), muestras=["Ejemplo"], comprobado=True,
             fecha=fecha, vuelta=0)
    if anterior:
        t["anterior"] = anterior
    t["huella"] = aula.huella(t)
    aula.guardar(t)
    aula.TAREAS[t["id"]] = t
    return t


class Versiones(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(aula.TAREAS.clear)
        aula.TAREAS.clear()
        self.salida = patch.object(aula, "SALIDA", Path(self.tmp.name))
        self.salida.start()
        self.addCleanup(self.salida.stop)

    def nueva(self, fecha):
        t = aula.iniciar(aula.configurar(aula.EJEMPLO))
        t["fecha"] = fecha
        return t

    def test_solo_se_aprueba_la_ultima_version(self):
        v1 = preparar_version(self.nueva("2026-12-18T10:00:00"))
        v2 = preparar_version(self.nueva("2026-12-18T10:05:00"), anterior=v1["id"])
        with self.assertRaisesRegex(ValueError, "versión más reciente"):
            aula.aprobar(v1)
        self.assertEqual(v1["estado"], "revision")
        aula.aprobar(v2)
        self.assertEqual(v2["estado"], "aprobado")
        self.assertEqual(aula.version_de(v1), dict(
            numero=1, total=2, ultima=False, ultima_id=v2["id"], representa_calidad=False))
        self.assertEqual(aula.version_de(v2), dict(
            numero=2, total=2, ultima=True, ultima_id=v2["id"], representa_calidad=True))

    def test_aprobar_una_version_suelta_sigue_funcionando(self):
        v1 = preparar_version(self.nueva("2026-12-18T10:00:00"))
        self.assertEqual(aula.version_de(v1), dict(
            numero=1, total=1, ultima=True, ultima_id=v1["id"], representa_calidad=True))
        aula.aprobar(v1)
        self.assertEqual(v1["estado"], "aprobado")


class Archivo(unittest.TestCase):
    setUp = Versiones.setUp
    nueva = Versiones.nueva

    def test_archiva_todas_las_versiones_sin_borrar_y_recupera(self):
        v1 = preparar_version(self.nueva("2026-12-18T10:00:00"))
        v2 = preparar_version(self.nueva("2026-12-18T10:05:00"), anterior=v1["id"])
        otro = preparar_version(self.nueva("2026-12-18T10:06:00"))
        estado = v2["estado"]
        aula.archivar(v1, True)
        self.assertTrue(v1["archivado"] and v2["archivado"])
        self.assertFalse(otro.get("archivado"))
        self.assertEqual(v2["estado"], estado)
        self.assertEqual(aula.huella(v2), v2["huella"])
        guardado = json.loads((aula.directorio(v2) / "informe.json").read_text(encoding="utf-8"))
        self.assertTrue(guardado["archivado"])
        aula.archivar(v2, False)
        self.assertFalse(v1["archivado"] or v2["archivado"])

    def test_no_se_archiva_en_curso_ni_con_datos_invalidos(self):
        v1 = preparar_version(self.nueva("2026-12-18T10:00:00"))
        with self.assertRaises(ValueError):
            aula.archivar(v1, "sí")
        activa = preparar_version(self.nueva("2026-12-18T10:05:00"), estado="trabajando", anterior=v1["id"])
        with self.assertRaisesRegex(ValueError, "Espera"):
            aula.archivar(v1, True)
        self.assertFalse(activa.get("archivado"))


class Edicion(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(aula.TAREAS.clear)
        aula.TAREAS.clear()
        self.salida = patch.object(aula, "SALIDA", Path(self.tmp.name))
        self.salida.start()
        self.addCleanup(self.salida.stop)
        self.t = aula.iniciar(aula.configurar(aula.EJEMPLO))
        t = self.t
        (aula.directorio(t)).mkdir(parents=True, exist_ok=True)
        (aula.directorio(t) / "tema.qmd").write_text(
            "---\ntitle: Prueba\n---\n\n## Ficha de la unidad\n\nTexto original.\n",
            encoding="utf-8",
        )
        t.update(estado="bloqueado", archivos=["tema.qmd"])
        aula.TAREAS[t["id"]] = t
        self.original = "## Ficha de la unidad\n\nTexto original."

    def test_guardar_sin_cambios_se_rechaza(self):
        with self.assertRaisesRegex(ValueError, "No has modificado"):
            aula.preparar_edicion(self.t, self.original)
        with self.assertRaisesRegex(ValueError, "No has modificado"):
            aula.preparar_edicion(self.t, self.original + "\n\n")

    def test_editar_crea_version_con_cambios(self):
        texto = aula.preparar_edicion(self.t, self.original + "\n\nAñadido.")
        self.assertIn("Añadido.", texto)
        self.assertIn("title: Prueba", texto)

    def test_no_se_edita_mientras_hay_trabajo_activo(self):
        self.t["estado"] = "trabajando"
        with self.assertRaisesRegex(ValueError, "trabajo en curso"):
            aula.preparar_edicion(self.t, self.original + "\n\nAñadido.")

    def test_error_de_sintaxis_identifica_la_linea(self):
        with self.assertRaisesRegex(ValueError, "\[x\]\(https://ejemplo"):
            aula.preparar_edicion(self.t, self.original + "\n\n[x](https://ejemplo.test)")

    def test_se_edita_prosa_junto_a_un_enlace_sin_alterarlo(self):
        original = "## Ficha\n\nVisita [la web](https://ejemplo.test) para ampliar.\n"
        aula.validar_edicion(original.replace("para ampliar", "para repasar"), original)
        with self.assertRaisesRegex(ValueError, r"\[la web\]"):
            aula.validar_edicion(original.replace("https://ejemplo.test", "https://otro.test"), original)
        with self.assertRaisesRegex(ValueError, r"\[la web\]"):
            aula.validar_edicion(original.replace("[la web](https://ejemplo.test) ", ""), original)


def contenido_ok(ok=True):
    return [dict(nombre=n, puntos=100 if ok else 70, minimo=m, ok=ok, evidencia="Evidencia",
                 problemas=[] if ok else [dict(gravedad="alta", apartado="Apartado 1",
                                               evidencia="Falta algo", correccion="Corrígelo")])
            for n, m in jueces.UMBRALES.items() if n != "Presentación"]


def originalidad_no_comprobada():
    return dict(nombre="Originalidad", puntos=None, minimo=95, ok=None, no_comprobada=True,
                evidencia="No comprobada · No había fuentes adecuadas para comparar.",
                motivo="No había fuentes adecuadas para comparar.", problemas=[], lecturas=[])


def contenido_sin_originalidad(ok=True):
    return ([j for j in contenido_ok(ok) if j["nombre"] != "Originalidad"]
            + [originalidad_no_comprobada()])


class PaginasDocente(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(aula.TAREAS.clear)
        aula.TAREAS.clear()
        self.salida = patch.object(aula, "SALIDA", Path(self.tmp.name))
        self.salida.start()
        self.addCleanup(self.salida.stop)

    def tarea(self, *, contenido=None, muestras=True, estado="borrador"):
        t = aula.iniciar(aula.configurar(aula.EJEMPLO))
        (aula.directorio(t)).mkdir(parents=True, exist_ok=True)
        for extension in ("qmd", "docx", "pdf"):
            (aula.directorio(t) / ("tema." + extension)).write_text("contenido", encoding="utf-8")
        t.update(estado=estado, archivos=["tema.qmd", "tema.docx", "tema.pdf"],
                 jueces=list(contenido if contenido is not None else contenido_ok()),
                 muestras=["Ejemplo"] if muestras else [], comprobado=True,
                 fecha="2026-12-18T10:00:00")
        t["huella"] = aula.huella(t)
        aula.TAREAS[t["id"]] = t
        return t

    def test_paginas_correctas_cierran_el_circuito(self):
        t = self.tarea()
        self.assertNotIn("Presentación", {j["nombre"] for j in t["jueces"]})
        aula.registrar_paginas(t, dict(ok=True, nota="Páginas revisadas"))
        presentacion = next(j for j in t["jueces"] if j["nombre"] == "Presentación")
        self.assertTrue(presentacion["ok"])
        self.assertTrue(presentacion["docente"])
        self.assertIsNone(presentacion["puntos"])
        self.assertEqual(presentacion["minimo"], 90)
        self.assertIn("Páginas revisadas", presentacion["evidencia"])
        self.assertEqual(t["estado"], "revision")
        self.assertEqual(t["paso"], "Pendiente de tu aprobación")
        aula.aprobar(t)
        self.assertEqual(t["estado"], "aprobado")

    def test_defectos_de_paginas_bloquean(self):
        t = self.tarea()
        aula.registrar_paginas(t, dict(ok=False, nota="La tabla de la página 2 está cortada"))
        presentacion = next(j for j in t["jueces"] if j["nombre"] == "Presentación")
        self.assertFalse(presentacion["ok"])
        self.assertTrue(presentacion["docente"])
        self.assertEqual(len(presentacion["problemas"]), 1)
        self.assertEqual(t["estado"], "bloqueado")
        self.assertIn("La tabla de la página 2 está cortada", " ".join(t["errores"]))
        with self.assertRaises(ValueError):
            aula.aprobar(t)

    def test_no_se_puede_repetir_ni_editar(self):
        t = self.tarea()
        aula.registrar_paginas(t, dict(ok=True, nota=""))
        with self.assertRaisesRegex(ValueError, "Ya has registrado"):
            aula.registrar_paginas(t, dict(ok=True, nota="Otra vez"))

    def test_requiere_seis_revisiones_de_texto_superadas(self):
        t = self.tarea(contenido=contenido_ok()[:5])
        with self.assertRaisesRegex(ValueError, "seis revisiones de texto"):
            aula.registrar_paginas(t, dict(ok=True, nota=""))
        t2 = self.tarea(contenido=contenido_ok(ok=False))
        with self.assertRaisesRegex(ValueError, "seis revisiones de texto"):
            aula.registrar_paginas(t2, dict(ok=True, nota=""))

    def test_validaciones_de_entrada_y_huella(self):
        t = self.tarea()
        for datos in (dict(ok="sí", nota=""), dict(ok=True, nota="x" * 801),
                      dict(ok=False, nota=""), dict(ok=True, nota=None)):
            with self.assertRaises(ValueError):
                aula.registrar_paginas(t, datos)
        (aula.directorio(t) / "tema.pdf").write_text("cambiado", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "cambiado"):
            aula.registrar_paginas(t, dict(ok=True, nota=""))

    def test_originalidad_no_comprobada_no_bloquea_la_aprobacion(self):
        t = self.tarea(contenido=contenido_sin_originalidad(), muestras=False)
        self.assertTrue(aula.contenido_completo(t))
        self.assertFalse(aula.controles_completos(t))
        with self.assertRaises(ValueError):
            aula.aprobar(t)
        aula.registrar_paginas(t, dict(ok=True, nota=""))
        self.assertTrue(aula.controles_completos(t))
        self.assertEqual(t["estado"], "revision")
        originalidad = next(j for j in t["jueces"] if j["nombre"] == "Originalidad")
        self.assertTrue(originalidad["no_comprobada"])
        self.assertIsNone(originalidad["ok"])
        self.assertIsNone(originalidad["puntos"])
        self.assertIn("No comprobada · No había fuentes adecuadas para comparar", originalidad["evidencia"])
        self.assertEqual(t["muestras"], [])
        aula.aprobar(t)
        self.assertEqual(t["estado"], "aprobado")
        self.assertEqual(next(j for j in t["jueces"] if j["nombre"] == "Originalidad")["no_comprobada"], True)

    def test_originalidad_no_comprobada_exige_el_resto_de_controles(self):
        contenido = [dict(j, ok=False) if j["nombre"] == "Rigor" else j
                     for j in contenido_sin_originalidad()]
        t = self.tarea(contenido=contenido, muestras=False)
        self.assertFalse(aula.contenido_completo(t))
        with self.assertRaisesRegex(ValueError, "Supera primero"):
            aula.registrar_paginas(t, dict(ok=True, nota=""))
        self.assertEqual(t["estado"], "borrador")

    def test_originalidad_normal_sigue_exigiendo_muestras(self):
        t = self.tarea(contenido=contenido_ok(), muestras=False)
        self.assertFalse(aula.contenido_completo(t))
        with self.assertRaisesRegex(ValueError, "muestras"):
            aula.registrar_paginas(t, dict(ok=True, nota=""))

    def test_no_comprobada_inconsistente_con_muestras_no_cuenta(self):
        t = self.tarea(contenido=contenido_sin_originalidad(), muestras=True)
        self.assertFalse(aula.contenido_completo(t))

    def test_revision_guardada_admite_paginas_locales(self):
        t = self.tarea(contenido=[], estado="borrador")
        datos, texto = aula.revision_guardada(t, dict(revisor="deepseek", visual="local", sin_coste=False))
        self.assertEqual((datos["revisor"], datos["visual"]), ("deepseek", "local"))
        self.assertEqual(texto, "contenido")
        with self.assertRaises(ValueError):
            aula.revision_guardada(t, dict(revisor="deepseek", visual="local", sin_coste=True))
        with self.assertRaises(ValueError):
            aula.revision_guardada(t, dict(revisor="deepseek", visual="grok", sin_coste=False))


class Programacion(unittest.TestCase):
    def test_criterios_validos(self):
        import curriculos
        _, _, criterios = curriculos.ficha("proyecto/3eso", "1.1 Diseña un proyecto.\n1.2. Expone el resultado.")
        self.assertEqual(set(criterios), {"1.1", "1.2"})

    def test_linea_mal_formada_se_senala(self):
        import curriculos
        with self.assertRaisesRegex(ValueError, "línea 2"):
            curriculos.ficha("proyecto/3eso", "1.1 Diseña un proyecto.\nCriterio 1.2: Expón.")
        with self.assertRaisesRegex(ValueError, "Añade al menos un criterio"):
            curriculos.ficha("proyecto/3eso", "   ")


class Calidad(unittest.TestCase):
    def version(self, id_, estado="revision", anterior=None, fecha="2026-12-18T10:00:00",
                auditoria=None, aprobado=None):
        t = dict(id=id_, datos=dict(grupo="fisica-quimica/3eso"), estado=estado,
                 version="a", fecha=fecha)
        if anterior:
            t["anterior"] = anterior
        if auditoria:
            t["auditoria"] = auditoria
        if aprobado:
            t["aprobado"] = aprobado
        return t

    def test_auditoria_de_la_version_aprobada_cuenta(self):
        v1 = self.version("1", fecha="2026-12-18T10:00:00")
        v2 = self.version("2", estado="aprobado", anterior="1", aprobado="2026-12-18T10:05:00",
                          fecha="2026-12-18T10:05:00",
                          auditoria=dict(resultado="menor", independiente=True))
        datos = calidad.panel([v1, v2])
        self.assertEqual(datos["total"]["candidatos"], 1)
        self.assertEqual(datos["total"]["auditados"], 1)
        self.assertEqual(datos["total"]["graves"], 0)

    def test_primera_version_aprobada_o_auditada_manda(self):
        v1 = self.version("1", estado="aprobado", fecha="2026-12-18T10:00:00",
                          auditoria=dict(resultado="bien", independiente=True))
        v2 = self.version("2", estado="aprobado", anterior="1", fecha="2026-12-18T10:05:00",
                          auditoria=dict(resultado="grave", independiente=True))
        datos = calidad.panel([v1, v2])
        self.assertEqual(datos["total"]["auditados"], 1)
        self.assertEqual(datos["total"]["graves"], 0)

    def test_sin_aprobacion_ni_auditoria_no_inventa(self):
        v1 = self.version("1")
        v2 = self.version("2", anterior="1", fecha="2026-12-18T10:05:00")
        datos = calidad.panel([v1, v2])
        self.assertEqual(datos["total"]["candidatos"], 1)
        self.assertEqual(datos["total"]["auditados"], 0)

    def test_auditoria_no_independiente_se_guarda_pero_no_cuenta(self):
        v1 = self.version("1", estado="aprobado", fecha="2026-12-18T10:00:00",
                          auditoria=dict(resultado="bien", independiente=False))
        datos = calidad.panel([v1])
        self.assertEqual(datos["total"]["auditados"], 0)
        self.assertEqual(datos["total"]["candidatos"], 1)


if __name__ == "__main__":
    unittest.main()
