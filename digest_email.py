"""Optional mailbox input -> register items.

Some sources announce new material only in posts or newsletters. If a mailbox is configured,
this module reads messages in a simple line format from it over IMAP and turns each entry into
an item. Only facts and direct links are kept: links to social-media posts are dropped, and
nothing about the mailbox, its messages or their senders is printed or written.

All settings come from environment variables (GitHub Actions secrets):
  DIGEST_IMAP_HOST, DIGEST_IMAP_USER, DIGEST_IMAP_PASSWORD, DIGEST_FROM   required
  DIGEST_SUBJECT   words the subject must contain (optional)
Only messages from DIGEST_FROM whose sender the receiving server confirmed (DMARC or DKIM)
are read. Messages read more than two days ago are deleted from the mailbox.

Line format:
  <Source> | <kind> | YYYY-MM-DD | <url(s)>
  Site links: <url> <url> …            (optional)
  - <place> | <what> | <where: source; archive; ref> | <url>   (url optional)

Test: python digest_email.py <saved_message.txt>
"""
import hashlib, json, re, sys

HEAD = re.compile(r'^(?P<src>[^|]+?) \| (?P<kind>[^|]+?) \|\s*(?P<date>\d{4}-\d\d-\d\d)\s*\|(?P<rest>.*)$')
NOTE = re.compile(r'^(Missing items|Corrections|Note:|Withdrawn)[^|]*$')  # parts of a correction email
SECTION = re.compile(r'^(New material|Other items|[^|]*\(site log\)|Wikisource \(|Other sources found|'
                     r'Other new sources|Sources:|Site links:|New sources added|End of |Legend:|[^|]*, \d{4}-\d\d-\d\d)')
REGION = {'DS': 'dolnośląskie', 'KP': 'kujawsko-pomorskie', 'LB': 'lubelskie', 'LS': 'lubuskie',
          'LD': 'łódzkie', 'MP': 'małopolskie', 'MZ': 'mazowieckie', 'WA': 'Warszawa', 'OP': 'opolskie',
          'PK': 'podkarpackie', 'PL': 'podlaskie', 'PM': 'pomorskie', 'SL': 'śląskie', 'SK': 'świętokrzyskie',
          'WM': 'warmińsko-mazurskie', 'WP': 'wielkopolskie', 'ZP': 'zachodniopomorskie', 'UK': 'Ukraina',
          'BR': 'Białoruś', 'LT': 'Litwa', 'PO': 'pozostałe'}
REG_COUNTRY = {'UK': 'UA', 'BR': 'BY', 'LT': 'LT', 'PO': 'XX'}
SRC = [  # first token of the "where" column -> source key, default link
    ('geneteka', 'geneteka', 'https://geneteka.genealodzy.pl/'),
    ('familysearch', 'familysearch', 'https://www.familysearch.org/search/catalog'),
    ('szukajwarchiwach', 'szukajwarchiwach', 'https://www.szukajwarchiwach.gov.pl/'),
    ('genbaza', 'genbaza', 'https://genbaza.pl/'),
    ('genealogie-kresowe', 'genealogie-kresowe', 'https://genealogie-kresowe.pl/ksiegi/'),
    ('wikisource', 'wikisource', 'https://uk.wikisource.org/'),
    ('skanoteka', 'metryki', 'https://metryki.genealodzy.pl/'),
    ('metryki', 'metryki', 'https://metryki.genealodzy.pl/'),
    ('epaveldas', 'lvia', 'https://www.epaveldas.lt/'),
    ('lvia', 'lvia', 'https://www.archyvai.lt/'),
    ('eais', 'lvia', 'https://www.archyvai.lt/'),
    ('projektmazury', 'projektmazury', 'https://www.projektmazury.org/wyszukiwarka/'),
    ('anteacta', 'anteacta', 'https://anteacta.pl/'),
    ('agad', 'szukajwarchiwach', 'https://www.szukajwarchiwach.gov.pl/'),
    ('nac', 'szukajwarchiwach', 'https://www.szukajwarchiwach.gov.pl/'),
    ('yandex', 'yandex', 'https://yandex.ru/archive/'),
    ('lubgens', 'lubgens', 'https://regestry.lubgens.eu/news.php'),  # monthly index news, no per-parish link
    ('litvaksig', 'litvaksig', 'https://www.litvaksig.org/'),  # All Lithuania Database, quarterly
    ('jewishgen', 'litvaksig', 'https://www.litvaksig.org/'),  # Yandex "Poisk po arkhivam" (Russia)
]
SKIP = re.compile(r'zrodlacyfrowe|źródła ?cyfrowe', re.I)  # listed on that site itself, never here
POST_HOST = re.compile(r'https?://([\w-]+\.)?(facebook|fb|instagram|x|twitter|t)\.(com|me|co)/')  # social posts: never kept
KIND = {'index': 'index', 'scans': 'scans', 'new uploads': 'scans', 'transcription': 'transcription',
        'inventory': 'inventory', 'catalogue': 'inventory', 'catalog': 'inventory', 'print': 'print'}


