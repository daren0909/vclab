import html
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

from common import ROOT, load, normal, safe_url, validate

DIST = ROOT / 'dist'
BASE = 'https://sites.google.com/view/scmda/'
CONTENT = load('content')
ASSETS = load('asset-sources')
EVENTS = load('seminars')
NAV = {'home':'Home','people':'People','research':'Research','projects':'Projects',
       'seminarevent':'Seminar/Event','media':'Media','references':'References','contact':'Contact'}
PEOPLE = {'people/professor':'Professor','people/researcher':'Researcher','people/alumni':'Alumni'}
DESCRIPTIONS = {
    'home':'Value Creation in Supply Chain Lab at Chung-Ang University. Research on supply chain networks, logistics, air cargo, resilience, and ESG.',
    'people':'VCSC Lab professor, researchers and alumni at Chung-Ang University.',
    'research':'Research topics and publications co-authored with VCSC Lab researchers and alumni.',
    'projects':'VCSC Lab research, consulting projects, presentations and awards.',
    'seminarevent':'VCSC Lab 방학 세미나와 학생 학회 발표 자료.',
    'media':'VCSC Lab 관련 기사와 공급망·물류 연구주제 관련 보도.',
    'references':'VCSC Lab 관련 기관, 추천 도서, 학회 및 참고 문헌.',
    'contact':'중앙대학교 국제물류학과 VCSC Lab 연락처.',
}

def esc(value):
    return html.escape(str(value), quote=True)

def with_lang(s):
    value = esc(s)
    return '<span lang="ko">'+value+'</span>' if re.search('[가-힣]',s) else value

def path(route):
    return 'index.html' if route=='home' else route+'/index.html'

def relative(route):
    return '' if route=='home' else '../'*(route.count('/')+1)

def link(route, label, root='', current=False):
    return f'<a href="{root}{path(route)}"'+(' aria-current="page"' if current else '')+'>'+esc(label)+'</a>'

def image(name, root='', alt='', eager=False):
    item = ASSETS.get(name, {})
    if not item.get('size') or not (ROOT/'assets/original'/name).is_file():
        return ''
    w,h = item['size']
    return f'<img src="{root}assets/original/{name}" alt="{esc(alt)}" width="{w}" height="{h}" loading="{"eager" if eager else "lazy"}" decoding="async">'

def migrated(fragment, route):
    fragment = re.sub(r'<img src="\{\{ASSET\}\}([^"]+)" alt="([^"]*)" loading="([^"]*)"[^>]*>',
        lambda m: image(m[1],relative(route),html.unescape(m[2]),m[3]=='eager'),fragment)
    fragment = re.sub(r'<a\b[^>]*>\s*</a>','',fragment)
    return fragment.replace('{{ROOT}}',relative(route))

def profile_id(block):
    return 'profile-'+normal(block.get('anchor',block['heading']))

def sections(route):
    body = []
    for block in CONTENT[route]['blocks']:
        content = migrated(block['html'],route)
        if not content.strip():
            continue
        if block['kind']=='profile':
            name=block['heading']
            body.append(f'<details class="profile" id="{esc(profile_id(block))}"><summary>{with_lang(name)}</summary><div class="profile-body">{content}</div></details>')
        else:
            body.append(f'<section>{content}</section>')
    return ''.join(body)

def source_link(route):
    return f'<a class="source" href="{esc(CONTENT[route]["source_url"])}">Google Sites 원본</a>' if route in CONTENT else ''

