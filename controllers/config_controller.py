import os
import io
import unittest
from typing import Dict, Tuple
from database import DatabaseManager

class ConfigController:
    """
    Controlador MVC responsable de gestionar parámetros de API y ejecutar la suite de unittest.
    """
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    def load_parameters(self) -> Dict[str, str]:
        key = os.getenv("RAPIDAPI_KEY") or self.db.getParameter("rapidapi_key", "")
        delay = self.db.getParameter("delay_seconds", "2")
        return {"rapidapi_key": key, "delay_seconds": delay}

    def save_parameters(self, key: str, delay: str) -> None:
        self.db.saveParameter("rapidapi_key", key)
        self.db.saveParameter("delay_seconds", delay)
        os.environ["RAPIDAPI_KEY"] = key

    def run_unit_tests(self) -> Tuple[str, bool]:
        output_stream = io.StringIO()
        loader = unittest.TestLoader()
        suite = loader.discover(start_dir="tests", pattern="test_*.py")
        runner = unittest.TextTestRunner(stream=output_stream, verbosity=2)

        result = runner.run(suite)
        output_text = output_stream.getvalue()

        header = "Ejecutando suite de pruebas unitarias en 'tests/'...\n" + "=" * 60 + "\n"
        footer = "\n" + "=" * 60 + "\n"
        if result.wasSuccessful():
            status_text = "🎉 RESULTADO: ¡Todas las pruebas unitarias pasaron exitosamente!"
        else:
            status_text = f"⚠️ RESULTADO: Pruebas con fallos. Errores: {len(result.errors)}, Fallos: {len(result.failures)}"

        full_output = header + output_text + footer + status_text
        return full_output, result.wasSuccessful()
