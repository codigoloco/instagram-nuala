from typing import Dict, Any, Tuple
from services.instagram_stats_service import IInstagramStatsService
from services.exceptions import InstagramStatsException
from models.instagram_profile import InstagramProfileModel

class InstagramController:
    """
    Controlador en el patrón MVC.
    Encargado de orquestar la comunicación entre la capa de presentación (Vista) y los servicios de negocio / modelos.
    """

    def __init__(self, stats_service: IInstagramStatsService):
        """
        Inyección de dependencias (DIP): recibe una implementación de IInstagramStatsService.
        """
        self.stats_service = stats_service

    def get_profile_info(self, profile_url: str) -> Tuple[bool, Any]:
        """
        Obtiene las métricas del perfil mediante la capa de servicios y gestiona las excepciones
        para devolver una respuesta limpia y normalizada hacia la vista.

        :param profile_url: URL del perfil a consultar.
        :return: Tupla (exito: bool, resultado: InstagramProfileModel | str)
        """
        try:
            profile_model: InstagramProfileModel = self.stats_service.fetch_profile_stats(profile_url)
            return True, profile_model
        except InstagramStatsException as err:
            # Retorna fallo controlado con el mensaje de error de dominio
            return False, f"[{err.__class__.__name__}] {err.message}"
        except Exception as err:
            return False, f"[UnexpectedError] Ha ocurrido un error no controlado: {str(err)}"
