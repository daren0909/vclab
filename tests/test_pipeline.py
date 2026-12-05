import datetime as dt
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import approve
import collect
from common import doi

class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.roster={
            'pi':dict(name='Lead Author',role='pi',aliases=[],orcid='0000-0003-1976-6754'),
            'alum':dict(name='Alum Author',role='alumni',aliases=[],openalex='A123'),
        }
        self.byline=[dict(name='Lead Author',orcid='0000-0003-1976-6754'),dict(name='Alum Author',openalex='A123')]
        self.work=dict(title='Pipeline fixture',year=2026,authors=self.byline,doi='10.5555/fixture',
                       source_url='https://openalex.org/W123',venue='Fixture',provider='OpenAlex')

    def test_doi_and_cross_provider_evidence(self):
        self.assertEqual(doi('https://doi.org/10.5555/FIXTURE'),'10.5555/fixture')
        second={**self.work,'source_url':'https://doi.org/10.5555/fixture','provider':'Crossref'}
        results=collect.publication_candidates([self.work,second],self.roster,[],set())
        self.assertEqual(len(results),1)
        self.assertEqual(results[0]['match_level'],'two-verified-lab-authors')
        self.assertEqual(len(results[0]['providers']),2)
        self.assertEqual(collect.publication_candidates([second],self.roster,[self.work],set()),[])

    def test_name_only_is_a_hint(self):
        byline=[self.byline[0],{'name':'Alum Author'}]
        result=collect.publication_candidates([{**self.work,'authors':byline}],self.roster,[],set())[0]
        self.assertEqual(result['match_level'],'manual-coauthor-check')
        self.assertEqual(result['name_hints'],['alum'])

    def test_atom_filter_date_and_article_dedup(self):
        raw=b'''<feed xmlns="http://www.w3.org/2005/Atom">
          <entry><title>Freight</title><published>2026-11-17T12:00:00Z</published><link href="https://example.org/a?utm_x=1"/></entry>
          <entry><title>Freight</title><updated>2026-11-17T12:00:00Z</updated><link href="https://example.org/a"/></entry>
          <entry><title>Freight</title><updated>2026-11-17T12:00:00Z</updated><link href="https://unlisted.org/a"/></entry>
          <entry><title>Unrelated</title><updated>2026-11-17T12:00:00Z</updated><link href="https://example.org/b"/></entry></feed>'''
        source=dict(id='fixture',name='Fixture',feed='https://example.org/feed',documentation='https://example.org',
                    hosts=['example.org'],lab_terms=[],topic_terms=['freight'])
        articles=list(collect.feed_candidates(raw,source,dt.date(2026,11,1),dt.date(2026,12,1)))
        self.assertEqual([i['date_basis'] for i in articles],['published','updated'])
        self.assertEqual(len(collect.article_candidates(articles,[],set())),1)
        with self.assertRaises(ValueError):
            list(collect.feed_candidates(b'<html/>',source,dt.date(2026,11,1),dt.date(2026,12,1)))

    def test_failed_collection_preserves_existing_artifact(self):
        with TemporaryDirectory() as temp:
            target=Path(temp)/'candidates.json'
            target.write_text('existing',encoding='utf-8')
            with patch.object(collect,'fetch',side_effect=RuntimeError('fixture outage')):
                with self.assertRaisesRegex(RuntimeError,'unchanged'):
                    collect.collect(target,dt.date(2026,11,1),dt.date(2026,12,1))
            self.assertEqual(target.read_text(encoding='utf-8'),'existing')

    def test_review_is_explicit_and_validation_precedes_write(self):
        item=collect.publication_candidates([self.work],self.roster,[],set())[0]
        report={'schema':1,'publications':[item]}
        with TemporaryDirectory() as temp, patch.object(approve,'DATA',Path(temp)), \
             patch.object(approve,'load',side_effect=lambda key:self.roster if key=='researchers' else []), \
             patch.object(approve,'validate') as validate:
            target=Path(temp)/'publications.json'
            with self.assertRaises(ValueError):
                approve.apply('publications',report,{item['id']:{'evidence_url':'https://example.org'}})
            self.assertFalse(target.exists())
            decision={item['id']:{'evidence_url':'https://example.org/work','members':['pi','alum']}}
            validate.side_effect=ValueError('duplicate')
            with self.assertRaises(ValueError): approve.apply('publications',report,decision)
            self.assertFalse(target.exists())
            validate.side_effect=None
            approve.apply('publications',report,decision)
            self.assertEqual(json.loads(target.read_text(encoding='utf-8'))[0]['approval'],'reviewed')

if __name__=='__main__':
    unittest.main()
