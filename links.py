"""Direct links: send each item to the record's own page instead of a site's home page.

  Geneteka            the parish's index for the record type (rid from rejestry.php,
                      read once a day and cached in raw/geneteka_rid.json)
  Szukaj w Archiwach  the fonds page when the digest gives it, otherwise the archive's page
  GenBaza             the archive's folder (GenBaza is never read automatically, so the
                      archive list below is fixed; other archives keep the home page)
  FamilySearch        a catalog search for the fonds' title
"""
import html, json, os, re, urllib.parse

GENERIC = {  # links that are only a site's home or search page
    'https://geneteka.genealodzy.pl/', 'https://geneteka.genealodzy.pl',
    'https://geneteka.genealodzy.pl/index.php?op=se&lang=pol',
    'https://www.szukajwarchiwach.gov.pl/', 'https://genbaza.pl/',
    'https://www.familysearch.org/search/catalog', 'https://metryki.genealodzy.pl/',
    'https://www.archyvai.lt/', 'https://www.epaveldas.lt/',
}
GENERIC_PREFIX = ('https://www.familysearch.org/search/catalog/results',)  # catalog searches: replaced when possible
REGC = {'dolnośląskie': 'ds', 'kujawsko-pomorskie': 'kp', 'lubelskie': 'lb', 'lubuskie': 'ls',
        'łódzkie': 'ld', 'małopolskie': 'mp', 'mazowieckie': 'mz', 'Warszawa': 'wa', 'opolskie': 'op',
        'podkarpackie': 'pk', 'podlaskie': 'pl', 'pomorskie': 'pm', 'śląskie': 'sl',
        'świętokrzyskie': 'sk', 'warmińsko-mazurskie': 'wm', 'wielkopolskie': 'wp',
        'zachodniopomorskie': 'zp', 'Ukraina': 'uk', 'Białoruś': 'br', 'Litwa': 'lt', 'pozostałe': 'po'}
TAGS = ('usc', 'gr.-kat.', 'ewang.-ref.', 'ewang.', 'mojż.', 'prawosł.', 'aneksy', 'ormiańsko-kat.')
CLASS = {'U': 'B', 'M': 'S', 'Z': 'D'}


def _norm(s):
    return re.sub(r'[\s.]+', '', html.unescape(s).lower())


def _parts(name):
    s = re.sub(r'\(m\.[^)]*\)', '', html.unescape(name).lower())
    tags = set()
    for t in TAGS:
        if t in s:
            tags.add(t)
            s = s.replace('(' + t + ')', '').replace(t, '')
    base = re.split(r'\s*[-(]\s*', s.strip())[0]
    return _norm(base), '|'.join(sorted(tags))


def geneteka_map(page):
    """rejestry.php -> {"base|tags|region": [[name, class, rid, w], ...]}"""
    m = {}
    for c, rid, w, name in re.findall(r'<a class="(\w)" href="(?:https://geneteka\.genealodzy\.pl/)?index\.php\?'
                                      r'rid=(\d+)&(?:amp;)?w=(\w+)&(?:amp;)?op=gt"[^>]*>([^<]+)</a>', page):
        b, t = _parts(name)
        m.setdefault(f'{b}|{t}|{w[-2:]}', []).append([_norm(name), c, rid, w])
    return m


def geneteka_link(place, region, what, gmap):
    b, t = _parts(place)
    reg = REGC.get(region, '')
    cands = gmap.get(f'{b}|{t}|{reg}')
    if not cands:  # parish not matched: that region's Geneteka search
        w = next((v[0][3] for k, v in gmap.items() if k.endswith('|' + reg)), None) if reg else None
        return f'https://geneteka.genealodzy.pl/index.php?op=gt&lang=pol&w={w}' if w else None
    letter = next((ch for ch in re.sub(r'\bSk', '', what) if ch in CLASS), 'U')
    full = _norm(re.sub(r'\(m\.[^)]*\)', '', place))
    best = sorted(cands, key=lambda c: (c[1] != CLASS[letter], c[0] != full))[0]
    return f'https://geneteka.genealodzy.pl/index.php?op=gt&lang=pol&w={best[3]}&rid={best[2]}'


