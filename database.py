import sqlite3
from datetime import datetime
from contextlib import contextmanager

class DatabaseManager:
    """
    Clase para gestionar la conexion y operaciones con la base de datos SQLite.
    """

    def __init__(self, db_path="instagram_scraper.db"):
        self.db_path = db_path
        self.initDatabase()

    @contextmanager
    def getConnection(self):
        """
        Obtiene una conexion gestora a la base de datos que se cierra al finalizar.
        :return Connection objeto de conexion sqlite3
        """
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
        finally:
            connection.close()

    def initDatabase(self):
        """
        Inicializa las tablas de la base de datos si no existen.
        """
        with self.getConnection() as conn:
            cursor = conn.cursor()
            
            # Tabla de cuentas
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS accounts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    url TEXT NOT NULL,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Tabla de parametros
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS parameters (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)

            # Tabla de historial de scraping
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS scraping_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_id INTEGER,
                    date TEXT NOT NULL,
                    followers_count INTEGER DEFAULT 0,
                    following_count INTEGER DEFAULT 0,
                    posts_count INTEGER DEFAULT 0,
                    video_title TEXT,
                    video_views INTEGER DEFAULT 0,
                    video_likes INTEGER DEFAULT 0,
                    video_comments INTEGER DEFAULT 0,
                    status TEXT NOT NULL,
                    is_active INTEGER DEFAULT 1,
                    FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE CASCADE
                )
            """)
            conn.commit()
            
            # Intentar agregar la columna is_active por si la base de datos ya existia
            try:
                cursor.execute("ALTER TABLE scraping_history ADD COLUMN is_active INTEGER DEFAULT 1")
                conn.commit()
            except sqlite3.OperationalError:
                pass

    def addAccount(self, username, url, description):
        """
        Registra una nueva cuenta en la base de datos.
        :param username nombre del usuario de Instagram
        :param url direccion web del perfil
        :param description descripcion de la cuenta
        :return bool True si se registro con exito, False de lo contrario
        """
        try:
            with self.getConnection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO accounts (username, url, description) VALUES (?, ?, ?)",
                    (username, url, description)
                )
                conn.commit()
                return True
        except sqlite3.IntegrityError:
            return False

    def accountExists(self, username, url):
        """
        Verifica si ya existe una cuenta registrada con el mismo username O la misma URL.
        :param username nombre de usuario
        :param url enlace del perfil
        :return bool True si existe en la BD, False si no existe
        """
        if not username or not url:
            return False

        with self.getConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id FROM accounts WHERE LOWER(username) = LOWER(?) OR LOWER(url) = LOWER(?)",
                (username.strip(), url.strip())
            )
            return cursor.fetchone() is not None

    def deleteAccount(self, account_id):
        """
        Elimina una cuenta registrada de la base de datos.
        :param account_id identificador unico de la cuenta
        :return bool True si se elimino con exito
        """
        with self.getConnection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM accounts WHERE id = ?", (account_id,))
            conn.commit()
            return True

    def getAccounts(self, search_term=None):
        """
        Obtiene la lista de todas las cuentas registradas con opción de filtrado por coincidencia / similitud.
        :param search_term término opcional de búsqueda
        :return list lista de diccionarios con la información de las cuentas
        """
        query = "SELECT * FROM accounts"
        params = []

        if search_term and search_term.strip():
            term = f"%{search_term.strip()}%"
            query += " WHERE username LIKE ? OR description LIKE ? OR url LIKE ?"
            params.extend([term, term, term])

        query += " ORDER BY username ASC"

        with self.getConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def saveParameter(self, key, value):
        """
        Guarda o actualiza un parametro de configuracion.
        :param key clave del parametro
        :param value valor a almacenar
        """
        with self.getConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR REPLACE INTO parameters (key, value) VALUES (?, ?)",
                (key, str(value))
            )
            conn.commit()

    def getParameter(self, key, default_value=""):
        """
        Obtiene el valor de un parametro de configuracion.
        :param key clave del parametro a consultar
        :param default_value valor retornado en caso de no existir la clave
        :return str valor del parametro
        """
        with self.getConnection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT value FROM parameters WHERE key = ?", (key,))
            row = cursor.fetchone()
            return row["value"] if row else default_value

    def addScrapingLog(self, account_id, followers_count, following_count, posts_count, video_title, video_views, video_likes, video_comments, status):
        """
        Registra una consulta en el historial de scraping.
        :param account_id identificador de la cuenta consultada
        :param followers_count numero de seguidores
        :param following_count numero de seguidos
        :param posts_count numero de publicaciones
        :param video_title titulo del video analizado
        :param video_views numero de reproducciones estimadas
        :param video_likes numero de me gusta estimados
        :param video_comments numero de comentarios estimados
        :param status estado de la operacion ('success' o 'failed')
        """
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.getConnection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO scraping_history (
                    account_id, date, followers_count, following_count, posts_count,
                    video_title, video_views, video_likes, video_comments, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                account_id, now_str, followers_count, following_count, posts_count,
                video_title, video_views, video_likes, video_comments, status
            ))
            conn.commit()

    def getDashboardStats(self):
        """
        Obtiene las estadisticas necesarias para mostrar en el dashboard.
        :return dict diccionario con los datos agregados del dashboard
        """
        today_str = datetime.now().strftime("%Y-%m-%d")
        stats = {
            "daily_queries": 0,
            "total_accounts_seen": 0,
            "successful_readings": 0,
            "recent_history": []
        }
        
        with self.getConnection() as conn:
            cursor = conn.cursor()
            
            # Consultas del dia de hoy (totales: exitosas y fallidas)
            cursor.execute("SELECT COUNT(*) as total FROM scraping_history WHERE date(date) = ? AND is_active = 1", (today_str,))
            row = cursor.fetchone()
            stats["daily_queries"] = row["total"] if row else 0

            # Cantidad de cuentas unicas vistas (exitosas) a lo largo de la historia
            cursor.execute("SELECT COUNT(DISTINCT account_id) as total FROM scraping_history WHERE status = 'success' AND is_active = 1")
            row = cursor.fetchone()
            stats["total_accounts_seen"] = row["total"] if row else 0

            # Lecturas exitosas hoy
            cursor.execute("SELECT COUNT(*) as total FROM scraping_history WHERE date(date) = ? AND status = 'success' AND is_active = 1", (today_str,))
            row = cursor.fetchone()
            stats["successful_readings"] = row["total"] if row else 0

            # Historial reciente de consultas (ultimas 10)
            cursor.execute("""
                SELECT h.*, a.username 
                FROM scraping_history h 
                LEFT JOIN accounts a ON h.account_id = a.id 
                WHERE h.is_active = 1
                ORDER BY h.id DESC 
                LIMIT 10
            """)
            rows = cursor.fetchall()
            stats["recent_history"] = [dict(row) for row in rows]

        return stats

    def clearScrapingHistory(self):
        """
        Marca todos los registros de la tabla scraping_history como inactivos (borrado logico).
        :return bool True si se actualizo con exito
        """
        with self.getConnection() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE scraping_history SET is_active = 0")
            conn.commit()
            return True

    def getFollowersHistoryFiltered(self, start_date=None, end_date=None, account_id=None):
        """
        Obtiene el historial de seguidores filtrado por rango de fechas y opcionalmente por cuenta.
        :param start_date fecha inicial ('YYYY-MM-DD')
        :param end_date fecha final ('YYYY-MM-DD')
        :param account_id identificador opcional de la cuenta
        :return list lista de diccionarios con fecha, username, followers_count y status
        """
        query = """
            SELECT h.id, h.date, h.followers_count, h.status, a.username, a.id as account_id
            FROM scraping_history h
            LEFT JOIN accounts a ON h.account_id = a.id
            WHERE h.is_active = 1 AND h.status = 'success'
        """
        params = []

        if start_date:
            query += " AND date(h.date) >= date(?)"
            params.append(start_date)

        if end_date:
            query += " AND date(h.date) <= date(?)"
            params.append(end_date)

        if account_id:
            query += " AND h.account_id = ?"
            params.append(account_id)

        query += " ORDER BY h.id ASC"

        with self.getConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def getExtendedScrapingHistory(self, search_term=None, status_filter=None):
        """
        Obtiene el historial completo de scraping con opciones de filtrado.
        :param search_term término de búsqueda por nombre de cuenta
        :param status_filter filtro de estado ('success', 'failed' o 'all')
        :return list lista de diccionarios con el historial de scraping
        """
        query = """
            SELECT h.id, h.date, h.followers_count, h.following_count, h.posts_count, h.status, a.username
            FROM scraping_history h
            LEFT JOIN accounts a ON h.account_id = a.id
            WHERE h.is_active = 1
        """
        params = []

        if search_term:
            query += " AND a.username LIKE ?"
            params.append(f"%{search_term}%")

        if status_filter and status_filter.lower() != "all":
            query += " AND h.status = ?"
            params.append(status_filter.lower())

        query += " ORDER BY h.id DESC"

        with self.getConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def getDailyFollowersHistory(self, start_date=None, end_date=None, account_id=None, search_term=None):
        """
        Obtiene el historial de seguidores consolidado por día único.
        Si account_id es None (Todas las cuentas), calcula la SUMA TOTAL de seguidores por día.
        Si account_id tiene valor, filtra la serie específica de esa cuenta.
        Soporta filtro por similitud en search_term.
        """
        if account_id:
            query = """
                SELECT h.id, date(h.date) as date, h.followers_count, h.status, a.username, a.id as account_id
                FROM scraping_history h
                INNER JOIN (
                    SELECT MAX(id) as max_id
                    FROM scraping_history
                    WHERE is_active = 1 AND status = 'success' AND account_id = ?
                    GROUP BY date(date), account_id
                ) latest ON h.id = latest.max_id
                LEFT JOIN accounts a ON h.account_id = a.id
                WHERE h.is_active = 1 AND h.status = 'success'
            """
            params = [account_id]
            if start_date:
                query += " AND date(h.date) >= date(?)"
                params.append(start_date)
            if end_date:
                query += " AND date(h.date) <= date(?)"
                params.append(end_date)
            query += " ORDER BY date(h.date) ASC"
        else:
            # Todas las cuentas (o filtro por similitud): agrupar por día y sumar la última lectura diaria
            query = """
                SELECT 
                    sub.day_date as date,
                    SUM(sub.followers_count) as followers_count,
                    'Todas las Cuentas' as username,
                    0 as account_id
                FROM (
                    SELECT 
                        date(h.date) as day_date,
                        h.followers_count
                    FROM scraping_history h
                    INNER JOIN (
                        SELECT MAX(id) as max_id
                        FROM scraping_history
                        WHERE is_active = 1 AND status = 'success'
                        GROUP BY date(date), account_id
                    ) latest ON h.id = latest.max_id
                    LEFT JOIN accounts a ON h.account_id = a.id
                    WHERE h.is_active = 1 AND h.status = 'success'
            """
            params = []
            if search_term and search_term.strip():
                term = f"%{search_term.strip()}%"
                query += " AND (a.username LIKE ? OR a.description LIKE ?)"
                params.extend([term, term])

            if start_date:
                query += " AND date(h.date) >= date(?)"
                params.append(start_date)
            if end_date:
                query += " AND date(h.date) <= date(?)"
                params.append(end_date)

            query += """
                ) sub
                GROUP BY sub.day_date
                ORDER BY sub.day_date ASC
            """

        with self.getConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
