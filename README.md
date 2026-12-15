# OCR România Pro

Aplicație desktop Windows pentru OCR local în limba română, proiectată pentru PDF-uri mari (1.000+ pagini).

## Motoare OCR
- **Tesseract 5** – motor clasic, configurabil cu modelele ron și tessdata_fast / tessdata_best.
- **RapidOCR + ONNX Runtime** – motor neuronal cu PP-OCRv6, recunoaștere în limba română (ro) și inferență CPU.
- Profilul **Rapid** selectează PP-OCRv6 Tiny; **Precizie** selectează PP-OCRv6 Small pentru RapidOCR.
- Motorul se selectează din interfață; ambele produc aceleași formate de ieșire.

## Funcții
- Interfață PySide6 în limba română.
- Procesare pagină cu pagină, checkpoint JSON și reluare.
- Export PDF căutabil, DOCX și TXT.
- DPI configurabil și raport de pagini nereușite.
- Detectare automată a textului PDF deja selectabil; OCR rulează doar pe paginile scanate.
- Moduri: Automat, Doar extragere text și Forțează OCR.
- Anulare cooperativă și păstrarea progresului intermediar.
- Schimbarea motorului sau profilului invalidează automat checkpoint-urile incompatibile.

## Instalare pentru dezvoltare
1. Windows 10/11 x64 și Python 3.11.
2. Creați un mediu virtual și instalați dependențele: pip install -r requirements.txt.
3. Pentru build local cu ambele motoare, puneți distribuția Tesseract 5 în `vendor/Tesseract-OCR/`, inclusiv `tesseract.exe`, DLL-urile și `tessdata/ron.traineddata`. Modelele RapidOCR trebuie să existe în `vendor/rapidocr_models/`; workflow-ul GitHub Actions le descarcă și verifică automat prin SHA256.
4. Copiați config.example.json în config.json.
5. Rulați install.bat, apoi start.bat.

## ONNX și utilizarea offline
RapidOCR folosește ONNX Runtime CPU. PP-OCRv6 Tiny și Small au rutare multilingvă care include româna. Workflow-ul Windows descarcă și verifică prin SHA256 modelele PP-OCRv6 Tiny și Small pentru detecție și recunoaștere, plus clasificatorul de orientare PP-OCRv4. Aplicația indică explicit dacă găsește setul local; în acest caz RapidOCR folosește căile locale și nu descarcă modele la prima pornire.

## Procesarea PDF-urilor cu text selectabil
În modul **Automat** (implicit), aplicația verifică fiecare pagină. Dacă găsește text selectabil suficient, îl extrage direct, păstrează textul original din PDF și nu rulează OCR pe acea pagină. Dacă pagina nu conține text selectabil suficient, aplică motorul OCR ales. Astfel sunt acceptate și PDF-uri mixte, cu pagini digitale și pagini scanate. Modul **Doar extragere text** nu pornește OCR, iar **Forțează OCR** ignoră stratul text existent.

## EXE
Rulați build_exe.bat. Rezultatul este în dist\OCR-Romania-Pro\. Build-ul GitHub Actions include Tesseract 5, datele românești și modelele ONNX necesare ambelor profiluri RapidOCR. Este încă necesară verificarea practică pe un calculator Windows fără internet înainte de a declara distribuția complet offline.

## Limitări cunoscute
- DOCX păstrează textul și separarea pe pagini, nu reproduce fidel coloane și tabele complexe.
- Calitatea diacriticelor depinde de scanare și de modelul OCR; este necesară verificare umană.
- Versiunea inițială rasterizează și paginile PDF care conțin deja text.
- Scrisul de mână și tabelele complexe nu sunt garantate.
- Exportul PDF căutabil folosește casetele de text detectate; pentru RapidOCR acestea sunt regiuni de linie, nu cuvinte individuale.

## Test de volum
Testați pe copii: 10, apoi 100, 500 și 1.000 de pagini. Comparați același eșantion românesc cu ambele motoare și verificați diacriticele, ordinea textului, căutarea în PDF, memoria și spațiul pe disc.