def home():
    blocks = CONTENT['home']['blocks']
    hero = image('projects-7-1.webp',alt='Two supply chain network visualizations connected by an arrow',eager=True)
    tiles = ''.join(f'<li><a href="{path(key)}">{image(f"home-4-{i}.webp")}<span>{NAV[key]}</span></a></li>'
                    for i,key in enumerate(['people','projects','research','references'],1))
    about = next(b['html'] for b in blocks if 'About our Lab' in b['html'])
    about = re.sub(r'<h2[^>]*>.*?About our Lab.*?</h2>', '', about, count=1, flags=re.S)
    about = about.replace('<ul>','<ul class="topics">',1)
    intro = next(b['html'] for b in blocks if 'We provide research-based' in b['html'])
    return f'''<div class="hero"><div class="wrap hero-grid"><div>
      <p class="affiliation">Chung-Ang University · Department of International Logistics</p>
      <h1>Value Creation in <br>Supply Chain Lab</h1>
      <p>Advancing the frontier of supply chain network analysis, resilience, and ESG integration.</p>
      <a class="action" href="{path('research')}">Discover Our Research →</a></div>
      <figure class="hero-frame">{hero}<figcaption>Supply Chain Network Analysis · <a href="{path('projects')}">Projects</a></figcaption></figure></div></div>
      <div class="wrap section-space home-overview"><div><h2>About our Lab</h2>{intro}</div><div>{about}</div></div>
      <div class="wrap section-space"><ul class="tiles">{tiles}</ul>{source_link('home')}</div>'''

def publication_list():
    rows = []
    for item in sorted(load('publications'),key=lambda i:-i['year']):
        doi = item.get('doi')
        matches = item.get('members',[])
        details = ''
        if matches:
            people = load('researchers')
            details = '<p class="meta" lang="ko">연구실 저자 · '+', '.join(with_lang(people[k]['name']) for k in matches)+'</p>'
        card = ('<p>'+with_lang(item['citation'])+'</p>' if item.get('citation') else
                f'<h3>{with_lang(item["title"])}</h3><p>{with_lang(", ".join(item["authors"]))}'
                + (' · '+with_lang(item['venue']) if item.get('venue') else '')+'</p>')
        if item.get('alternate_title'):
            card += '<p>'+with_lang(item['alternate_title'])+'</p>'
        if item.get('record_note'):
            card += '<p class="note">'+with_lang(item['record_note'])+'</p>'
        links = f'<a href="https://doi.org/{esc(doi)}">{esc(doi)}</a> · ' if doi else ''
        if item.get('record_url'):
            links += f'<a href="{esc(item["record_url"])}">학술지 기록</a> · '
        links += f'<a href="{esc(item["source_url"])}">출처</a>'
        rows.append(f'<li class="paper" data-publication><p class="meta">{item["year"]}'+
                    (' · Forthcoming' if item['status']=='forthcoming' else '')+f'</p>{card}{details}<p class="meta">{links}</p></li>')
    return '<h2>Journal article (with students)</h2><div class="filter" data-search hidden lang="ko"><label>논문 검색<input type="search" placeholder="제목, 저자, 연도, DOI"></label><output aria-live="polite"></output></div><ol class="stack">'+''.join(rows)+'</ol>'

def media():
    cards = []
    for section, label in [('lab','연구실 관련 기사'),('topic','연구주제 관련 기사'),('archive','기존 사이트의 기사 및 행사 링크')]:
        entries = sorted([item for item in load('news') if item['category']==section],key=lambda i:i.get('date') or str(i.get('year') or ''),reverse=True)
        if not entries and section!='topic': continue
        cards.append(f'<h2 lang="ko">{label}</h2>')
        if not entries: cards.append('<p class="note" lang="ko">검토를 마친 새 기사가 등록되면 이곳에 표시됩니다.</p>')
        for i in entries:
            date = f'<time datetime="{esc(i["date"])}">{esc(i["date"])}</time>' if i.get('date') else esc(i.get('year') or '')
            cards.append(f'<article class="media-card"><p class="meta">{date} · {with_lang(i["source"])}</p>'
                         f'<h3><a href="{esc(i["url"])}">{with_lang(i["title"])}</a></h3></article>')
    return ''.join(cards)

def local(route, options):
    return '<nav aria-label="Section"><ul class="local">'+''.join(
        f'<li>{link(key,label,relative(route),key==route)}</li>' for key,label in options.items())+'</ul></nav>'

