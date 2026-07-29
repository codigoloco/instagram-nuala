import os
import unittest
from database import DatabaseManager
from controllers.accounts_controller import AccountsController

class TestAccountsController(unittest.TestCase):
    def setUp(self):
        self.db_path = "test_instagram.db"
        self.db = DatabaseManager(self.db_path)
        self.controller = AccountsController(self.db)
        self.template_path = "test_plantilla.xlsx"

    def tearDown(self):
        import gc
        gc.collect()
        if os.path.exists(self.template_path):
            try:
                os.remove(self.template_path)
            except OSError:
                pass
        if os.path.exists(self.db_path):
            try:
                os.remove(self.db_path)
            except OSError:
                pass

    def test_generate_and_import_xlsx(self):
        # 1. Generar Plantilla Excel (.xlsx) con columnas URL, Descripción, Cuenta
        generated_file = self.controller.generate_xlsx_template(self.template_path)
        self.assertTrue(os.path.exists(generated_file))

        # 2. Importar Cuentas desde Excel (.xlsx)
        added, skipped, errors = self.controller.import_accounts_from_file(generated_file)
        self.assertEqual(added, 2)
        self.assertEqual(skipped, 0)
        self.assertEqual(len(errors), 0)

        # 3. Verificar que las cuentas existan en la DB
        accounts = self.db.getAccounts()
        usernames = [a["username"] for a in accounts]
        self.assertIn("nuala.vzla", usernames)
        self.assertIn("nuala.caracas", usernames)

    def test_duplicate_prevention(self):
        # 1. Registrar cuenta inicial
        self.db.addAccount("nuala.vzla", "https://www.instagram.com/nuala.vzla/", "Oficial")

        # 2. Generar archivo Excel con cuenta/URL duplicadas
        generated_file = self.controller.generate_xlsx_template(self.template_path)

        # 3. Importar archivo Excel
        added, skipped, errors = self.controller.import_accounts_from_file(generated_file)

        # 'nuala.vzla' debe omitirse (skipped=1) y 'nuala.caracas' agregarse (added=1)
        self.assertEqual(added, 1)
        self.assertEqual(skipped, 1)

if __name__ == "__main__":
    unittest.main()
