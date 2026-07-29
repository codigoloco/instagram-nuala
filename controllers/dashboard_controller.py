from typing import Dict, Any, List
from database import DatabaseManager

class DashboardController:
    """
    Controlador MVC responsable de procesar y consolidar las métricas
    y datos de la vista Dashboard sin redundancias.
    """
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    def get_dashboard_summary(self, start_date: str, end_date: str, account_id: Any = None) -> Dict[str, Any]:
        """
        Obtiene las métricas consolidadas por día y la serie de tiempo para la gráfica.
        """
        stats = self.db.getDashboardStats()
        queries = stats["daily_queries"]
        readings = stats["successful_readings"]

        accounts = self.db.getAccounts()
        total_accounts = len(accounts)

        # Cálculo de tasas y porcentajes
        success_rate = (readings / queries * 100.0) if queries > 0 else 0.0
        active_rate = (readings / total_accounts * 100.0) if total_accounts > 0 else 0.0

        # Historial consolidado por día único
        daily_history = self.db.getDailyFollowersHistory(start_date=start_date, end_date=end_date, account_id=account_id)

        net_diff = 0
        pct_gain = 0.0
        if len(daily_history) >= 2:
            initial_followers = daily_history[0]["followers_count"]
            final_followers = daily_history[-1]["followers_count"]
            net_diff = final_followers - initial_followers
            if initial_followers > 0:
                pct_gain = (net_diff / initial_followers) * 100.0

        return {
            "queries": queries,
            "readings": readings,
            "success_rate": success_rate,
            "total_accounts": total_accounts,
            "active_rate": active_rate,
            "net_diff": net_diff,
            "pct_gain": pct_gain,
            "daily_history": daily_history,
            "accounts_list": accounts
        }
