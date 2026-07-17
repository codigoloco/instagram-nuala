import sys
import time
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTabWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit,
    QTableWidget, QTableWidgetItem, QHeaderView, QFormLayout,
    QCheckBox, QSpinBox, QMessageBox, QFrame, QProgressBar
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont, QColor

from database import DatabaseManager
from scraper import InstagramScraper

class ScrapeWorker(QThread):
    """
    Hilo secundario para ejecutar el scraper de Instagram sin congelar la interfaz grafica.
    """
    logSignal = pyqtSignal(str)
    finishedSignal = pyqtSignal()
    statsUpdatedSignal = pyqtSignal()
    progressSignal = pyqtSignal(int, int, str)

    def __init__(self, db_manager, headless, username, password, video_title, delay):
        super().__init__()
        self.db = db_manager
        self.headless = headless
        self.username = username
        self.password = password
        self.video_title = video_title
        self.delay = delay

    def run(self):
        self.logSignal.emit("Iniciando proceso de scraping programado...")
        accounts = self.db.getAccounts()
        
        if not accounts:
            self.logSignal.emit("No hay cuentas registradas en la base de datos. Cancelo el proceso.")
            self.finishedSignal.emit()
            return

        scraper = InstagramScraper(log_callback=lambda msg: self.logSignal.emit(msg))
        
        try:
            # Inicializar el navegador
            scraper.initDriver(headless=self.headless)
            
            # Intentar login si hay credenciales
            if self.username and self.password:
                login_success = scraper.login(self.username, self.password)
                if not login_success:
                    self.logSignal.emit("El inicio de sesion fallo. Se procedera de forma publica pero puede haber limitaciones.")
            
            # Recorrer las cuentas registradas
            for index, account in enumerate(accounts):
                acc_id = account["id"]
                username = account["username"]
                url = account["url"]
                
                # Emitir senal de progreso
                self.progressSignal.emit(index, len(accounts), username)
                
                self.logSignal.emit(f"Procesando cuenta [{index + 1}/{len(accounts)}]: {username}...")
                
                # Realizar scraping del perfil
                result = scraper.scrapeAccount(username, url, search_video_title=self.video_title)
                
                if result:
                    self.db.addScrapingLog(
                        account_id=acc_id,
                        followers_count=result["followers"],
                        following_count=result["following"],
                        posts_count=result["posts"],
                        video_title=result["video_title"],
                        video_views=result["video_views"],
                        video_likes=result["video_likes"],
                        video_comments=result["video_comments"],
                        status="success"
                    )
                    self.logSignal.emit(f"Cuenta {username} analizada correctamente.")
                else:
                    self.db.addScrapingLog(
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
                    self.logSignal.emit(f"Error al analizar la cuenta {username}. Registrado en el historial como fallido.")

                # Emitir señal de actualizacion de estadisticas tras cada cuenta procesada
                self.statsUpdatedSignal.emit()
                
                # Esperar delay parametrizado si no es la ultima cuenta
                if index < len(accounts) - 1:
                    self.logSignal.emit(f"Esperando {self.delay} segundos antes de continuar...")
                    self.sleep(self.delay)

        except Exception as e:
            self.logSignal.emit(f"Ocurrio un error critico durante el proceso: {str(e)}")
        finally:
            scraper.close()
            self.logSignal.emit("Proceso de scraping finalizado.")
            self.progressSignal.emit(len(accounts) if accounts else 0, len(accounts) if accounts else 0, "Completado")
            self.finishedSignal.emit()


class InstagramScraperApp(QMainWindow):
    """
    Ventana principal de la aplicacion PyQt6.
    """

    def __init__(self):
        super().__init__()
        self.db = DatabaseManager()
        self.worker = None
        self.initUI()

    def initUI(self):
        self.setWindowTitle("Instagram Metric Scraper")
        self.setFixedSize(1000, 700)
        
        # Aplicar tema oscuro premium con QSS
        self.setStyleSheet("""
            QMainWindow {
                background-color: #0f0f12;
            }
            QWidget {
                color: #e4e4e7;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 13px;
            }
            QTabWidget::pane {
                border: 1px solid #27272a;
                background-color: #18181b;
                border-radius: 8px;
                top: -1px;
            }
            QTabBar::tab {
                background-color: #121214;
                border: 1px solid #27272a;
                border-bottom-color: none;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                padding: 10px 20px;
                margin-right: 4px;
                color: #a1a1aa;
                font-weight: bold;
            }
            QTabBar::tab:selected, QTabBar::tab:hover {
                background-color: #18181b;
                color: #ffffff;
                border-bottom: 2px solid #6366f1;
            }
            QLineEdit, QTextEdit, QSpinBox {
                background-color: #27272a;
                border: 1px solid #3f3f46;
                border-radius: 6px;
                padding: 8px;
                color: #ffffff;
            }
            QLineEdit:focus, QTextEdit:focus, QSpinBox:focus {
                border: 1px solid #6366f1;
            }
            QPushButton {
                background-color: #6366f1;
                border: none;
                color: white;
                padding: 10px 18px;
                text-align: center;
                text-decoration: none;
                font-weight: bold;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #4f46e5;
            }
            QPushButton:pressed {
                background-color: #4338ca;
            }
            QPushButton:disabled {
                background-color: #3f3f46;
                color: #71717a;
            }
            QTableWidget {
                background-color: #18181b;
                border: 1px solid #27272a;
                gridline-color: #27272a;
                border-radius: 6px;
            }
            QHeaderView::section {
                background-color: #27272a;
                color: #a1a1aa;
                padding: 8px;
                border: 1px solid #18181b;
                font-weight: bold;
            }
            QTableWidget::item {
                padding: 6px;
                border-bottom: 1px solid #27272a;
            }
            QTableWidget::item:selected {
                background-color: #2e2e38;
                color: #ffffff;
            }
        """)

        # Widget central y layout principal
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)
        self.main_layout.setContentsMargins(15, 15, 15, 15)

        # Encabezado de la aplicacion
        self.header_label = QLabel("Instagram Business Analyst")
        self.header_label.setStyleSheet("font-size: 24px; font-weight: bold; color: #ffffff; margin-bottom: 10px;")
        self.main_layout.addWidget(self.header_label)

        # Tab Widget
        self.tabs = QTabWidget()
        self.main_layout.addWidget(self.tabs)

        # Inicializar las pestañas
        self.initDashboardTab()
        self.initParametersTab()
        self.initAccountsTab()

        # Cargar datos iniciales
        self.updateDashboardStats()

    # --- PESTAÑA DASHBOARD ---
    def initDashboardTab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(15, 15, 15, 15)

        # Panel de metricas (Tarjetas superiores)
        metrics_layout = QHBoxLayout()

        # Tarjeta 1: Consultas de Hoy
        self.card_queries = self.createMetricCard("Consultas de Hoy", "0", "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #1e1b4b, stop:1 #311042); border: 1px solid #4c1d95;")
        metrics_layout.addWidget(self.card_queries)

        # Tarjeta 2: Lecturas Completadas
        self.card_readings = self.createMetricCard("Lecturas Exitosas (Hoy)", "0", "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #062f4f, stop:1 #0b3c5d); border: 1px solid #00567a;")
        metrics_layout.addWidget(self.card_readings)

        # Tarjeta 3: Cuentas Registradas
        self.card_accounts = self.createMetricCard("Cuentas Monitoreadas", "0", "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #1c1917, stop:1 #292524); border: 1px solid #44403c;")
        metrics_layout.addWidget(self.card_accounts)

        layout.addLayout(metrics_layout)
        # Fila intermedia: Boton de ejecucion y seccion
        exec_layout = QHBoxLayout()
        exec_label = QLabel("Progreso del Análisis:")
        exec_label.setStyleSheet("font-size: 13px; font-weight: bold; color: #ffffff;")
        
        self.btn_run = QPushButton("Iniciar Proceso de Scraping")
        self.btn_run.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6366f1, stop:1 #8b5cf6);
                padding: 6px 14px;
                font-size: 12px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4f46e5, stop:1 #7c3aed);
            }
        """)
        self.btn_run.clicked.connect(self.startScrapingProcess)
        
        exec_layout.addWidget(exec_label)
        exec_layout.addStretch()
        exec_layout.addWidget(self.btn_run)
        layout.addLayout(exec_layout)

        # Consola de log en tiempo real (Oculta pero instanciada para evitar errores en otras funciones)
        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.console.hide()

        # Contenedor de progreso con barra de carga y estimaciones (diseño ultra compacto horizontal)
        self.progress_panel = QFrame()
        self.progress_panel.setFixedHeight(35)
        self.progress_panel.setStyleSheet("""
            QFrame {
                background-color: #18181b;
                border: 1px solid #27272a;
                border-radius: 6px;
                padding: 4px 10px;
            }
            QLabel {
                color: #e4e4e7;
                background: transparent;
                font-size: 11px;
            }
            QProgressBar {
                background-color: #27272a;
                border: 1px solid #3f3f46;
                border-radius: 4px;
                text-align: center;
                color: #ffffff;
                font-weight: bold;
                height: 16px;
                font-size: 10px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6366f1, stop:1 #8b5cf6);
                border-radius: 3px;
            }
        """)
        progress_layout = QHBoxLayout(self.progress_panel)
        progress_layout.setContentsMargins(5, 2, 5, 2)
        progress_layout.setSpacing(15)
        
        self.lbl_progress_status = QLabel("Preparado para iniciar scraping...")
        self.lbl_progress_status.setMinimumWidth(250)
        self.lbl_progress_status.setStyleSheet("font-weight: bold;")
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        
        self.lbl_eta = QLabel("Tiempo restante: --")
        self.lbl_eta.setMinimumWidth(180)
        self.lbl_eta.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        
        progress_layout.addWidget(self.lbl_progress_status, stretch=2)
        progress_layout.addWidget(self.progress_bar, stretch=3)
        progress_layout.addWidget(self.lbl_eta, stretch=1)
        
        layout.addWidget(self.progress_panel, stretch=0)

        # Historial de consultas recientes (Tabla)
        history_label = QLabel("Ultimos Registros Obtenidos:")
        history_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #ffffff; margin-top: 10px;")
        layout.addWidget(history_label)

        # Filtros para la tabla
        filter_layout = QHBoxLayout()
        
        self.filter_acc_input = QLineEdit()
        self.filter_acc_input.setPlaceholderText("Filtrar por Cuenta...")
        self.filter_acc_input.textChanged.connect(self.filterHistoryTable)
        
        self.filter_date_input = QLineEdit()
        self.filter_date_input.setPlaceholderText("Filtrar por Fecha...")
        self.filter_date_input.textChanged.connect(self.filterHistoryTable)
        
        self.filter_time_input = QLineEdit()
        self.filter_time_input.setPlaceholderText("Filtrar por Hora...")
        self.filter_time_input.textChanged.connect(self.filterHistoryTable)
        
        self.btn_clear_history = QPushButton("Limpiar Tabla")
        self.btn_clear_history.setStyleSheet("background-color: #ef4444; padding: 6px 12px; font-size: 12px; font-weight: bold;")
        self.btn_clear_history.clicked.connect(self.clearHistoryData)
        
        filter_layout.addWidget(self.filter_acc_input)
        filter_layout.addWidget(self.filter_date_input)
        filter_layout.addWidget(self.filter_time_input)
        filter_layout.addWidget(self.btn_clear_history)
        
        layout.addLayout(filter_layout)

        self.table_history = QTableWidget(0, 6)
        self.table_history.setHorizontalHeaderLabels([
            "Cuenta", "Fecha", "Hora", "Seguidores", "Seguidos", "Posts"
        ])
        self.table_history.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table_history, stretch=5)

        self.tabs.addTab(tab, "Dashboard")

    def createMetricCard(self, title, value, style):
        """
        Crea una tarjeta visual para mostrar metricas.
        :param title nombre de la metrica
        :param value valor inicial
        :param style estilo QSS de fondo
        :return QFrame tarjeta estructurada
        """
        card = QFrame()
        card.setStyleSheet(style + " border-radius: 6px; padding: 6px 10px;")
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(1)
        card_layout.setContentsMargins(8, 4, 8, 4)
        
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("color: #a1a1aa; font-size: 11px; font-weight: bold; background: transparent;")
        
        lbl_val = QLabel(value)
        lbl_val.setStyleSheet("color: #ffffff; font-size: 20px; font-weight: bold; background: transparent; margin-top: 0px;")
        
        card_layout.addWidget(lbl_title)
        card_layout.addWidget(lbl_val)
        
        # Guardar referencia al label del valor para poder actualizarlo
        setattr(card, "value_label", lbl_val)
        return card

    # --- PESTAÑA PARAMETROS ---
    def initParametersTab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(25, 25, 25, 25)

        title = QLabel("Configuracion de Parametros de Instagram")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #ffffff; margin-bottom: 15px;")
        layout.addWidget(title)

        form_layout = QFormLayout()
        form_layout.setSpacing(15)

        # Campos de texto y configuracion
        self.input_ig_user = QLineEdit()
        self.input_ig_user.setPlaceholderText("Nombre de usuario de Instagram para iniciar sesion (Opcional)")
        form_layout.addRow(QLabel("Usuario Instagram:"), self.input_ig_user)

        self.input_ig_pass = QLineEdit()
        self.input_ig_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.input_ig_pass.setPlaceholderText("Contraseña de la cuenta (Opcional)")
        form_layout.addRow(QLabel("Contraseña:"), self.input_ig_pass)

        self.input_video_keyword = QLineEdit()
        self.input_video_keyword.setPlaceholderText("Palabra clave a buscar en los videos de la cuenta (Reels)")
        form_layout.addRow(QLabel("Palabra Clave Video:"), self.input_video_keyword)

        self.spin_delay = QSpinBox()
        self.spin_delay.setRange(2, 60)
        self.spin_delay.setValue(5)
        self.spin_delay.setSuffix(" segundos")
        form_layout.addRow(QLabel("Retraso entre Cuentas:"), self.spin_delay)

        self.check_headless = QCheckBox("Ejecutar en Segundo Plano (Modo Invisible)")
        self.check_headless.setChecked(False)
        form_layout.addRow(QLabel("Navegador:"), self.check_headless)

        layout.addLayout(form_layout)

        # Boton Guardar Parametros
        self.btn_save_params = QPushButton("Guardar Parametros")
        self.btn_save_params.setStyleSheet("margin-top: 20px; font-size: 14px; padding: 12px;")
        self.btn_save_params.clicked.connect(self.saveParametersData)
        layout.addWidget(self.btn_save_params)

        layout.addStretch()
        self.tabs.addTab(tab, "Parametros")

        # Cargar parametros guardados en la BD
        self.loadParametersData()

    # --- PESTAÑA CUENTAS ---
    def initAccountsTab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(20, 20, 20, 20)

        # Formulario para registrar cuenta
        form_title = QLabel("Registrar Nueva Cuenta de Instagram")
        form_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #ffffff; margin-bottom: 10px;")
        layout.addWidget(form_title)

        form_layout = QHBoxLayout()
        form_layout.setSpacing(10)

        self.input_acc_name = QLineEdit()
        self.input_acc_name.setPlaceholderText("Nombre de cuenta (ej. nike)")
        
        self.input_acc_url = QLineEdit()
        self.input_acc_url.setPlaceholderText("URL (ej. https://instagram.com/nike)")
        
        self.input_acc_desc = QLineEdit()
        self.input_acc_desc.setPlaceholderText("Descripcion corta")

        self.btn_add_account = QPushButton("Agregar")
        self.btn_add_account.clicked.connect(self.addAccountData)

        form_layout.addWidget(self.input_acc_name, stretch=2)
        form_layout.addWidget(self.input_acc_url, stretch=3)
        form_layout.addWidget(self.input_acc_desc, stretch=3)
        form_layout.addWidget(self.btn_add_account, stretch=1)
        layout.addLayout(form_layout)

        # Listado de cuentas registradas
        list_title = QLabel("Cuentas Monitoreadas:")
        list_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #ffffff; margin-top: 15px; margin-bottom: 5px;")
        layout.addWidget(list_title)

        self.table_accounts = QTableWidget(0, 4)
        self.table_accounts.setHorizontalHeaderLabels(["Nombre Cuenta", "Enlace Perfil", "Descripcion", "Accion"])
        self.table_accounts.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table_accounts)

        self.tabs.addTab(tab, "Cuentas")

        # Cargar cuentas en la tabla
        self.loadAccountsData()

    # --- LOGICA DE DATOS Y EVENTOS ---

    def loadParametersData(self):
        """
        Carga los parametros desde la base de datos a los inputs visuales.
        """
        self.input_ig_user.setText(self.db.getParameter("ig_username", ""))
        self.input_ig_pass.setText(self.db.getParameter("ig_password", ""))
        self.input_video_keyword.setText(self.db.getParameter("video_keyword", ""))
        self.spin_delay.setValue(int(self.db.getParameter("delay_seconds", "5")))
        self.check_headless.setChecked(self.db.getParameter("headless_mode", "True") == "True")

    def saveParametersData(self):
        """
        Guarda los parametros ingresados en la base de datos.
        """
        self.db.saveParameter("ig_username", self.input_ig_user.text().strip())
        self.db.saveParameter("ig_password", self.input_ig_pass.text().strip())
        self.db.saveParameter("video_keyword", self.input_video_keyword.text().strip())
        self.db.saveParameter("delay_seconds", str(self.spin_delay.value()))
        self.db.saveParameter("headless_mode", str(self.check_headless.isChecked()))
        
        QMessageBox.information(self, "Configuracion", "Parametros guardados con exito.")

    def loadAccountsData(self):
        """
        Refresca la lista de cuentas monitoreadas en la tabla de la pestaña de Cuentas.
        """
        accounts = self.db.getAccounts()
        self.table_accounts.setRowCount(len(accounts))

        for row_idx, account in enumerate(accounts):
            acc_id = account["id"]
            
            # Nombre de cuenta
            self.table_accounts.setItem(row_idx, 0, QTableWidgetItem(account["username"]))
            # URL
            self.table_accounts.setItem(row_idx, 1, QTableWidgetItem(account["url"]))
            # Descripcion
            self.table_accounts.setItem(row_idx, 2, QTableWidgetItem(account["description"]))

            # Boton Eliminar
            btn_delete = QPushButton("Eliminar")
            btn_delete.setStyleSheet("background-color: #ef4444; padding: 4px 8px; font-size: 11px;")
            # Usar una clausura adecuada para pasar el ID correcto
            btn_delete.clicked.connect(lambda checked, aid=acc_id: self.deleteAccountData(aid))
            self.table_accounts.setCellWidget(row_idx, 3, btn_delete)

        # Actualizar tambien la tarjeta del total de cuentas en el Dashboard
        self.card_accounts.value_label.setText(str(len(accounts)))

    def addAccountData(self):
        """
        Registra una nueva cuenta en la base de datos y actualiza la tabla.
        """
        username = self.input_acc_name.text().strip()
        url = self.input_acc_url.text().strip()
        description = self.input_acc_desc.text().strip()

        if not username or not url:
            QMessageBox.warning(self, "Registro", "Por favor, completa al menos el nombre de usuario y la URL.")
            return

        success = self.db.addAccount(username, url, description)
        if success:
            self.input_acc_name.clear()
            self.input_acc_url.clear()
            self.input_acc_desc.clear()
            self.loadAccountsData()
        else:
            QMessageBox.critical(self, "Error", "La cuenta ya existe en la base de datos o tiene un formato no valido.")

    def deleteAccountData(self, account_id):
        """
        Elimina una cuenta de la lista de monitoreo.
        :param account_id identificador de la cuenta a eliminar
        """
        reply = QMessageBox.question(
            self, "Confirmar eliminacion", "¿Seguro que deseas eliminar esta cuenta del monitoreo?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.deleteAccount(account_id)
            self.loadAccountsData()

    def updateDashboardStats(self):
        """
        Obtiene los datos actualizados de la base de datos y refresca la interfaz del Dashboard.
        """
        stats = self.db.getDashboardStats()
        
        # Actualizar Tarjetas
        self.card_queries.value_label.setText(str(stats["daily_queries"]))
        self.card_readings.value_label.setText(str(stats["successful_readings"]))
        
        # Cargar historial en la tabla
        history = stats["recent_history"]
        self.table_history.setRowCount(len(history))
        
        for row_idx, log in enumerate(history):
            date_time_parts = log["date"].split(" ") if log["date"] else ["", ""]
            date_part = date_time_parts[0]
            time_part = date_time_parts[1] if len(date_time_parts) > 1 else ""

            self.table_history.setItem(row_idx, 0, QTableWidgetItem(log["username"] if log["username"] else "Desconocido"))
            self.table_history.setItem(row_idx, 1, QTableWidgetItem(date_part))
            self.table_history.setItem(row_idx, 2, QTableWidgetItem(time_part))
            self.table_history.setItem(row_idx, 3, QTableWidgetItem(str(log["followers_count"])))
            self.table_history.setItem(row_idx, 4, QTableWidgetItem(str(log["following_count"])))
            self.table_history.setItem(row_idx, 5, QTableWidgetItem(str(log["posts_count"])))

    def filterHistoryTable(self):
        """
        Filtra localmente las filas del historial por cuenta, fecha y hora.
        """
        filter_acc = self.filter_acc_input.text().lower().strip()
        filter_date = self.filter_date_input.text().lower().strip()
        filter_time = self.filter_time_input.text().lower().strip()
        
        for row in range(self.table_history.rowCount()):
            acc_item = self.table_history.item(row, 0)
            date_item = self.table_history.item(row, 1)
            time_item = self.table_history.item(row, 2)
            
            acc_val = acc_item.text().lower() if acc_item else ""
            date_val = date_item.text().lower() if date_item else ""
            time_val = time_item.text().lower() if time_item else ""
            
            match_acc = filter_acc in acc_val
            match_date = filter_date in date_val
            match_time = filter_time in time_val
            
            if match_acc and match_date and match_time:
                self.table_history.setRowHidden(row, False)
            else:
                self.table_history.setRowHidden(row, True)

    def clearHistoryData(self):
        """
        Elimina todo el historial del log de scraping de la base de datos tras confirmacion.
        """
        reply = QMessageBox.question(
            self, "Confirmar Limpieza", "¿Seguro que deseas eliminar permanentemente todo el historial de consultas de la base de datos?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.clearScrapingHistory()
            self.updateDashboardStats()
            QMessageBox.information(self, "Limpieza", "El historial ha sido eliminado.")

    # --- MANEJO DEL HILO DE SCRAPING ---

    def logToConsole(self, text):
        """
        Escribe una linea en la consola del Dashboard.
        :param text mensaje a registrar
        """
        self.console.append(text)
        # Desplazar al final
        self.console.ensureCursorVisible()

    def startScrapingProcess(self):
        """
        Configura e inicia el hilo secundario del scraper.
        """
        if self.worker and self.worker.isRunning():
            QMessageBox.warning(self, "Ejecucion", "Ya hay un proceso de scraping ejecutandose.")
            return

        self.console.clear()
        self.btn_run.setEnabled(False)
        
        # Inicializar barra de carga y estimaciones
        self.scrape_start_time = time.time()
        self.progress_bar.setValue(0)
        self.lbl_progress_status.setText("Iniciando navegador...")
        self.lbl_eta.setText("Tiempo restante estimado: calculando...")

        # Cargar configuraciones del scraper
        headless = self.check_headless.isChecked()
        username = self.input_ig_user.text().strip()
        password = self.input_ig_pass.text().strip()
        video_title = self.input_video_keyword.text().strip()
        delay = self.spin_delay.value()

        # Inicializar el worker
        self.worker = ScrapeWorker(
            db_manager=self.db,
            headless=headless,
            username=username,
            password=password,
            video_title=video_title,
            delay=delay
        )

        # Conectar señales
        self.worker.logSignal.connect(self.logToConsole)
        self.worker.statsUpdatedSignal.connect(self.updateDashboardStats)
        self.worker.progressSignal.connect(self.updateProgressInfo)
        self.worker.finishedSignal.connect(self.onScrapingProcessFinished)

        # Iniciar hilo
        self.worker.start()

    def updateProgressInfo(self, index, total, username):
        """
        Actualiza la barra de carga, la cuenta procesada y el tiempo estimado restante.
        """
        if total == 0:
            return
            
        # Calcular porcentaje
        percentage = int((index / total) * 100)
        self.progress_bar.setValue(percentage)
        
        if username == "Completado":
            self.lbl_progress_status.setText("Proceso completado con éxito.")
            self.lbl_eta.setText("Tiempo restante estimado: 0s")
            return
            
        self.lbl_progress_status.setText(f"Analizando cuenta [{index + 1}/{total}]: {username}")
        
        # Calcular tiempo estimado
        delay = self.spin_delay.value()
        estimated_seconds_per_account = delay + 8 
        
        if index > 0 and hasattr(self, 'scrape_start_time'):
            elapsed = time.time() - self.scrape_start_time
            avg_time = elapsed / index
            remaining_accounts = total - index
            remaining_seconds = int(avg_time * remaining_accounts)
        else:
            remaining_accounts = total - index
            remaining_seconds = int(estimated_seconds_per_account * remaining_accounts)
            
        if remaining_seconds >= 60:
            mins = remaining_seconds // 60
            secs = remaining_seconds % 60
            self.lbl_eta.setText(f"Tiempo restante estimado: {mins}m {secs}s")
        else:
            self.lbl_eta.setText(f"Tiempo restante estimado: {remaining_seconds}s")

    def onScrapingProcessFinished(self):
        """
        Habilita la interfaz grafica nuevamente al concluir el scraping.
        """
        self.btn_run.setEnabled(True)
        self.progress_bar.setValue(100)
        self.lbl_progress_status.setText("Proceso de scraping finalizado.")
        self.lbl_eta.setText("Tiempo restante estimado: 0s")
        self.updateDashboardStats()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Ajustar fuente global por defecto
    default_font = QFont("Segoe UI", 10)
    app.setFont(default_font)
    
    window = InstagramScraperApp()
    window.show()
    sys.exit(app.exec())
