from __future__ import annotations
import sys, traceback
from pathlib import Path
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QApplication,QComboBox,QFileDialog,QFrame,QHBoxLayout,QLabel,QLineEdit,QMainWindow,QMessageBox,QPushButton,QProgressBar,QSpinBox,QTextEdit,QVBoxLayout,QWidget)
from ocr_engine import OCRJob

class Worker(QThread):
    progress=Signal(int,int,str); log=Signal(str); done=Signal(str); failed=Signal(str)
    def __init__(self,src,out,dpi,profile,engine):
        super().__init__()
        self.job=OCRJob(Path(src),Path(out),dpi,profile,self.progress.emit,self.log.emit,engine)
    def run(self):
        try: self.done.emit(str(self.job.run()))
        except Exception: self.failed.emit(traceback.format_exc())
    def cancel(self): self.job.cancel()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("OCR România Pro"); self.resize(1020,700); self.worker=None
        self.src=QLineEdit(); self.out=QLineEdit(); self.dpi=QSpinBox(); self.dpi.setRange(150,500); self.dpi.setSingleStep(50); self.dpi.setValue(300)
        self.engine=QComboBox(); self.engine.addItem("Tesseract 5", "tesseract"); self.engine.addItem("RapidOCR (ONNX)", "rapidocr")
        self.profile=QComboBox(); self.profile.addItem("Rapid", "fast"); self.profile.addItem("Precizie", "best")
        self.bar=QProgressBar(); self.status=QLabel("Pregătit"); self.log=QTextEdit(); self.log.setReadOnly(True)
        self.start=QPushButton("Pornește OCR"); self.cancel=QPushButton("Anulează"); self.cancel.setEnabled(False)
        self.build_ui(); self.setStyleSheet("""
        QMainWindow,QWidget{background:#101827;color:#e8eef8;font-family:Segoe UI;font-size:10pt}
        QLabel#title{font-size:25pt;font-weight:700;color:white}
        QLabel#sub,QLabel#foot{color:#91a2ba}
        QFrame#card{background:#1a2638;border:1px solid #2a3a52;border-radius:16px}
        QLineEdit,QSpinBox,QComboBox,QTextEdit{background:#0c1421;border:1px solid #34465f;border-radius:8px;padding:9px;color:#edf3fb}
        QPushButton{background:#2878d0;border:0;border-radius:9px;padding:10px 18px;color:white;font-weight:600}
        QPushButton:disabled{background:#34445a;color:#8998ab}
        QProgressBar{background:#0c1421;border:1px solid #34465f;border-radius:8px;height:18px;text-align:center}
        QProgressBar::chunk{background:#2fbd8b;border-radius:7px}
        """)
    def build_ui(self):
        c=QWidget(); l=QVBoxLayout(c); l.setContentsMargins(28,24,28,24); l.setSpacing(14)
        h=QHBoxLayout(); b=QVBoxLayout(); t=QLabel("OCR România Pro"); t.setObjectName("title")
        s=QLabel("OCR local • Limba română • Documente mari"); s.setObjectName("sub"); b.addWidget(t); b.addWidget(s); h.addLayout(b); h.addStretch(); h.addWidget(QLabel("● OFFLINE")); l.addLayout(h)
        card=QFrame(); card.setObjectName("card"); f=QVBoxLayout(card); f.setContentsMargins(20,18,20,18)
        f.addWidget(QLabel("DOCUMENT PDF")); r=QHBoxLayout(); r.addWidget(self.src); q=QPushButton("Alege PDF"); q.clicked.connect(self.pick_src); r.addWidget(q); f.addLayout(r)
        f.addWidget(QLabel("DOSAR REZULTATE")); r=QHBoxLayout(); r.addWidget(self.out); q=QPushButton("Alege dosar"); q.clicked.connect(self.pick_out); r.addWidget(q); f.addLayout(r)
        r=QHBoxLayout(); r.addWidget(QLabel("Motor OCR")); r.addWidget(self.engine); r.addSpacing(12); r.addWidget(QLabel("Rezoluție")); r.addWidget(self.dpi); r.addWidget(QLabel("DPI")); r.addSpacing(12); r.addWidget(QLabel("Profil")); r.addWidget(self.profile); r.addStretch(); f.addLayout(r); l.addWidget(card)
        self.engine.currentIndexChanged.connect(self.engine_changed)
        l.addWidget(QLabel("PROGRES")); l.addWidget(self.bar); l.addWidget(self.status)
        r=QHBoxLayout(); r.addStretch(); self.start.clicked.connect(self.start_job); self.cancel.clicked.connect(self.cancel_job); r.addWidget(self.cancel); r.addWidget(self.start); l.addLayout(r)
        l.addWidget(QLabel("JURNAL")); l.addWidget(self.log,1); foot=QLabel("Documentele rămân pe acest calculator."); foot.setObjectName("foot"); l.addWidget(foot); self.setCentralWidget(c)
    def engine_changed(self):
        self.profile.setToolTip("Rapid = PP-OCRv6 Tiny; Precizie = PP-OCRv6 Small." if self.engine.currentData()=="rapidocr" else "Profilul selectează tessdata_fast sau tessdata_best.")
    def pick_src(self):
        p,_=QFileDialog.getOpenFileName(self,"Alege PDF","","PDF (*.pdf)")
        if p:
            self.src.setText(p)
            if not self.out.text(): self.out.setText(str(Path(p).parent/(Path(p).stem+"_OCR")))
    def pick_out(self):
        p=QFileDialog.getExistingDirectory(self,"Dosar rezultate")
        if p:self.out.setText(p)
    def start_job(self):
        if not Path(self.src.text()).is_file(): QMessageBox.warning(self,"OCR","Alege un PDF valid."); return
        if not self.out.text(): QMessageBox.warning(self,"OCR","Alege dosarul de rezultate."); return
        self.log.clear(); self.bar.setValue(0)
        self.worker=Worker(self.src.text(),self.out.text(),self.dpi.value(),self.profile.currentData(),self.engine.currentData())
        self.worker.progress.connect(self.on_progress); self.worker.log.connect(self.log.append)
        self.worker.done.connect(self.on_done); self.worker.failed.connect(self.on_fail); self.worker.start()
        self.start.setEnabled(False); self.cancel.setEnabled(True); self.status.setText("Se inițializează...")
    def cancel_job(self):
        if self.worker:self.worker.cancel(); self.status.setText("Oprire după pagina curentă...")
    def on_progress(self,n,total,msg):
        self.bar.setValue(int(n*100/max(total,1))); self.status.setText(f"{n:,}/{total:,} pagini — {msg}")
    def on_done(self,path):
        self.start.setEnabled(True); self.cancel.setEnabled(False); self.status.setText("Finalizat")
        QMessageBox.information(self,"OCR finalizat",f"Rezultatele sunt în:\n{path}")
    def on_fail(self,err):
        self.start.setEnabled(True); self.cancel.setEnabled(False); self.status.setText("Procesare oprită")
        self.log.append(err); QMessageBox.critical(self,"Eroare OCR","Consultă jurnalul.")
    def closeEvent(self,event):
        if self.worker and self.worker.isRunning():
            a=QMessageBox.question(self,"OCR","Procesarea rulează. Oprești aplicația?")
            if a==QMessageBox.Yes:self.worker.cancel(); self.worker.wait(8000); event.accept()
            else:event.ignore()
        else:event.accept()

if __name__=="__main__":
    app=QApplication(sys.argv); app.setApplicationName("OCR România Pro"); app.setFont(QFont("Segoe UI",10))
    w=MainWindow(); w.show(); sys.exit(app.exec())