SZWA = 'https://www.szukajwarchiwach.gov.pl/web/'
AP_CITY = {  # archive as the digest names it -> its page on szukajwarchiwach
    'białystok': 'archiwum-panstwowe-w-bialymstoku', 'łomża': 'archiwum-panstwowe-w-bialymstoku-oddzial-w-lomzy',
    'bydgoszcz': 'archiwum-panstwowe-w-bydgoszczy', 'częstochowa': 'archiwum-panstwowe-w-czestochowie',
    'gdańsk': 'archiwum-panstwowe-w-gdansku', 'gorzów wielkopolski': 'archiwum-panstwowe-w-gorzowie-wielkopolskim',
    'kalisz': 'archiwum-panstwowe-w-kaliszu', 'katowice': 'archiwum-panstwowe-w-katowicach',
    'racibórz': 'archiwum-panstwowe-w-katowicach-oddzial-w-raciborzu',
    'gliwice': 'archiwum-panstwowe-w-katowicach-oddzial-w-gliwicach',
    'kielce': 'archiwum-panstwowe-w-kielcach', 'sandomierz': 'archiwum-panstwowe-w-kielcach-oddzial-w-sandomierzu',
    'koszalin': 'archiwum-panstwowe-w-koszalinie', 'kraków': 'archiwum-narodowe-w-krakowie',
    'leszno': 'archiwum-panstwowe-w-lesznie', 'lublin': 'archiwum-panstwowe-w-lublinie',
    'łódź': 'archiwum-panstwowe-w-lodzi', 'sieradz': 'archiwum-panstwowe-w-lodzi-oddzial-w-sieradzu',
    'olsztyn': 'archiwum-panstwowe-w-olsztynie', 'opole': 'archiwum-panstwowe-w-opolu',
    'piotrków trybunalski': 'archiwum-panstwowe-w-piotrkowie-trybunalskim', 'płock': 'archiwum-panstwowe-w-plocku',
    'poznań': 'archiwum-panstwowe-w-poznaniu', 'przemyśl': 'archiwum-panstwowe-w-przemyslu',
    'radom': 'archiwum-panstwowe-w-radomiu', 'rzeszów': 'archiwum-panstwowe-w-rzeszowie',
    'siedlce': 'archiwum-panstwowe-w-siedlcach', 'suwałki': 'archiwum-panstwowe-w-suwalkach',
    'szczecin': 'archiwum-panstwowe-w-szczecinie', 'toruń': 'archiwum-panstwowe-w-toruniu',
    'warszawa': 'archiwum-panstwowe-w-warszawie', 'wrocław': 'archiwum-panstwowe-we-wroclawiu',
    'zamość': 'archiwum-panstwowe-w-zamosciu', 'zielona góra': 'archiwum-panstwowe-w-zielonej-gorze',
    'agad': 'archiwum-glowne-akt-dawnych', 'aan': 'archiwum-akt-nowych', 'nac': 'narodowe-archiwum-cyfrowe',
}
GENBAZA = {
 "aan-warszawa": "https://genbaza.pl/metryki/fyf7wt95p1/aan-warszawa-2",
 "ad-kielce": "https://genbaza.pl/metryki/bkb8feqmx6/ad-kielce",
 "ad-pelplin": "https://genbaza.pl/metryki/b2racg63fk/ad-pelplin",
 "an-krakow": "https://genbaza.pl/metryki/nx405k3srf/an-krakow-29",
 "ap-bydgoszcz": "https://genbaza.pl/metryki/3cdgp5vvsf/ap-bydgoszcz-6",
 "ap-chelm": "https://genbaza.pl/metryki/dm7evj6qbv/ap-chelm-36",
 "ap-czestochowa": "https://genbaza.pl/metryki/k2f3bhzarb/ap-czestochowa-8",
 "ap-elk": "https://genbaza.pl/metryki/s7svkjxecf/ap-elk-64",
 "ap-gdansk": "https://genbaza.pl/metryki/mgx4c1rc0w/ap-gdansk-10",
 "ap-gniezno": "https://genbaza.pl/metryki/k6014bbtm0/ap-gniezno-92",
 "ap-grodzisk-mazowiecki": "https://genbaza.pl/metryki/9ev6yddk58/ap-grodzisk-mazowiecki-73",
 "ap-kalisz": "https://genbaza.pl/metryki/8vtqy5xx1r/ap-kalisz-11",
 "ap-katowice": "https://genbaza.pl/metryki/2n13at19gp/ap-katowice-12",
 "ap-kielce": "https://genbaza.pl/metryki/bkazr0fdwc/ap-kielce-21",
 "ap-konin": "https://genbaza.pl/metryki/9p4nzkqfjz/ap-konin-54",
 "ap-koszalin": "https://genbaza.pl/metryki/aqsqcq96vv/ap-koszalin-26",
 "ap-kutno": "https://genbaza.pl/metryki/0pr503txz3/ap-kutno-51",
 "ap-leczyca": "https://genbaza.pl/metryki/z4hep8yhtr/ap-leczyca-52",
 "ap-lomza": "https://genbaza.pl/metryki/t7n73674g7/ap-lomza-05",
 "ap-lowicz": "https://genbaza.pl/metryki/wyp3dyxm88/ap-lowicz-75",
 "ap-lodz": "https://genbaza.pl/metryki/j75w06gbp2/ap-lodz-39",
 "ap-mlawa": "https://genbaza.pl/metryki/pwe1b6aeqr/ap-mlawa-76",
 "ap-olsztyn": "https://genbaza.pl/metryki/asph3tchxn/ap-olsztyn-42",
 "ap-opole": "https://genbaza.pl/metryki/w6jy9zv37p/ap-opole-45",
 "ap-otwock": "https://genbaza.pl/metryki/kws756mq6b/ap-otwock-78",
 "ap-piotrkow-trybunalski": "https://genbaza.pl/metryki/arkdwyz3zq/ap-piotrkow-trybunalski-48",
 "ap-plock": "https://genbaza.pl/metryki/v19shk23p9/ap-plock-50",
 "ap-przemysl": "https://genbaza.pl/metryki/rdj7w1gapv/ap-przemysl-56",
 "ap-pultusk": "https://genbaza.pl/metryki/k7hhda4kz6/ap-pultusk-79",
 "ap-raciborz": "https://genbaza.pl/metryki/mn9mdrg1hb/ap-raciborz-18",
 "ap-radom": "https://genbaza.pl/metryki/cxpx1zc5p8/ap-radom-58",
 "ap-rzeszow": "https://genbaza.pl/metryki/8b5wvyhg48/ap-rzeszow-59",
 "ap-sandomierz": "https://genbaza.pl/metryki/0dqd0s8s8a/ap-sandomierz-24",
 "ap-sanok": "https://genbaza.pl/metryki/cg2vg61d7w/ap-sanok-60",
 "ap-sieradz": "https://genbaza.pl/metryki/277sf6qfm3/ap-sieradz-41",
 "ap-slupsk": "https://genbaza.pl/metryki/m9mwk8qyv8/ap-slupsk-27",
 "ap-suwalki": "https://genbaza.pl/metryki/q1xhgn7pm3/ap-suwalki-63",
 "ap-szczecinek": "https://genbaza.pl/metryki/rz3k6v5q2k/ap-szczecinek-28",
 "ap-warszawa": "https://genbaza.pl/metryki/88q24x2q56/ap-warszawa-72",
 "ap-wloclawek": "https://genbaza.pl/metryki/yykp3pdjz9/ap-wloclawek-71",
 "ap-zamosc": "https://genbaza.pl/metryki/8y6myx8fj9/ap-zamosc-88"
}
FOLD = str.maketrans('ąćęłńóśźż', 'acelnoszz')


