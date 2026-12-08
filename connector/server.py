"""Archive Arrivals MCP connector (scaffold).

Serves the same items.json the site reads, as three read-only tools.
Run locally:   pip install "mcp>=2.3"  &&  python server.py            (stdio)
Run hosted:    python server.py --http 8000                             (streamable HTTP)
ITEMS_URL or ITEMS_PATH points at the nightly items.json.
"""
import json, os, sys, unicodedata, urllib.request
from mcp.server.mcpserver import MCPServer

ITEMS_PATH = os.environ.get('ITEMS_PATH', os.path.join(os.path.dirname(__file__), '..', 'docs', 'items.json'))
ITEMS_URL = os.environ.get('ITEMS_URL')  # e.g. the public items.json once hosted

mcp = MCPServer('archive-arrivals', instructions='Read-only register of newly published archive material '
                '(indexes, scans, transcriptions) for Polish, Lithuanian, Belarusian and Ukrainian sources. Links and facts only.')


def _load():
    if ITEMS_URL:
        with urllib.request.urlopen(ITEMS_URL, timeout=20) as r:
            return json.load(r)
    with open(ITEMS_PATH, encoding='utf-8') as f:
        return json.load(f)


def _fold(s):
    s = unicodedata.normalize('NFD', (s or '').lower()).replace('ł', 'l')
    return ''.join(c for c in s if not unicodedata.combining(c))


def _stem(w):
    f = _fold(w)
    return f[:-2] if len(f) > 6 else f


def _text(i):
    return _fold(' '.join(str(i.get(k) or '') for k in ('place', 'region', 'what', 'ref')))


@mcp.tool()
def list_new_items(since: str | None = None, until: str | None = None, source: str | None = None,
                   country: str | None = None, place: str | None = None,
                   year_from: int | None = None, year_to: int | None = None, limit: int = 50) -> list[dict]:
    """New archive material, newest first. Dates are YYYY-MM-DD. source is one of geneteka,
    genealogie-kresowe, szukajwarchiwach, wikisource. country is PL, LT, BY,
    UA or XX. year_from/year_to keep items whose records overlap that span. genealogie-kresowe
    items are a private transcription project hosted by genealogie-kresowe.pl, not archive
    publications: credit them as such (hosted_by); CDIAK in ref is only the archival reference."""
    out = []
    for i in _load()['items']:
        if i.get('kind') == 'notice':
            continue
        if since and i['date'] < since or until and i['date'] > until:
            continue
        if source and i['source'] != source or country and i['country'] != country.upper():
            continue
        if place and _stem(place) not in _text(i):
            continue
        if year_from or year_to:
            if i.get('year_from') is None:
                continue
            if year_from and i['year_to'] < year_from or year_to and i['year_from'] > year_to:
                continue
        out.append(i)
        if len(out) >= limit:
            break
    return out


@mcp.tool()
def watch_matches(places: list[str], since: str | None = None) -> dict:
    """For each watched place, the new items that name it (place, fond or description)."""
    items = [i for i in _load()['items'] if i.get('kind') != 'notice' and (not since or i['date'] >= since)]
    return {p: [i for i in items if _stem(p) in _text(i)] for p in places}


@mcp.tool()
def list_sources() -> dict:
    """Sources in the register, how each is collected, and when the data was built."""
    d = _load()
    counts = {}
    for i in d['items']:
        counts[i['source']] = counts.get(i['source'], 0) + 1
    return {'generated': d['generated'], 'items_per_source': counts,
            'collection': {'geneteka': 'news.php dated list', 'genealogie-kresowe': '/ksiegi/ new-books block',
                           'szukajwarchiwach': 'NAC monthly spreadsheet of new scans',
                           'wikisource': 'MediaWiki API, new Архів: pages'}}


if __name__ == '__main__':
    if '--http' in sys.argv:
        mcp.run(transport='streamable-http', port=int(sys.argv[sys.argv.index('--http') + 1]))
    else:
        mcp.run()
