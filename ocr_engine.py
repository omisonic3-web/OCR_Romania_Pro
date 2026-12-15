from __future__ import annotations
import json, threading, time, os, shutil, sys
from pathlib import Path
import fitz, pytesseract
from PIL import Image
from pytesseract import Output
from docx import Document
from docx.shared import Pt

BASE=Path(__file__).resolve().parent
APP_DIR=Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else BASE
INTERNAL_DIR=APP_DIR / "_internal"

def find_tesseract(configured=""):
    """Resolve Tesseract from config, PATH, or standard Windows install folders."""
    candidates=[]
    if configured:
        candidates.append(Path(os.path.expandvars(configured.strip().strip('"'))))
    candidates.extend([
        Path(os.environ.get("ProgramFiles", "C:/Program Files"))/"Tesseract-OCR"/"tesseract.exe",
        Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)"))/"Tesseract-OCR"/"tesseract.exe",
        Path(os.environ.get("LOCALAPPDATA", ""))/"Programs"/"Tesseract-OCR"/"tesseract.exe",
        INTERNAL_DIR/"tesseract"/"tesseract.exe",
        APP_DIR/"tesseract"/"tesseract.exe",
        APP_DIR/"Tesseract-OCR"/"tesseract.exe",
        BASE/"tesseract"/"tesseract.exe",
        BASE/"Tesseract-OCR"/"tesseract.exe",
    ])
    found=shutil.which("tesseract")
    if found:
        candidates.append(Path(found))
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return ""

def tesseract_status():
    """Return whether Tesseract and Romanian language data are available."""
    cfg=config()
    cmd=find_tesseract(cfg.get("tesseract_cmd",""))
    if not cmd:
        return False, "Tesseract 5 nu este inclus sau instalat."
    configured=(cfg.get("tessdata_dir_fast","") or cfg.get("tessdata_dir_best","")).strip().strip('"')
    bundled=Path(cmd).resolve().parent/"tessdata"
    tessdata=Path(configured) if configured else bundled
    if not (tessdata/"ron.traineddata").is_file() and (bundled/"ron.traineddata").is_file():
        tessdata=bundled
    if not (tessdata/"ron.traineddata").is_file():
        return False, f"Lipsește ron.traineddata din {tessdata}"
    return True, f"Tesseract disponibil: {cmd}"

def rapidocr_model_files(profile="fast", roots=None):
    """Locate the complete local ONNX model set; never rely on an online cache."""
    model = "tiny" if profile == "fast" else "small"
    names = (
        f"PP-OCRv6_det_{model}.onnx",
        f"PP-OCRv6_rec_{model}.onnx",
        "ch_ppocr_mobile_v2.0_cls_mobile.onnx",
    )
    if roots is None:
        roots = [
            INTERNAL_DIR / "rapidocr_models",
            APP_DIR / "rapidocr_models",
            BASE / "rapidocr_models",
            BASE / "vendor" / "rapidocr_models",
        ]
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            roots.insert(0, Path(meipass) / "rapidocr_models")
            roots.insert(0, Path(meipass) / "_internal" / "rapidocr_models")
    checked = []
    for root in roots:
        root = Path(root)
        if root in checked:
            continue
        checked.append(root)
        paths = tuple(root / name for name in names)
        if all(path.is_file() and path.stat().st_size > 0 for path in paths):
            return root, paths
    missing = []
    for name in names:
        if not any((Path(root) / name).is_file() and (Path(root) / name).stat().st_size > 0 for root in checked):
            missing.append(name)
    searched = "; ".join(str(root) for root in checked)
    raise RuntimeError(
        "Setul local de modele RapidOCR/ONNX este incomplet. "
        f"Lipsesc: {', '.join(missing)}. Directoare verificate: {searched}. "
        "Aplicația a oprit inițializarea pentru a evita descărcarea modelelor de pe internet. "
        "Reextrage pachetul complet OCR România Pro."
    )


