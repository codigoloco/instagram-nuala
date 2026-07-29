import os
from abc import ABC, abstractmethod
from typing import Optional
import requests

from models.instagram_profile import InstagramProfileModel
from services.exceptions import (
    InstagramStatsException,
    InstagramAuthError,
    InstagramNotFoundError,
    InstagramRateLimitError,
    InstagramNetworkError
)


class IInstagramStatsService(ABC):
    """
    Interfaz abstracta para el servicio de estadísticas de Instagram.
    Cumple con Dependency Inversion Principle (DIP) y Open/Closed Principle (OCP).
    """

    @abstractmethod
    def fetch_profile_stats(self, profile_url: str) -> InstagramProfileModel:
        """
        Obtiene y devuelve los datos normalizados de un perfil a partir de su URL.
        """
        pass


class InstagramStatsService(IInstagramStatsService):
    """
    Servicio reutilizable para consumir la Instagram Statistics API a través de RapidAPI utilizando requests.
    Encapsula la lógica de red, gestión de headers, parámetros y manejo de excepciones HTTP.
    """

    DEFAULT_HOST = "instagram-statistics-api.p.rapidapi.com"
    BASE_URL = f"https://{DEFAULT_HOST}/community"

    def __init__(self, api_key: Optional[str] = None, api_host: Optional[str] = None, timeout: int = 15):
        """
        Inicializa el servicio inyectando la API Key.
        Si no se proporciona explícitamente, se obtiene de las variables de entorno (RAPIDAPI_KEY).
        """
        self.api_key = api_key or os.getenv("RAPIDAPI_KEY")
        self.api_host = api_host or os.getenv("RAPIDAPI_HOST", self.DEFAULT_HOST)
        self.timeout = timeout

        if not self.api_key:
            raise ValueError(
                "API Key no configurada. Asigne la variable de entorno 'RAPIDAPI_KEY' "
                "o pase la clave explícitamente al instanciar InstagramStatsService."
            )

    def get_headers(self) -> dict:
        """
        Devuelve las cabeceras HTTP obligatorias requeridas por RapidAPI.
        """
        return {
            "Content-Type": "application/json",
            "x-rapidapi-host": self.api_host,
            "x-rapidapi-key": self.api_key
        }

    def fetch_profile_stats(self, profile_url: str) -> InstagramProfileModel:
        """
        Realiza la petición HTTP GET al endpoint /community pasando la URL como parámetro de consulta.

        :param profile_url: URL completa del perfil (ej: https://www.instagram.com/nuala.vzla/)
        :return: Instancia normalizada de InstagramProfileModel
        :raises InstagramAuthError: En caso de error 403 (autenticación o cuota)
        :raises InstagramNotFoundError: En caso de error 404 (perfil no encontrado)
        :raises InstagramRateLimitError: En caso de error 429 (límite superado)
        :raises InstagramNetworkError: En caso de errores 5xx o fallos de red/timeout
        """
        if not profile_url or not isinstance(profile_url, str):
            raise ValueError("Debe proporcionar una URL de perfil válida.")

        clean_url = profile_url.strip()
        headers = self.get_headers()
        params = {"url": clean_url}

        try:
            response = requests.get(
                self.BASE_URL,
                headers=headers,
                params=params,
                timeout=self.timeout
            )

            status_code = response.status_code

            if status_code == 200:
                json_data = response.json()
                return InstagramProfileModel.from_api_response(json_data)
            else:
                self._handle_error_status(status_code, response.text)

        except requests.exceptions.Timeout as timeout_err:
            raise InstagramNetworkError(
                f"Tiempo de espera agotado al conectar con RapidAPI ({self.timeout}s): {timeout_err}"
            ) from timeout_err
        except requests.exceptions.RequestException as req_err:
            raise InstagramNetworkError(
                f"Fallo de conexión o red al realizar la petición HTTP: {req_err}"
            ) from req_err
        except ValueError as json_err:
            raise InstagramNetworkError(
                f"La respuesta recibida del servidor no es un JSON válido: {json_err}"
            ) from json_err

    def _handle_error_status(self, status_code: int, detail: str):
        """
        Mapea códigos de estado HTTP a excepciones específicas de dominio.
        """
        if status_code == 403:
            raise InstagramAuthError(
                f"Error 403 Acceso Prohibido: Verifica tu API Key o cuota en RapidAPI. Detalle: {detail}",
                status_code=403
            )
        elif status_code == 404:
            raise InstagramNotFoundError(
                f"Error 404 No Encontrado: El perfil especificado no existe o no tiene métricas disponibles. Detalle: {detail}",
                status_code=404
            )
        elif status_code == 429:
            raise InstagramRateLimitError(
                f"Error 429 Límite Excedido: Has superado la tasa permitida de peticiones en RapidAPI.",
                status_code=429
            )
        elif status_code >= 500:
            raise InstagramNetworkError(
                f"Error {status_code} Servidor RapidAPI: El servicio remoto devolvió un error interno.",
                status_code=status_code
            )
        else:
            raise InstagramStatsException(
                f"Error HTTP {status_code}: {detail}",
                status_code=status_code
            )