def iid(*parts):
    return hashlib.sha1('|'.join(parts).encode()).hexdigest()[:12]


def years_of(text):
    ys, century = [], None
    for m in re.finditer(r'(?<![\d])(1[3-9]\d\d|\d\d)(?![\d])', text):
        tok = m.group(1)
        if len(tok) == 4:
            ys.append(int(tok)); century = int(tok) // 100
        elif century is not None and re.search(r'[-,]\s*$', text[:m.start()]):
            ys.append(century * 100 + int(tok))
    ys = [y for y in ys if 1300 <= y <= 1999]
    return (min(ys), max(ys)) if ys else (None, None)


def record_types(spec):
    out = set()
    for tok in re.findall(r'\b(Sk|[UMZ]+)', spec):
        if tok == 'Sk':
            out.add('index')
        else:
            out.update({'U': 'births', 'M': 'marriages', 'Z': 'deaths'}[c] for c in tok)
    return sorted(out)


def unwrap(text):
    """Join the mailer's wrapped lines back into logical lines."""
    out = []
    lines = [l.strip() for l in text.replace('\r', '').split('\n') if l.strip()]
    for ix, line in enumerate(lines):
        nxt = lines[ix + 1] if ix + 1 < len(lines) else ''
        starts = (line.startswith('- ') or HEAD.match(line) or SECTION.match(line) or NOTE.match(line)
                  or (' | ' in line and not line.startswith(('|', 'http')) and HEAD.match(line + ' ' + nxt)))
        if starts or not out:
            out.append(line)
        else:
            out[-1] += ('' if out[-1].endswith(('/', '-')) and not line.startswith('|') else ' ') + line
    return out


def source_of(where):
    w = where.lower().replace(' ', '')
    for key, src, url in SRC:
        if w.startswith(key):
            return src, url
    return 'other', None


def country_of(*texts):
    t = ' '.join(texts)
    if re.search(r'ЦГИА|ЦДІА|CDIA|ДА[А-ЯІ]|genealogie-kresowe|Ukrain', t) or re.search(r'[А-Яа-яІіЇї]{4}', t):
        return 'UA'
    if re.search(r'LVIA|Litw|epaveldas', t):
        return 'LT'
    if re.search(r'NIAB|Białoru', t):
        return 'BY'
    return 'PL'


