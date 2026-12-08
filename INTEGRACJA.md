# Integracja

Rejestr jest otwarty (licencja MIT, dane to fakty i linki). Można go włączyć do innej strony
na trzy sposoby, od najprostszego.

## 1. Plik danych (zalecane)

    https://zrodla-sweep.github.io/nowosci-w-archiwach/items.json

- Odświeżany codziennie ok. 11:31 UTC, obejmuje ostatnie 30 dni.
- GitHub Pages wysyła nagłówek `Access-Control-Allow-Origin: *`, więc plik można pobrać
  wprost z przeglądarki (fetch) albo po stronie serwera (cron raz dziennie).
- Format: `{"generated": "RRRR-MM-DDTHH:MMZ", "items": [ … ]}`. Pola pozycji opisuje README
  („Pozycja”). Stałe pola: `id` (stały, do usuwania duplikatów), `source`, `kind`
  (index / scans / transcription), `date` (dzień pojawienia się), `place`, `region`, `country`
  (PL/LT/BY/UA), `what`, `year_from`, `year_to`, `ref`, `url` (link wprost do materiału).
  Opcjonalne: `announce_url`, `via` (kto ogłosił), `place_orig` / `what_orig` (oryginał
  cyrylicą, gdy `place` / `what` to odczyt polski).
- Linki prowadzą tylko pod `https://`. Teksty należy wstawiać jako tekst (nie HTML).

Przykład (JavaScript):

```js
const r = await fetch('https://zrodla-sweep.github.io/nowosci-w-archiwach/items.json');
const {items} = await r.json();
const nowe = items.filter(i => i.country === 'PL' && i.kind === 'scans');
```

## 2. Własna kopia

Repozytorium można sforkować: zadanie `.github/workflows/refresh.yml` zbiera dane samo, bez
kluczy (przegląd e-mailowy jest opcjonalny i wyłącza się, gdy brak sekretów). Kod źródeł jest
w `collect.py`; nowe źródło to jedna funkcja zwracająca listę pozycji.

## 3. Konektor MCP

`connector/server.py` udostępnia te same dane asystentom AI jako trzy narzędzia tylko do
odczytu. Ustaw `ITEMS_URL` na adres pliku z punktu 1. Można też dodać podobne narzędzie do
istniejącego konektora innej strony.

Źródła Cyfrowe są celowo pominięte: publikują własny dziennik nowości.
