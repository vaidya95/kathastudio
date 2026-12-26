def stylesheet(dark):
    bg, panel, ink, line, accent = (
        ("#111621", "#1c2332", "#eef2ff", "#384257", "#6755d8") if dark else
        ("#f3f5fb", "#ffffff", "#222943", "#dce0ef", "#5946c6")
    )
    return f"""
    QWidget {{ color:{ink}; font:10pt 'Segoe UI'; }}
    QMainWindow, QDialog, QMessageBox {{ background:{bg}; }}
    QListWidget, QPlainTextEdit, QComboBox, QLineEdit, QSpinBox, QComboBox QAbstractItemView,
    QLabel#preview {{ background:{panel}; border:1px solid {line}; border-radius:10px;
    padding:8px; selection-background-color:{accent}; selection-color:white; }}
    QListWidget::item {{ padding:9px; border-radius:6px; }}
    QListWidget::item:selected, QPushButton#primary {{ background:{accent}; color:white; }}
    QListWidget::item:disabled {{ color:#858ba1; }}
    QPushButton {{ background:{panel}; border:1px solid {line}; border-radius:8px;
    padding:9px 14px; font-weight:600; }}
    QPushButton:hover, QPushButton#primary:hover {{ border-color:#998bff; }}
    QPushButton:disabled {{ color:#858ba1; }}
    QLabel#title {{ font:700 20pt 'Segoe UI'; }}
    QLabel#brand {{ font:700 15pt 'Segoe UI'; color:{'#ad9eff' if dark else accent}; }}
    QPlainTextEdit {{ font:14pt 'Nirmala UI'; padding:16px; }}
    """