def parse(text, msg_date=None):
    items, head, section, heads = [], None, None, []
    dm = re.search(r'^[^|\n]*, (\d{4}-\d\d-\d\d)', text, re.M)
    email_date = msg_date or (dm[1] if dm else None)
    corr = False  # inside the 'Corrections' part of a correction email
    for line in unwrap(text):
        if NOTE.match(line):
            corr = line.startswith('Corrections')
            continue
        if line.startswith('Site links:') and head is not None:
            head['links'] += [u for u in re.findall(r'https://\S+', line) if not POST_HOST.search(u)]
            continue
        sm = SECTION.match(line)
        if sm:
            section = sm.group(1)
            if section == 'Other items' and email_date:
                head = dict(src='Other', kind='scans', date=email_date, site=None, links=[], items=[])
                heads.append(head)
            elif section.endswith('(site log)'):
                head = None
            elif section.startswith(('Sources:', 'Other sources found', 'Other new sources', 'End of',
                                   'Legend', 'New sources added')) or re.search(r', \d{4}-\d\d-\d\d', section):
                head = None
            continue
        hm = HEAD.match(line)
        if hm:
            urls = re.findall(r'https://\S+', hm['rest'])
            site = next((u for u in urls if not POST_HOST.search(u)), None)
            head = dict(src=hm['src'].strip(), kind=hm['kind'].strip().lower(), date=hm['date'], site=site,
                        links=[u for u in urls if not POST_HOST.search(u)], items=[])
            heads.append(head)
            continue
        if not line.startswith('- ') or head is None:
            continue
        own = [u for u in re.findall(r'https://\S+', line) if not POST_HOST.search(u)]
        line = re.sub(r'\s*\|?\s*https?://\S+', '', line)  # http:// links are dropped too
        cols = [c.strip() for c in line[2:].split(' | ')]
        if len(cols) < 2 or re.match(r'(no new|none)', cols[0], re.I):
            continue
        place, what = cols[0], re.sub(r'\s+in (the )?post\b', '', cols[1])
        what = what.replace('years not stated', 'lata nie podane')
        where = cols[2] if len(cols) > 2 else head['src']
        if SKIP.search(where) or SKIP.search(head['src']) or where.lower().startswith('geneteka'):
            continue  # Geneteka is read directly from its own list (same entries, other dates)
        src, default_url = source_of(where)
        if src == 'other':
            src, default_url = source_of(head['src'])
        ref = '; '.join(p.strip() for p in where.split(';')[1:]) or None
        region, country = None, None
        gm = re.match(r'^(.*?)\s*\((\w\w)\)$', place)
        if src == 'geneteka' and gm and gm[2] in REGION:
            place, region, country = gm[1], REGION[gm[2]], REG_COUNTRY.get(gm[2], 'PL')
        country = country or ('RU' if src == 'yandex' else 'LT' if src == 'litvaksig' else country_of(place, what, where))
        kind = KIND.get(head['kind'].split(',')[0].strip(), 'scans')
        if src == 'geneteka':
            kind = 'index'
        elif src == 'genealogie-kresowe':
            kind = 'transcription'
        y0, y1 = years_of(what)
        # ids match the old crawl adapters' ids, so the same arrival is never listed twice
        if src == 'geneteka':
            item_id = iid('geneteka', head['date'], place, what)
        elif src == 'genealogie-kresowe' and head['site'] and '/ksiegi/' in head['site']:
            item_id = iid('gk', head['site'].rstrip('/').split('/')[-2])
        else:
            item_id = iid(src, head['date'], place, what)
        if src == 'other' and 'projektmazury' in ' '.join(head['links']):
            src = 'projektmazury'
        via = None  # who announced it is not published
        it = dict(id=item_id, source=src, kind=kind, date=head['date'], place=place, region=region,
                  country=country, what=what, types=[], year_from=y0, year_to=y1, ref=ref,
                  url=own[0] if own else None, announce_url=None, via=via, _default=default_url)
        if src == 'other':  # a source with no adapter yet: keep its name so the item says where it is
            # only a site address from the line's source column, never the announcer's name
            name = re.sub(r'^https?://(www\.)?', '', where.split(';')[0].strip().lower()).split('/')[0]
            if len(cols) > 2 and re.fullmatch(r'[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}', name) and not SKIP.search(name):
                it['source_name'] = name
        if corr:  # replaces the earlier line for the same place, source and day
            it['corrects'] = True
        head['items'].append(it)
        items.append(it)
    # links given for a whole post: one link serves all its lines, or one per line in order
    for h in heads:
        its = [i for i in h['items'] if not i['url']]
        if len(h['links']) == 1 or (h['links'] and len(h['links']) != len(its)):
            for i in its:
                i['url'] = h['links'][0] if len(h['links']) == 1 else None
        else:
            for i, u in zip(its, h['links']):
                i['url'] = u
    for i in items:
        d = i.pop('_default')
        i['url'] = i['url'] or d
    return items


