"""Apply explicit decisions for one publication dataset. Review the resulting diff before merging."""
import argparse
import json
from pathlib import Path

from common import DATA, date, load, require, safe_url, save, validate

def apply(kind, report, decisions):
    require(report.get('schema')==1,'Unsupported candidate report')
    candidates={i['id']:i for i in report[kind]}
    approved=load(kind)
    existing={i['id'] for i in approved}
    roster=load('researchers')
    require(isinstance(decisions,dict) and decisions,'Select at least one candidate in the decisions JSON')
    for ident, decision in decisions.items():
        require(ident in candidates,f'Unknown candidate: {ident}')
        require(ident not in existing,f'Already approved: {ident}')
        c=candidates[ident]
        evidence=decision.get('evidence_url')
        require(safe_url(evidence,https=True),f'Add a verified HTTPS evidence URL for {ident}')
        if kind=='publications':
            members=decision.get('members',[])
            require(len(set(members))>=2 and all(m in roster for m in members),f'Confirm two roster IDs for {ident}')
            require(any(roster[m]['role'] in {'current','alumni'} for m in members),f'Confirm a researcher or alum for {ident}')
            known=set(c['matched_members'])
            allowed=set(members)
            if not allowed.issubset(known):
                require(bool(str(decision.get('coauthor_note','')).strip()),f'Document how the source identifies the unverified coauthor for {ident}')
            item={k:c[k] for k in ['id','title','year','doi','venue','source_url']}
            item.update(authors=[a['name'] for a in c['authors'] if a.get('name')],
                        members=members,status='published')
            if decision.get('coauthor_note'): item['coauthor_note']=decision['coauthor_note']
        else:
            category=decision.get('category')
            require(category in {'lab','topic'},f'Select lab or topic after checking relevance for {ident}')
            require(decision.get('date') or c['date_basis']=='published',f'Verify and record the original publication date for {ident}')
            confirmed=decision.get('date',c['date'])
            date(confirmed)
            item={k:c[k] for k in ['id','title','url','source','source_url']}
            item.update(date=confirmed,category=category)
        approved.append(dict(item,approval='reviewed',review_evidence=evidence))
    validate(**{kind:approved})
    save(DATA/(kind+'.json'),approved)
    print(f'Applied {len(decisions)} explicit decisions to data/{kind}.json')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('kind',choices=['publications','news'])
    p.add_argument('report',type=Path)
    p.add_argument('decisions',type=Path)
    a=p.parse_args()
    apply(a.kind,json.loads(a.report.read_text(encoding='utf-8')),json.loads(a.decisions.read_text(encoding='utf-8')))
