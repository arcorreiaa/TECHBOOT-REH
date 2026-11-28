from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class RehResponseSchema(BaseModel):
    """Saída estruturada obrigatória do desafio final (Pydantic V2)."""

    corredor_reh: str = Field(..., description="Identificador ou nome do corredor REH.")
    altitude_autorizada_ft: int = Field(
        ..., ge=0, description="Altitude autorizada em pés; 0 se indeterminado."
    )
    pontos_notificacao: List[str] = Field(default_factory=list)
    restricoes_meteorologicas: str = Field(default="")
    nivel_confianca: float = Field(..., ge=0.0, le=1.0)
    requires_handoff: bool = Field(False)
    resposta_usuario: str = Field(..., min_length=1)
    map_lat: Optional[float] = Field(None, description="Latitude WGS84 para mapa (didático).")
    map_lon: Optional[float] = Field(None, description="Longitude WGS84 para mapa (didático).")
    map_label: str = Field(default="", description="Rótulo do ponto no mapa.")
    map_pins: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Vários helipontos no mapa (lat/lon/label/icao).",
    )

    @field_validator("pontos_notificacao", mode="before")
    @classmethod
    def coerce_points(cls, v):
        if v is None:
            return []
        return list(v)