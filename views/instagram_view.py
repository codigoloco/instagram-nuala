from models.instagram_profile import InstagramProfileModel

class InstagramView:
    """
    Capa de Vista (MVC) encargada de la presentación visual y formateo de los datos
    hacia la interfaz de usuario o terminal.
    """

    @staticmethod
    def render_profile_metrics(profile: InstagramProfileModel):
        """
        Renderiza las métricas del perfil normalizado de manera limpia.
        """
        print("\n" + "=" * 55)
        print("         📊 RESULTADOS DE INSTAGRAM STATISTICS API")
        print("=" * 55)
        print(f" 👤 Usuario (screenName):  {profile.screen_name}")
        print(f" 📛 Nombre (name):         {profile.name}")
        print(f" 👥 Seguidores (usersCount): {profile.followers_count:,}")
        print("=" * 55 + "\n")

    @staticmethod
    def render_error(error_message: str):
        """
        Renderiza un mensaje de error estilizado.
        """
        print("\n" + "❌ " + "!" * 50)
        print(f" Error en la integración: {error_message}")
        print("!" * 52 + "\n")
