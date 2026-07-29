class InstagramStatsException(Exception):
    """Excepción base para errores relacionados con el servicio de Instagram Stats."""
    def __init__(self, message: str, status_code: int = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class InstagramAuthError(InstagramStatsException):
    """Lanzada cuando ocurre un error 403 de autenticación o falta de permisos en RapidAPI."""
    pass


class InstagramNotFoundError(InstagramStatsException):
    """Lanzada cuando el perfil de Instagram (404) no existe o no fue encontrado."""
    pass


class InstagramRateLimitError(InstagramStatsException):
    """Lanzada cuando se excede el límite de peticiones (429) en RapidAPI."""
    pass


class InstagramNetworkError(InstagramStatsException):
    """Lanzada ante fallos de conectividad, timeouts o errores de servidor (5xx)."""
    pass
