# OCR România Pro

Aplicație desktop Windows pentru OCR offline în limba română, proiectată pentru PDF-uri mari (1.000+ pagini).

## Funcții inițiale
- Interfață PySide6 în limba română.
- OCR local Tesseract 5 cu modelul `ron`.
- Procesare pagină cu pagină, checkpoint JSON și reluare.
- Export PDF căutabil, DOCX și TXT.
- DPI configurabil și profil rapid / precizie.
- Raport de pagini nereușite și anulare cooperativă.

## Offline
Documentele nu sunt încărcate în cloud. După instalarea aplicației, Tesseract și modelul `ron.traineddata`, procesarea funcționează fără internet. Pachetul EXE nu este încă un instalator offline complet: motorul Tesseract și modelul lingvistic trebuie incluse în distribuția finală.

## Instalare pentru dezvoltare
1. Windows 10/11 x64 și Python 3.11.
2. Instalați Tesseract OCR 5.x și modelul românesc `ron.traineddata`.
3. Copiați `config.example.json` în `config.json` și completați calea Tesseract dacă nu este în PATH.
4. Rulați `install.bat`, apoi `start.bat`.

## EXE
Rulați `build_exe.bat`. Rezultatul este în `dist\OCR-Romania-Pro\`. Pentru distribuire complet offline, adăugați Tesseract, DLL-urile sale și folderul tessdata cu modelul `ron`, apoi testați pe un Windows curat.

## Limitări cunoscute
- DOCX păstrează textul și separarea pe pagini, nu reproduce fidel coloane și tabele complexe.
- Calitatea diacriticelor depinde de scanare și de modelul OCR; este necesară verificare umană.
- Versiunea inițială rasterizează și paginile PDF care conțin deja text.
- Scrisul de mână și tabelele complexe nu sunt garantate.

## Test de volum
Testați pe copii: 100, apoi 500, apoi 1.000 de pagini. Verificați memoria, spațiul pe disc, diacriticele și căutarea în PDF înainte de utilizarea pe arhive importante.