def _archive(ref):
    """'AP Leszno; Akta gminy …' -> 'leszno' (or 'agad', 'aan', 'nac')."""
    m = re.search(r'\b(AGAD|AAN|NAC)\b', ref or '')
    if m:
        return m[1].lower()
    m = re.search(r'\bA[PN] ([A-ZŁŚŻŹĆ][\wąćęłńóśźż]+(?: [A-ZŁŚŻŹĆ][\wąćęłńóśźż]+)?)', ref or '')
    return m[1].lower() if m else None


# Fonds already looked up on szukajwarchiwach (name -> zespol id), for exact links.
SZWA_ZESPOL = {
    'Akta gminy Śmigiel': 26935, 'Akta gminy Piaski': 26925, 'Akta gminy Krzywiń': 26932,
    'Akta gminy Krobia': 26924, 'Akta miasta Kościan': 26906,
    'Starostwo Powiatowe w Gostyniu': 27061,
}


def szwa_link(ref, what=''):
    for k, v in SZWA_ZESPOL.items():
        if k in (ref or '') + ' ' + (what or ''):
            return 'https://www.szukajwarchiwach.gov.pl/zespol/-/zespol/%d' % v
    m = re.search(r'Archiwum (Państwowe|Narodowe) we? [^;()]+|Archiwum Główne Akt Dawnych|Archiwum Akt Nowych'
                  r'|Narodowe Archiwum Cyfrowe', ref or '')
    if m:  # full name, e.g. from the NAC list: slug of the name
        return SZWA + re.sub(r'\s+', '-', m[0].replace('.', ' ').strip().lower().translate(FOLD))
    a = _archive(ref) or ''
    for k in (a, a.split(' ')[0]):
        if k in AP_CITY:
            return SZWA + AP_CITY[k]
    return None


