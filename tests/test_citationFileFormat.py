from __future__ import annotations

from ruamel.yaml import YAML
from tests import assertEqualTo
from typing import TYPE_CHECKING
from updateCitation import addCitation, writeCitation
from updateCitation.citationFileFormat import getCitation
import pytest

if TYPE_CHECKING:
	from pathlib import Path
	from updateCitation.variables import CitationNexus

def test_addCitation(nexusCitation: CitationNexus, pathFilenameCFFAlpha: Path) -> None:
	assert addCitation(nexusCitation, pathFilenameCFFAlpha) is nexusCitation

@pytest.mark.parametrize('fieldName, expected', (
	pytest.param('cffDASHversion', '1.2.0', id='cffDASHversion'),
	pytest.param('message', 'If you use this software, you can cite it using the metadata from this file.', id='message'),
	pytest.param('authors', [{'given-names': 'Hunter', 'family-names': 'Hogan', 'email': 'HunterHogan@pm.me'}], id='authors'),
	pytest.param('commit', '0d70eb67ffbab9563208ec06294887fb7fa6768a', id='commit'),
	pytest.param('dateDASHreleased', '2025-02-07', id='dateDASHreleased'),
	pytest.param('identifiers', [{
		'type': 'url',
		'value': 'https://github.com/hunterhogan/mapFolding/releases/tag/0.3.9',
		'description': 'The URL for mapFolding 0.3.9.',
	}], id='identifiers'),
	pytest.param('keywords', [
		'A001415', 'A001416', 'A001417', 'A001418', 'A195646', 'folding', 'map folding', 'OEIS', 'stamp folding'
	], id='keywords'),
	pytest.param('license', 'CC-BY-NC-4.0', id='license'),
	pytest.param('repository', 'https://github.com/hunterhogan/mapFolding.git', id='repository'),
	pytest.param('repositoryDASHartifact', 'https://pypi.org/project/mapfolding/0.3.9/', id='repositoryDASHartifact'),
	pytest.param('repositoryDASHcode', 'https://github.com/hunterhogan/mapFolding/releases/tag/0.3.9', id='repositoryDASHcode'),
	pytest.param('title', 'mapFolding', id='title'),
	pytest.param('type', 'software', id='type'),
	pytest.param('url', 'https://github.com/hunterhogan/mapFolding', id='url'),
	pytest.param('version', '0.3.9', id='version'),
))
def test_addCitation_fields(nexusCitation: CitationNexus, pathFilenameCFFAlpha: Path, fieldName: str,
	expected: str | list[str] | list[dict[str, str]]
) -> None:
	citation: CitationNexus = addCitation(nexusCitation, pathFilenameCFFAlpha)
	assertEqualTo(getattr(citation, fieldName), expected, f'{addCitation.__name__}.{fieldName}', nexusCitation, pathFilenameCFFAlpha)

def test_getCitation(pathFilenameCFFAlpha: Path) -> None:
	citation: dict[str, object] = getCitation(pathFilenameCFFAlpha)
	assertEqualTo(citation['title'], 'mapFolding', getCitation.__name__, pathFilenameCFFAlpha)
	assertEqualTo(citation['date-released'], '2025-02-07', getCitation.__name__, pathFilenameCFFAlpha)

def test_writeCitation(pathFilenameCFFSource: Path, pathFilenameCFFRoot: Path, nexusCitation: CitationNexus) -> None:
	nexusCitation.title = 'Citation-Diamond'
	nexusCitation.authors = [{'given-names': 'Ada', 'family-names': 'Lovelace'}]
	nexusCitation.dateDASHreleased = '2025-06-02'
	assert writeCitation(nexusCitation, pathFilenameCFFSource, pathFilenameCFFRoot) is True
	expected: dict[str, str | list[dict[str, str]]] = {
		'cff-version': '1.2.0',
		'message': 'Cite this software with the metadata in this file.',
		'title': 'Citation-Diamond',
		'authors': [{'given-names': 'Ada', 'family-names': 'Lovelace'}],
		'date-released': '2025-06-02',
	}
	yaml: YAML = YAML(typ='safe')
	assertEqualTo(yaml.load(pathFilenameCFFSource), expected, writeCitation.__name__, nexusCitation, pathFilenameCFFSource, pathFilenameCFFRoot)
	assertEqualTo(yaml.load(pathFilenameCFFRoot), expected, writeCitation.__name__, nexusCitation, pathFilenameCFFSource, pathFilenameCFFRoot)
