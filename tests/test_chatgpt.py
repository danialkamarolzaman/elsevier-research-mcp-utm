import asyncio
import json
import os

import httpx
import pytest
import respx

from conftest import load_fixture
from elsevier_research_mcp_utm import __version__, abstracts, chatgpt, limits
from elsevier_research_mcp_utm.server import mcp

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
url = 'https://api.elsevier.com/content/search/scopus'


def paper(**kw):
    p = dict(doi='10.1/x', title='T', abstract='A', authors=[], year=2024, journal='J', cited_by=1,
             open_access=False, abstract_source='openalex', proxy_url=None, url='https://doi.org/10.1/x')
    return {'paper': {**p, **kw}, 'notes': ['n']}


@pytest.mark.parametrize('text, want', [
    ('what is "RUL" (bearings)?', 'TITLE-ABS-KEY(what is RUL bearings)'),
    ('TITLE(pump) AND PUBYEAR > 2020', 'TITLE(pump) AND PUBYEAR > 2020'),
    ('pump OR valve', 'pump OR valve'),
])
def test_query(text, want):
    assert chatgpt.scopus_query(text) == want


def test_empty_query():
    with pytest.raises(ValueError):
        chatgpt.scopus_query(' ?! ')


@respx.mock
def test_search_tool_structured_output():
    respx.get(url).mock(return_value=httpx.Response(200, json=load_fixture('scopus_search.json')))
    res = asyncio.run(mcp.call_tool('search', {'query': 'maintenance'}))
    data = res.structured_content
    assert json.loads(res.content[0].text) == data  # ChatGPT needs both
    assert set(data['results'][0]) == {'id', 'title', 'url'}
    assert data['results'][0]['id'] == '10.9999/example.2024.001'


def test_fetch_not_counted(monkeypatch):
    monkeypatch.setattr(abstracts, 'get_abstract', lambda doi: paper())
    before = limits.usage()
    res = asyncio.run(mcp.call_tool('fetch', {'id': '10.1/x'}))
    assert set(res.structured_content) == {'id', 'title', 'text', 'url', 'metadata'}
    assert json.loads(res.content[0].text) == res.structured_content
    assert limits.usage() == before


def test_fetch_without_abstract(monkeypatch):
    monkeypatch.setattr(abstracts, 'get_abstract', lambda doi: paper(abstract=None))
    res = chatgpt.fetch('10.1/x')
    assert res['text'].startswith('No abstract') and res['metadata']['level'] == 'metadata only'
    monkeypatch.setattr(abstracts, 'get_abstract', lambda doi: paper(abstract=None, title=None))
    with pytest.raises(ValueError):
        chatgpt.fetch('10.1/x')


def test_annotations():
    tools = {t.name: t for t in asyncio.run(mcp.list_tools())}
    safe = {n for n, t in tools.items() if t.annotations.read_only_hint}
    assert safe == {'check_access', 'search_scopus', 'get_abstract', 'find_open_access',
                    'verify_references', 'check_quotes', 'search', 'fetch'}
    assert all(t.annotations.destructive_hint is False for t in tools.values())
    assert tools['search'].output_schema and tools['fetch'].output_schema


def test_manifests_match_version():
    def load(name):
        with open(os.path.join(root, *name.split('/')), encoding='utf-8') as f:
            return json.load(f)
    assert load('plugin.json')['version'] == __version__
    assert load('.claude-plugin/plugin.json')['version'] == __version__
    server = load('mcp.json')['mcpServers']['elsevier']
    assert server['type'] == 'stdio' and '${PLUGIN_ROOT}' in server['args']
