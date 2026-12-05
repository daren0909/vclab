"""Create a review artifact without modifying published records."""
import argparse
import datetime as dt
from email.utils import parsedate_to_datetime
import hashlib
import json
import os
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

from common import date, doi, identifier, load, normal, safe_url, save, url_key, validate

def today_kst():
    # KST is UTC+09:00 for this workflow's publication windows.
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()

def fetch(url, params=None, hosts=None):
    if params: url += '?'+urlencode(params)
    host = urlsplit(url).hostname
    for attempt in range(3):
        try:
            req=Request(url,headers={'User-Agent':'VCSC-Lab-public-metadata/1.0 (mailto:dchoi@cau.ac.kr)'})
            with urlopen(req,timeout=27) as response:
                final = response.geturl()
                if not safe_url(final,https=True) or urlsplit(final).hostname not in (hosts or [host]):
                    raise RuntimeError(f'{host}: unexpected redirect')
                raw=response.read(12_000_001)
                if len(raw)>12_000_000: raise RuntimeError(f'{host}: response too large')
                return raw
        except (HTTPError,URLError,TimeoutError) as e:
            if isinstance(e,HTTPError) and e.code<500 and e.code not in {408,429}:
                raise RuntimeError(f'{host}: HTTP {e.code}') from None
            if attempt==2:
                raise RuntimeError(f'{host}: '+(f'HTTP {e.code}' if isinstance(e,HTTPError) else type(e).__name__)) from None
            retry_after=e.headers.get('Retry-After','') if isinstance(e,HTTPError) else ''
            time.sleep(min(int(retry_after),25) if retry_after.isdecimal() else 2**attempt)

def openalex(person, start, end):
    key = os.environ.get('OPENALEX_API_KEY')
    identity_filter = ('author.id:'+person['openalex'] if person.get('openalex') else 'author.orcid:'+person['orcid'])
    query = {'filter':f'{identity_filter},type:article,from_publication_date:{start},to_publication_date:{end}',
             'per_page':100,'cursor':'*',
             'select':'id,doi,display_name,publication_year,authorships,primary_location,is_authors_truncated'}
    if key: query['api_key']=key
    for _ in range(20):
        response=json.loads(fetch('https://api.openalex.org/works',query))
        for record in response['results']:
            if record.get('is_authors_truncated'):
                work_id=identifier(record['id'])
                if not re.fullmatch(r'W\d+',work_id): raise ValueError('Invalid OpenAlex work ID')
                record=json.loads(fetch('https://api.openalex.org/works/'+work_id,{'api_key':key} if key else None))
            authors = []
            for a in record['authorships']:
                identity=a['author']
                authors.append({'name':identity.get('display_name') or a.get('raw_author_name') or '',
                                'openalex':identifier(identity.get('id')),'orcid':identifier(identity.get('orcid')),
                                'affiliations':a.get('raw_affiliation_strings',[])})
            venue=((record.get('primary_location') or {}).get('source') or {}).get('display_name') or ''
            yield dict(title=record['display_name'],year=record['publication_year'],authors=authors,
                       doi=doi(record['doi']),source_url=record['id'],venue=venue,provider='OpenAlex')
        next_cursor=response['meta'].get('next_cursor')
        if not next_cursor or len(response['results'])<100: return
        query['cursor']=next_cursor
    raise RuntimeError('OpenAlex pagination limit exceeded. Use a shorter window.')

