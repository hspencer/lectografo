"""
Formato de archivo .lg, versión 1. Contrato: specs/exportacion.allium.

Estos modelos son la única fuente del esquema público. Tras cambiarlos:
    .venv/bin/python -m src.models.lg
"""
import json
from pathlib import Path
from typing import Annotated, Literal, Optional

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

MIME_LG = "application/vnd.lectografo.graph+json"
URL_ESQUEMA = "https://lectografo.web.app/esquemas/lectografo-lg-v1.schema.json"
RUTA_ESQUEMA = Path(__file__).parents[2] / "static" / "esquemas" / "lectografo-lg-v1.schema.json"
MAX_BYTES_LG = 20 * 1024 * 1024

Id = Annotated[str, Field(min_length=1, max_length=200)]
Corto = Annotated[str, Field(max_length=1_000)]
Largo = Annotated[str, Field(max_length=20_000)]
Confianza = Annotated[float, Field(ge=0, le=1)]


class GeneradorLg(BaseModel):
    nombre: Corto
    version: Corto


class FuenteLg(BaseModel):
    titulo: Corto
    autores: list[Corto] = Field(default_factory=list, max_length=200)
    anio: Optional[Annotated[int, Field(ge=-10_000, le=10_000)]] = None
    editorial: Optional[Corto] = None
    url: Optional[Annotated[str, Field(max_length=4_000)]] = None


class NotaLg(BaseModel):
    texto: Largo
    autor: Optional[Corto] = None
    fecha: Optional[AwareDatetime] = None


class ConceptoLg(BaseModel):
    id: Id
    label: Corto
    tipos: list[Corto] = Field(max_length=20)
    descripcion: Largo = ""
    cita: Largo = ""
    ubicacion: Optional[Corto] = None
    sinonimos: list[Corto] = Field(default_factory=list, max_length=500)
    menciones: int = Field(default=1, ge=1, le=1_000_000)
    confianza: Confianza = 1.0
    manual: bool
    notas: list[NotaLg] = Field(default_factory=list, max_length=1_000)


class RelacionLg(BaseModel):
    id: Id
    origen: Id
    destino: Id
    tipo: Corto
    etiqueta: Corto
    bidireccional: bool
    frase: Largo = ""
    matiz: Optional[Largo] = None
    confianza: Confianza = 1.0
    manual: bool


class BucleLg(BaseModel):
    id: Id
    conceptos: list[Id] = Field(min_length=2, max_length=1_000)
    tipo: Corto
    descripcion: Largo = ""


class ArchivoLg(BaseModel):
    """Grafo conceptual de un texto, exportado por Lectógrafo."""
    model_config = ConfigDict(title="Archivo .lg de Lectógrafo, versión 1")

    esquema: Literal[URL_ESQUEMA] = Field(default=URL_ESQUEMA, alias="$schema")
    formato: Literal["lectografo"]
    version: Literal[1]
    generador: Optional[GeneradorLg] = None
    grafo_id: Optional[Id] = None
    exportado_en: AwareDatetime
    slug: Corto
    titulo: Corto
    fuente: FuenteLg
    conceptos: list[ConceptoLg] = Field(max_length=5_000)
    relaciones: list[RelacionLg] = Field(max_length=20_000)
    bucles: list[BucleLg] = Field(max_length=1_000)


def esquema_json() -> str:
    esquema = {"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": URL_ESQUEMA,
               **ArchivoLg.model_json_schema(by_alias=True)}
    return json.dumps(esquema, ensure_ascii=False, indent=2) + "\n"


if __name__ == "__main__":
    RUTA_ESQUEMA.write_text(esquema_json(), encoding="utf-8")
