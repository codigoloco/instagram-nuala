from dataclasses import dataclass
from typing import Dict, Any, Optional

@dataclass
class AccountModel:
    """
    Modelo de Dominio (MVC) para representar una cuenta monitoreada en la aplicación.
    """
    id: Optional[int]
    username: str
    url: str
    description: str = ""
    created_at: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AccountModel":
        return cls(
            id=data.get("id"),
            username=data.get("username", ""),
            url=data.get("url", ""),
            description=data.get("description", ""),
            created_at=data.get("created_at")
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "username": self.username,
            "url": self.url,
            "description": self.description,
            "created_at": self.created_at
        }
