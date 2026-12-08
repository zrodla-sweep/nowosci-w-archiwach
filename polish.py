"""Polish readings of Cyrillic (Ukrainian and Russian) titles.

Archive titles from Ukrainian archives come in Cyrillic. Each one gets a Polish reading:
known archive terms and place names in their Polish form (Київ -> Kijów, метричні книги ->
księgi metrykalne), everything else transliterated by Polish rules (Золотоноша -> Zołotonosza).
The original stays in the item (place_orig, what_orig) for search and checking.
"""
import re

CYR = re.compile(r'[А-Яа-яЁёІіЇїЄєҐґ]')

# multi-word terms first; matched case-insensitively at word starts
TERMS = [
    ('київська духовна консисторія', 'Kijowski konsystorz duchowny'),
    ('київське охоронне відділення', 'Kijowski oddział ochrany'),
    ('київське намісницьке правління', 'Kijowski zarząd namiestnictwa'),
    ('метричні книги', 'księgi metrykalne'), ('метрические книги', 'księgi metrykalne'),
    ('духовна консисторія', 'konsystorz duchowny'), ('духовная консистория', 'konsystorz duchowny'),
    ('духовної консисторії', 'konsystorza duchownego'), ('єврейських громад', 'gmin żydowskich'),
    ('охоронне відділення', 'oddział ochrany'), ('намісницьке правління', 'zarząd namiestnictwa'),
    ('військових поселень', 'osiedli wojskowych'), ('військового поселення', 'osiedla wojskowego'),
    ('ревізькі казки', 'skazki rewizyjne'), ('ревизские сказки', 'skazki rewizyjne'),
    ('францисканська метрика', 'metryka franciszkańska'), ('нижня розправа', 'sąd niższy (rozprawa)'),
    ('географический каталог', 'katalog geograficzny'), ('об\'єднаний архівний фонд', 'połączony zespół archiwalny'),
    ('торгово-промислових підприємств', 'przedsiębiorstw handlowo-przemysłowych'),
    ('сільських товариств', 'gromad wiejskich'), ('православного віросповідання', 'wyznania prawosławnego'),
    ('римо-католицьк', 'rzymskokatolick'), ('греко-католицьк', 'greckokatolick'),
    ('фонд', 'zespół'), ('опис', 'inwentarz'), ('справа', 'sprawa'), ('справи', 'sprawy'),
    ('колекція', 'kolekcja'), ('карта', 'mapa'), ('відомості', 'wykazy'), ('приговори', 'wyroki'),
    ('про', 'o'), ('та', 'i'), ('і', 'i'), ('и', 'i'), ('в', 'w'), ('з', 'z'), ('м.', 'm.'),
    ('повіту', 'powiatu'), ('повіт', 'powiat'), ('губернії', 'guberni'), ('губернія', 'gubernia'),
    ('губерній', 'guberni'), ('губерния', 'gubernia'), ('уезда', 'powiatu'), ('уезд', 'powiat'),
    ('деканати', 'dekanaty'), ('деканат', 'dekanat'), ('управління', 'zarząd'), ('правління', 'zarząd'),
    ('штаб', 'sztab'), ('штаби', 'sztaby'), ('округу', 'okręgu'), ('округів', 'okręgów'), ('лавра', 'Ławra'),
    ('намісництва', 'namiestnictwa'), ('власників', 'właścicieli'), ('селян', 'chłopów'), ('селянок', 'chłopek'),
    ('перехід', 'przejście'), ('католицизм', 'katolicyzm'), ('полків', 'pułków'), ('комітети', 'komitety'),
    ('буквы', 'litery'), ('книги', 'księgi'), ('книга', 'księga'), ('костел', 'kościół'), ('костелу', 'kościoła'),
    ('церкви', 'cerkwi'), ('церква', 'cerkiew'), ('парафії', 'parafii'), ('парафія', 'parafia'),
    ('народження', 'urodzeń'), ('шлюбів', 'małżeństw'), ('смерті', 'zgonów'), ('померлих', 'zmarłych'),
    ('архів', 'archiwum'), ('державний', 'państwowy'), ('центральний', 'centralny'), ('історичний', 'historyczny'),
]
# place names and their adjective stems: Cyrillic stem -> Polish stem (+ Polish adjective ending)
PLACES = {
    'Київ': 'Kijów', 'Житомир': 'Żytomierz', 'Вінниц': 'Winnic', 'Луцьк': 'Łuck', 'Рівне': 'Równe',
    'Львів': 'Lwów', 'Тернопіль': 'Tarnopol', 'Одеса': 'Odessa', 'Умань': 'Humań', 'Чугуїв': 'Czuhujew',
    'Звягель': 'Zwiahel', 'Новоград-Волинськ': 'Nowogród Wołyńsk', 'Вознесенськ': 'Wozniesieńsk',
    'Єлисаветград': 'Elizawetgrad', 'Кам\'янець': 'Kamieniec', 'Бердичів': 'Berdyczów', 'Золотоноша': 'Zołotonosza',
    'Голованівськ': 'Hołowaniewsk', 'Чернівці': 'Czerniowce', 'Полтава': 'Połtawa', 'Харків': 'Charków',
    'Херсон': 'Chersoń', 'Чернігів': 'Czernihów', 'Кропивницьк': 'Kropywnyck', 'Запоріжж': 'Zaporoż',
}
ADJ = {  # Ukrainian place adjectives: stem -> Polish stem
    'Київськ': 'kijowsk', 'Волинськ': 'wołyńsk', 'Подільськ': 'podolsk', 'Херсонськ': 'chersońsk',
    'Полтавськ': 'połtawsk', 'Чернігівськ': 'czernihowsk', 'Харківськ': 'charkowsk', 'Бердичівськ': 'berdyczowsk',
    'Острозьк': 'ostrogsk', 'Старокостянтинівськ': 'starokonstantynowsk', 'Вінницьк': 'winnick',
    'Рівненськ': 'rówieńsk', 'Житомирськ': 'żytomiersk', 'Слобідсько-Українськ': 'słobodzko-ukraińsk',
    'Зміївськ': 'zmijowsk', 'Єлисаветградськ': 'elizawetgradzk', 'Балтськ': 'bałck', 'Васильківськ': 'wasylkowsk',
    'Малоросійськ': 'małorosyjsk', 'Українськ': 'ukraińsk', 'Херсонськ': 'chersońsk', 'Чернецьк': 'zakonn',
    'Загальночернецьк': 'ogólnozakonn', 'Послушницьк': 'nowicjack', 'Свято-Успенськ': 'Świętouspieńsk',
    'Києво-Печерськ': 'Kijowsko-Peczersk', 'Харківськ': 'charkowsk', 'Державн': 'państwow', 'Губернськ': 'gubernialn',
    'Повітов': 'powiatow', 'Кінно-козач': 'konno-kozack', 'Козач': 'kozack', 'Поселен': 'osiedlon',
    'Уланськ': 'ułańsk', 'Жандармськ': 'żandarmsk', 'Єврейськ': 'żydowsk', 'Православн': 'prawosławn',
}
END = [('ого', 'iego'), ('ому', 'iemu'), ('ої', 'iej'), ('ій', 'iej'), ('их', 'ich'), ('ими', 'imi'),
       ('ий', 'i'), ('а', 'a'), ('е', 'ie'), ('і', 'ie'), ('у', 'ą'), ('ю', 'ą')]

