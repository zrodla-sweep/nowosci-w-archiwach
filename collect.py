"""Collect newly published archive material from sources that publish dated lists.

Sources: Geneteka (news.php), genealogie-kresowe.pl (new books), a daily digest email
(digest_email.py: FamilySearch, GenBaza, state-archive and other announcements),
NAC's monthly spreadsheet of newly scanned units on szukajwarchiwach, and new archive pages
on uk.wikisource. Reads each source's own public page (one request per source per run), turns every
announcement into one item, merges with the previous items_all.json and keeps a rolling window.
Writes docs/items_all.json (every kind) and docs/items.json (new scans only).

  python collect.py                         # fetch live, update docs/items.json
  python collect.py --from-dir saved/       # parse saved pages (geneteka.html, gk.html)
  python collect.py --days 30 --extra extra.json

extra.json (optional) is a list of hand-entered items in the same shape, for sources that
publish no list of their own.
"""
import argparse, datetime as dt, hashlib, html, json, os, re, sys, urllib.parse, urllib.request
from collections import Counter

_REPO = (os.environ.get('GITHUB_SERVER_URL', 'https://github.com') + '/' + os.environ['GITHUB_REPOSITORY']) \
    if os.environ.get('GITHUB_REPOSITORY') else 'local run'
UA = f'NowosciWArchiwach/0.1 (daily digest of new archival material, one request per page per day; {_REPO})'
PAGES = {
    'geneteka': 'https://geneteka.genealodzy.pl/news.php',
    'genealogie-kresowe': 'https://genealogie-kresowe.pl/ksiegi/',
    'metryki': 'https://metryki.genealodzy.pl/opzo',  # Skanoteka: "Ostatnio zaktualizowane"
    'archion': 'https://www.archion.de/de/archion-entdecken/alle-news/neue-digitalisate',
    'szwa-aktualizacje': 'https://www.szukajwarchiwach.gov.pl/pl/strona_glowna?p_p_id=GaleriaGlowna_INSTANCE_OdLBkax03jo7'
                         '&p_p_lifecycle=0&p_p_state=maximized&p_p_mode=view&_GaleriaGlowna_INSTANCE_OdLBkax03jo7_'
                         'galeriaGlownaTabs=aktualizacje&_GaleriaGlowna_INSTANCE_OdLBkax03jo7_deltatab1Param=200',
    'geneteka-rejestry': 'https://geneteka.genealodzy.pl/rejestry.php?lang=pol&w=05ld&rid=B',  # lists all regions  # parish ids for direct links
}
FILES = {'archion': 'archion.html', 'szwa-aktualizacje': 'szwa_akt.html', 'metryki': 'opzo.html', 'geneteka': 'geneteka.html', 'genealogie-kresowe': 'gk.html', 'geneteka-rejestry': 'rejestry.html'}

REGION = {  # Geneteka region codes -> (label, country)
    'DS': ('dolnośląskie', 'PL'), 'KP': ('kujawsko-pomorskie', 'PL'), 'LB': ('lubelskie', 'PL'),
    'LS': ('lubuskie', 'PL'), 'LD': ('łódzkie', 'PL'), 'MP': ('małopolskie', 'PL'),
    'MZ': ('mazowieckie', 'PL'), 'WA': ('Warszawa', 'PL'), 'OP': ('opolskie', 'PL'),
    'PK': ('podkarpackie', 'PL'), 'PL': ('podlaskie', 'PL'), 'PM': ('pomorskie', 'PL'),
    'SL': ('śląskie', 'PL'), 'SK': ('świętokrzyskie', 'PL'), 'WM': ('warmińsko-mazurskie', 'PL'),
    'WP': ('wielkopolskie', 'PL'), 'ZP': ('zachodniopomorskie', 'PL'), 'UK': ('Ukraina', 'UA'),
    'BR': ('Białoruś', 'BY'), 'LT': ('Litwa', 'LT'), 'PO': ('pozostałe', 'XX'),
}
GK_PLACE = {'kamieniecka': 'Kamieniec Podolski', 'kijowska': 'Kijów', 'krzemieniecka': 'Krzemieniec',
            'włodzimierska': 'Włodzimierz', 'łucka': 'Łuck', 'winnicka': 'Winnica',
            'latyczowska': 'Latyczów', 'owrucka': 'Owrucz', 'bracławska': 'Bracław'}
TYPE_LETTERS = {'U': 'births', 'M': 'marriages', 'Z': 'deaths'}


def iid(*parts):
    return hashlib.sha1('|'.join(parts).encode()).hexdigest()[:12]


def text(s):
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', s)).split())


def years_of(t):
    """Years 1300-1999, short range ends expanded (1917-20 -> 1920) -> (min, max)."""
    ys, century = [], None
    for m in re.finditer(r'(?<!\d)(1[3-9]\d\d|\d\d)(?!\d)', t):
        tok = m.group(1)
        if len(tok) == 4:
            ys.append(int(tok)); century = int(tok) // 100
        elif century is not None and re.search(r'[-,–]\s*$', t[:m.start()]):
            ys.append(century * 100 + int(tok))
    return (min(ys), max(ys)) if ys else (None, None)


