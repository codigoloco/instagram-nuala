import os
import tkinter as tk
from tkinter import filedialog
import flet as ft
from database import DatabaseManager
from controllers.accounts_controller import AccountsController

def get_save_xlsx_path() -> str:
    """
    Abre la ventana nativa del Explorador de Windows para seleccionar dónde guardar la plantilla Excel (.xlsx).
    """
    try:
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        file_path = filedialog.asksaveasfilename(
            title="Guardar Plantilla Excel de Cuentas",
            initialfile="plantilla_cuentas.xlsx",
            defaultextension=".xlsx",
            filetypes=[("Libro de Excel", "*.xlsx"), ("Todos los archivos", "*.*")]
        )
        root.destroy()
        return file_path
    except Exception:
        return "plantilla_cuentas.xlsx"

def get_open_xlsx_path() -> str:
    """
    Abre la ventana nativa del Explorador de Windows para seleccionar qué archivo Excel o CSV importar.
    """
    try:
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        file_path = filedialog.askopenfilename(
            title="Seleccionar Archivo de Cuentas",
            filetypes=[
                ("Archivos de Excel y CSV", "*.xlsx;*.csv"),
                ("Libro de Excel", "*.xlsx"),
                ("Archivos CSV", "*.csv"),
                ("Todos los archivos", "*.*")
            ]
        )
        root.destroy()
        return file_path
    except Exception:
        return ""

