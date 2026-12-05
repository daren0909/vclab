from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from common import ROOT, require, validate

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.headings = 0
        self.ids = set()
        self.links = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag=='h1': self.headings+=1
        if 'id' in a:
            require(a['id'] not in self.ids,f'Duplicate HTML id: {a["id"]}')
            self.ids.add(a['id'])
        if tag=='img':
            require('alt' in a and a.get('width') and a.get('height'),'Image dimensions or alternative text missing')
        if tag in {'a','img','script','link'}:
            link = a.get('href') or a.get('src')
            if link: self.links.append(link)

def check():
    validate()
    dist=ROOT/'dist'
    pages={}
    for file in dist.rglob('*.html'):
        page=Page()
        page.feed(file.read_text(encoding='utf-8'))
        require(page.headings==1 and 'main' in page.ids,f'Heading or main landmark error: {file}')
        pages[file.resolve()]=page
    require(len(pages)>=13,'Missing site pages')
    for file,page in pages.items():
        for link in page.links:
            u=urlsplit(link)
            if u.scheme or u.netloc: continue
            dest=(file.parent/unquote(u.path)).resolve() if u.path else file.resolve()
            require(dest.is_relative_to(dist) and dest.is_file(),f'Broken local link: {file.name}: {link}')
            if u.fragment and dest in pages: require(unquote(u.fragment) in pages[dest].ids,f'Broken fragment: {link}')
    require(not (dist/'data').exists() and not (dist/'review').exists(),'Project data or candidate files included in publication')
    print(f'Validated {len(pages)} pages and their local links, images and landmarks.')

if __name__=='__main__':
    check()
