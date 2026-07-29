import flet as ft

def create_metric_card(title: str, value: str, percentage_text: str = "", style_type: str = "indigo") -> ft.Container:
    """
    Crea una tarjeta de métrica Flet con degradado de colores atenuados, bordes y badge de porcentaje.
    """
    styles = {
        "indigo": {
            "start_color": "#1e1b4d",
            "end_color": "#311042",
            "border_color": "#7c3aed",
            "badge_text": "#a78bfa",
            "badge_bg": "#2e1065"
        },
        "sky": {
            "start_color": "#062f4f",
            "end_color": "#0b3c5d",
            "border_color": "#0ea5e9",
            "badge_text": "#38bdf8",
            "badge_bg": "#0c4a6e"
        },
        "emerald": {
            "start_color": "#064e3b",
            "end_color": "#022c22",
            "border_color": "#10b981",
            "badge_text": "#34d399",
            "badge_bg": "#065f46"
        },
        "amber": {
            "start_color": "#2c2416",
            "end_color": "#1c1917",
            "border_color": "#f59e0b",
            "badge_text": "#fbbf24",
            "badge_bg": "#451a03"
        }
    }

    st = styles.get(style_type, styles["indigo"])

    lbl_title = ft.Text(title, size=11, color="#a1a1aa", weight=ft.FontWeight.BOLD)
    lbl_val = ft.Text(value, size=20, color="#ffffff", weight=ft.FontWeight.BOLD)
    lbl_pct = ft.Text(percentage_text, size=10, color=st["badge_text"], weight=ft.FontWeight.BOLD)

    badge_container = ft.Container(
        content=lbl_pct,
        bgcolor=st["badge_bg"],
        padding=ft.Padding(6, 2, 6, 2),
        border_radius=4
    )

    card_container = ft.Container(
        content=ft.Column(
            controls=[
                lbl_title,
                ft.Row(
                    controls=[lbl_val, badge_container],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER
                )
            ],
            spacing=4,
            tight=True
        ),
        gradient=ft.LinearGradient(
            begin=ft.Alignment(-1, -1),
            end=ft.Alignment(1, 1),
            colors=[st["start_color"], st["end_color"]]
        ),
        border=ft.Border.all(1, st["border_color"]),
        border_radius=8,
        padding=10,
        expand=True
    )

    card_container.lbl_val = lbl_val
    card_container.lbl_pct = lbl_pct
    return card_container