def people_directory():
    groups = {}
    group = 'Researchers'
    for block in CONTENT['people/researcher']['blocks']:
        if block['kind']!='profile' and block['heading']:
            group = {'Ph.D Students':'PhD Students','Master Students':'Master’s Students'}.get(block['heading'],block['heading'])
        elif block['kind']=='profile':
            groups.setdefault(group,[]).append(block)
    alumni = [block for block in CONTENT['people/alumni']['blocks'] if block['kind']=='profile']
    professor = next(member['name'] for member in load('researchers').values() if member['role']=='pi')

    def name_list(route, profiles):
        items = ''.join(f'<li><a href="../{path(route)}#{esc(profile_id(profile))}">{with_lang(profile["heading"])}</a></li>'
                        for profile in profiles)
        return '<ul class="directory-names">'+items+'</ul>'

    jump = '<nav class="directory-nav" aria-label="People sections"><ul>'+''.join(
        f'<li><a href="#{key}">{label}</a></li>' for key,label in
        [('professor','Professor'),('researchers','Researchers'),('alumni','Alumni')])+'</ul></nav>'
    research_groups = ''.join(f'<div><h3>{with_lang(label)}</h3>{name_list("people/researcher",names)}</div>'
                              for label,names in groups.items())
    return f'''{jump}<div class="directory-content">
        <section class="directory-group" id="professor">
          <h2>Professor</h2>
          <a class="directory-lead" href="../{path('people/professor')}">{with_lang(professor)} <span aria-hidden="true">↗</span></a>
          <p class="meta">Associate Professor · Chung-Ang University</p>
        </section>
        <section class="directory-group" id="researchers">
          <h2>Researchers</h2>
          <div class="directory-cohorts">{research_groups}</div>
        </section>
        <section class="directory-group" id="alumni">
          <h2>Alumni</h2>
          <div class="directory-alumni">{name_list('people/alumni',alumni)}</div>
        </section>
        {source_link('people')}
        </div>'''

def seminar(route):
    event = next(e for e in EVENTS if route.endswith('/'+e['slug']))
    body = local(route,{'seminarevent':'Seminar/Event'})
    if route in CONTENT:
        body += sections(route)
    elif event['date_label']:
        body += '<p class="meta">'+with_lang(event['date_label'])+'</p>'
    for session in event['sessions']:
        details = ' · '.join(with_lang(session[k]) for k in ('date','speaker','location') if session.get(k))
        materials = ''.join(f'<li><a href="{esc(a["url"])}">{with_lang(a["label"])}</a></li>' for a in session.get('materials',[]))
        body += f'<section><h2>{with_lang(session["title"])}</h2>'
        if details: body += f'<p class="meta">{details}</p>'
        if materials: body += f'<ul>{materials}</ul>'
        body += '</section>'
    if route not in CONTENT and not event['sessions']:
        body += '<section lang="ko"><p>일정과 발표 자료는 확정 후 이 페이지에 게시합니다.</p></section>'
    return body

def conference_presentations():
    entries=sorted(load('conference-presentations'),key=lambda item:item['date'],reverse=True)
    groups={}
    for item in entries:
        groups.setdefault((item['date'],item['conference']),[]).append(item)
    conference_groups=[]
    for (year_month, conference), presentations in groups.items():
        rows=[]
        for item in presentations:
            participants=', '.join(with_lang(name) for name in item['participants'])
            note=' · '+with_lang(item['note']) if item.get('note') else ''
            source=with_lang(item['source_label'])
            if item.get('source_url'):
                source=f'<a class="presentation-source" href="{esc(item["source_url"])}">{source}</a>'
            else:
                source=f'<span class="presentation-source meta">{source}</span>'
            rows.append(f'<li><h4>{with_lang(item["title"])}</h4>'
                        f'<p class="meta">{participants}{note}</p>{source}</li>')
        location = ' · '+with_lang(presentations[0]['location']) if presentations[0].get('location') else ''
        conference_groups.append(f'<div class="conference-group"><header><p class="meta"><time datetime="{esc(year_month)}">'
                                 f'{esc(year_month.replace("-","."))}</time>{location}</p><h3>{with_lang(conference)}</h3></header>'
                                 f'<ul>{"".join(rows)}</ul></div>')
    return f'<div id="conference-presentations" class="conference-presentations"><h2 lang="ko">학생 학회 발표</h2>{"".join(conference_groups)}</div>'

