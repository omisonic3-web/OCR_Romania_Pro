THEMES = {
    "Întunecat (Dark)": """
        QMainWindow, QWidget {
            background-color: #121212;
            color: #e0e0e0;
            font-family: 'Segoe UI', sans-serif;
            font-size: 13px;
        }
        QGroupBox {
            border: 1px solid #2d2d2d;
            border-radius: 6px;
            margin-top: 12px;
            padding-top: 10px;
            font-weight: bold;
            color: #90caf9;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px;
        }
        QPushButton {
            background-color: #1e1e1e;
            border: 1px solid #3a3a3a;
            border-radius: 5px;
            padding: 6px 14px;
            color: #ffffff;
        }
        QPushButton:hover {
            background-color: #2c2c2c;
            border-color: #555555;
        }
        QPushButton#primaryBtn {
            background-color: #1976d2;
            border: none;
            font-weight: bold;
        }
        QPushButton#primaryBtn:hover {
            background-color: #1565c0;
        }
        QPushButton#dangerBtn {
            background-color: #c62828;
            border: none;
        }
        QComboBox, QSpinBox, QLineEdit {
            background-color: #1e1e1e;
            border: 1px solid #3a3a3a;
            border-radius: 4px;
            padding: 5px;
            color: #ffffff;
        }
        QProgressBar {
            border: 1px solid #3a3a3a;
            border-radius: 5px;
            text-align: center;
            background-color: #1e1e1e;
            height: 22px;
        }
        QProgressBar::chunk {
            background-color: #2e7d32;
            border-radius: 4px;
        }
        QTextEdit {
            background-color: #0d0d0d;
            border: 1px solid #2d2d2d;
            border-radius: 4px;
            font-family: 'Consolas', monospace;
            font-size: 12px;
            color: #a5d6a7;
        }
    """,

    "Luminos (Light)": """
        QMainWindow, QWidget {
            background-color: #f5f7fa;
            color: #212529;
            font-family: 'Segoe UI', sans-serif;
            font-size: 13px;
        }
        QGroupBox {
            border: 1px solid #dce1e7;
            border-radius: 6px;
            margin-top: 12px;
            padding-top: 10px;
            font-weight: bold;
            color: #0d47a1;
            background-color: #ffffff;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px;
        }
        QPushButton {
            background-color: #ffffff;
            border: 1px solid #ced4da;
            border-radius: 5px;
            padding: 6px 14px;
            color: #212529;
        }
        QPushButton:hover {
            background-color: #e9ecef;
        }
        QPushButton#primaryBtn {
            background-color: #0d6efd;
            border: none;
            color: #ffffff;
            font-weight: bold;
        }
        QPushButton#primaryBtn:hover {
            background-color: #0b5ed7;
        }
        QPushButton#dangerBtn {
            background-color: #dc3545;
            border: none;
            color: #ffffff;
        }
        QComboBox, QSpinBox, QLineEdit {
            background-color: #ffffff;
            border: 1px solid #ced4da;
            border-radius: 4px;
            padding: 5px;
            color: #212529;
        }
        QProgressBar {
            border: 1px solid #ced4da;
            border-radius: 5px;
            text-align: center;
            background-color: #e9ecef;
            height: 22px;
        }
        QProgressBar::chunk {
            background-color: #198754;
            border-radius: 4px;
        }
        QTextEdit {
            background-color: #ffffff;
            border: 1px solid #ced4da;
            border-radius: 4px;
            font-family: 'Consolas', monospace;
            font-size: 12px;
            color: #1e293b;
        }
    """,

    "Contrast Ridicat": """
        QMainWindow, QWidget {
            background-color: #000000;
            color: #ffffff;
            font-family: 'Segoe UI', sans-serif;
            font-size: 14px;
        }
        QGroupBox {
            border: 2px solid #ffff00;
            border-radius: 4px;
            margin-top: 14px;
            padding-top: 10px;
            font-weight: bold;
            color: #ffff00;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px;
        }
        QPushButton {
            background-color: #000000;
            border: 2px solid #ffffff;
            border-radius: 4px;
            padding: 6px 14px;
            color: #ffffff;
            font-weight: bold;
        }
        QPushButton:hover {
            background-color: #ffff00;
            color: #000000;
        }
        QPushButton#primaryBtn {
            background-color: #00ffff;
            border: 2px solid #00ffff;
            color: #000000;
        }
        QPushButton#dangerBtn {
            background-color: #ff0000;
            border: 2px solid #ffffff;
            color: #ffffff;
        }
        QComboBox, QSpinBox, QLineEdit {
            background-color: #000000;
            border: 2px solid #ffffff;
            padding: 5px;
            color: #ffff00;
        }
        QProgressBar {
            border: 2px solid #ffffff;
            text-align: center;
            background-color: #000000;
            color: #ffffff;
            height: 24px;
        }
        QProgressBar::chunk {
            background-color: #00ff00;
        }
        QTextEdit {
            background-color: #000000;
            border: 2px solid #00ffff;
            font-family: 'Consolas', monospace;
            font-size: 13px;
            color: #00ff00;
        }
    """,

    "Albastru Ardezie (Slate)": """
        QMainWindow, QWidget {
            background-color: #0f172a;
            color: #f8fafc;
            font-family: 'Segoe UI', sans-serif;
            font-size: 13px;
        }
        QGroupBox {
            border: 1px solid #334155;
            border-radius: 6px;
            margin-top: 12px;
            padding-top: 10px;
            font-weight: bold;
            color: #38bdf8;
            background-color: #1e293b;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px;
        }
        QPushButton {
            background-color: #334155;
            border: 1px solid #475569;
            border-radius: 5px;
            padding: 6px 14px;
            color: #f8fafc;
        }
        QPushButton:hover {
            background-color: #475569;
        }
        QPushButton#primaryBtn {
            background-color: #0284c7;
            border: none;
            font-weight: bold;
        }
        QPushButton#primaryBtn:hover {
            background-color: #0369a1;
        }
        QPushButton#dangerBtn {
            background-color: #e11d48;
            border: none;
        }
        QComboBox, QSpinBox, QLineEdit {
            background-color: #0f172a;
            border: 1px solid #475569;
            border-radius: 4px;
            padding: 5px;
            color: #f8fafc;
        }
        QProgressBar {
            border: 1px solid #475569;
            border-radius: 5px;
            text-align: center;
            background-color: #0f172a;
            height: 22px;
        }
        QProgressBar::chunk {
            background-color: #0ea5e9;
            border-radius: 4px;
        }
        QTextEdit {
            background-color: #020617;
            border: 1px solid #334155;
            border-radius: 4px;
            font-family: 'Consolas', monospace;
            font-size: 12px;
            color: #7dd3fc;
        }
    """
}
