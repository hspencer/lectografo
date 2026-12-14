"""Archivo .lg: contrato de specs/exportacion.allium."""
import json
import unittest

import test_colaboracion
from src.models.extraccion import ResultadoExtraccion
from src.models.lg import MIME_LG, RUTA_ESQUEMA, URL_ESQUEMA, ArchivoLg, esquema_json
from src.models.validacion import AnotacionInvestigador, EstadoValidacion
from src.persistencia.estado import guardar
from src.persistencia.grafo import exportar_lg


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
        self.assertEqual(r.headers["content-type"], MIME_LG)
        self.assertEqual((lg["formato"], lg["version"], lg["$schema"]), ("lectografo", 1, URL_ESQUEMA))
        ArchivoLg.model_validate(lg)
        conceptos = {c["id"]: c for c in lg["conceptos"]}
        self.assertEqual(set(conceptos), {"c_1", "c_2", "m_1"})
        self.assertEqual(conceptos["c_1"]["tipos"], ["derivado"])
        self.assertEqual([c["id"] for c in lg["conceptos"] if c["manual"]], ["m_1"])
        self.assertEqual(conceptos["c_2"]["sinonimos"], ["C3"])
        self.assertEqual(conceptos["c_2"]["notas"][0]["autor"], "Ana")
        self.assertEqual([(x["origen"], x["destino"]) for x in lg["relaciones"]], [("c_1", "c_2")])
        self.assertEqual([(b["id"], b["conceptos"]) for b in lg["bucles"]], [("b_1", ["c_1", "c_2"])])
        self.assertNotIn("uid-secreto", json.dumps(lg))
        self.assertEqual(self.request("ajena", "GET", "/api/grafo/lectura/exportar").status_code, 404)


    def test_identidad_estable_y_distinta_entre_bibliotecas(self):
        estado = EstadoValidacion(titulo="L", slug="lectura", extraccion=ResultadoExtraccion(), decisiones=[])
        ids = [exportar_lg(estado, bib).grafo_id for bib in ("a", "a", "b", None)]
        self.assertEqual(ids[0], ids[1])
        self.assertNotEqual(ids[0], ids[2])
        self.assertIsNone(ids[3])

    def test_rechaza_lo_que_excede_el_formato(self):
        guardar(EstadoValidacion(titulo="Lectura", slug="lectura", decisiones=[],
                                 extraccion=ResultadoExtraccion.model_validate(
                                     {"conceptos": [concepto(1, descripcion="x" * 20_001)]})), self.ruta)
        r = self.request("a", "GET", "/api/grafo/lectura/exportar")
        self.assertEqual(r.status_code, 422)
        self.assertIn("conceptos.0.descripcion", r.json()["detail"])

    def test_el_esquema_publicado_esta_al_dia(self):
        self.assertEqual(RUTA_ESQUEMA.read_text(encoding="utf-8"), esquema_json(),
                         "Regenerar con: python -m src.models.lg")


if __name__ == "__main__":
    unittest.main()
