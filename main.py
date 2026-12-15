import sys
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QComboBox, QSpinBox, QCheckBox, QLineEdit,
    QProgressBar, QTextEdit, QGroupBox, QFileDialog, QFormLayout
)
from PySide6.QtCore import Qt
from themes import THEMES


class OCRRomaniaProWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("OCR România Pro - Procesare Locală PDF")
        self.resize(850, 650)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(12)
        main_layout.setContentsMargins(16, 16, 16, 16)

        # --- Bara superioară: Titlu și Selector Temă ---
        header_layout = QHBoxLayout()
        title_label = QLabel("OCR România Pro")
        title_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        header_layout.addWidget(title_label)
        header_layout.addStretch()

        theme_label = QLabel("Temă interfață:")
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(list(THEMES.keys()))
        self.theme_combo.currentTextChanged.connect(self.apply_theme)
        header_layout.addWidget(theme_label)
        header_layout.addWidget(self.theme_combo)
        main_layout.addLayout(header_layout)

        # --- Secțiunea 1: Fișier Sursă & Checkpoint ---
        file_group = QGroupBox("1. Document PDF & Reluare Progres (Checkpoint)")
        file_layout = QVBoxLayout(file_group)

        path_row = QHBoxLayout()
        self.file_path_edit = QLineEdit()
        self.file_path_edit.setPlaceholderText("Selectați fișierul PDF (ex. 1.000+ pagini)...")
        browse_btn = QPushButton("Răsfoiește PDF...")
        browse_btn.clicked.connect(self.select_pdf)
        path_row.addWidget(self.file_path_edit)
        path_row.addWidget(browse_btn)
        file_layout.addLayout(path_row)

        self.checkpoint_chk = QCheckBox("Activează salvare checkpoint JSON (permite reluarea după întrerupere)")
        self.checkpoint_chk.setChecked(True)
        file_layout.addWidget(self.checkpoint_chk)
        main_layout.addWidget(file_group)

        # --- Secțiunea 2: Configurare Motor OCR & Export ---
        settings_row = QHBoxLayout()

        # Configurare Motor
        engine_group = QGroupBox("2. Motor OCR & Calitate")
        engine_form = QFormLayout(engine_group)

        self.engine_combo = QComboBox()
        self.engine_combo.addItems([
            "RapidOCR + ONNX Runtime (PP-OCRv6 - ro)",
            "Tesseract 5 (ron)"
        ])
        self.engine_combo.currentIndexChanged.connect(self.update_profile_options)

        self.profile_combo = QComboBox()
        self.dpi_spin = QSpinBox()
        self.dpi_spin.setRange(72, 600)
        self.dpi_spin.setValue(300)
        self.dpi_spin.setSuffix(" DPI")

        engine_form.addRow("Motor OCR:", self.engine_combo)
        engine_form.addRow("Profil / Model:", self.profile_combo)
        engine_form.addRow("Rezoluție rasterizare:", self.dpi_spin)
        settings_row.addWidget(engine_group, 2)

        # Formate Export
        export_group = QGroupBox("3. Formate de Export")
        export_layout = QVBoxLayout(export_group)
        self.exp_pdf = QCheckBox("PDF Căutabil (strat text)")
        self.exp_pdf.setChecked(True)
        self.exp_docx = QCheckBox("Document Word (.docx)")
        self.exp_txt = QCheckBox("Text Simplu (.txt)")
        self.exp_report = QCheckBox("Raport pagini nereușite (.json)")
        self.exp_report.setChecked(True)

        export_layout.addWidget(self.exp_pdf)
        export_layout.addWidget(self.exp_docx)
        export_layout.addWidget(self.exp_txt)
        export_layout.addWidget(self.exp_report)
        settings_row.addWidget(export_group, 1)

        main_layout.addLayout(settings_row)

        # --- Secțiunea 4: Control & Progres ---
        progress_group = QGroupBox("4. Execuție și Jurnal Procesare")
        progress_layout = QVBoxLayout(progress_group)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("%v / %m pagini (%p%)")
        progress_layout.addWidget(self.progress_bar)

        self.log_console = QTextEdit()
        self.log_console.setReadOnly(True)
        self.log_console.setPlaceholderText("Jurnalul de procesare pagină cu pagină va apărea aici...")
        progress_layout.addWidget(self.log_console)

        btn_row = QHBoxLayout()
        self.start_btn = QPushButton("▶ Pornește Procesarea")
        self.start_btn.setObjectName("primaryBtn")
        self.start_btn.clicked.connect(self.start_processing)

        self.cancel_btn = QPushButton("■ Anulare Cooperativă")
        self.cancel_btn.setObjectName("dangerBtn")
        self.cancel_btn.setEnabled(False)

        btn_row.addStretch()
        btn_row.addWidget(self.cancel_btn)
        btn_row.addWidget(self.start_btn)
        progress_layout.addLayout(btn_row)

        main_layout.addWidget(progress_group)

        # Inițializare stări
        self.update_profile_options()
        self.apply_theme(self.theme_combo.currentText())

    def apply_theme(self, theme_name: str):
        self.setStyleSheet(THEMES.get(theme_name, ""))

    def update_profile_options(self):
        self.profile_combo.clear()
        if "RapidOCR" in self.engine_combo.currentText():
            self.profile_combo.addItems(["Rapid (PP-OCRv6 Tiny)", "Precizie (PP-OCRv6 Small)"])
        else:
            self.profile_combo.addItems(["tessdata_fast (Rapid)", "tessdata_best (Precizie)"])
        self.log_console.append("[INFO] Schimbarea motorului va invalida checkpoint-urile incompatibile.")

    def select_pdf(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Selectează PDF", "", "Fișiere PDF (*.pdf)")
        if file_name:
            self.file_path_edit.setText(file_name)
            self.log_console.append(f"[FIȘIER] Încărcat: {file_name}")

    def start_processing(self):
        # Aici se conectează worker-ul din ocr_engine.py (QThread)
        self.log_console.append(f"[START] Motor: {self.engine_combo.currentText()} | {self.profile_combo.currentText()} | {self.dpi_spin.value()} DPI")
        self.start_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = OCRRomaniaProWindow()
    window.show()
    sys.exit(app.exec())
