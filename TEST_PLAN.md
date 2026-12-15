# Plan de testare

## Funcțional
- PDF scanat și PDF cu text nativ.
- ă â î ș ț și majuscule.
- Pagini rotite, alb-negru, color, goale și deteriorate.
- Export PDF căutabil, DOCX și TXT.
- Anulare și reluare din checkpoint.
- Verificare font PDF pentru diacritice.

- PDF cu text selectabil: extragere directă, fără apelarea motorului OCR.
- PDF mixt: pagini digitale extrase și pagini scanate recunoscute OCR.
- Modurile Doar extragere text și Forțează OCR.
- Verificare că PDF-ul exportat nu primește strat text duplicat pe paginile digitale.

## Volum
1. 100 pagini pentru validare.
2. 500 pagini cu monitorizare RAM și disc.
3. 1.000 pagini, export complet și căutare.
4. Întrerupere forțată și reluare.

## Acceptanță
- Toate paginile sursă sunt prezente în export.
- Memoria nu crește proporțional cu numărul de pagini.
- Checkpoint-urile valide sunt reutilizate.
- Textul este UTF-8 și diacriticele pot fi căutate.
- Niciun transfer de documente prin rețea.