MAX_PER_EMAIL = 400


def want_from_env():
    import os
    return (os.environ.get('DIGEST_FROM') or '').strip().lower()


def genuine(msg, want_from):
    """True only when the From address is exactly the digest sender AND the receiving server
    (the first Authentication-Results header, added by the mailbox's own provider) says DMARC
    passed for that sender's domain. A forged From fails DMARC, so it is ignored."""
    return why_not(msg, want_from) is None


def why_not(msg, want_from):
    """None when the message is genuine, else a short reason (no addresses, for the public log)."""
    from email.utils import parseaddr
    addr = parseaddr(str(msg['from'] or ''))[1].lower()
    if not want_from or addr != want_from.strip().lower():
        return 'other sender'
    ar = ' '.join((msg.get_all('Authentication-Results') or [''])[:1]).lower()
    dom = re.escape(addr.rsplit('@', 1)[-1])
    if re.search(r'dmarc=pass\b[^;]*header\.from=' + dom + r'\b', ar):
        return None
    if re.search(r'dkim=pass\b[^;]*header\.(i=[^;\s]*@|d=)' + dom + r'\b', ar):
        return None  # DKIM signed by the sender's own domain: as strong as DMARC here
    return 'sender not confirmed by the mail server'


def fetch(days=3):
    """Items from digest emails of the last few days. Returns [] when no mailbox is set."""
    import email, imaplib, os, datetime as dt
    from email.policy import default
    host, user, pw = (os.environ.get(k) for k in ('DIGEST_IMAP_HOST', 'DIGEST_IMAP_USER', 'DIGEST_IMAP_PASSWORD'))
    if not (host and user and pw):
        return []
    if not want_from_env():
        print('digest email: DIGEST_FROM not set, mailbox not read', file=sys.stderr)
        return []
    want_subject = (os.environ.get('DIGEST_SUBJECT') or '').lower()
    want_from = (os.environ.get('DIGEST_FROM') or '').lower()
    since = (dt.date.today() - dt.timedelta(days=days)).strftime('%d-%b-%Y')
    items, rejected = [], {}
    with imaplib.IMAP4_SSL(host) as box:
        box.login(user, pw)
        box.select('INBOX')
        old = (dt.date.today() - dt.timedelta(days=2)).strftime('%d-%b-%Y')
        _, data = box.search(None, 'SINCE', since)
        for num in data[0].split():
            _, parts = box.fetch(num, '(RFC822)')
            msg = email.message_from_bytes(parts[0][1], policy=default)
            if want_subject not in str(msg['subject'] or '').lower():
                continue
            why = why_not(msg, want_from)
            if why:
                rejected[why] = rejected.get(why, 0) + 1
                continue
            body = msg.get_body(preferencelist=('plain',))
            if body is not None:
                items += parse(body.get_content())[:MAX_PER_EMAIL]
        # clean up: genuine messages older than two days are no longer needed
        _, olds = box.search(None, 'BEFORE', old)
        for num in olds[0].split():
            _, parts = box.fetch(num, '(BODY.PEEK[HEADER])')
            if why_not(email.message_from_bytes(parts[0][1], policy=default), want_from) is None:
                box.store(num, '+FLAGS', '\\Deleted')
        box.expunge()
    if rejected:
        print('digest email: ignored', ', '.join(f'{n} ({w})' for w, n in rejected.items()), file=sys.stderr)
    return items


if __name__ == '__main__':
    its = parse(open(sys.argv[1], encoding='utf-8').read())
    from collections import Counter
    print(len(its), Counter(i['source'] for i in its))
    for i in its[:3] + its[-3:]:
        print(json.dumps(i, ensure_ascii=False))
