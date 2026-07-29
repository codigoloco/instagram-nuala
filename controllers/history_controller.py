from typing import List
from database import DatabaseManager
from models.scraping_log import ScrapingLogModel

class HistoryController:
    """
    Controlador MVC encargado de la lógica del Historial (consultas, filtros y borrado).
    """
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    def fetch_history(self, search_term: str = "", status_filter: str = "all") -> List[ScrapingLogModel]:
        """
        Consulta y retorna la lista de registros de scraping normalizados.
        """
        raw_records = self.db.getExtendedScrapingHistory(search_term=search_term, status_filter=status_filter)
        return [ScrapingLogModel.from_dict(rec) for rec in raw_records]

    def clear_history(self) -> bool:
        """
        Ejecuta el borrado lógico del historial en la base de datos.
        """
        return self.db.clearScrapingHistory()
