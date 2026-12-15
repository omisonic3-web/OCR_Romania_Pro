from __future__ import annotations

import sys
import traceback
from pathlib import Path

from PySide6.QtCore import QSettings, QThread, Signal
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QComboBox, QSpinBox, QCheckBox, QLineEdit,
    QProgressBar, QTextEdit, QGroupBox, QFileDialog, QFormLayout,
    QMessageBox
)

from ocr_engine import OCRJob, tesseract_status
from themes import THEMES

# Regression fixes: safe cooperative shutdown and tested TXT/checkpoint handling.


class OCRWorker(QThread):
    progress = Signal(int, int, str)
    log = Signal(str)
    done = Signal(str)
    failed = Signal(str)
    cancelled = Signal(str)

    def __init__(self, source, output_dir, dpi, profile, engine, exports, source_mode):
        super().__init__()
        self.job = OCRJob(
            Path(source),
            Path(output_dir),
            dpi=dpi,
            profile=profile,
            progress_cb=self.progress.emit,
            log_cb=self.log.emit,
            engine=engine,
            exports=exports,
            source_mode=source_mode,
        )

    def run(self):
        try:
            result = self.job.run()
            self.done.emit(str(result))
        except InterruptedError as exc:
            self.cancelled.emit(str(exc))
        except Exception:
            self.failed.emit(traceback.format_exc())

    def cancel(self):
        self.job.cancel()


class OCRRomaniaProWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings("OCRRomaniaPro", "OCRRomaniaPro")
        self.worker = None
        self.setWindowTitle("OCR România Pro - Procesare Locală PDF")
        icon_path = Path(__file__).resolve().parent / "assets" / "ocr-romania-pro.ico"
        if icon_path.is_file():
            self.setWindowIcon(QIcon(str(icon_path)))
        self.resize(960, 720)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(12)
        main_layout.setContentsMargins(18, 16, 18, 16)

        header_layout = QHBoxLayout()
        title_label = QLabel("OCR România Pro")
        title_label.setStyleSheet("font-size: 22px; font-weight: bold;")
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        header_layout.addWidget(QLabel("Temă interfață:"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(list(THEMES.keys()))
        saved_theme = self.settings.value("theme", "Întunecat (Dark)")
        if saved_theme in THEMES:
            self.theme_combo.setCurrentText(saved_theme)
        self.theme_combo.currentTextChanged.connect(self.apply_theme)
        header_layout.addWidget(self.theme_combo)
        main_layout.addLayout(header_layout)

        file_group = QGroupBox("1. Document PDF și dosar rezultate")
        file_layout = QVBoxLayout(file_group)
        source_row = QHBoxLayout()
        self.file_path_edit = QLineEdit()
        self.file_path_edit.setPlaceholderText("Selectați documentul PDF...")
        browse_source = QPushButton("Răsfoiește PDF...")
        browse_source.clicked.connect(self.select_pdf)
        source_row.addWidget(self.file_path_edit, 1)
        source_row.addWidget(browse_source)
        file_layout.addLayout(source_row)

        output_row = QHBoxLayout()
        self.output_path_edit = QLineEdit()
        self.output_path_edit.setPlaceholderText("Dosarul în care vor fi salvate rezultatele...")
        browse_output = QPushButton("Alege dosar...")
        browse_output.clicked.connect(self.select_output)
        output_row.addWidget(self.output_path_edit, 1)
        output_row.addWidget(browse_output)
        file_layout.addLayout(output_row)

        self.checkpoint_chk = QCheckBox(
            "Checkpoint JSON activ (reluare sigură după întrerupere)"
        )
        self.checkpoint_chk.setChecked(True)
        self.checkpoint_chk.setEnabled(False)
        self.checkpoint_chk.setToolTip(
            "Checkpoint-urile sunt obligatorii pentru procesarea sigură a PDF-urilor mari."
        )
        file_layout.addWidget(self.checkpoint_chk)
        main_layout.addWidget(file_group)

        settings_row = QHBoxLayout()
        engine_group = QGroupBox("2. Motor OCR și calitate")
        engine_form = QFormLayout(engine_group)
        self.engine_combo = QComboBox()
        self.engine_combo.addItem(
            "RapidOCR + ONNX Runtime (PP-OCRv6 - română)", "rapidocr"
        )
        self.engine_combo.addItem("Tesseract 5 (română)", "tesseract")
        tess_ok, tess_message = tesseract_status()
        tess_item = self.engine_combo.model().item(1)
        if not tess_ok:
            tess_item.setEnabled(False)
            tess_item.setToolTip(tess_message + " Motorul va fi activat automat când este disponibil.")
        else:
            tess_item.setToolTip(tess_message)
        self.engine_combo.currentIndexChanged.connect(self.update_profile_options)
        self.profile_combo = QComboBox()
        self.dpi_spin = QSpinBox()
        self.dpi_spin.setRange(72, 600)
        self.dpi_spin.setValue(300)
        self.dpi_spin.setSuffix(" DPI")
        engine_form.addRow("Motor OCR:", self.engine_combo)
        engine_form.addRow("Profil / Model:", self.profile_combo)
        engine_form.addRow("Rezoluție rasterizare:", self.dpi_spin)
        self.source_mode_combo = QComboBox()
        self.source_mode_combo.addItem("Automat (text existent + OCR)", "auto")
        self.source_mode_combo.addItem("Doar extragere text", "extract")
        self.source_mode_combo.addItem("Forțează OCR", "ocr")
        self.source_mode_combo.setToolTip(
            "Automat extrage textul selectabil și aplică OCR doar paginilor scanate."
        )
        engine_form.addRow("Procesare PDF:", self.source_mode_combo)
        settings_row.addWidget(engine_group, 2)

        export_group = QGroupBox("3. Formate de export")
        export_layout = QVBoxLayout(export_group)
        self.exp_pdf = QCheckBox("PDF căutabil (strat text)")
        self.exp_pdf.setChecked(True)
        self.exp_docx = QCheckBox("Document Word (.docx)")
        self.exp_docx.setChecked(True)
        self.exp_txt = QCheckBox("Text simplu (.txt)")
        self.exp_txt.setChecked(True)
        self.exp_report = QCheckBox("Raport pagini nereușite (.json)")
        self.exp_report.setChecked(True)
        for checkbox in (self.exp_pdf, self.exp_docx, self.exp_txt, self.exp_report):
            export_layout.addWidget(checkbox)
        settings_row.addWidget(export_group, 1)
        main_layout.addLayout(settings_row)

        progress_group = QGroupBox("4. Execuție și jurnal procesare")
        progress_layout = QVBoxLayout(progress_group)
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("%v / %m pagini (%p%)")
        progress_layout.addWidget(self.progress_bar)
        self.status_label = QLabel("Pregătit")
        progress_layout.addWidget(self.status_label)
        self.log_console = QTextEdit()
        self.log_console.setReadOnly(True)
        self.log_console.setPlaceholderText(
            "Jurnalul de procesare pagină cu pagină va apărea aici..."
        )
        progress_layout.addWidget(self.log_console, 1)

        button_row = QHBoxLayout()
        button_row.addStretch()
        self.cancel_btn = QPushButton("■ Anulare cooperativă")
        self.cancel_btn.setObjectName("dangerBtn")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.cancel_processing)
        self.start_btn = QPushButton("▶ Pornește procesarea")
        self.start_btn.setObjectName("primaryBtn")
        self.start_btn.clicked.connect(self.start_processing)
        button_row.addWidget(self.cancel_btn)
        button_row.addWidget(self.start_btn)
        progress_layout.addLayout(button_row)
        main_layout.addWidget(progress_group, 1)

        self.update_profile_options()
        if not tess_ok:
            self.log_console.append("[INFO] Tesseract este indisponibil; folosește RapidOCR (ONNX).")
        else:
            self.log_console.append("[INFO] " + tess_message)
        self.apply_theme(self.theme_combo.currentText())

    def apply_theme(self, theme_name: str):
        self.setStyleSheet(THEMES.get(theme_name, ""))
        self.settings.setValue("theme", theme_name)

    def update_profile_options(self):
        self.profile_combo.clear()
        if self.engine_combo.currentData() == "rapidocr":
            self.profile_combo.addItem("Rapid (PP-OCRv6 Tiny)", "fast")
            self.profile_combo.addItem("Precizie (PP-OCRv6 Small)", "best")
        else:
            self.profile_combo.addItem("tessdata_fast (Rapid)", "fast")
            self.profile_combo.addItem("tessdata_best (Precizie)", "best")
        self.log_console.append(
            "[INFO] Checkpoint-urile incompatibile cu motorul/profilul ales vor fi refăcute."
        )

    def select_pdf(self):
        file_name, _ = QFileDialog.getOpenFileName(
            self, "Selectează PDF", "", "Fișiere PDF (*.pdf)"
        )
        if file_name:
            self.file_path_edit.setText(file_name)
            if not self.output_path_edit.text().strip():
                source = Path(file_name)
                self.output_path_edit.setText(
                    str(source.parent / (source.stem + "_OCR"))
                )
            self.log_console.append(f"[FIȘIER] {file_name}")

    def select_output(self):
        folder = QFileDialog.getExistingDirectory(self, "Alege dosarul pentru rezultate")
        if folder:
            self.output_path_edit.setText(folder)

    def start_processing(self):
        source_text = self.file_path_edit.text().strip()
        output_text = self.output_path_edit.text().strip()
        source = Path(source_text) if source_text else None
        if source is None or not source.is_file() or source.suffix.lower() != ".pdf":
            QMessageBox.warning(self, "Document invalid", "Alege un fișier PDF valid.")
            return
        if not output_text:
            QMessageBox.warning(self, "Dosar lipsă", "Alege dosarul pentru rezultate.")
            return

        exports = {
            "pdf": self.exp_pdf.isChecked(),
            "docx": self.exp_docx.isChecked(),
            "txt": self.exp_txt.isChecked(),
            "report": self.exp_report.isChecked(),
        }
        if not any(exports.values()):
            QMessageBox.warning(
                self, "Export neselectat",
                "Selectează cel puțin un format de export sau raportul."
            )
            return

        self.progress_bar.setValue(0)
        self.progress_bar.setMaximum(100)
        self.log_console.clear()
        engine = self.engine_combo.currentData()
        profile = self.profile_combo.currentData()
        dpi = self.dpi_spin.value()
        source_mode = self.source_mode_combo.currentData()
        self.log_console.append(
            f"[START] Motor: {engine} | Profil: {profile} | {dpi} DPI | Mod: {source_mode}"
        )

        self.worker = OCRWorker(
            source_text, output_text, dpi, profile, engine, exports, source_mode
        )
        self.worker.progress.connect(self.on_progress)
        self.worker.log.connect(self.log_console.append)
        self.worker.done.connect(self.on_done)
        self.worker.failed.connect(self.on_failed)
        self.worker.cancelled.connect(self.on_cancelled)
        self.worker.finished.connect(self.on_worker_finished)
        self.start_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.status_label.setText("Se inițializează motorul OCR...")
        self.worker.start()

    def cancel_processing(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.cancel_btn.setEnabled(False)
            self.status_label.setText("Se oprește după pagina curentă...")
            self.log_console.append(
                "[INFO] Anulare solicitată. Progresul salvat va putea fi reluat."
            )

    def on_progress(self, current, total, message):
        self.progress_bar.setMaximum(max(total, 1))
        self.progress_bar.setValue(current)
        self.status_label.setText(f"{current:,}/{total:,} pagini — {message}")

    def on_done(self, output_path):
        self.status_label.setText("Procesare finalizată")
        QMessageBox.information(
            self, "OCR finalizat", f"Rezultatele au fost salvate în:\n{output_path}"
        )

    def on_failed(self, error):
        self.status_label.setText("Procesare oprită din cauza unei erori")
        self.log_console.append(error)
        QMessageBox.critical(
            self, "Eroare OCR", "Procesarea a eșuat. Consultă jurnalul pentru detalii."
        )

    def on_cancelled(self, message):
        self.status_label.setText("Procesare anulată — progres păstrat")
        self.log_console.append(f"[ANULAT] {message}")
        QMessageBox.information(
            self, "Procesare anulată",
            "Procesarea a fost oprită. Poți relua aceeași lucrare; paginile finalizate vor fi reutilizate."
        )

    def on_worker_finished(self):
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.worker = None
        if getattr(self, "_close_when_finished", False):
            self._close_when_finished = False
            self.close()

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            answer = QMessageBox.question(
                self,
                "Procesare în desfășurare",
                "OCR rulează. Dorești să anulezi procesarea și să închizi după oprirea sigură?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer == QMessageBox.Yes:
                self._close_when_finished = True
                self.worker.cancel()
                self.cancel_btn.setEnabled(False)
                self.status_label.setText("Se oprește în siguranță înainte de închidere...")
                self.log_console.append(
                    "[INFO] Închiderea va continua după terminarea paginii curente."
                )
            event.ignore()
        else:
            event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("OCR România Pro")
    app.setFont(QFont("Segoe UI", 10))
    window = OCRRomaniaProWindow()
    window.show()
    sys.exit(app.exec())