def record_types(spec):
    out = set()
    for tok in re.findall(r'\b(Sk|[UMZ]+)\b', spec):
        out.update(['index'] if tok == 'Sk' else [TYPE_LETTERS[c] for c in tok])
    return sorted(out)


def parse_geneteka(page, since):
    items = []
    for block in re.split(r'<hr>', page):
        m = re.search(r'font-weight:bold;">(\d\d)-(\d\d)-(\d{4})</div>', block)
        if not m:
            continue
        day = f'{m[3]}-{m[2]}-{m[1]}'
        if day < since:
            continue
        for b, reg, rest in re.findall(r'<div style="margin-left:100px"><b>(.+?)</b>\s*\((\w\w)\)\s*--\s*(.+?)</div>', block):
            place = text(b)
            spec = re.split(r',\s*indeksował', text(rest))[0].strip()  # indexer credit dropped
            y0, y1 = years_of(spec)
            label, country = REGION.get(reg, (reg, 'XX'))
            items.append(dict(id=iid('geneteka', day, place, spec), source='geneteka', kind='index',
                              date=day, place=place, region=label, country=country, what=spec,
                              types=record_types(spec), year_from=y0, year_to=y1, ref=None,
                              url='https://geneteka.genealodzy.pl/index.php?op=se&lang=pol',  # links.py: parish
                              announce_url=PAGES['geneteka']))
    return items


GK_HOSTED_BY = ('genealogie-kresowe.pl: prywatny projekt transkrypcji „Staropolskie Księgi Sądowe” na koszt autora, '
                'na podstawie skanów z CDIAK; nie jest to publikacja archiwum (ref = tylko sygnatura archiwalna)')
GK_SUPPORT = 'https://genealogie-kresowe.pl/wiesci/staropolskie-ksiegi-sadowe-transkrypcje/'


def parse_gk(page, today):
    m = re.search(r'Nowe księgi:(.*?)</p>', page, re.S)
    items = []
    for url, title in re.findall(r'<a href="(https://genealogie-kresowe\.pl/ksiegi/[^"]+)">(.+?)</a>', m[1] if m else ''):
        title = text(title)
        code = url.rstrip('/').split('/')[-2]
        f, o, s = (code.split('-') + ['', '', ''])[:3]
        adj = re.sub(r'^Księga (grodzka|ziemska) ', '', title).split(' ')[0].lower()
        y0, y1 = years_of(title.split('(')[0])
        items.append(dict(id=iid('gk', code), source='genealogie-kresowe', kind='transcription',
                          date=today, place=GK_PLACE.get(adj, adj.capitalize()), region='Ukraina',
                          country='UA', what=title, types=['court'], year_from=y0, year_to=y1,
                          ref=f'CDIAK f. {f}, op. {o}, spr. {s}', url=url, announce_url=PAGES['genealogie-kresowe']))
    return items


SK_ROW = re.compile(r'opnw-id(\d+)".*?class="center date">\s*(\d\d)\.(\d\d)\.(\d{4})\s*<.*?<td class="center">(.*?)</td>'
                    r'.*?/id\d+">\s*([^<]*?)\s*</a>.*?/id\d+">\s*([^<]*?)\s*</a>', re.S)


def sk_place(name):
    """'Akta stanu cywilnego parafii rzymskokatolickiej Tyczyn' -> 'Tyczyn'."""
    n = re.sub(r'^(Akta stanu cywilnego|Urząd Stanu Cywilnego|Księgi metrykalne|Akta metrykalne)\s*', '', name, flags=re.I)
    n = re.sub(r'^(parafii|okręgu bóżniczego|gminy wyznaniowej \S+|gminy|miasta|kościoła)\s+', '', n, flags=re.I)
    n = re.sub(r'^(\S*(katolick|prawosławn|ewangelick|mariawick|augsbursk|reformowan|unick|staroobrzędow|żydowsk|mojżeszow)\S*\s+)+',
               '', n, flags=re.I)
    n = re.sub(r'^w\s+', '', n)
    return n.strip(' .') or name


def parse_metryki(page, since):
    """Skanoteka (metryki.genealodzy.pl) list of recently updated fonds: one item per fond and day."""
    items = []
    for uid, d, mo, y, arch, fond, name in SK_ROW.findall(page):
        day = f'{y}-{mo}-{d}'
        if day < since:
            continue
        arch, name = text(arch), text(name)
        items.append(dict(id=iid('metryki', uid, day), source='metryki', kind='scans', date=day,
                          place=sk_place(name), region=None,
                          country='UA' if re.search(r'Lw[óo]w|Ukrain|CDIA', arch) else 'PL',
                          what=name, types=[], year_from=None, year_to=None,
                          ref=f'{arch}; zesp. {fond}'.strip('; '),
                          url=f'https://metryki.genealodzy.pl/id{uid}',
                          announce_url=PAGES['metryki']))
    return items


