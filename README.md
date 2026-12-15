# Nowości w archiwach: dane

Codzienny rejestr nowych skanów materiałów archiwalnych z publicznych stron źródeł.
Wynik to dwa pliki, odświeżane dwa razy dziennie przez `.github/workflows/refresh.yml`:
- `docs/items.json`: tylko nowe skany (`kind` = `scans`),
- `docs/items_all.json`: wszystkie pozycje, także indeksy, transkrypcje, opisy inwentarzy i druki.

Każda pozycja to fakt i link do strony źródła: `id`, `source`, `kind`, `date` (dzień pierwszego
pojawienia się), `place`, `country`, `what`, `year_from`, `year_to`, `ref`, `url`.

Pole `kind` mówi, czym jest nowość:
- `scans`: nowe skany dokumentów archiwalnych (Szukaj w Archiwach, Skanoteka, GenBaza, Archion, FamilySearch, EAIS, Yandex Archiwum,
  nowe strony spraw w Wikiźródłach z linkiem do skanu: PDF/DjVu w Commons albo FamilySearch),
- `index`: nowy indeks osób lub baza do wyszukiwania (Geneteka, indeksy GenBazy, Projekt Mazury, archival.name),
- `transcription`: transkrypcje, odpisy, sumariusze i opracowania (genealogie-kresowe.pl, Archiwum Kaczanowskiego, Anteacta),
- `inventory`: nowe opisy inwentarzowe bez skanów (pozostałe strony Архів: w Wikiźródłach, fond-vopis-sprava),
- `print`: skany druków (archive.org, Polona).

Rodzaj ustala `collect.py` (funkcja `classify`) dla całej historii przy każdym odświeżeniu.
Pojedynczą pozycję można przestawić w `corrections.json`, w kluczu `kind` (id: rodzaj).

- `collect.py` czyta strony źródeł i łączy wynik z poprzednim `items_all.json`, niczego nie usuwając.
- `links.py` zamienia linki ogólne na linki wprost do materiału.
- `polish.py` dodaje polskie odczyty tytułów cyrylicą (oryginał w polach `*_orig`).

Transkrypcje z genealogie-kresowe.pl (Staropolskie Księgi Sądowe) to prywatny projekt na koszt autora,
na podstawie skanów z CDIAK, nie publikacje archiwum; pozycje mają pola `hosted_by` i `support_url`.
Zachęcamy do wsparcia: https://genealogie-kresowe.pl/wiesci/staropolskie-ksiegi-sadowe-transkrypcje/

Źródła, których regulamin zabrania automatycznego odczytu, nie są czytane.