class AccountsView(ft.Container):
    """
    Vista Flet para el Registro y Gestión de Cuentas monitoreadas con carga masiva e impresión de plantillas Excel (.xlsx).
    """
    def __init__(self, db_manager: DatabaseManager, on_account_changed):
        super().__init__()
        self.db = db_manager
        self.controller = AccountsController(db_manager)
        self.on_account_changed = on_account_changed
        self.expand = True
        self.padding = 20

        # Botones de Carga Masiva y Plantilla Excel
        self.btn_template = ft.OutlinedButton(
            "📄 Generar Plantilla Excel (.xlsx)",
            icon=ft.Icons.DESCRIPTION,
            on_click=self._on_generate_template
        )
        self.btn_import = ft.ElevatedButton(
            "📥 Importar Cuentas (.xlsx / .csv)",
            icon=ft.Icons.UPLOAD_FILE,
            style=ft.ButtonStyle(color="#ffffff", bgcolor="#10b981", shape=ft.RoundedRectangleBorder(radius=6)),
            on_click=self._on_import_click
        )

        actions_row = ft.Container(
            content=ft.Row(
                controls=[
                    ft.Text("⚡ Acciones Masivas:", size=13, color="#ffffff", weight=ft.FontWeight.BOLD),
                    ft.Row(
                        controls=[
                            self.btn_template,
                            self.btn_import
                        ],
                        spacing=10
                    )
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN
            ),
            bgcolor="#18181b",
            border=ft.Border.all(1, "#27272a"),
            border_radius=6,
            padding=ft.Padding(12, 8, 12, 8)
        )

        # Formulario de Registro Individual
        self.input_name = ft.TextField(label="Nombre usuario", hint_text="ej: nuala.vzla", expand=2, height=40, text_size=12)
        self.input_url = ft.TextField(label="URL Perfil", hint_text="ej: https://www.instagram.com/nuala.vzla/", expand=3, height=40, text_size=12)
        self.input_desc = ft.TextField(label="Descripción", hint_text="Descripción corta", expand=3, height=40, text_size=12)
        self.btn_add = ft.ElevatedButton("Agregar", icon=ft.Icons.ADD, style=ft.ButtonStyle(color="#ffffff", bgcolor="#6366f1", shape=ft.RoundedRectangleBorder(radius=6)), on_click=self._on_add_account)

        form_row = ft.Row(
            controls=[
                self.input_name,
                self.input_url,
                self.input_desc,
                self.btn_add
            ],
            spacing=10
        )

        # DataTable de Cuentas Monitoreadas
        self.data_table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Nombre Cuenta", weight=ft.FontWeight.BOLD, color="#a1a1aa")),
                ft.DataColumn(ft.Text("Enlace Perfil", weight=ft.FontWeight.BOLD, color="#a1a1aa")),
                ft.DataColumn(ft.Text("Descripción", weight=ft.FontWeight.BOLD, color="#a1a1aa")),
                ft.DataColumn(ft.Text("Acción", weight=ft.FontWeight.BOLD, color="#a1a1aa")),
            ],
            rows=[],
            border=ft.Border.all(1, "#27272a"),
            border_radius=6,
            heading_row_color="#27272a",
            expand=True
        )

        # Buscador Reactivo de Cuentas
        self.input_search_account = ft.TextField(
            hint_text="🔍 Buscar cuenta por nombre o descripción...",
            height=40,
            text_size=12,
            expand=True,
            on_change=lambda e: self.update_accounts()
        )

        header_accounts_row = ft.Row(
            controls=[
                ft.Text("Cuentas Monitoreadas:", size=15, color="#ffffff", weight=ft.FontWeight.BOLD),
                self.input_search_account
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN
        )

        self.content = ft.Column(
            controls=[
                actions_row,
                ft.Text("Registrar Cuenta de Instagram para Monitoreo", size=15, color="#ffffff", weight=ft.FontWeight.BOLD),
                form_row,
                header_accounts_row,
                ft.Column(controls=[self.data_table], scroll=ft.ScrollMode.AUTO, expand=True)
            ],
            spacing=12,
            expand=True
        )

    def _on_generate_template(self, e):
        save_path = get_save_xlsx_path()
        if not save_path:
            return

        file_path = self.controller.generate_xlsx_template(save_path)
        try:
            if self.page:
                snack = ft.SnackBar(
                    content=ft.Text(f"✅ Plantilla Excel generada en: {file_path}", color="#ffffff"),
                    bgcolor="#10b981"
                )
                self.page.overlay.append(snack)
                snack.open = True
                self.page.update()
        except (RuntimeError, Exception):
            pass

    def _on_import_click(self, e):
        open_path = get_open_xlsx_path()
        if not open_path or not os.path.exists(open_path):
            return

        added, skipped, errors = self.controller.import_accounts_from_file(open_path)

        self.update_accounts()
        self.on_account_changed()

        msg = f"✅ Importación completada: {added} agregadas, {skipped} omitidas."
        if errors:
            msg += f" Errores: {len(errors)}"

        try:
            if self.page:
                snack = ft.SnackBar(content=ft.Text(msg, color="#ffffff"), bgcolor="#6366f1" if added > 0 else "#dc2626")
                self.page.overlay.append(snack)
                snack.open = True
                self.page.update()
        except (RuntimeError, Exception):
            pass

    def _on_add_account(self, e):
        username = self.input_name.value.strip()
        url = self.input_url.value.strip()
        desc = self.input_desc.value.strip()

        if not username or not url:
            return

        if self.db.addAccount(username, url, desc):
            self.input_name.value = ""
            self.input_url.value = ""
            self.input_desc.value = ""
            self.update_accounts()
            self.on_account_changed()

    def _on_delete_account(self, account_id):
        self.db.deleteAccount(account_id)
        self.update_accounts()
        self.on_account_changed()

    def update_accounts(self):
        search_term = self.input_search_account.value.strip() if hasattr(self, "input_search_account") and self.input_search_account.value else None
        accounts = self.db.getAccounts(search_term=search_term)
        rows = []
        for acc in accounts:
            acc_id = acc["id"]
            btn_delete = ft.IconButton(
                icon=ft.Icons.DELETE,
                icon_color="#ef4444",
                tooltip="Eliminar",
                on_click=lambda e, aid=acc_id: self._on_delete_account(aid)
            )

            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(acc["username"], color="#ffffff", weight=ft.FontWeight.BOLD)),
                        ft.DataCell(ft.Text(acc["url"], color="#a1a1aa")),
                        ft.DataCell(ft.Text(acc["description"], color="#a1a1aa")),
                        ft.DataCell(btn_delete)
                    ]
                )
            )

        self.data_table.rows = rows
        try:
            self.page.update()
        except (RuntimeError, Exception):
            pass
