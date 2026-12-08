# Nowości w archiwach: dane

Codzienny rejestr nowych materiałów archiwalnych (nowe indeksy, skany i transkrypcje)
z publicznych stron źródeł. Wynik to jeden plik: `docs/items.json`, odświeżany raz dziennie
przez `.github/workflows/refresh.yml`.

Każda pozycja to fakt i link do strony źródła: `id`, `source`, `kind`, `date` (dzień pierwszego
pojawienia się), `place`, `country`, `what`, `year_from`, `year_to`, `ref`, `url`.

- `collect.py` czyta strony źródeł i łączy wynik z poprzednim `items.json`, niczego nie usuwając.
- `links.py` zamienia linki ogólne na linki wprost do materiału.
- `polish.py` dodaje polskie odczyty tytułów cyrylicą (oryginał w polach `*_orig`).

Transkrypcje z genealogie-kresowe.pl (Staropolskie Księgi Sądowe) to prywatny projekt na koszt autora,
na podstawie skanów z CDIAK, nie publikacje archiwum; pozycje mają pola `hosted_by` i `support_url`.
Zachęcamy do wsparcia: https://genealogie-kresowe.pl/wiesci/staropolskie-ksiegi-sadowe-transkrypcje/

Źródła, których regulamin zabrania automatycznego odczytu, nie są czytane.