def config():
    p=BASE/"config.json"
    try:return json.loads(p.read_text(encoding="utf-8"))
    except Exception:return {"tesseract_cmd":"","language":"ron","font_path":"C:/Windows/Fonts/arial.ttf"}

class OCRJob:
    def __init__(self,source,output_dir,dpi=300,profile="fast",progress_cb=None,log_cb=None,engine="tesseract",exports=None,source_mode="auto"):
        self.source=source; self.output_dir=output_dir; self.dpi=dpi; self.profile=profile; self.engine=engine; self.source_mode=source_mode
        self.exports=exports or {"pdf":True,"docx":True,"txt":True,"report":True}
        self.progress_cb=progress_cb or (lambda *a:None); self.log_cb=log_cb or (lambda *a:None)
        self.stop=threading.Event(); self.work=output_dir/(source.stem+"_work"); self.pages=self.work/"pages"; self.cfg=config()
        self.lang=self.cfg.get("language","ron"); self.tessdir=self.cfg.get("tessdata_dir_"+profile,"").strip().strip('"')
        # Nu introducem ghilimele în argumentele pytesseract pe Windows:
        # shlex(posix=False) le poate transmite ca parte literală a căii.
        self.tessarg=""
        try:
            stat=self.source.stat()
            self.source_signature={"path":str(self.source.resolve()),"size":stat.st_size,"mtime_ns":stat.st_mtime_ns}
        except OSError:
            self.source_signature={"path":str(self.source.resolve()),"size":-1,"mtime_ns":-1}
        self.ocr_config=(self.tessarg+" --oem 1 --psm 3").strip()
        self.rapid_engine=None; self.rapid_model="tiny" if profile=="fast" else "small"
    def cancel(self):self.stop.set()
    def log(self,s):self.log_cb(s)
    def setup(self):
        if self.engine=="rapidocr":
            try:
                from rapidocr import ModelType, OCRVersion, RapidOCR
                import onnxruntime
            except ImportError as e:
                raise RuntimeError("Motorul RapidOCR lipsește. Instalează dependențele cu: pip install rapidocr onnxruntime") from e
            model_type=ModelType.TINY if self.rapid_model=="tiny" else ModelType.SMALL
            # ONNX Runtime este motorul implicit RapidOCR; nu suprascriem engine_type.
            # Astfel evităm incompatibilitățile de validare Enum dintre versiunile RapidOCR.
            # Modelele PP-OCRv6 sunt incluse în distribuția Windows pentru funcționare offline.
            model_root, required = rapidocr_model_files(self.profile)
            det_path, rec_path, cls_path = required
            params={"Global.model_root_dir": str(model_root),
                    "Det.model_path": str(det_path),
                    "Rec.model_path": str(rec_path),
                    "Cls.model_path": str(cls_path),
                    "Det.lang_type":"ro","Det.model_type":model_type,
                    "Det.ocr_version":OCRVersion.PPOCRV6,"Rec.lang_type":"ro",
                    "Rec.model_type":model_type,"Rec.ocr_version":OCRVersion.PPOCRV6}
            self.log(f"Modele ONNX locale încărcate din: {model_root}")
            try:self.rapid_engine=RapidOCR(params=params)
            except Exception as e:raise RuntimeError(f"Nu pot inițializa RapidOCR/ONNX: {e}") from e
            self.log(f"RapidOCR ONNX Runtime {onnxruntime.__version__}; PP-OCRv6 {self.rapid_model}; română; CPU.")
            return
        if self.engine!="tesseract":raise RuntimeError(f"Motor OCR necunoscut: {self.engine}")
        cmd=find_tesseract(self.cfg.get("tesseract_cmd",""))
        if not cmd:
            raise RuntimeError(
                "Tesseract 5.x nu a fost găsit. Instalează Tesseract OCR 5 pentru Windows "
                'sau setează în config.json calea completă, de exemplu: '
                '"tesseract_cmd": "C:/Program Files/Tesseract-OCR/tesseract.exe". '
                "Alternativ, selectează motorul RapidOCR (ONNX), care nu necesită Tesseract."
            )
        pytesseract.pytesseract.tesseract_cmd=cmd
        bundled_tessdata=Path(cmd).resolve().parent/"tessdata"
        configured_tessdata=Path(self.tessdir) if self.tessdir else None
        # Preferăm modelul românesc inclus lângă executabilul Tesseract din pachet.
        if (bundled_tessdata/"ron.traineddata").is_file():
            self.tessdir=str(bundled_tessdata)
        elif configured_tessdata and (configured_tessdata/"ron.traineddata").is_file():
            self.tessdir=str(configured_tessdata)
        else:
            raise RuntimeError(
                "Nu găsesc ron.traineddata. Am verificat: "
                f"{bundled_tessdata} și {self.tessdir or '(config necompletat)'}. "
                "Reinstalează pachetul OCR România Pro sau verifică folderul tessdata."
            )
        # Setăm explicit directorul de date prin variabila de mediu.
        # Evităm --tessdata-dir cu ghilimele: pe Windows pytesseract/shlex
        # poate transmite ghilimelele ca parte din argument, iar Tesseract
        # caută apoi un fișier inexistent de forma '"C:\\...\\tessdata"/ron.traineddata'.
        os.environ["TESSDATA_PREFIX"] = str(Path(self.tessdir).resolve())
        self.tessarg=""
        self.ocr_config="--oem 1 --psm 3"
        try:
            v=pytesseract.get_tesseract_version()
            langs=pytesseract.get_languages(config="")
        except Exception as e:
            raise RuntimeError(
                f"Tesseract nu poate încărca datele OCR din {self.tessdir}: {e}"
            ) from e
        if self.lang not in langs:
            raise RuntimeError(
                f"Lipsește modelul {self.lang}.traineddata sau nu poate fi încărcat din {self.tessdir}. "
                f"Limbi detectate: {', '.join(langs) if langs else '(niciuna)'}"
            )
        self.log(f"Tesseract {v}; profil {self.profile}; limbă {self.lang}.")
    def page_json(self,n):return self.pages/f"{n:06d}.json"
    def read_page(self,n):
        p=self.page_json(n)
        if p.exists():
            try:
                d=json.loads(p.read_text(encoding="utf-8"))
                size=d.get("size") or [0,0]
                # Checkpoint-urile paginilor eșuate (salvate cu dimensiunea [0, 0])
                # nu trebuie considerate finalizate; pagina va fi reîncercată.
                valid_size=len(size)==2 and int(size[0])>0 and int(size[1])>0
                if (valid_size and d.get("dpi")==self.dpi and d.get("profile")==self.profile and d.get("language")==self.lang
                    and d.get("engine","tesseract")==self.engine
                    and d.get("source_signature")==self.source_signature and d.get("source_mode","auto")==self.source_mode):return d
                p.unlink(missing_ok=True)
            except Exception:p.unlink(missing_ok=True)
        return None
    def extract_native_text(self,page):
        """Extract selectable PDF text and map word boxes to rendered-pixel coordinates."""
        raw_words=page.get_text("words", sort=True)
        words=[]
        scale=self.dpi/72.0
        lines={}
        for item in raw_words:
            if len(item)<5:continue
            x0,y0,x1,y1,raw=item[:5]
            value=(raw or "").strip()
            if not value:continue
            x,y,w,h=(max(0,int(round(x0*scale))),max(0,int(round(y0*scale))),
                     max(1,int(round((x1-x0)*scale))),max(1,int(round((y1-y0)*scale))))
            words.append({"text":value,"x":x,"y":y,"w":w,"h":h})
            key=(item[5] if len(item)>5 else 0,item[6] if len(item)>6 else 0,item[7] if len(item)>7 else 0)
            lines.setdefault(key,[]).append((x,value))
        text="\n".join(" ".join(value for _,value in sorted(line)) for _,line in sorted(lines.items())).strip()
        meaningful=sum(ch.isalnum() for ch in text)
        size=(max(1,int(round(page.rect.width*scale))),
              max(1,int(round(page.rect.height*scale))))
        if meaningful<12:return "",[],size
        return text,words,size

    def ocr(self,img):
        if self.engine=="rapidocr":
            import numpy as np
            result=self.rapid_engine(np.asarray(img.convert("RGB")))
            boxes=getattr(result,"boxes",None) if result is not None else None
            texts=getattr(result,"txts",None) if result is not None else None
            if boxes is None or texts is None:return "",[],img.size
            entries=[]; scores=getattr(result,"scores",None)
            for idx,(box,raw) in enumerate(zip(boxes,texts)):
                text=(raw or "").strip()
                if not text:continue
                try:
                    xs=[float(p[0]) for p in box]; ys=[float(p[1]) for p in box]
                    x0,y0=min(xs),min(ys); x1,y1=max(xs),max(ys)
                    score=float(scores[idx]) if scores is not None else 1.0
                except (TypeError,ValueError,IndexError):continue
                entries.append((y0,x0,{"text":text,"x":max(0,int(x0)),"y":max(0,int(y0)),
                    "w":max(1,int(x1-x0)),"h":max(1,int(y1-y0)),"confidence":round(score,4)}))
            if entries:
                line_height=max(1,sorted(e[2]["h"] for e in entries)[len(entries)//2])
                entries.sort(key=lambda e:(round(e[0]/line_height),e[1]))
            words=[e[2] for e in entries]
            return "\n".join(w["text"] for w in words).strip(),words,img.size
        data=pytesseract.image_to_data(img,lang=self.lang,config=self.ocr_config,output_type=Output.DICT)
        lines={}; words=[]
        for i,raw in enumerate(data["text"]):
            word=(raw or "").strip()
            try:conf=float(data["conf"][i])
            except (TypeError,ValueError):conf=-1
            if not word or conf<0:continue
            x,y,w,h=[int(data[k][i]) for k in ("left","top","width","height")]
            key=(data["block_num"][i],data["par_num"][i],data["line_num"][i])
            lines.setdefault(key,[]).append((x,word)); words.append({"text":word,"x":x,"y":y,"w":w,"h":h})
        text="\n".join(" ".join(w for _,w in sorted(v)) for _,v in sorted(lines.items())).strip()
        return text,words,img.size
    def save_page(self,n,text,words,size,origin="ocr"):
        p=self.page_json(n); tmp=p.with_suffix(".tmp")
        data={"page":n,"text":text,"words":words,"size":size,"dpi":self.dpi,"profile":self.profile,
              "language":self.lang,"engine":self.engine,"source_mode":self.source_mode,"origin":origin,"source_signature":self.source_signature,
              "model":("PP-OCRv6-"+self.rapid_model if self.engine=="rapidocr" else "tesseract")}
        tmp.write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8"); tmp.replace(p)
    def render(self,page):
        pix=page.get_pixmap(dpi=self.dpi,colorspace=fitz.csRGB,alpha=False)
        return Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
    def export_pdf(self,total):
        doc=fitz.open(self.source); font=self.cfg.get("font_path","C:/Windows/Fonts/arial.ttf")
        try:
            for i in range(total):
                if self.stop.is_set():raise InterruptedError("Anulat înainte de export; checkpoint-urile au fost păstrate.")
                d=self.read_page(i+1)
                if not d:continue
                if d.get("origin")=="native":continue
                page=doc[i]; iw,ih=d["size"]
                if iw<=0 or ih<=0:continue
                sx,sy=page.rect.width/iw,page.rect.height/ih; fontname="helv"
                if font and Path(font).exists():fontname="ocrfont"; page.insert_font(fontname=fontname,fontfile=font)
                for w in d["words"]:
                    try:page.insert_text((w["x"]*sx,(w["y"]+w["h"]*.9)*sy),w["text"],fontsize=max(3.5,min(28,w["h"]*sy*.82)),fontname=fontname,render_mode=3)
                    except Exception:continue
            out=self.output_dir/(self.source.stem+"_cautabil.pdf"); doc.save(out,garbage=4,deflate=True); return out
        finally:doc.close()
    def export_text(self,total,write_txt=True,write_docx=True):
        txt=self.output_dir/(self.source.stem+".txt") if write_txt else None
        docx=self.output_dir/(self.source.stem+".docx") if write_docx else None
        word=None
        if write_docx:
            word=Document(); word.styles["Normal"].font.name="Arial"; word.styles["Normal"].font.size=Pt(10)
        handle=txt.open("w",encoding="utf-8",newline="\n") if write_txt else None
        try:
            for i in range(total):
                d=self.read_page(i+1); page_text=d["text"] if d else ""
                if handle:
                    handle.write(f"\n\n===== PAGINA {i+1} =====\n{page_text}\n")
                if word is not None:
                    if i:word.add_page_break()
                    word.add_paragraph(page_text)
            if word is not None:word.save(docx)
        finally:
            if handle:handle.close()
        return txt,docx
    def run(self):
        if not self.source.is_file():raise FileNotFoundError(self.source)
        self.output_dir.mkdir(parents=True,exist_ok=True); self.pages.mkdir(parents=True,exist_ok=True)
        pdf=fitz.open(self.source); total=pdf.page_count
        if not total:pdf.close(); raise RuntimeError("PDF fără pagini.")
        self.log(f"{self.source.name}: {total:,} pagini; {self.dpi} DPI; profil {self.profile}; motor {self.engine}; mod {self.source_mode}.")
        start=time.time(); errors=[]; engine_ready=False
        try:
            for i in range(total):
                if self.stop.is_set():raise InterruptedError("Anulat. Relansează aceeași lucrare pentru reluare.")
                n=i+1
                if self.read_page(n):self.progress_cb(n,total,f"pagina {n} existentă"); continue
                try:
                    origin="ocr"
                    text,words,size="",[],(0,0)
                    if self.source_mode in ("auto","extract"):
                        text,words,size=self.extract_native_text(pdf[i])
                        if text:
                            origin="native"
                            self.log(f"Pagina {n:,}/{total:,}: text PDF extras direct ({len(words)} elemente).")
                        elif self.source_mode=="extract":
                            self.log(f"Pagina {n:,}/{total:,}: nu există text selectabil suficient; fără OCR (mod doar extragere).")
                    if not text and self.source_mode!="extract":
                        if not engine_ready:
                            self.setup()
                            engine_ready=True
                        text,words,size=self.ocr(self.render(pdf[i]))
                        origin="ocr"
                        self.log(f"Pagina {n:,}/{total:,}: OCR — {len(words)} regiuni de text.")
                    self.save_page(n,text,words,size,origin=origin)
                except Exception as e:
                    errors.append({"page":n,"error":str(e)}); self.save_page(n,"",[],[0,0]); self.log(f"Eroare pagina {n}: {e}")
                self.progress_cb(n,total,f"pagina {n}")
        finally:pdf.close()
        if self.stop.is_set():raise InterruptedError("Anulat; progresul intermediar a fost păstrat.")
        outputs=[]
        if self.exports.get("pdf",True):
            outpdf=self.export_pdf(total); outputs.append(str(outpdf))
        outtxt,outdocx=self.export_text(total,self.exports.get("txt",True),self.exports.get("docx",True))
        if outtxt:outputs.append(str(outtxt))
        if outdocx:outputs.append(str(outdocx))
        report={"source":str(self.source),"pages":total,"dpi":self.dpi,"profile":self.profile,"engine":self.engine,
          "model":("PP-OCRv6-"+self.rapid_model if self.engine=="rapidocr" else "Tesseract"),
          "source_mode":self.source_mode,"errors":errors,"elapsed_seconds":round(time.time()-start,2),"outputs":outputs}
        if self.exports.get("report",True):
            (self.output_dir/"raport_ocr.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
        self.log(f"Finalizat. Pagini cu erori: {len(errors)}.")
        return self.output_dir
