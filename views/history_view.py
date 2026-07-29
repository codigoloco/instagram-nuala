import flet as ft
from controllers.history_controller import HistoryController

class HistoryView(ft.Container):
    """
    Vista Flet para el Historial Completo con DataTable y menú checklist desplegable de columnas.
    """
    def __init__(self, controller: HistoryController):
        super().__init__()
        self.controller = controller
        self.expand = True
        self.padding = 15

        # Estado de visibilidad de columnas
        self.column_visibility = {
            "ID": True,
            "Cuenta": True,
            "Fecha y Hora": True,
            "Seguidores": True,
            "Seguidos": True,
            "Posts": True,
            "Estado": True
        }

        # Controles de Filtros y Menú Checklist
        self.input_search = ft.TextField(
            hint_text="🔍 Buscar por nombre de usuario...",
            height=40,
            text_size=12,
            expand=True,
            on_change=lambda e: self.update_history()
        )

        self.combo_status = ft.Dropdown(
            label="Estado",
            options=[
                ft.dropdown.Option(key="all", text="Todos los Estados"),
                ft.dropdown.Option(key="success", text="Éxito (SUCCESS)"),
                ft.dropdown.Option(key="failed", text="Error (FAILED)")
            ],
            value="all",
            width=180,
            height=40,
            text_size=12,
            on_select=lambda e: self.update_history()
        )

        # Construcción del Menú Checklist Desplegable para Selección de Columnas
        self.column_checkboxes = {}
        checkbox_items = []
        for col_name in self.column_visibility.keys():
            chk = ft.Checkbox(
                label=col_name,
                value=self.column_visibility[col_name],
                on_change=self._on_column_checkbox_change
            )
            self.column_checkboxes[col_name] = chk
            checkbox_items.append(chk)

        self.btn_columns_menu = ft.PopupMenuButton(
            icon=ft.Icons.VIEW_COLUMN,
            tooltip="👁️ Seleccionar Columnas",
            items=[
                ft.PopupMenuItem(content=chk) for chk in checkbox_items
            ]
        )

        self.btn_clear = ft.ElevatedButton(
            "Limpiar Historial",
            icon=ft.Icons.DELETE_SWEEP,
            style=ft.ButtonStyle(color="#ffffff", bgcolor="#dc2626", shape=ft.RoundedRectangleBorder(radius=6)),
            on_click=self._on_clear_click
        )

        filter_row = ft.Container(
            content=ft.Row(
                controls=[
                    self.input_search,
                    self.combo_status,
                    self.btn_columns_menu,
                    ft.IconButton(icon=ft.Icons.REFRESH, tooltip="Refrescar", on_click=lambda e: self.update_history())
                ],
                spacing=10
            ),
            bgcolor="#18181b",
            border=ft.Border.all(1, "#27272a"),
            border_radius=6,
            padding=ft.Padding(12, 6, 12, 6)
        )

        # Tabla del Historial Flet (DataTable)
        self.data_table = ft.DataTable(
            columns=[],
            rows=[],
            border=ft.Border.all(1, "#27272a"),
            border_radius=6,
            vertical_lines=ft.BorderSide(1, "#27272a"),
            horizontal_lines=ft.BorderSide(1, "#27272a"),
            heading_row_color="#27272a",
            expand=True
        )

        self.table_container = ft.Column(
            controls=[self.data_table],
            scroll=ft.ScrollMode.AUTO,
            expand=True
        )

        self.content = ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Text("📜 Historial Completo de Consultas (Scraping)", size=16, color="#ffffff", weight=ft.FontWeight.BOLD),
                        self.btn_clear
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                ),
                filter_row,
                self.table_container
            ],
            spacing=12,
            expand=True
        )

    def _on_column_checkbox_change(self, e):
        chk = e.control
        self.column_visibility[chk.label] = chk.value
        self.update_history()

    def _on_clear_click(self, e):
        if self.page:
            dlg = ft.AlertDialog(
                title=ft.Text("Limpiar Historial"),
                content=ft.Text("¿Estás seguro de ocultar/limpiar todo el historial de scraping?"),
                actions=[
                    ft.TextButton("Cancelar", on_click=lambda ev: self._close_dialog(dlg)),
                    ft.TextButton("Sí, Limpiar", on_click=lambda ev: self._confirm_clear(dlg))
                ]
            )
            self.page.dialog = dlg
            dlg.open = True
            self.page.update()

    def _close_dialog(self, dlg):
        dlg.open = False
        if self.page:
            self.page.update()

    def _confirm_clear(self, dlg):
        dlg.open = False
        self.controller.clear_history()
        self.update_history()

    def update_history(self):
        search_term = self.input_search.value.strip()
        status_filter = self.combo_status.value

        records = self.controller.fetch_history(search_term=search_term, status_filter=status_filter)

        # Definición de Columnas Visibles
        all_cols_info = [
            ("ID", "id"),
            ("Cuenta", "username"),
            ("Fecha y Hora", "date"),
            ("Seguidores", "followers_count"),
            ("Seguidos", "following_count"),
            ("Posts", "posts_count"),
            ("Estado", "status")
        ]

        active_cols = [c for c in all_cols_info if self.column_visibility.get(c[0], True)]

        self.data_table.columns = [
            ft.DataColumn(ft.Text(col_title, weight=ft.FontWeight.BOLD, color="#a1a1aa"))
            for col_title, _ in active_cols
        ]

        rows = []
        for rec in records:
            cells = []
            for col_title, attr_key in active_cols:
                val = getattr(rec, attr_key, "")
                if attr_key in ["followers_count", "following_count", "posts_count"]:
                    val_str = f"{val:,}"
                elif attr_key == "status":
                    val_str = str(val).upper()
                    cell_color = "#10b981" if val_str == "SUCCESS" else "#ef4444"
                    cells.append(ft.DataCell(ft.Text(val_str, color=cell_color, weight=ft.FontWeight.BOLD)))
                    continue
                else:
                    val_str = str(val)

                cells.append(ft.DataCell(ft.Text(val_str, color="#e4e4e7")))

            rows.append(ft.DataRow(cells=cells))

        self.data_table.rows = rows

        try:
            self.page.update()
        except (RuntimeError, Exception):
            pass