# ---- NAC monthly list of newly scanned units on szukajwarchiwach -------------------------
NAC_HEAD = {  # header keyword (folded) -> field
    'sygnatura': 'sig', 'tytul': 'title', 'nazwa jednostki': 'title', 'zespol': 'fond',
    'nazwa zespolu': 'fond', 'archiwum': 'archive', 'nazwa archiwum': 'archive', 'instytucja': 'archive', 'daty': 'dates',
    'data publikacji': 'pub', 'data udostepnienia': 'pub', 'opublikowano': 'pub',
    'liczba skanow': 'scans', 'ilosc skanow': 'scans', 'skany': 'scans', 'link': 'url', 'adres': 'url', 'url': 'url'}


def _fold(s):
    import unicodedata
    s = unicodedata.normalize('NFD', str(s or '').lower()).replace('ł', 'l')
    return ''.join(c for c in s if not unicodedata.combining(c)).strip()


def pl(n, one, few, many):
    """Polish plural: 1 skan, 2-4 skany (not 12-14), 5+ skanów."""
    if n == 1:
        return one
    return few if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else many


def nac_xlsx(path, month, max_per_fond_titles=3):
    """One item per archive fond in the month's list (a list has ~10,000 unit rows).
    Columns are found by header words, so a renamed or reordered column still reads;
    a list whose headers are not recognised raises, rather than producing wrong items.
    month: 'YYYY-MM' of the data (the file name's month)."""
    import openpyxl
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
    rows = ws.iter_rows(values_only=True)
    cols = None
    for r in rows:  # header may sit below a title row
        found = {}
        for ix, v in enumerate(r):
            f = _fold(v)
            for key, field in NAC_HEAD.items():
                if f and (f == key or f.startswith(key)) and field not in found:
                    found[field] = ix
        if 'sig' in found:
            cols = found
            break
    if not cols:
        raise ValueError(f'{path}: no "sygnatura" header found; check the list layout')
    get = lambda r, k: r[cols[k]] if k in cols and cols[k] < len(r) else None
    groups = {}
    for r in rows:
        sig = str(get(r, 'sig') or '').strip()
        if not sig:
            continue
        parts = sig.split('/')
        fond_key = '/'.join(parts[:2]) if len(parts) >= 2 else sig  # archive no / fond no
        g = groups.setdefault(fond_key, dict(n=0, scans=0, titles=[], years=[], pub=None,
                                             fond=get(r, 'fond'), url=None,
                                             archive=re.sub(r'^\d+\s+', '', str(get(r, 'archive') or '').strip())))
        g['n'] += 1
        try:
            g['scans'] += int(get(r, 'scans') or 0)
        except (TypeError, ValueError):
            pass
        t = str(get(r, 'title') or '').strip()
        if t and t not in g['titles'] and len(g['titles']) < max_per_fond_titles:
            g['titles'].append(t)
        y0, y1 = years_of(str(get(r, 'dates') or '') + ' ' + t)
        if y0:
            g['years'] += [y0, y1]
        pub = get(r, 'pub')
        if pub is not None:
            pub = pub.strftime('%Y-%m-%d') if hasattr(pub, 'strftime') else str(pub)[:10]
            if re.match(r'\d{4}-\d\d-\d\d$', pub) and (g['pub'] is None or pub > g['pub']):
                g['pub'] = pub
        if not g['url'] and get(r, 'url'):
            g['url'] = str(get(r, 'url'))
    y, m = map(int, month.split('-'))
    month_end = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)).isoformat()
    items = []
    for key, g in groups.items():
        fond = str(g['fond'] or '').strip() or f'zespół {key}'
        what = f"{g['n']} {pl(g['n'], 'jednostka', 'jednostki', 'jednostek')} ze skanami" + \
               (f", {g['scans']} {pl(g['scans'], 'skan', 'skany', 'skanów')}" if g['scans'] else '') + \
               (': ' + '; '.join(g['titles']) if g['titles'] else '')
        items.append(dict(
            id=iid('nac', month, key), source='szukajwarchiwach', kind='scans', 
            date=g['pub'] or month_end, place=fond, region=str(g['archive'] or '').strip() or None,
            country='PL', what=what, types=[],
            year_from=min(g['years']) if g['years'] else None,
            year_to=max(g['years']) if g['years'] else None,
            ref=f'sygn. {key}' + (f' ({g["archive"]})' if g['archive'] else ''),
            url=g['url'],  # without a unit link, links.py points to the archive's page
            announce_url='https://www.szukajwarchiwach.gov.pl/aktualnosci'))
    return items


# ---- Archion: "Neue Digitalisate" (last 4 weeks, per day and archive) --------------------
DE_MONTH = {'Januar': 1, 'Februar': 2, 'März': 3, 'April': 4, 'Mai': 5, 'Juni': 6, 'Juli': 7, 'August': 8,
            'September': 9, 'Oktober': 10, 'November': 11, 'Dezember': 12}
ARCHION_EAST = re.compile(r'zentralarchiv|polen|litauen|lettland|russland|baltikum|ostpreu|westpreu|posen|'
                          r'schlesien|pommern|galizien|wolhynien|ukraine|wei[sß]russ', re.I)
ANCHOR = re.compile(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.S)


