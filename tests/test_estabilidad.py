import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import estabilidad as e


def lectura(n, gravedad=None):
    problemas = [dict(apartado="Inicio", gravedad=gravedad)] if gravedad else []
    return dict(puntos=n, minimo=90, ok=n >= 90 and gravedad != "alta",
                problemas=problemas, consumo=[dict(entrada=10, salida=20, segundos=1, euros=None)])


class Estabilidad(unittest.TestCase):
    def test_arbitraje_es_estimacion_y_respeta_veto(self):
        r = e.metricas([lectura(90), lectura(89), lectura(88)])
        self.assertTrue(r["arbitraje"])
        self.assertTrue(r["cambio_estimado"])
        self.assertEqual(r["extra"]["tokens"], 60)
        self.assertIsNone(r["extra"]["euros"])
        r = e.metricas([lectura(90), lectura(80, "alta"), lectura(100)])
        self.assertFalse(r["arbitraje"])
        self.assertTrue(r["cambio_estimado"])

    def test_presupuesto_y_lecturas_incompletas(self):
        with patch.object(e.jueces, "evaluar", return_value=lectura(94)) as juez:
            caso = dict(texto="texto", encargos={"Pedagogía": "contexto"})
            filas = list(e.medir({"A": caso}, 2))
            self.assertEqual(juez.call_count, 2)
            self.assertEqual(len(filas), 2)
            self.assertIsNone(e.metricas([lectura(90), lectura(89)])["cambio_estimado"])
            with self.assertRaises(ValueError):
                list(e.medir({"A": caso}, 61))

    def test_mismo_encargo_para_todos_los_casos(self):
        for codigo, ruta in e.RUTAS.items():
            if not (e.RAIZ / ruta).exists():
                continue
            c = e.caso(ruta)
            curriculo = e.curriculos.ficha(c["grupo"], "")[0]
            with self.subTest(codigo):
                self.assertTrue(all(e.recomendadas.SIN_BUSQUEDA in x for x in c["encargos"].values()))
                self.assertIn(curriculo, c["encargos"]["Rigor"])

    def test_reanudar_completa_sin_repetir_y_cuenta_los_fallos(self):
        casos = {"A": dict(texto="texto", encargos={"Pedagogía": "p", "Rigor": "r"})}
        previas = [dict(lectura(94), caso="A", dimension="Pedagogía"),
                   dict(caso="A", dimension="Rigor", error="RuntimeError", consumo=[{}])]
        with patch.object(e.jueces, "evaluar", return_value=lectura(94)):
            filas = list(e.medir(casos, 58, previas))
            self.assertEqual([f["dimension"] for f in filas],
                             ["Rigor", "Pedagogía", "Rigor", "Pedagogía", "Rigor"])
            with self.assertRaises(ValueError):
                list(e.medir(casos, 59, previas))

    def test_reanudar_exige_los_mismos_datos(self):
        casos = {"A": dict(sha256="x", contextos={"Rigor": "y"})}
        fila = dict(caso="A", dimension="Rigor", consumo=[dict(modelo="m")])
        with TemporaryDirectory() as carpeta:
            archivo = Path(carpeta) / "previo.json"
            archivo.write_text(json.dumps(dict(casos=casos, lecturas=[fila])))
            self.assertEqual(e.recuperar(archivo, casos, "m"), [fila])
            for otros, modelo in (({"A": dict(casos["A"], sha256="z")}, "m"),
                                  ({"A": dict(casos["A"], contextos={})}, "m"),
                                  ({**casos, "B": casos["A"]}, "m"), (casos, "n")):
                with self.assertRaises(ValueError):
                    e.recuperar(archivo, otros, modelo)

    def test_un_fallo_guarda_su_motivo_y_detiene_la_tanda(self):
        casos = {"A": dict(texto="texto", encargos={"Pedagogía": "p", "Rigor": "r"})}
        with patch.object(e.jueces, "evaluar", side_effect=RuntimeError("rechazada (402)")) as juez:
            filas = list(e.medir(casos, 5))
        self.assertEqual(juez.call_count, 1)
        self.assertIn("402", filas[0]["motivo"])
