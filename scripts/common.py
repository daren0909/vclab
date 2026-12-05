import datetime as dt
import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'

def load(name):
    return json.loads((DATA / (name+'.json')).read_text(encoding='utf-8'))

def save(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary = path.with_name(path.name+'.tmp')
    temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    temporary.replace(path)

def normal(text):
    return ''.join(c for c in unicodedata.normalize('NFKC',text).casefold() if c.isalnum())

def doi(value):
    normalized = re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)','',unquote(value or '').strip(),flags=re.I).lower()
    return normalized if re.fullmatch(r'10\.\d{4,9}/[^\s"<>]+',normalized) else None

def identifier(value):
    return (value or '').strip().rstrip('/').rsplit('/',1)[-1].upper()

def safe_url(value, *, https=False):
    try:
        u = urlsplit(value)
        return bool(u.hostname and not (u.username or u.password) and u.scheme in ({'https'} if https else {'http','https'})
                    and not re.search(r'[\s\\<>"\x00-\x1f]',value))
    except (TypeError, ValueError):
        return False

def url_key(value):
    u = urlsplit(value)
    query = sorted((k,v) for k,v in parse_qsl(u.query,keep_blank_values=True)
                   if not k.lower().startswith('utm_') and k.lower() not in {'gclid','fbclid','yclid'})
    return urlunsplit(('https',u.netloc.casefold(),u.path.rstrip('/') or '/',urlencode(query),''))

def date(value):
    if not isinstance(value,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',value):
        raise ValueError(f'Expected YYYY-MM-DD: {value!r}')
    return dt.date.fromisoformat(value)

def require(condition, message):
    if not condition: raise ValueError(message)

def unique(keys, label):
    seen = set()
    for k in keys:
        require(k not in seen, f'Duplicate {label}: {k}')
        seen.add(k)

def orcid_ok(value):
    if not re.fullmatch(r'\d{4}-\d{4}-\d{4}-\d{3}[0-9X]',value): return False
    digits = value.replace('-','')
    total = 0
    for digit in digits[:-1]: total=(total+int(digit))*2
    check=(12-total%11)%11
    return digits[-1]==('X' if check==10 else str(check))

def validate(*, publications=None, news=None):
    roster, papers, stories, sources, events = (load(n) for n in ['researchers','publications','news','news-sources','seminars'])
    if publications is not None: papers = publications
    if news is not None: stories = news
    unique((p['id'] for p in papers),'publication ID')
    unique((p['doi'] for p in papers if p.get('doi')),'DOI')
    unique(((normal(p['title']),p['year']) for p in papers),'publication title/year')
    unique((n['id'] for n in stories),'article ID')
    unique((url_key(n['url']) for n in stories),'article URL')
    unique(((normal(n['title']),n.get('date') or n.get('year')) for n in stories),'article title/date')
    unique((s['id'] for s in sources),'source ID')
    unique((e['slug'] for e in events),'seminar slug')
    unique(load('rejected'),'rejected candidate')
    for field in ['orcid','openalex']:
        unique((entry[field] for entry in roster.values() if entry.get(field)),field)
    for key,item in roster.items():
        require(item['name'].strip() and item['role'] in {'pi','current','alumni'},f'Invalid person {key}')
        require(safe_url(item.get('source_url')) or
                (item.get('source_url') is None and bool(item.get('source_note','').strip())),f'Invalid roster source {key}')
        require(all(isinstance(a,str) and a.strip() for a in item['aliases']),f'Invalid aliases: {key}')
        if item.get('orcid') or item.get('openalex'):
            require(item['identity_evidence'] and all(safe_url(u,https=True) for u in item['identity_evidence']),f'Identity evidence missing: {key}')
        if item.get('orcid'): require(orcid_ok(item['orcid']),f'Invalid ORCID: {key}')
        if item.get('openalex'): require(re.fullmatch(r'A[1-9]\d+',item['openalex']),f'Invalid OpenAlex ID: {key}')
    for p in papers:
        require(normal(p['title']) and 1900<=p['year']<=2100 and safe_url(p['source_url']),f'Invalid publication: {p["id"]}')
        require(p['status'] in {'published','forthcoming'},f'Invalid status: {p["id"]}')
        require(not p.get('doi') or doi(p['doi'])==p['doi'],f'Invalid DOI: {p["id"]}')
        require(not p.get('record_url') or safe_url(p['record_url'],https=True),f'Invalid journal record link: {p["id"]}')
        require(p['approval'] in {'migration','reviewed'},f'Approval needed: {p["id"]}')
        members=p.get('members',[])
        unique(members,p['id']+' members')
        require(all(k in roster for k in members),f'Unknown research team member: {p["id"]}')
        if p['approval']=='reviewed':
            require(p.get('authors') and safe_url(p['review_evidence'],https=True),f'Publication evidence needed: {p["id"]}')
            require(len(members)>=2 and any(roster[k]['role'] in {'current','alumni'} for k in members),f'Confirm at least two lab authors including a current researcher or alum: {p["id"]}')
    for n in stories:
        require(normal(n['title']) and n['source'].strip() and safe_url(n['url']) and safe_url(n['source_url']),f'Invalid article: {n["id"]}')
        require(n['category'] in {'lab','topic','archive'} and n['approval'] in {'migration','reviewed'},f'Invalid article category or approval: {n["id"]}')
        if n.get('date'): date(n['date'])
        else: require(n['approval']=='migration' and 1900<=n.get('year',0)<=2100,f'Article date needed: {n["id"]}')
        if n['approval']=='reviewed': require(safe_url(n['review_evidence'],https=True),f'Article evidence needed: {n["id"]}')
    for s in sources:
        require(type(s['enabled']) is bool and safe_url(s['feed'],https=True) and safe_url(s['documentation'],https=True),f'Invalid source: {s["id"]}')
        require(s['hosts'] and urlsplit(s['feed']).hostname in s['hosts'],f'Feed host missing from allowlist: {s["id"]}')
        require(any(normal(term) for term in s['lab_terms']+s['topic_terms']),f'No matching terms: {s["id"]}')
    for e in events:
        require(re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',e['slug']) and e['title'].strip() and isinstance(e['date_label'],str),f'Invalid seminar: {e}')
        for session in e['sessions']:
            require(session['title'].strip(),f'Invalid session: {e["slug"]}')
            if session.get('date'): date(session['date'])
            for asset in session.get('materials',[]):
                require(asset['label'].strip() and safe_url(asset['url'],https=True),f'Invalid seminar link: {e["slug"]}')
    talks=load('conference-presentations')
    unique(((t['date'],normal(t['conference']),normal(t['title'])) for t in talks),'presentation')
    for talk in talks:
        stamp=talk['date']
        date(stamp+'-01' if re.fullmatch(r'\d{4}-\d{2}',stamp) else stamp)
        require(talk['conference'].strip() and talk['title'].strip() and
                talk['participants'] and all(p.strip() for p in talk['participants']) and
                talk['source_label'].strip() and
                (not talk.get('source_url') or safe_url(talk['source_url'],https=True)),
                f'Incomplete conference record: {talk["title"]}')