def parse_archion(page, since):
    """Only books from the former eastern provinces, Poland and the Baltics (most of Archion is
    western Germany). One item per day, archive and parish, linking to the parish page."""
    groups = {}
    for sec in re.split(r'<h2>', page)[1:]:
        dm = re.match(r'\s*(\d{1,2})\.\s*(\w+)\s+(\d{4})\s*</h2>', sec)
        if not dm or dm[2] not in DE_MONTH:
            continue
        day = f'{dm[3]}-{DE_MONTH[dm[2]]:02d}-{int(dm[1]):02d}'
        if day < since:
            continue
        for block in re.split(r'<h3>', sec)[1:]:
            arch = text(re.sub(r'\s*\(\d+\)\s*$', '', block.split('</h3>')[0]))
            for crumb in re.findall(r'<p class="digitized-breadcrumb[^"]*">(.*?)</p>', block, re.S):
                links = [(u, text(t)) for u, t in ANCHOR.findall(crumb)]
                if len(links) < 2 or not ARCHION_EAST.search(arch + ' ' + ' '.join(u + ' ' + t for u, t in links)):
                    continue
                parish_url, parish = links[-2]
                g = groups.setdefault((day, arch, parish), dict(url=parish_url, path=[t for _, t in links[:-2]],
                                                                 books=[], years=[]))
                book = links[-1][1]
                if len(g['books']) < 3:
                    g['books'].append(book)
                y0, y1 = years_of(book)
                if y0:
                    g['years'] += [y0, y1]
                g.setdefault('n', 0)
                g['n'] += 1
    items = []
    for (day, arch, parish), g in groups.items():
        n = g['n']
        items.append(dict(
            id=iid('archion', day, arch, parish), source='archion', kind='scans', date=day, place=parish,
            region=' / '.join(g['path']) or None,
            country='LT' if re.search(r'litau', arch + ' '.join(g['path']), re.I) else 'PL',
            what=f"{n} {pl(n, 'księga kościelna', 'księgi kościelne', 'ksiąg kościelnych')}: " + '; '.join(g['books']),
            types=[], year_from=min(g['years']) if g['years'] else None,
            year_to=max(g['years']) if g['years'] else None, ref=arch,
            url=g['url'] if g['url'].startswith('https://www.archion.de/') else None,
            announce_url=PAGES['archion']))
    return items


# ---- Szukaj w Archiwach home page, tab "Aktualizacje": the newest units with scans ----------
SZWA_UNIT = re.compile(r'_Jednostka_id_jednostki=(\d+)">\s*<p class="opis[^"]*">\s*(.*?)\s*</p>.*?'
                       r'class="daty-box">(.*?)</span>.*?<strong>Zespół</strong>:\s*(.*?)</div>.*?'
                       r'<strong>Archiwum</strong>:\s*(.*?)</div>', re.S)


def szwa_updates(page, seen, today, since):
    """The tab shows no dates: a unit is dated by the day this job first saw it (kept in `seen`,
    unit id -> day). One item per day, archive and fond, linking to the unit if it is the only one."""
    i = page.find('id="galeriaGlownaAktualizacje"')
    j = page.find('id="galeriaGlownaTwojeWyszukiwania"')
    if i < 0:
        return []
    groups = {}
    for uid, title, dates, fond, arch in SZWA_UNIT.findall(page[i:j if j > i else None]):
        day = seen.setdefault(uid, today)
        if day < since:
            continue
        title, dates, fond, arch = text(title), text(dates), text(fond), text(arch)
        g = groups.setdefault((day, arch, fond), dict(units=[], titles=[], years=[]))
        g['units'].append(uid)
        if len(g['titles']) < 3 and title not in g['titles']:
            g['titles'].append(title + (f' ({dates})' if dates else ''))
        y0, y1 = years_of(dates)
        if y0:
            g['years'] += [y0, y1]
    items = []
    for (day, arch, fond, scan), g in groups.items():
        n = len(g['units'])
        what = f"{n} {pl(n, 'jednostka', 'jednostki', 'jednostek')} ze skanami: " + '; '.join(g['titles'])
        place = fond
        items.append(dict(
            id=iid('szwa-akt', day, arch, fond), source='szukajwarchiwach', kind='scans', date=day,
            place=place, region=None, country='PL', what=what, types=[],
            year_from=min(g['years']) if g['years'] else None,
            year_to=max(g['years']) if g['years'] else None, ref=f'{arch}; {fond}',
            url='https://www.szukajwarchiwach.gov.pl/jednostka/-/jednostka/' + g['units'][0],
            announce_url=None))
    return items


