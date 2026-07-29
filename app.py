import os
import sys
import time
import threading
from datetime import datetime
import flet as ft
from dotenv import load_dotenv

load_dotenv()

from database import DatabaseManager
from services.instagram_stats_service import InstagramStatsService
from controllers.instagram_controller import InstagramController
from controllers.dashboard_controller import DashboardController
from controllers.history_controller import HistoryController
from controllers.config_controller import ConfigController

from models.instagram_profile import InstagramProfileModel

from views.dashboard_view import DashboardView
from views.history_view import HistoryView
from views.accounts_view import AccountsView
from views.config_view import ConfigView


def main(page: ft.Page):
    page.title = "Instagram Business Analyst & API Integrator"
    page.theme_mode = ft.ThemeMode.DARK
    page.window.width = 1080
    page.window.height = 800
    page.padding = 10
    page.bgcolor = "#0f0f12"

    # Inicializar Persistencia y Controladores MVC
    db_manager = DatabaseManager()

    dash_controller = DashboardController(db_manager)
    hist_controller = HistoryController(db_manager)
    cfg_controller = ConfigController(db_manager)

    # Estado del Hilo de Scraping
    is_scraping_running = False

    def on_fetch_data_click(e):
        nonlocal is_scraping_running
        if is_scraping_running:
            return

        is_scraping_running = True
        dash_view.btn_run.disabled = True
        dash_view.progress_bar.value = 0.0
        dash_view.progress_status.value = "Iniciando peticiones HTTP..."
        page.update()

        def worker():
            nonlocal is_scraping_running
            try:
                accounts = db_manager.getAccounts()
                if not accounts:
                    dash_view.progress_status.value = "No hay cuentas registradas en la base de datos."
                    return

                params = cfg_controller.load_parameters()
                api_key = params["rapidapi_key"]
                delay = int(params["delay_seconds"])

                if not api_key:
                    dash_view.progress_status.value = "❌ ERROR: No se ha configurado la RAPIDAPI_KEY."
                    return

                service = InstagramStatsService(api_key=api_key)
                inst_controller = InstagramController(stats_service=service)

                total = len(accounts)
                for index, account in enumerate(accounts):
                    acc_id = account["id"]
                    username = account["username"]
                    url = account["url"]

                    dash_view.progress_status.value = f"Consultando [{index + 1}/{total}]: {username}"
                    dash_view.progress_bar.value = (index + 1) / total
                    page.update()

                    success, result = inst_controller.get_profile_info(url)

                    if success and isinstance(result, InstagramProfileModel):
                        db_manager.addScrapingLog(
                            account_id=acc_id,
                            followers_count=result.followers_count,
                            following_count=0,
                            posts_count=0,
                            video_title="",
                            video_views=0,
                            video_likes=0,
                            video_comments=0,
                            status="success"
                        )
                    else:
                        db_manager.addScrapingLog(
                            account_id=acc_id,
                            followers_count=0,
                            following_count=0,
                            posts_count=0,
                            video_title="",
                            video_views=0,
                            video_likes=0,
                            video_comments=0,
                            status="failed"
                        )

                    dash_view.update_dashboard()
                    hist_view.update_history()

                    if index < total - 1 and delay > 0:
                        time.sleep(delay)

                dash_view.progress_status.value = "Consulta completada con éxito."
                dash_view.progress_bar.value = 1.0

            except Exception as err:
                dash_view.progress_status.value = f"❌ Error crítico en trabajador: {err}"
            finally:
                is_scraping_running = False
                dash_view.btn_run.disabled = False
                dash_view.update_dashboard()
                hist_view.update_history()
                page.update()

        threading.Thread(target=worker, daemon=True).start()

    # Instanciar Vistas Flet
    dash_view = DashboardView(dash_controller, on_fetch_data_click)
    hist_view = HistoryView(hist_controller)
    acc_view = AccountsView(db_manager, on_account_changed=lambda: (dash_view.update_dashboard(), acc_view.update_accounts()))
    cfg_view = ConfigView(cfg_controller)

    # Cargar datos iniciales
    dash_view.update_dashboard()
    hist_view.update_history()
    acc_view.update_accounts()
    cfg_view.load_parameters()

    tab_views = [dash_view, hist_view, acc_view, cfg_view]
    content_area = ft.Container(content=dash_view, expand=True)

    def on_tab_change(e):
        idx = e.control.selected_index
        if 0 <= idx < len(tab_views):
            content_area.content = tab_views[idx]
            page.update()

    tab_bar = ft.TabBar(
        tabs=[
            ft.Tab(label="Dashboard", icon=ft.Icons.DASHBOARD),
            ft.Tab(label="Historial", icon=ft.Icons.HISTORY),
            ft.Tab(label="Cuentas", icon=ft.Icons.PEOPLE),
            ft.Tab(label="Configuración", icon=ft.Icons.SETTINGS),
        ]
    )

    tabs_control = ft.Tabs(
        content=tab_bar,
        length=4,
        selected_index=0,
        on_change=on_tab_change
    )

    header_title = ft.Text(
        "Instagram Business Analyst",
        size=22,
        weight=ft.FontWeight.BOLD,
        color="#ffffff"
    )

    page.add(
        header_title,
        tabs_control,
        content_area
    )


if __name__ == "__main__":
    try:
        ft.run(main)
    except (AttributeError, Exception):
        ft.app(target=main)
