# Nowości w archiwach

Codzienny rejestr nowo udostępnionych materiałów archiwalnych do badań w Polsce, na Litwie,
Białorusi i Ukrainie: nowe indeksy ksiąg metrykalnych i aktów stanu cywilnego, nowe skany i nowe
transkrypcje, zbierane z datowanych list, które publikują same źródła. Można go przeglądać jako
stronę internetową albo pytać o niego asystenta AI przez dołączony konektor MCP.

## Źródła

| Źródło | Co dodaje | Skąd odczytywane |
| --- | --- | --- |
| Geneteka | Nowe indeksy ksiąg | `geneteka.genealodzy.pl/news.php` |
| genealogie-kresowe.pl (Staropolskie Księgi Sądowe) | Nowe transkrypcje ksiąg sądowych hostowane przez genealogie-kresowe.pl: prywatny projekt na koszt autora, na podstawie skanów z CDIAK (Kijów); nie są to publikacje archiwum. Zachęcamy do wsparcia projektu: https://genealogie-kresowe.pl/wiesci/staropolskie-ksiegi-sadowe-transkrypcje/ | `genealogie-kresowe.pl/ksiegi/` |
| Skanoteka (Metryki PTG) | Nowe i uzupełnione zespoły skanów | `metryki.genealodzy.pl/opzo` |
| Archion | Nowe księgi kościelne (tylko dawne prowincje wschodnie, Polska, kraje bałtyckie) | `archion.de/.../neue-digitalisate` |
| Szukaj w Archiwach (zakładka Aktualizacje) | Najnowsze jednostki ze skanami, z linkiem do jednostki | strona główna, zakładka „Aktualizacje” |
| Szukaj w Archiwach | Jednostki nowo zeskanowane przez archiwa państwowe | miesięczny arkusz NAC `swa_nowe_skany_RRRR-MM.xlsx` |
| Wikiźródła (uk) | Nowe strony zespołów, opisów i spraw | API MediaWiki, przestrzeń `Архів:` |
| Wszystkie źródła z codziennego przeglądu: FamilySearch, GenBaza, Projekt Mazury, LVIA (EAIS), Skanoteka, Anteacta, AGAD, AAN, NAC i ponad 30 archiwów państwowych oraz grupy genealogiczne | Nowe skany i indeksy ogłaszane poza stronami źródeł | opcjonalna skrzynka z ogłoszeniami (niżej) |

Każda strona jest pobierana raz dziennie, z nagłówkiem User-Agent wskazującym to repozytorium.
Zapisywane są tylko fakty i linki: żadne skany nie są kopiowane, nazwiska indeksujących są
pomijane, a każda pozycja prowadzi wprost do materiału u źródła (`links.py`): Geneteka do
indeksu danej parafii, Szukaj w Archiwach do zespołu albo strony archiwum, EAIS do księgi,
GenBaza do folderu archiwum, FamilySearch do strony zespołu w Wikiźródłach (spis spraw). Obrazy
z FamilySearch można oglądać, pobierać i drukować do własnego, niekomercyjnego użytku, ale nie
wolno ich publikować na innych stronach (https://www.familysearch.org/en/legal/terms). GenBaza zastrzega eksplorację tekstu
i danych, więc jej strona nigdy nie jest odczytywana automatycznie.

## Opcjonalna skrzynka z ogłoszeniami

Część archiwów ogłasza nowe skany tylko we wpisach i newsletterach. Jeśli skonfigurowano
skrzynkę, `digest_email.py` odczytuje z niej wiadomości w prostym formacie wierszowym i dodaje
z nich pozycje. Czytane są tylko wiadomości od jednego nadawcy, potwierdzonego przez serwer
pocztowy; nic o skrzynce ani nadawcy nie jest wypisywane ani zapisywane. Ustawienia są wyłącznie
w sekretach repozytorium (`DIGEST_IMAP_HOST`, `DIGEST_IMAP_USER`, `DIGEST_IMAP_PASSWORD`,
`DIGEST_FROM`). Bez nich zadanie działa tylko na źródłach bezpośrednich.

## Jak to działa

- `collect.py` pobiera strony i przegląd, zamienia każde ogłoszenie w jedną pozycję, łączy je z
  poprzednim `docs/items.json` (zachowując datę pierwszego pojawienia się) i niczego nie usuwa: strona pokazuje domyślnie 30 dni, a „90 dni” i „Całość” sięgają dalej.
- `links.py` zamienia linki do strony głównej na linki wprost do materiału; numery parafii
  Geneteki bierze raz dziennie z `rejestry.php` i trzyma w `raw/geneteka_rid.json`.
- `.github/workflows/refresh.yml` uruchamia go co noc i zapisuje wynik. Bez kluczy w kodzie.
  Uruchomiony ręcznie (Run workflow) przyjmuje `days` (do ~150) i `nac_months`, żeby jednorazowo sięgnąć dalej wstecz.
- `docs/index.html` to strona (GitHub Pages serwuje katalog `docs/`): pasek dzień po dniu, lista
  obserwowanych miejscowości zapisywana tylko w przeglądarce czytelnika oraz filtry według
  źródła, kraju i lat, których dotyczą akta.
- `connector/server.py` udostępnia ten sam plik asystentom AI jako trzy narzędzia MCP tylko do odczytu.

Uruchomienie lokalne:

```
pip install -r requirements.txt
python collect.py                # pobiera i aktualizuje docs/items.json
python -m http.server -d docs    # otwórz http://localhost:8000
```

## Integracja z inną stroną

Zob. [INTEGRACJA.md](INTEGRACJA.md).

## Pozycja

```json
{"id": "…", "source": "genealogie-kresowe", "kind": "transcription",
 "date": "2026-12-07", "place": "Kamieniec Podolski", "region": "Ukraina", "country": "UA",
 "what": "Księga grodzka kamieniecka 1658–1660 …", "types": ["court"],
 "year_from": 1658, "year_to": 1660, "ref": "CDIAK f. 38, op. 1, spr. 28",
 "url": "https://genealogie-kresowe.pl/ksiegi/38-1-28/index.html",
 "announce_url": "https://genealogie-kresowe.pl/ksiegi/",
 "hosted_by": "genealogie-kresowe.pl: prywatny projekt transkrypcji … nie jest to publikacja archiwum …",
 "support_url": "https://genealogie-kresowe.pl/wiesci/staropolskie-ksiegi-sadowe-transkrypcje/"}
```

`kind` to index (indeks), scans (skany) albo transcription (transkrypcja). Pozycje z genealogie-kresowe.pl
mają `hosted_by` i `support_url`: to prywatne transkrypcje hostowane przez ten serwis, a `ref` (CDIAK)
jest tylko sygnaturą archiwalną.

## Konektor

```
pip install "mcp>=2.3"
python connector/server.py               # stdio, dla asystenta na komputerze
python connector/server.py --http 8000   # streamable HTTP, dla konektora w sieci
ITEMS_URL=https://<użytkownik>.github.io/<repozytorium>/items.json python connector/server.py
```

Narzędzia: `list_new_items(since, until, source, country, place, year_from, year_to, limit)`,
`watch_matches(places, since)`, `list_sources()`.

## Dodanie źródła

Napisz funkcję `parse_<nazwa>(page, since)`, która zwraca pozycje w powyższym kształcie, dodaj
jej adres do `PAGES` i wywołaj ją w `main()`. Lepiej korzystać z datowanej listy publikowanej
przez stronę niż przeszukiwać całą witrynę.

Licencja: MIT dla kodu. Wymienione materiały należą do ich wydawców.