# ---- uk.wikisource: new archive pages (Архів:<archive>/<fond>/<opis>[/<sprava>]) --------
UA_ARCH = {  # archive abbreviation -> (Latin abbreviation, place used for watch matching)
    'ЦДІАК': ('CDIAK', 'Kijów'), 'ЦДІАЛ': ('CDIAL', 'Lwów'), 'ДАЛО': ('DALO', 'Lwów'),
    'ДАКО': ('DAKO', 'Kijów'), 'ДАМК': ('DAK', 'Kijów'), 'ДАЖО': ('DAZhO', 'Żytomierz'),
    'ДАІФО': ('DAIFO', 'Stanisławów'), 'ДАТО': ('DATO', 'Tarnopol'), 'ДАВіО': ('DAVinO', 'Winnica'),
    'ДАХмО': ('DAKhmO', 'Chmielnicki'), 'ДАВО': ('DAVO', 'Łuck'), 'ДАРО': ('DARO', 'Równe'),
    'ДАЧвО': ('DAChvO', 'Czerniowce'), 'ДАЗО': ('DAZO', 'Użhorod'), 'ДАОО': ('DAOO', 'Odessa'),
    'ДАЧгО': ('DAChgO', 'Czernihów'), 'ДАЧкО': ('DAChkO', 'Czerkasy'), 'ДАПО': ('DAPO', 'Połtawa'),
    'ДАХО': ('DAKhO', 'Charków'), 'ДАМО': ('DAMO', 'Mikołajów'), 'ДАСО': ('DASO', 'Sumy'),
    'ДАДО': ('DADO', 'Dniepr'), 'ДАКрО': ('DAKrO', 'Kropywnycki'), 'ДАЗпО': ('DAZpO', 'Zaporoże'),
    'ДАВоО': ('DAVolO', 'Łuck'), 'ДАДнО': ('DADnO', 'Dniepr'), 'ДАКіО': ('DAKO', 'Kropywnycki'),
    'ДАЛуО': ('DALuO', 'Ługańsk'), 'ДАДоО': ('DADoO', 'Donieck'), 'ДАХсО': ('DAKhsO', 'Chersoń'),
    'ДАТерО': ('DATO', 'Tarnopol'), 'ДАІФО': ('DAIFO', 'Stanisławów'),
}


def wikisource_new(api_json, since):
    """api_json: the recentchanges answer (rctype=new, Архів: namespace). New pages come in
    bursts of hundreds, so they are grouped: one item per day, archive and fonds. Case pages
    that link a scan (api_json['scan_pages']) form their own 'scans' item; the rest are new
    inventory descriptions."""
    scan_pages = set(api_json.get('scan_pages') or [])
    groups = {}
    for rc in api_json.get('query', {}).get('recentchanges', []):
        title = rc.get('title', '')
        day = rc.get('timestamp', '')[:10]
        if not title.startswith('Архів:') or day < since:
            continue
        parts = title[len('Архів:'):].split('/')
        if parts[0] not in UA_ARCH:  # anyone can create wiki pages: only known archives
            continue
        scan = title in scan_pages
        g = groups.setdefault((day, parts[0], parts[1] if len(parts) > 1 else '', scan),
                              dict(n=0, levels=Counter(), names=[], titles=[]))
        g['n'] += 1
        g['titles'].append(title)
        g['levels'][{1: 'archiwum', 2: 'zespół', 3: 'opis'}.get(len(parts), 'sprawa')] += 1
        m = re.search(r'назва\s*=\s*([^|}]+)', rc.get('comment') or '')
        if m and m[1].strip(' ;.') and len(g['names']) < 2 and m[1].strip() not in g['names']:
            g['names'].append(m[1].strip().rstrip('.…)')[:110])
    items = []
    for (day, arch, fond, scan), g in groups.items():
        lat, place = UA_ARCH.get(arch, (arch, arch))
        lv = ', '.join(f'{n} {pl(n, *forms)}' for lv, forms in
                       [('zespół', ('zespół', 'zespoły', 'zespołów')), ('opis', ('opis', 'opisy', 'opisów')),
                        ('sprawa', ('sprawa', 'sprawy', 'spraw')), ('archiwum', ('strona', 'strony', 'stron'))]
                       for n in [g['levels'][lv]] if n)
        head = 'Nowe skany w Wikiźródłach' if scan else 'Nowe strony w Wikiźródłach'
        what = f'{head}: {lv}' + (': ' + '; '.join(g['names']) if g['names'] else '')
        page = g['titles'][0] if scan and g['n'] == 1 else 'Архів:' + arch + (f'/{fond}' if fond else '')
        items.append(dict(  # inventory items keep the old ids, so history is not listed twice
            id=iid('wikisource', day, arch, fond, 'skany') if scan else iid('wikisource', day, arch, fond),
            source='wikisource', kind='scans' if scan else 'inventory',
            date=day, place=place, region='Ukraina', country='UA', what=what, types=[],
            year_from=None, year_to=None, ref=lat + (f' f. {fond}' if fond else ''),
            url='https://uk.wikisource.org/wiki/' + urllib.parse.quote(page.replace(' ', '_')),
            announce_url='https://uk.wikisource.org/wiki/Спеціальна:Нові_сторінки'))
    return items


# ---- fetching -----------------------------------------------------------------------------
WS_API = 'https://uk.wikisource.org/w/api.php'


def http_get(url, timeout=60):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


def nac_months(today, n=2):
    """The last n data months: a list appears early in the month after its data month."""
    out, d = [], today.replace(day=1)
    for _ in range(max(1, n)):
        d = d - dt.timedelta(days=1)
        out.append(d.strftime('%Y-%m'))
        d = d.replace(day=1)
    return out


