import os
import csv
from typing import Tuple, List
import openpyxl
from database import DatabaseManager

class AccountsController:
    """
    Controlador MVC responsable de la gestión, generación e importación
    masiva de cuentas mediante archivos Excel (.xlsx) y CSV.
    """
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    def generate_xlsx_template(self, output_path: str = "plantilla_cuentas.xlsx") -> str:
        """
        Genera una plantilla Excel (.xlsx) con las columnas requeridas:
        Columna A: URL
        Columna B: Descripción
        Columna C: Cuenta
        """
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Cuentas"

        # Encabezados exactos requeridos
        headers = ["URL", "Descripción", "Cuenta"]
        ws.append(headers)

        # Estilar encabezados (Negrita)
        for cell in ws[1]:
            cell.font = openpyxl.styles.Font(bold=True)

        # Filas de ejemplo de demostración
        sample_rows = [
            ["https://www.instagram.com/nuala.vzla/", "Cuenta oficial Venezuela", "nuala.vzla"],
            ["https://www.instagram.com/nuala.caracas/", "Sucursal Caracas", "nuala.caracas"]
        ]

        for row in sample_rows:
            ws.append(row)

        # Ajustar ancho automático de columnas
        ws.column_dimensions["A"].width = 45
        ws.column_dimensions["B"].width = 30
        ws.column_dimensions["C"].width = 25

        wb.save(output_path)
        return os.path.abspath(output_path)

    def import_accounts_from_file(self, file_path: str) -> Tuple[int, int, List[str]]:
        """
        Lee e importa cuentas desde un archivo Excel (.xlsx) o CSV.
        Busca las columnas URL, Descripción y Cuenta.
        :return Tuple (cuentas_agregadas, cuentas_omitidas, lista_errores)
        """
        if not os.path.exists(file_path):
            return 0, 0, [f"El archivo {file_path} no existe."]

        ext = os.path.splitext(file_path)[1].lower()

        if ext == ".xlsx":
            return self._import_from_xlsx(file_path)
        else:
            return self._import_from_csv(file_path)

    def _import_from_xlsx(self, file_path: str) -> Tuple[int, int, List[str]]:
        added_count = 0
        skipped_count = 0
        errors = []

        try:
            wb = openpyxl.load_workbook(file_path, data_only=True)
            ws = wb.active

            rows = list(ws.iter_rows(values_only=True))
            if not rows or len(rows) < 1:
                return 0, 0, ["El archivo Excel está vacío."]

            header_row = [str(cell).strip().lower() if cell is not None else "" for cell in rows[0]]

            # Identificar índices de columnas
            idx_url = -1
            idx_desc = -1
            idx_user = -1

            for col_idx, col_name in enumerate(header_row):
                if "url" in col_name or "enlace" in col_name:
                    idx_url = col_idx
                elif "descrip" in col_name or "detall" in col_name:
                    idx_desc = col_idx
                elif "cuenta" in col_name or "user" in col_name or "nombre" in col_name:
                    idx_user = col_idx

            if idx_url == -1 or idx_user == -1:
                return 0, 0, ["El archivo Excel debe contener los encabezados 'URL' y 'Cuenta'."]

            for row_num, row_values in enumerate(rows[1:], start=2):
                if not row_values or all(v is None for v in row_values):
                    continue

                url = str(row_values[idx_url]).strip() if idx_url < len(row_values) and row_values[idx_url] is not None else ""
                desc = str(row_values[idx_desc]).strip() if idx_desc != -1 and idx_desc < len(row_values) and row_values[idx_desc] is not None else ""
                user = str(row_values[idx_user]).strip() if idx_user < len(row_values) and row_values[idx_user] is not None else ""

                if not user or not url:
                    skipped_count += 1
                    errors.append(f"Fila {row_num}: URL o Cuenta vacíos.")
                    continue

                if self.db.accountExists(user, url):
                    skipped_count += 1
                    errors.append(f"Fila {row_num}: La cuenta '{user}' o su URL ya existen.")
                    continue

                if self.db.addAccount(user, url, desc):
                    added_count += 1
                else:
                    skipped_count += 1

        except Exception as err:
            errors.append(f"Error al procesar archivo Excel: {err}")

        return added_count, skipped_count, errors

    def _import_from_csv(self, file_path: str) -> Tuple[int, int, List[str]]:
        added_count = 0
        skipped_count = 0
        errors = []

        try:
            with open(file_path, mode="r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                if not reader.fieldnames:
                    return 0, 0, ["El archivo CSV está vacío."]

                for row_num, row in enumerate(reader, start=2):
                    clean_row = {str(k).strip().lower(): str(v).strip() for k, v in row.items() if k}
                    
                    url = clean_row.get("url", clean_row.get("enlace", ""))
                    desc = clean_row.get("descripción", clean_row.get("descripcion", clean_row.get("description", "")))
                    user = clean_row.get("cuenta", clean_row.get("username", clean_row.get("nombre", "")))

                    if not user or not url:
                        skipped_count += 1
                        errors.append(f"Línea {row_num}: Usuario o URL vacíos.")
                        continue

                    if self.db.accountExists(user, url):
                        skipped_count += 1
                        errors.append(f"Línea {row_num}: La cuenta '{user}' o su URL ya existen.")
                        continue

                    if self.db.addAccount(user, url, desc):
                        added_count += 1
                    else:
                        skipped_count += 1
        except Exception as err:
            errors.append(f"Error al leer CSV: {err}")

        return added_count, skipped_count, errors
