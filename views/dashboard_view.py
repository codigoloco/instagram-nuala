import io
import base64
from datetime import datetime, timedelta
import flet as ft
import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
import matplotlib.dates as mdates

from controllers.dashboard_controller import DashboardController
from views.components.metric_card import create_metric_card

class DashboardView(ft.Container):
    """
    Vista Flet para el Dashboard (Cabecera horizontal de métricas, barra de progreso, filtros y gráfica de tendencia).
    """
    def __init__(self, controller: DashboardController, on_fetch_data_click):
        super().__init__()
        self.controller = controller
        self.on_fetch_data_click = on_fetch_data_click
        self.expand = True
        self.padding = 15

        # Tarjetas de Métricas en Cabecera Horizontal
        self.card_queries = create_metric_card("Consultas de Hoy", "0", "Hoy", "indigo")
        self.card_readings = create_metric_card("Lecturas Exitosas", "0", "0.0%", "sky")
        self.card_net_gain = create_metric_card("Variación Seguidores", "0", "0.0%", "emerald")
        self.card_accounts = create_metric_card("Cuentas Monitoreadas", "0", "0%", "amber")

        self.metrics_row = ft.Row(
            controls=[
                self.card_queries,
                self.card_readings,
                self.card_net_gain,
                self.card_accounts
            ],
            spacing=10
        )

        # Control y Progreso del Análisis
        self.btn_run = ft.ElevatedButton(
            "Obtener Datos",
            icon=ft.Icons.PLAY_ARROW,
            style=ft.ButtonStyle(
                color="#ffffff",
                bgcolor="#6366f1",
                shape=ft.RoundedRectangleBorder(radius=6)
            ),
            on_click=self.on_fetch_data_click
        )

        self.progress_status = ft.Text("Listo para consultar API...", size=12, color="#e4e4e7", weight=ft.FontWeight.BOLD)
        self.progress_bar = ft.ProgressBar(value=0, color="#6366f1", bgcolor="#27272a", height=8, expand=True)
        self.lbl_eta = ft.Text("Tiempo restante: --", size=11, color="#a1a1aa")

        self.progress_panel = ft.Container(
            content=ft.Row(
                controls=[
                    self.progress_status,
                    self.progress_bar,
                    self.lbl_eta
                ],
                spacing=10,
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN
            ),
            bgcolor="#18181b",
            border=ft.Border.all(1, "#27272a"),
            border_radius=6,
            padding=ft.Padding(12, 8, 12, 8)
        )

        # Filtros de Fecha y Cuenta (Por defecto: últimos 30 días, filtrado automático)
        today_str = datetime.now().strftime("%Y-%m-%d")
        from_str = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        self.input_from_date = ft.TextField(
            label="Desde",
            value=from_str,
            width=130,
            height=40,
            text_size=12,
            on_change=lambda e: self.update_dashboard()
        )
        self.input_to_date = ft.TextField(
            label="Hasta",
            value=today_str,
            width=130,
            height=40,
            text_size=12,
            on_change=lambda e: self.update_dashboard()
        )
        self.combo_accounts = ft.Dropdown(
            label="Cuenta",
            options=[ft.dropdown.Option(key="all", text="Todas las Cuentas")],
            value="all",
            width=180,
            height=40,
            text_size=12,
            on_select=lambda e: self.update_dashboard()
        )
        self.btn_filter = ft.OutlinedButton("Filtrar", icon=ft.Icons.FILTER_ALT, on_click=lambda e: self.update_dashboard())

        filter_row = ft.Container(
            content=ft.Row(
                controls=[
                    ft.Text("📈 Tendencia de Seguidores:", size=13, color="#ffffff", weight=ft.FontWeight.BOLD),
                    ft.Row(
                        controls=[
                            self.input_from_date,
                            self.input_to_date,
                            self.combo_accounts,
                            self.btn_filter
                        ],
                        spacing=10
                    )
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN
            ),
            bgcolor="#18181b",
            border=ft.Border.all(1, "#27272a"),
            border_radius=6,
            padding=ft.Padding(12, 6, 12, 6)
        )

        # Lienzo Gráfico Matplotlib convertido en Control Flet Image
        self.chart_image = ft.Image(src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=", expand=True)

        self.content = ft.Column(
            controls=[
                self.metrics_row,
                ft.Row(
                    controls=[
                        ft.Text("Progreso del Análisis:", size=13, color="#ffffff", weight=ft.FontWeight.BOLD),
                        self.btn_run
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                ),
                self.progress_panel,
                filter_row,
                ft.Container(content=self.chart_image, expand=True, bgcolor="#18181b", border_radius=8, padding=10)
            ],
            spacing=12,
            expand=True
        )

        # Renderizado inicial del lienzo de la gráfica para asegurar un src_base64 válido
        self._render_chart([])

    def update_dashboard(self):
        start_date = self.input_from_date.value.strip()
        end_date = self.input_to_date.value.strip()
        acc_val = self.combo_accounts.value
        account_id = None if acc_val == "all" else acc_val

        summary = self.controller.get_dashboard_summary(start_date, end_date, account_id)

        # Actualizar Tarjetas
        self.card_queries.lbl_val.value = f"{summary['queries']:,}"
        self.card_readings.lbl_val.value = f"{summary['readings']:,}"
        self.card_readings.lbl_pct.value = f"{summary['success_rate']:.1f}% Éxito"

        self.card_accounts.lbl_val.value = str(summary['total_accounts'])
        self.card_accounts.lbl_pct.value = f"{summary['active_rate']:.0f}% Activas"

        net_diff = summary['net_diff']
        sign = "+" if net_diff > 0 else ""
        pct_sign = "+" if summary['pct_gain'] > 0 else ""
        self.card_net_gain.lbl_val.value = f"{sign}{net_diff:,}"
        self.card_net_gain.lbl_pct.value = f"{pct_sign}{summary['pct_gain']:.1f}%"

        # Actualizar opciones del dropdown de cuentas
        current_options = [ft.dropdown.Option(key="all", text="Todas las Cuentas")]
        for acc in summary['accounts_list']:
            current_options.append(ft.dropdown.Option(key=str(acc['id']), text=acc['username']))
        self.combo_accounts.options = current_options

        # Generar Gráfica Matplotlib
        self._render_chart(summary['daily_history'])

        try:
            self.page.update()
        except (RuntimeError, Exception):
            pass

    def _render_chart(self, history_records):
        fig = Figure(figsize=(8, 3.2), dpi=100, facecolor="#18181b")
        ax = fig.add_subplot(111)
        ax.set_facecolor("#121214")
        ax.tick_params(colors="#a1a1aa", labelsize=8)
        for spine in ax.spines.values():
            spine.set_color("#27272a")
        ax.grid(True, color="#27272a", linestyle="--", linewidth=0.7)

        if not history_records:
            ax.text(0.5, 0.5, "No hay datos de seguidores en el rango seleccionado", color="#a1a1aa", ha="center", va="center", transform=ax.transAxes, fontsize=10)
        else:
            dates = []
            followers = []
            for rec in history_records:
                raw_d = rec["date"]
                try:
                    dt = datetime.strptime(raw_d, "%Y-%m-%d") if len(raw_d) == 10 else datetime.strptime(raw_d, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    dt = datetime.now()
                dates.append(dt)
                followers.append(rec["followers_count"])

            differences = [0]
            for i in range(1, len(followers)):
                differences.append(followers[i] - followers[i-1])

            ax.plot(dates, followers, color="#6366f1", marker="o", linewidth=2.2, markersize=5)
            ax.fill_between(dates, followers, color="#6366f1", alpha=0.15)

            for i in range(len(dates)):
                diff = differences[i]
                color = "#10b981" if diff > 0 else ("#ef4444" if diff < 0 else "#8b5cf6")
                txt = f"+{diff:,}" if diff > 0 else f"{diff:,}"
                ax.annotate(txt, (dates[i], followers[i]), textcoords="offset points", xytext=(0, 6), ha="center", color=color, fontsize=7, fontweight="bold")

            ax.set_title("Evolución y Ganancia/Pérdida Diaria de Seguidores", color="#ffffff", fontsize=10, fontweight="bold", pad=10)
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
            fig.autofmt_xdate(rotation=20)

        fig.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="png", bbox_inches="tight", facecolor=fig.get_facecolor())
        img_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        self.chart_image.src = f"data:image/png;base64,{img_b64}"