def crossref(person, start, end):
    query={'filter':f'orcid:{person["orcid"]},type:journal-article,from-pub-date:{start},until-pub-date:{end}',
           'rows':100,'cursor':'*','mailto':'dchoi@cau.ac.kr'}
    for _ in range(20):
        response=json.loads(fetch('https://api.crossref.org/works',query))['message']
        for record in response['items']:
            match = doi(record.get('DOI'))
            issued = (record.get('issued') or {}).get('date-parts',[[]])[0]
            titles = record.get('title') or []
            if not match or not issued or not titles: continue
            authors = [{'name':' '.join(filter(None,[a.get('given'),a.get('family'),a.get('name')])),
                        'orcid':identifier(a.get('ORCID')),'openalex':'',
                        'affiliations':[aff['name'] for aff in a.get('affiliation',[]) if aff.get('name')]}
                       for a in record.get('author',[])]
            yield dict(title=titles[0],year=issued[0],authors=authors,doi=match,source_url='https://doi.org/'+match,
                       venue=(record.get('container-title') or [''])[0],provider='Crossref')
        if len(response['items'])<100: return
        query['cursor']=response['next-cursor']
    raise RuntimeError('Crossref pagination limit exceeded. Use a shorter window.')

def get_authorship(authors, roster):
    strong, weak, roles = set(), set(), {}
    for author in authors:
        matched = {k for k,p in roster.items() if any(
            author.get(f) and author[f]==p.get(f) for f in ('orcid','openalex'))}
        if len(matched)==1:
            key=matched.pop()
            strong.add(key)
            roles[key]=roster[key]['role']
        elif not matched and normal(author['name']):
            weak.update(k for k,p in roster.items() if normal(author['name']) in
                        {normal(n) for n in [p['name'],*p['aliases']]})
    return sorted(strong), sorted(weak-strong), roles

def candidate_id(kind, key):
    return kind+'-'+hashlib.sha256(key.encode()).hexdigest()[:24]

def publication_candidates(records, roster, approved, rejected):
    existing_dois={p['doi'] for p in approved if p.get('doi')}
    existing_titles={(normal(p['title']),p['year']) for p in approved}
    existing_titles.update((normal(p['alternate_title']),p['year']) for p in approved if p.get('alternate_title'))
    by_key={}
    for p in records:
        title_key=(normal(p['title'] or ''),p['year'])
        if not title_key[0] or not title_key[1] or p['doi'] in existing_dois or title_key in existing_titles or not safe_url(p['source_url'],https=True):
            continue
        strong, weak, roles = get_authorship(p['authors'],roster)
        if not strong or len(p['authors'])<2: continue
        priority = 'two-verified-lab-authors' if len(strong)>=2 and any(r in {'current','alumni'} for r in roles.values()) else 'manual-coauthor-check'
        p={**p,'matched_members':strong,'name_hints':weak,'match_level':priority}
        key=p['doi'] or p['source_url']
        group=by_key.setdefault(key,[])
        if not any(item['provider']==p['provider'] and item['source_url']==p['source_url'] for item in group):
            group.append(p)
    # Prefer a known DOI for an otherwise indistinguishable DOI-less candidate.
    doi_titles={}
    for key, group in by_key.items():
        if doi(key):
            for p in group:
                title_key=(normal(p['title']),p['year'])
                doi_titles.setdefault(title_key,set()).add(key)
    for key in list(by_key):
        if doi(key): continue
        possible=doi_titles.get((normal(by_key[key][0]['title']),by_key[key][0]['year']),set())
        if len(possible)==1: by_key[next(iter(possible))].extend(by_key.pop(key))
    items=[]
    for key,group in by_key.items():
        ident=candidate_id('paper',key)
        if ident in rejected: continue
        best=max(group,key=lambda p:(p['match_level']=='two-verified-lab-authors',len(p['matched_members']),len(p['name_hints']),bool(p['doi'])))
        items.append({**best,'doi':doi(key),'id':ident,'providers':[{'provider':p['provider'],'url':p['source_url'],
            'matched_members':p['matched_members'],'authors':p['authors']} for p in group]})
    return sorted(items,key=lambda i:(-i['year'],i['title']))