def genbaza_link(ref):
    a = _archive(ref)
    if not a:
        return None
    k = a.translate(FOLD).replace(' ', '-')
    return GENBAZA.get('ap-' + k) or GENBAZA.get('an-' + k) or GENBAZA.get(k + '-warszawa')


WS_ARCH = {'ЦГИАК': 'ЦДІАК', 'ЦДІАК': 'ЦДІАК', 'CDIAK': 'ЦДІАК', 'ЦГИАЛ': 'ЦДІАЛ', 'ЦДІАЛ': 'ЦДІАЛ', 'CDIAL': 'ЦДІАЛ'}


def familysearch_ws_link(ref, place):
    """Ukrainian archives: the fonds page on uk.wikisource, which lists every case with its
    FamilySearch film link. Used when the digest gives no film link of its own."""
    arch = next((v for k, v in WS_ARCH.items() if k in (ref or '')), None)
    if not arch:
        return None
    m = re.search(r'(?:fond|zespół|Фонд|Zespół)\s*(\d+)', (ref or '') + ' ' + (place or ''))
    page = 'Архів:' + arch + (f'/{m[1]}' if m else '')
    return 'https://uk.wikisource.org/wiki/' + urllib.parse.quote(page)


def familysearch_link(place):
    title = re.sub(r'^Фонд \d+\.\s*', '', place)
    title = re.split(r'[,(]', title)[0].replace('"', '').strip()
    return 'https://www.familysearch.org/search/catalog/results?count=20&query=' + \
        urllib.parse.quote('+keywords:"' + title + '"')


def improve(items, gmap=None):
    """Give every item that has only a home or search link the most direct link available."""
    n = 0
    for i in items:
        if i.get('url') and i['url'] not in GENERIC and not i['url'].startswith(GENERIC_PREFIX):
            continue
        new = None
        if i['source'] == 'geneteka' and gmap:
            new = geneteka_link(i['place'], i.get('region'), i.get('what', ''), gmap)
        elif i['source'] == 'szukajwarchiwach':
            new = szwa_link(i.get('ref'), i.get('what'))
        elif i['source'] == 'genbaza':
            new = genbaza_link(i.get('ref'))
        elif i['source'] == 'familysearch':
            new = familysearch_ws_link(i.get('ref'), i.get('place_orig') or i['place']) or \
                familysearch_link(i.get('place_orig') or i['place'])
        if new:
            i['url'] = new
            n += 1
    return n


def load_gmap(raw_dir, page=None):
    """Geneteka map from a fresh rejestry.php page, else the cached copy."""
    path = os.path.join(raw_dir, 'geneteka_rid.json')
    if page:
        m = geneteka_map(page)
        if len(m) > 1000:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(m, f, ensure_ascii=False, separators=(',', ':'))
            return m
    return json.load(open(path, encoding='utf-8')) if os.path.exists(path) else None
