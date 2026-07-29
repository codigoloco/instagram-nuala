from dataclasses import dataclass
from typing import Dict, Any, Optional

@dataclass
class ScrapingLogModel:
    """
    Modelo de Dominio (MVC) para representar un registro del historial de scraping.
    """
    id: Optional[int]
    account_id: Optional[int]
    username: str
    date: str
    followers_count: int = 0
    following_count: int = 0
    posts_count: int = 0
    status: str = "success"

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ScrapingLogModel":
        return cls(
            id=data.get("id"),
            account_id=data.get("account_id"),
            username=data.get("username", "Desconocido"),
            date=data.get("date", ""),
            followers_count=data.get("followers_count", 0),
            following_count=data.get("following_count", 0),
            posts_count=data.get("posts_count", 0),
            status=data.get("status", "success")
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "account_id": self.account_id,
            "username": self.username,
            "date": self.date,
            "followers_count": self.followers_count,
            "following_count": self.following_count,
            "posts_count": self.posts_count,
            "status": self.status
        }