UK = {'а': 'a', 'б': 'b', 'в': 'w', 'г': 'h', 'ґ': 'g', 'д': 'd', 'е': 'e', 'ж': 'ż', 'з': 'z', 'и': 'y',
      'і': 'i', 'ї': 'ji', 'й': 'j', 'к': 'k', 'л': 'ł', 'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r',
      'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'ch', 'ц': 'c', 'ч': 'cz', 'ш': 'sz', 'щ': 'szcz',
      'ь': '', 'є': 'je', 'ю': 'ju', 'я': 'ja', "'": '', 'ʼ': '', '’': ''}
RU = dict(UK, г='g', и='i', е='e', ы='y', э='e', ё='jo', ъ='', щ='szcz')
SOFT = {'н': 'ń', 'с': 'ś', 'ц': 'ć', 'з': 'ź', 'л': 'l', 'т': 'ć', 'д': 'dź'}
VOW = set('аеєиіїоуюяыэё')


def translit(s):
    ru = not re.search(r'[ІіЇїЄєҐґ]', s) and re.search(r'[ЫыЭэЁёЪъ]|\bи\b', s)
    table = RU if ru else UK
    out, low = [], s.lower()
    for i, ch in enumerate(s):
        c = low[i]
        if c not in table and c not in 'ьъ':
            out.append(ch); continue
        nxt = low[i + 1] if i + 1 < len(s) else ''
        prev = low[i - 1] if i else ''
        if nxt == 'ь' and c in SOFT:
            r = SOFT[c]
        elif c == 'л' and nxt in ('я', 'ю', 'є', 'і', 'ї', 'е' if ru else 'є', 'и' if ru else 'і', 'ё'):
            r = 'l'
        elif c in 'яюєё' and prev and prev.isalpha() and prev not in VOW and prev not in "ьъ'":
            r = {'я': 'ia', 'ю': 'iu', 'є': 'ie', 'ё': 'io'}[c]
        elif c == 'е' and ru and (not prev or not prev.isalpha() or prev in VOW):
            r = 'je'
        else:
            r = table.get(c, '')
        if ch.isupper() and r:
            r = r[0].upper() + r[1:]
        out.append(r)
    return ''.join(out)