def fetch_nac(data_dir, today, n=2):
    got = []
    for month in nac_months(today, n):
        y, m = map(int, month.split('-'))
        up = dt.date(y + (m == 12), m % 12 + 1, 1)  # usually uploaded in the following month
        for folder in (up, dt.date(y, m, 1)):
            url = f'https://nac.gov.pl/wp-content/uploads/{folder:%Y/%m}/swa_nowe_skany_{month}.xlsx'
            try:
                status, raw = http_get(url)
            except Exception:
                continue
            if status == 200 and raw[:2] == b'PK':  # an xlsx is a zip; anything else is a redirect page
                open(f'{data_dir}/swa_nowe_skany_{month}.xlsx', 'wb').write(raw)
                got.append(url)
                break
    return got


def fetch_wikisource(data_dir, days=31):
    days = min(days, 90)  # the wiki keeps 90 days of recent changes
    q = lambda **p: json.loads(http_get(WS_API + '?' + urllib.parse.urlencode({'format': 'json', **p}))[1])
    ns = q(action='query', meta='siteinfo', siprop='namespaces')['query']['namespaces']
    ns_id = next((k for k, v in ns.items() if v.get('*') == 'Архів' or v.get('canonical') == 'Архів'), None)
    start = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime('%Y-%m-%dT%H:%M:%SZ')
    params = dict(action='query', list='recentchanges', rctype='new', rcdir='older', rcend=start,
                  rclimit='500', rcprop='title|timestamp|comment|sizes')  # newest first
    if ns_id is not None:
        params['rcnamespace'] = ns_id
    rc, cont = [], {}
    for _ in range(20):  # 500 a page; follow continuation for longer windows
        d = q(**params, **cont)
        rc += d.get('query', {}).get('recentchanges', [])
        cont = d.get('continue') or {}
        if 'rccontinue' not in cont:
            break
    scans = wikisource_scan_flags(q, [r.get('title', '') for r in rc], data_dir)
    json.dump({'query': {'recentchanges': rc}, 'scan_pages': sorted(t for t, v in scans.items() if v)},
              open(f'{data_dir}/wikisource_new.json', 'w'), ensure_ascii=False)
    return len(rc)


WS_SCAN = re.compile(r'link_commons\s*=\s*[^\s|}]|link_FS\s*=\s*https?://|\[\[\s*(c:|:c:)?(File|Файл)\s*:'
                     r'|familysearch\.org/(ark:|records/images|search/film)|\.(pdf|djvu)\b', re.I)


def ws_is_case(title):
    """Архів:<archive>/<fonds>/<opis>/<case>: the level that holds a scan, if any."""
    return title.startswith('Архів:') and len(title[len('Архів:'):].split('/')) == 4


