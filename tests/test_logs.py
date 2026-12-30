"""Pruebas de scripts/logs.py con la fixture del caso de pagos conjuntos.

Ejecutar: python3 -m unittest discover -s tests -v
"""
import datetime as dt
import importlib.util
import json
import pathlib
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
FIXTURE = RAIZ / "tests" / "fixtures" / "pagos_multiples.json"

_spec = importlib.util.spec_from_file_location("logs", RAIZ / "scripts" / "logs.py")
logs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(logs)


def cargar():
    entradas = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return [logs.analizar(entrada) for entrada in entradas]


class CasoPagosMultiples(unittest.TestCase):
    def setUp(self):
        self.registros = cargar()

    def test_peticion_de_pago_multiple_responde_201(self):
        peticiones = [
            r for r in self.registros
            if r["tipo"] == "HTTP" and "POST /payments/multiple" in r["lineas"][0]
        ]
        self.assertEqual(len(peticiones), 1)
        self.assertEqual(peticiones[0]["estado"], 201)

    def test_cuatro_pagos_y_cuatro_documentos(self):
        cabeceras = [r["lineas"][0] for r in self.registros if r["tipo"] == "EVENTO"]
        self.assertEqual(sum("PAYMENT_CREATED" in c for c in cabeceras), 4)
        self.assertEqual(sum("DOCUMENT_UPDATED" in c for c in cabeceras), 4)

    def test_dos_documentos_con_cambio_no_escrito(self):
        afectados = {
            r["lineas"][0].split()[-1]: r["no_escritos"]
            for r in self.registros
            if r["no_escritos"]
        }
        self.assertEqual(set(afectados), {"GM56", "GM99"})
        for campos in afectados.values():
            self.assertIn("paidStatus", campos)
            self.assertIn("totalAmountFromPayments", campos)

    def test_los_otros_dos_documentos_se_escribieron(self):
        correctos = [
            r["lineas"][0].split()[-1]
            for r in self.registros
            if "DOCUMENT_UPDATED" in r["lineas"][0] and not r["no_escritos"]
        ]
        self.assertEqual(sorted(correctos), ["GM21", "GM49"])

    def test_el_informe_cuenta_los_no_escritos(self):
        texto = logs.informe(self.registros)
        self.assertIn("eventos con cambios NO ESCRITOS en BBDD: 2", texto)
        self.assertIn("respuestas HTTP >=400: 0", texto)

    def test_el_informe_no_contiene_datos_personales(self):
        texto = logs.informe(self.registros)
        self.assertNotRegex(texto, r"[\w.+-]+@[\w-]+\.\w+")
        self.assertNotIn("Mozilla", texto)


class Utilidades(unittest.TestCase):
    def test_fechas(self):
        esperado = dt.datetime(2026, 12, 3, 10, 15, tzinfo=dt.timezone.utc)
        self.assertEqual(logs.a_rfc3339("2026-12-03T10:15Z"), esperado)
        self.assertEqual(logs.a_rfc3339("2026-12-03T10:15:00Z"), esperado)
        self.assertEqual(logs.a_rfc3339("2026-12-03T11:15:00+01:00"), esperado)

    def test_filtro(self):
        desde = logs.a_rfc3339("2026-12-03T10:15Z")
        hasta = logs.a_rfc3339("2026-12-03T10:25Z")
        filtro = logs.construir_filtro("tortilla", desde, hasta, ["a", "b"], "s", [])
        self.assertIn('resource.labels.container_name="tortilla"', filtro)
        self.assertIn('timestamp>="2026-12-03T10:15:00Z"', filtro)
        self.assertIn('(textPayload:"a" OR textPayload:"b" OR textPayload:"s")', filtro)

    def test_filtro_rechaza_comillas(self):
        desde = logs.a_rfc3339("2026-12-03T10:15Z")
        hasta = logs.a_rfc3339("2026-12-03T10:25Z")
        with self.assertRaises(SystemExit):
            logs.construir_filtro("tortilla", desde, hasta, ['x" OR "y'], None, [])

    def test_relacion_como_id_u_objeto_no_es_cambio(self):
        carga = {
            "originalEntity": {"owner": "abc", "paidStatus": "NOT_PAID"},
            "entity": {"owner": {"id": "abc"}, "paidStatus": "PAID"},
            "changes": {"paidStatus": "PAID"},
        }
        diferencias, _, no_escritos = logs.comparar_evento(carga)
        self.assertEqual(list(diferencias), ["paidStatus"])
        self.assertEqual(no_escritos, [])

    def test_campos_calculados_en_listas_no_son_cambio(self):
        carga = {
            "originalEntity": {"concepts": [{"name": "x", "unitPrice": 120}]},
            "entity": {"concepts": [{"name": "x", "unitPrice": 120, "subtotal": 120}]},
            "changes": {"updatedAt": "2026-12-03T10:20:16.803Z"},
        }
        diferencias, _, no_escritos = logs.comparar_evento(carga)
        self.assertEqual(list(diferencias), [])
        self.assertEqual(no_escritos, [])

    def test_cambio_real_dentro_de_una_lista_se_detecta(self):
        carga = {
            "originalEntity": {"concepts": [{"unitPrice": 120}]},
            "entity": {"concepts": [{"unitPrice": 130, "subtotal": 130}]},
            "changes": {},
        }
        _, _, no_escritos = logs.comparar_evento(carga)
        self.assertEqual(no_escritos, ["concepts"])


if __name__ == "__main__":
    unittest.main()
