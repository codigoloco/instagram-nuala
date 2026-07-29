import flet as ft
from controllers.config_controller import ConfigController

class ConfigView(ft.Container):
    """
    Vista Flet para Configuración de API y Suite de Pruebas Unitarias.
    """
    def __init__(self, controller: ConfigController):
        super().__init__()
        self.controller = controller
        self.expand = True
        self.padding = 20

        # Parámetros API
        self.input_key = ft.TextField(label="RapidAPI Key", password=True, can_reveal_password=True, hint_text="Tu clave privada de RapidAPI", expand=True)
        self.input_delay = ft.TextField(label="Retraso entre Peticiones (segundos)", value="2", width=220)
        self.btn_save = ft.ElevatedButton("Guardar Parámetros", icon=ft.Icons.SAVE, style=ft.ButtonStyle(color="#ffffff", bgcolor="#6366f1", shape=ft.RoundedRectangleBorder(radius=6)), on_click=self._on_save_params)

        # Consola de Pruebas Unitarias
        self.btn_run_tests = ft.ElevatedButton("Ejecutar Pruebas Unitarias", icon=ft.Icons.BUG_REPORT, style=ft.ButtonStyle(color="#ffffff", bgcolor="#10b981", shape=ft.RoundedRectangleBorder(radius=6)), on_click=self._on_run_tests)
        self.console_output = ft.TextField(multiline=True, read_only=True, expand=True, text_size=11, text_style=ft.TextStyle(font_family="Consolas, monospace", color="#10b981"), bgcolor="#121214")

        self.content = ft.Column(
            controls=[
                ft.Text("⚙️ Configuración de Parámetros de API", size=16, color="#ffffff", weight=ft.FontWeight.BOLD),
                ft.Row(controls=[self.input_key, self.input_delay]),
                ft.Row(controls=[self.btn_save]),
                ft.Divider(color="#27272a", height=20),
                ft.Text("🧪 Suite de Pruebas Unitarias de Integración (tests/)", size=16, color="#ffffff", weight=ft.FontWeight.BOLD),
                self.btn_run_tests,
                self.console_output
            ],
            spacing=12,
            expand=True
        )

    def load_parameters(self):
        params = self.controller.load_parameters()
        self.input_key.value = params["rapidapi_key"]
        self.input_delay.value = params["delay_seconds"]
        try:
            self.page.update()
        except (RuntimeError, Exception):
            pass

    def _on_save_params(self, e):
        key = self.input_key.value.strip()
        delay = self.input_delay.value.strip()
        self.controller.save_parameters(key, delay)

    def _on_run_tests(self, e):
        self.console_output.value = "Ejecutando suite de pruebas unitarias...\n"
        try:
            self.page.update()
        except (RuntimeError, Exception):
            pass

        output, success = self.controller.run_unit_tests()
        self.console_output.value = output
        try:
            self.page.update()
        except (RuntimeError, Exception):
            pass