def polish(s):
    """Polish reading of a Cyrillic title; text without Cyrillic is returned unchanged."""
    if not s or not CYR.search(s):
        return s
    t = s
    multi = [x for x in TERMS if ' ' in x[0]]
    single = [x for x in TERMS if ' ' not in x[0]]

    def terms(t, lst):
        for cyr, pol in sorted(lst, key=lambda x: -len(x[0])):
            t = re.sub(r'(?i)(?<![\wА-Яа-яЁёІіЇїЄєҐґ])' + re.escape(cyr) + r'(?![А-Яа-яЁёІіЇїЄєҐґ])',
                       lambda m, pol=pol: pol[0].upper() + pol[1:] if m[0][0].isupper() else pol, t)
        return t
    t = terms(t, multi)
    for stem, pol in sorted(ADJ.items(), key=lambda x: -len(x[0])):
        def adj(m, pol=pol):
            end = next((p for c, p in END if m[2].lower() == c), m[2])
            return pol + end
        t = re.sub(r'(?i)(?<![А-Яа-яЁёІіЇїЄєҐґ])(' + re.escape(stem) + r')(ого|ому|ої|ій|их|ими|ий|а|е|і|у|ю)(?![А-Яа-яЁёІіЇїЄєҐґ])', adj, t)
    for cyr, pol in sorted(PLACES.items(), key=lambda x: -len(x[0])):
        t = t.replace(cyr, pol)
    t = terms(t, single)
    t = translit(t)
    m = re.search(r'[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]', t)
    return t[:m.start()] + t[m.start()].upper() + t[m.start() + 1:] if m else t



ARCH = {'ЦГИАК': 'CDIAK (Kijów)', 'ЦДІАК': 'CDIAK (Kijów)', 'ЦГИАЛ': 'CDIAL (Lwów)', 'ЦДІАЛ': 'CDIAL (Lwów)',
        'fond': 'zespół'}


def polish_ref(s):
    if not s:
        return s
    if 'oryg.' in s:  # the original title the digest keeps: left as written
        head, tail = s.split('oryg.', 1)
        return polish_ref(head) + 'oryg.' + tail
    for k, v in ARCH.items():
        s = s.replace(k, v)
    return polish(s)


def apply(items):
    """Add Polish readings in place; keeps the originals."""
    n = 0
    for i in items:
        for k in ('place', 'what'):
            v = i.get(k)
            if v and CYR.search(v):
                i[k + '_orig'] = v
                i[k] = polish(v)
                n += 1
        if i.get('ref') and (CYR.search(i['ref'].split('oryg.')[0]) or 'fond' in i['ref']):
            i['ref'] = polish_ref(i['ref'])
    return n