def inner(route):
    if route=='people':
        return people_directory()
    if route.startswith('people'):
        return local(route,{'people':'People',**PEOPLE})+sections(route)
    if route=='research':
        return sections(route)+publication_list()
    if route=='seminarevent':
        seminars = '<ul class="events">'+''.join(
            f'<li class="media-card">{link("seminarevent/"+e["slug"],e["title"],relative(route))}'
            f'<p class="meta">{with_lang(e["date_label"])}</p></li>' for e in EVENTS if e['date_label'] or e['title'])+'</ul>'
        return '<h2 lang="ko">방학 세미나</h2>'+seminars+conference_presentations()
    if route.startswith('seminarevent/'):
        return seminar(route)
    if route=='media': return media()
    if route=='contact':
        return '<section><h2>Chung-Ang University</h2><address>Department of International Logistics<br><span lang="ko">310관 1001호</span><br><a href="mailto:dchoi@cau.ac.kr">dchoi@cau.ac.kr</a></address></section>'
    return sections(route)

def build(base_url=''):
    validate()
    if base_url and not safe_url(base_url,https=True): raise ValueError('Use an HTTPS Pages base URL.')
    if DIST.exists(): shutil.rmtree(DIST)
    DIST.mkdir()
    shutil.copytree(ROOT/'assets',DIST/'assets')
    (DIST/'.nojekyll').touch()
    names = {**NAV,**PEOPLE,**{'seminarevent/'+e['slug']:e['title'] for e in EVENTS}}
    urls = []
    for route,title in names.items():
        group = route.split('/')[0]
        root = relative(route)
        desc = DESCRIPTIONS.get(route,DESCRIPTIONS[group])
        label = 'VCSC Lab · Value Creation in Supply Chain' if route=='home' else title+' | VCSC Lab'
        canonical = base_url.rstrip('/')+'/'+('' if route=='home' else route+'/') if base_url else ''
        if canonical: urls.append(canonical)
        nav = ''.join(f'<li>{link(key,name,root,group==key)}</li>' for key,name in NAV.items())
        crumb = link(group,NAV[group],root) if group!=route else link('home','Home',root)
        content_class = 'flow people-directory' if route=='people' else 'flow'
        original = '' if route=='people' else source_link(route)
        script = f'<script defer src="{root}assets/site.js"></script>' if route in {'research','people/researcher','people/alumni'} else ''
        article = home() if route=='home' else f'''<div class="banner"><div class="wrap">
            <div class="crumb">{crumb}</div><h1>{esc(title)}</h1></div></div>
            <div class="wrap section-space"><div class="{content_class}">{inner(route)}{original}</div></div>'''
        seo = f'<link rel="canonical" href="{esc(canonical)}"><meta property="og:url" content="{esc(canonical)}">' if canonical else ''
        markup = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(label)}</title><meta name="description" content="{esc(desc)}">
<meta property="og:type" content="website"><meta property="og:title" content="{esc(label)}">
<meta property="og:description" content="{esc(desc)}">{seo}
<link rel="stylesheet" href="{root}assets/site.css">{script}
</head><body><a class="skip" href="#main">Skip to content</a>
<header class="mast"><div class="wrap top"><a class="brand" href="{root}index.html"><span class="brand-mark" aria-hidden="true">V</span><span>VCSC Lab<small>Value Creation in Supply Chain</small></span></a>
<nav class="primary" aria-label="Main"><ul>{nav}</ul></nav></div></header>
<main id="main" tabindex="-1">{article}</main>
<footer class="foot"><div class="wrap foot-grid"><div><strong>VCSC Lab</strong><p class="meta">Value Creation in Supply Chain</p></div>
<address>Chung-Ang University · Department of International Logistics<br><span lang="ko">310관 1001호</span><br><a href="mailto:dchoi@cau.ac.kr">dchoi@cau.ac.kr</a></address></div></footer>
</body></html>'''
        target = DIST/path(route)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(markup,encoding='utf-8')
    if urls:
        sitemap = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
        for u in urls: ET.SubElement(ET.SubElement(sitemap,'url'),'loc').text=u
        ET.ElementTree(sitemap).write(DIST/'sitemap.xml',encoding='utf-8',xml_declaration=True)
        (DIST/'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {base_url.rstrip("/")}/sitemap.xml\n',encoding='utf-8')
    print(f'Built {len(names)} pages in {DIST.name}/')

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--base-url',default='')
    build(parser.parse_args().base_url)