def feed_candidates(raw, source, start, end):
    if b'<!DOCTYPE' in raw.upper(): raise ValueError('Feed contains a DOCTYPE')
    root=ET.fromstring(raw)
    entries=root.findall('./{*}entry') if root.tag.split('}')[-1]=='feed' else root.findall('./{*}channel/{*}item')
    if root.tag.split('}')[-1] not in {'rss','feed'}: raise ValueError('Expected RSS 2.0 or Atom feed')
    if root.tag.split('}')[-1]=='rss' and root.find('./{*}channel') is None: raise ValueError('RSS channel missing')
    for e in entries:
        title=' '.join((e.findtext('{*}title') or '').split())
        summary=e.findtext('{*}summary') or e.findtext('{*}description') or ''
        links=[link.get('href') or link.text for link in e.findall('{*}link')
               if link.get('rel','alternate')=='alternate']
        stamp=e.findtext('{*}pubDate') or e.findtext('{*}published')
        basis='published' if stamp else 'updated'
        stamp=stamp or e.findtext('{*}updated')
        if not (title and links and links[0] and stamp): continue
        u=urljoin(source['feed'],links[0])
        if not safe_url(u,https=True) or urlsplit(u).hostname not in source['hosts']: continue
        try:
            published=dt.datetime.fromisoformat(stamp.replace('Z','+00:00')).date()
        except ValueError:
            try: published=parsedate_to_datetime(stamp).date()
            except (TypeError,ValueError,OverflowError): continue
        if not start<=published<=end: continue
        details=normal(title+' '+summary)
        lab=[term for term in source['lab_terms'] if normal(term) and normal(term) in details]
        topic=[term for term in source['topic_terms'] if normal(term) and normal(term) in details]
        if not lab and not topic: continue
        yield dict(id=candidate_id('news',url_key(u)),title=title,date=published.isoformat(),date_basis=basis,
                   url=u,source=source['name'],source_url=source['documentation'],category_hint='lab' if lab else 'topic',
                   matched_terms=lab+topic,source_id=source['id'])

def article_candidates(records, approved, rejected):
    urls={url_key(i['url']) for i in approved}
    titles={(normal(i['title']),i.get('date')) for i in approved}
    items=[]
    for i in sorted(records,key=lambda i:(i['date'],i['date_basis']=='published',i['url']),reverse=True):
        u=url_key(i['url'])
        t=(normal(i['title']),i['date'])
        if i['id'] in rejected or u in urls or t in titles: continue
        urls.add(u)
        titles.add(t)
        items.append(i)
    return items

def collect(output, start, end):
    validate()
    roster=load('researchers')
    rejected=set(load('rejected'))
    papers, articles, errors=[],[],[]
    for person_id,person in roster.items():
        if person.get('orcid') or person.get('openalex'):
            for name, provider in [('OpenAlex',openalex),('Crossref',crossref)]:
                if name=='Crossref' and not person.get('orcid'): continue
                try: papers.extend(list(provider(person,start,end)))
                except Exception as e: errors.append(f'{name} ({person_id}): {type(e).__name__}: '+str(e).split('?')[0])
    for source in load('news-sources'):
        if not source['enabled']: continue
        try: articles.extend(list(feed_candidates(fetch(source['feed'],hosts=source['hosts']),source,start,end)))
        except Exception as e: errors.append(f'{source["id"]}: {type(e).__name__}: '+str(e).split('?')[0])
    if errors:
        raise RuntimeError('Candidate collection failed. Published data and prior candidate reports are unchanged.\n'+'\n'.join(errors))
    publications=publication_candidates(papers,roster,load('publications'),rejected)
    news=article_candidates(articles,load('news'),rejected)
    save(output,{'schema':1,'window':{'from':str(start),'to':str(end)},'publications':publications,'news':news})
    print(f'Saved {len(publications)} paper and {len(news)} news candidates to {output}')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--output',type=Path,default=Path('review/candidates.json'))
    p.add_argument('--since',type=date)
    p.add_argument('--until',type=date,default=today_kst())
    a=p.parse_args()
    start=a.since or a.until-dt.timedelta(days=120)
    if start>a.until: p.error('--since must precede --until')
    collect(a.output,start,a.until)
