import re

from . import abstracts
from .sources import scopus

# the two read-only tools ChatGPT deep research looks for. metadata and abstracts only, never counted


def scopus_query(text):
    # a Scopus query (field code, or AND / OR / NOT) is passed on,
    # plain words are searched in title, abstract and keywords
    text = (text or '').strip()
    if re.search(r'\b[A-Z][A-Z-]*\(|\b(AND|OR|NOT)\b|\bPUBYEAR\b', text):
        return text
    words = ' '.join(re.sub(r'[^\w\s-]', ' ', text).split())
    if not words:
        raise ValueError('a search query is required')
    return f'TITLE-ABS-KEY({words})'


def search(query):
    papers = scopus.search(scopus_query(query), sort='relevance')['papers']
    # fetch needs the DOI, so papers without one are left out
    return {'results': [{'id': p['doi'], 'title': p['title'] or p['doi'], 'url': p['url']}
                        for p in papers if p['doi']]}


def fetch(doi):
    result = abstracts.get_abstract(doi)
    p = result['paper']
    if not (p['title'] or p['abstract']):
        raise ValueError(f'no record found for {doi}: ' + '; '.join(result['notes']))
    # no abstract: say so, so nothing is cited from the title alone
    text = p['abstract'] or 'No abstract available. Do not make claims about this paper from its title.'
    metadata = {k: p[k] for k in ('authors', 'year', 'journal', 'cited_by', 'open_access',
                                  'abstract_source', 'proxy_url')}
    metadata['level'] = 'abstract' if p['abstract'] else 'metadata only'
    return {'id': p['doi'], 'title': p['title'] or p['doi'], 'text': text, 'url': p['url'],
            'metadata': metadata}
