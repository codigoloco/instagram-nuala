from dataclasses import dataclass, field
from typing import Dict, Any, Optional

@dataclass
class InstagramProfileModel:
    """
    Modelo de Datos (DTO) para representar la información normalizada
    de un perfil de Instagram obtenido desde la API de Estadísticas.
    Principio de Responsabilidad Única (SRP).
    """
    screen_name: str
    name: str
    followers_count: int
    raw_data: Optional[Dict[str, Any]] = field(default_factory=dict)

    @classmethod
    def from_api_response(cls, response_data: Dict[str, Any]) -> "InstagramProfileModel":
        """
        Método de fábrica para construir y normalizar el modelo a partir
        de la respuesta JSON provista por el endpoint /community.
        
        Mapeo específico:
        - screenName -> screen_name
        - name -> name
        - usersCount -> followers_count
        """
        data = response_data.get("data", response_data) if isinstance(response_data, dict) else {}
        
        screen_name = data.get("screenName") or data.get("username") or "N/A"
        name = data.get("name") or "N/A"
        users_count = data.get("usersCount", 0)

        # Conversión segura del número de seguidores
        try:
            followers_count = int(users_count)
        except (ValueError, TypeError):
            followers_count = 0

        return cls(
            screen_name=screen_name,
            name=name,
            followers_count=followers_count,
            raw_data=response_data if isinstance(response_data, dict) else {}
        )

    def to_dict(self) -> Dict[str, Any]:
        """
        Devuelve la representación en diccionario del modelo.
        """
        return {
            "screen_name": self.screen_name,
            "name": self.name,
            "followers_count": self.followers_count
        }
