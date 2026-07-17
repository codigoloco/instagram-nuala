import sqlite3
from datetime import datetime

class DatabaseManager:
    """
    Clase para gestionar la conexion y operaciones con la base de datos SQLite.
    """

    def __init__(self, db_path="instagram_scraper.db"):
        self.db_path = db_path
        self.initDatabase()

    def getConnection(self):
        """
        Obtiene una conexion a la base de datos.
        :return Connection objeto de conexion sqlite3
        """
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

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

    def getAccounts(self):
        """
        Obtiene la lista de todas las cuentas registradas.
        :return list lista de diccionarios con la informacion de las cuentas
        """
        with self.getConnection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM accounts ORDER BY username ASC")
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