def wikisource_scan_flags(q, titles, data_dir, max_calls=200):
    """title -> True when a new case page links a scan (a Commons PDF/DjVu, link_commons,
    link_FS or a FamilySearch image link). Cached in raw/wikisource_scans.json, so each page is
    read once; 50 pages a request."""
    path = os.path.join(data_dir, 'wikisource_scans.json')
    cache = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    todo = sorted({t for t in titles if ws_is_case(t) and t not in cache})
    for n in range(0, min(len(todo), max_calls * 50), 50):
        batch = todo[n:n + 50]
        d = q(action='query', prop='revisions', rvprop='content', rvslots='main', formatversion='2',
              titles='|'.join(batch))
        for pg in d.get('query', {}).get('pages', []):
            rev = (pg.get('revisions') or [{}])[0]
            text = rev.get('slots', {}).get('main', {}).get('content') or rev.get('content') or ''
            cache[pg.get('title', '')] = bool(WS_SCAN.search(text))
    keep = set(titles)
    cache = {t: v for t, v in cache.items() if t in keep}  # only the window's pages
    json.dump(cache, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return cache



def get(src, from_dir):
    if from_dir:
        p = os.path.join(from_dir, FILES[src])
        return open(p, encoding='utf-8').read() if os.path.exists(p) else ''
    req = urllib.request.Request(PAGES[src], headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode('utf-8', 'replace')


def skanoteka_links(items, raw):
    """Skanoteka items from the digest carry no link: match them to the fond ids read from the
    'Ostatnio zaktualizowane' list (kept in raw/skanoteka_ids.json), else link that list, not the home page."""
    path = os.path.join(raw, 'skanoteka_ids.json')
    ids = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    for i in items:
        m = re.search(r'genealodzy\.pl/(?:opnw-)?id(\d+)$', i.get('url') or '')
        if i['source'] == 'metryki' and m:
            for k in {i['place'], i['what']}:
                ids[k.lower()] = [m[1], (i.get('ref') or '').split(';')[0].strip()]
    json.dump(ids, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    n = 0
    for i in items:
        if i['source'] != 'metryki' or (i.get('url') or '').rstrip('/') not in ('https://metryki.genealodzy.pl', PAGES['metryki']):
            continue
        name = re.sub(r'^Zespół osobowy,\s*', '', i['what'])
        hit = ids.get(i['what'].lower()) or ids.get(name.lower()) or ids.get(i['place'].lower())
        arch = (i.get('ref') or '').split(';')[0].strip()
        uid = hit[0] if hit and (not arch.startswith('AP ') or not hit[1] or arch.startswith(hit[1])) else None
        i['url'] = f'https://metryki.genealodzy.pl/id{uid}' if uid else PAGES['metryki']
        n += bool(uid)
    return n


def apply_corrections(items, path):
    """Corrections: a corrected line from a correction email replaces the earlier line for the same
    source, day and place; corrections.json drops withdrawn items and fixes wrong titles by id."""
    fixed = {(i['source'], i['date'], i['place']): i['id'] for i in items if i.get('corrects')}
    items = [i for i in items if fixed.get((i['source'], i['date'], i['place']), i['id']) == i['id']]
    corr = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    drop, what = corr.get('drop', {}), corr.get('what', {})
    items = [i for i in items if i['id'] not in drop]
    for i in items:
        i.pop('corrects', None)
        if i['id'] in what:
            i['what'] = what[i['id']]
            i['year_from'], i['year_to'] = years_of(i['what'])
    return items


# ---- content type -------------------------------------------------------------------------
# kind: scans = new images of archival records; index = name index or search database;
# transcription = records retyped or abstracted (also editions built on them);
# inventory = new catalogue/inventory descriptions, no images; print = scans of printed books.
KINDS = ('scans', 'index', 'transcription', 'inventory', 'print')
_TRANSCR = re.compile(r'transkryp|przepisan|sumar(y)?iusz|odpis|regest|edycj', re.I)
_IMAGES = re.compile(r'skan|zdjęć|zdjęcia|obraz(y|ów)|kart\b', re.I)
_INVENT = re.compile(r'wpis(y|ów) katalogow|inwentarz|opis(y|ów) archiwaln', re.I)


def classify(items, overrides=None):
    """Sets each item's kind by what the item is, not by how the announcement was filed:
    the sweep and old adapters called many catalogue and transcription items 'scans' or 'index'.
    Runs over the whole history, so earlier items are relabelled too. overrides: id -> kind."""
    overrides = overrides or {}
    n = 0
    for i in items:
        src, what = i['source'], i.get('what') or ''
        site = (i.get('source_name') or '') + ' ' + (i.get('url') or '')
        k = i.get('kind') if i.get('kind') in KINDS else 'scans'
        if src in ('geneteka', 'projektmazury'):
            k = 'index'
        elif src == 'wikisource':  # case pages linking a scan are grouped as 'Nowe skany ...'
            k = 'scans' if what.startswith('Nowe skany') else 'inventory'
        elif src in ('genealogie-kresowe', 'anteacta') or 'genealogie-kresowe.pl' in site:
            k = 'transcription'
        elif src in ('yandex', 'metryki', 'archion', 'lvia', 'familysearch'):
            k = 'scans'
        elif src in ('szukajwarchiwach', 'genbaza'):
            # unit titles such as 'Sumariusz' or 'Odpis rejestru' name the scanned book, not a transcription
            k = 'index' if src == 'genbaza' and k == 'index' else 'scans'
        elif src != 'other':
            pass  # a known source keeps the kind it was filed with
        elif 'archival.name' in site:
            k = 'index'
        elif 'fond-vopis-sprava' in site or (_INVENT.search(what) and not _IMAGES.search(what)):
            k = 'inventory'
        elif re.search(r'archive\.org|polona\.pl|books\.google', site):
            k = 'print'
        elif _TRANSCR.search(what):
            k = 'transcription'
        elif k == 'index' and _IMAGES.search(what):
            k = 'scans'  # images announced as an index
        k = overrides.get(i['id'], k)
        if k != i.get('kind'):
            i['kind'] = k
            n += 1
    return n


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='docs/items.json')  # new scans only: what the public page shows
    ap.add_argument('--all-out', default='docs/items_all.json')  # every kind; the merge base
    ap.add_argument('--from-dir')
    ap.add_argument('--extra')
    ap.add_argument('--days', type=int, default=30)
    ap.add_argument('--nac-months', type=int, default=2)
    ap.add_argument('--today', default=dt.date.today().isoformat())
    a = ap.parse_args(argv)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I drops the script folder
    since = (dt.date.fromisoformat(a.today) - dt.timedelta(days=a.days)).isoformat()

    items, failed = [], []
    for src, parse in [('geneteka', lambda p: parse_geneteka(p, since)),
                       ('genealogie-kresowe', lambda p: parse_gk(p, a.today)),
                       ('metryki', lambda p: parse_metryki(p, since)),
                       ('archion', lambda p: parse_archion(p, since))]:
        try:
            got = parse(get(src, a.from_dir))
            if not got and src != 'archion':  # Archion: most days nothing from the eastern regions
                failed.append(src)
            items += got
        except Exception as e:  # one source down must not stop the others
            failed.append(src)
            print(f'{src}: {e}', file=sys.stderr)
    # monthly NAC list and new Wikisource archive pages
    raw = a.from_dir or os.path.join(os.path.dirname(a.out) or '.', '..', 'raw')
    os.makedirs(raw, exist_ok=True)
    if not a.from_dir:
        for name, fn in [('nac', lambda: fetch_nac(raw, dt.date.fromisoformat(a.today), a.nac_months)),
                         ('wikisource', lambda: fetch_wikisource(raw, a.days))]:
            try:
                fn()
            except Exception as e:
                failed.append(name); print(f'{name}: {e}', file=sys.stderr)
    for f in sorted(os.listdir(raw)):
        m = re.match(r'swa_nowe_skany_(\d{4}-\d\d)\.xlsx$', f)
        if m:
            try:
                items += nac_xlsx(os.path.join(raw, f), m[1])
                if not a.from_dir:
                    os.remove(os.path.join(raw, f))  # items are kept in items.json; the list is not needed again
            except Exception as e:
                failed.append('nac'); print(f'nac {f}: {e}', file=sys.stderr)
    try:  # Szukaj w Archiwach, newest units (first-seen days kept in raw/szwa_seen.json)
        sp = os.path.join(raw, 'szwa_seen.json')
        seen = json.load(open(sp, encoding='utf-8')) if os.path.exists(sp) else {}
        got = szwa_updates(get('szwa-aktualizacje', a.from_dir), seen, a.today, since)
        seen = {k: v for k, v in seen.items() if v >= since}
        json.dump(seen, open(sp, 'w', encoding='utf-8'), separators=(',', ':'))
        if not got:
            failed.append('szwa-aktualizacje')
        items += got
    except Exception as e:
        failed.append('szwa-aktualizacje'); print(f'szwa-aktualizacje: {e}', file=sys.stderr)
    wp = os.path.join(raw, 'wikisource_new.json')
    if os.path.exists(wp):
        items += wikisource_new(json.load(open(wp, encoding='utf-8')), since)
    # daily digest email (only when the mailbox secrets are set)
    if not a.from_dir:
        try:
            import digest_email
            got = digest_email.fetch()
            items += got
            print('digest email items:', len(got), '(mailbox set)' if os.environ.get('DIGEST_IMAP_HOST') else '(no mailbox secrets)')
        except Exception as e:  # never print mailbox details
            failed.append('digest'); print('digest email: failed (' + type(e).__name__ + ')', file=sys.stderr)
    # direct links: Geneteka parish ids (rejestry.php, cached in raw/), archive pages, catalog searches
    import links
    try:
        page = get('geneteka-rejestry', a.from_dir)
    except Exception as e:
        page = None; print(f'geneteka-rejestry: {e}', file=sys.stderr)
    gmap = links.load_gmap(raw, page)
    print('geneteka parishes for direct links:', len(gmap or {}), '(page', len(page or ''), 'bytes)')
    if a.extra and os.path.exists(a.extra):
        for it in json.load(open(a.extra, encoding='utf-8')):
            it.setdefault('id', iid(it['source'], it['date'], it['place'], it['what']))
            if 'year_from' not in it:
                it['year_from'], it['year_to'] = years_of(it['what'])
            items.append(it)

    base = a.all_out if os.path.exists(a.all_out) else a.out  # first run: items.json still holds every kind
    if os.path.exists(base):  # keep earlier items and first-seen dates
        old = {i['id']: i for i in json.load(open(base, encoding='utf-8'))['items']}
        for i in items:
            if i['id'] in old and old[i['id']]['date'] < i['date']:
                i['date'] = old[i['id']]['date']
            if i['id'] in old and i.get('url') in links.GENERIC and old[i['id']].get('url') not in links.GENERIC:
                i['url'] = old[i['id']]['url']  # keep a direct link found earlier
        new_ids = {i['id'] for i in items}
        items += [i for i in old.values() if i['id'] not in new_ids]
    items = list({i['id']: i for i in items}.values())  # nothing is dropped: older items stay for 'Całość'
    print('skanoteka direct links:', skanoteka_links(items, raw))
    items = apply_corrections(items, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'corrections.json'))
    corr_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'corrections.json')
    overrides = json.load(open(corr_path, encoding='utf-8')).get('kind', {}) if os.path.exists(corr_path) else {}
    print('content types set:', classify(items, overrides), dict(Counter(i['kind'] for i in items)))
    print('direct links added:', links.improve(items, gmap))
    import polish  # Polish readings of Cyrillic titles, originals kept in *_orig
    print('Polish readings added:', polish.apply(items))
    for i in items:
        i.pop('via', None)  # who announced an item is not published
        if i['source'] == 'genealogie-kresowe':  # private transcription project, not an archive publication
            if i.get('ref'):
                i['ref'] = 'CDIAK ' + re.sub(r'^CDIAK[;,]?\s*', '', i['ref'])
            i['hosted_by'] = GK_HOSTED_BY
            i['support_url'] = GK_SUPPORT
    items.sort(key=lambda i: (i['date'], i['source'], i['place']), reverse=True)
    generated = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
    scans = [i for i in items if i['kind'] == 'scans']
    for path, rows in [(a.all_out, items), (a.out, scans)]:
        os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(dict(generated=generated, items=rows), f, ensure_ascii=False, separators=(',', ':'))
    print(len(items), 'items,', len(scans), 'scans in', a.out, dict(Counter(i['source'] for i in scans)),
          'no new items from:', failed or 'none')


if __name__ == '__main__':
    main()
