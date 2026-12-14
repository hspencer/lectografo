"""Archivo .lg: contrato de specs/exportacion.allium."""
import json
import unittest

import test_colaboracion
from src.models.extraccion import ResultadoExtraccion
from src.models.validacion import AnotacionInvestigador, EstadoValidacion
from src.persistencia.estado import guardar


def concepto(i, **extra):
    return {"id": f"c_{i}", "label": f"C{i}", "descripcion": "d", "confianza": .9, "cita_directa": "cita", **extra}


def relacion(i, origen, destino):
    return {"id": f"r_{i}", "origen_id": origen, "destino_id": destino, "tipo": "fundamenta",
            "etiqueta": "funda", "confianza": .8, "frase_completa": "frase"}


class ExportacionTest(unittest.TestCase):
    setUp = test_colaboracion.ColaboracionTest.setUp
    request = test_colaboracion.ColaboracionTest.request

    def test_exporta_el_grafo_vigente_y_autocontenido(self):
        guardar(EstadoValidacion(
            titulo="Lectura", slug="lectura", decisiones=[],
            extraccion=ResultadoExtraccion.model_validate({
                "conceptos": [concepto(1, tipo="derivado"), concepto(2), concepto(3), concepto(4)],
                "relaciones": [relacion(1, "c_1", "c_3"), relacion(2, "c_1", "c_4")],
                "bucles": [{"id": "b_1", "nodos_ids": ["c_1", "c_3"], "descripcion": "", "tipo": "fundamental"},
                           {"id": "b_2", "nodos_ids": ["c_1", "c_2", "c_4"], "descripcion": "", "tipo": "contingente"}],
            }),
            conceptos_fusionados={"c_3": "c_2"},
            conceptos_ocultos=["c_4"],
            conceptos_investigador=[{"id": "m_1", "label": "Manual"}],
            anotaciones=[AnotacionInvestigador(id="n", objeto_anotado="c_3", nota="glosa",
                                               autor_uid="uid-secreto", autor_nombre="Ana")],
        ), self.ruta)
        r = self.request("a", "GET", "/api/grafo/lectura/exportar")
        self.assertEqual(r.status_code, 200, r.text)
        lg = r.json()
        self.assertEqual((lg["formato"], lg["version"]), ("lectografo", 1))
        conceptos = {c["id"]: c for c in lg["conceptos"]}
        self.assertEqual(set(conceptos), {"c_1", "c_2", "m_1"})
        self.assertEqual(conceptos["c_1"]["tipo"], "derivado")
        self.assertEqual([c["id"] for c in lg["conceptos"] if c["manual"]], ["m_1"])
        self.assertEqual(conceptos["c_2"]["sinonimos"], ["C3"])
        self.assertEqual(conceptos["c_2"]["notas"][0]["autor"], "Ana")
        self.assertEqual([(x["origen"], x["destino"]) for x in lg["relaciones"]], [("c_1", "c_2")])
        self.assertEqual([(b["id"], b["conceptos"]) for b in lg["bucles"]], [("b_1", ["c_1", "c_2"])])
        self.assertNotIn("uid-secreto", json.dumps(lg))
        self.assertEqual(self.request("ajena", "GET", "/api/grafo/lectura/exportar").status_code, 404)


if __name__ == "__main__":
    unittest.main()
