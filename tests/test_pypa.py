from __future__ import annotations

from packaging.version import InvalidVersion
from tests import assertEqualTo
from typing import TYPE_CHECKING
from updateCitation import addPyPAMetadata, CitationNexus, compareVersions
from updateCitation.pypa import getPyPAMetadata
import pytest

if TYPE_CHECKING:
	from packaging.metadata import Metadata

def test_getPyPAMetadata_missingName() -> None:
	with pytest.raises(KeyError, match=r"^'name'$"):
		getPyPAMetadata({'version': '17.19.23'})

@pytest.mark.parametrize('packageData, expected', (
	pytest.param({
		'name': 'Citation-Diamond',
		'version': '2.3.5',
		'keywords': ['citation', 'metadata'],
		'license': 'MIT',
		'urls': {
			'Homepage': 'https://example.test/citation-diamond',
			'Repository': 'https://github.com/hunterhogan/citation-diamond',
		},
	}, ('citation-diamond', '2.3.5', {
		'homepage': 'https://example.test/citation-diamond',
		'repository': 'https://github.com/hunterhogan/citation-diamond',
	}, 'MIT'), id='citationDiamond'),
	pytest.param({
		'name': 'Citation-Emerald',
		'version': '3.5.8',
		'keywords': ['citation', 'metadata'],
		'urls': {
			'Homepage': 'https://example.test/citation-emerald',
			'Repository': 'https://github.com/hunterhogan/citation-emerald',
		},
	}, ('citation-emerald', '3.5.8', {
		'homepage': 'https://example.test/citation-emerald',
		'repository': 'https://github.com/hunterhogan/citation-emerald',
	}, None), id='citationEmerald'),
	pytest.param({'name': 'Citation_Quartz', 'version': '1.0', 'license': {'text': 'Apache-2.0'}}
		, ('citation-quartz', '1.0', {}, 'Apache-2.0'), id='citationQuartz'),
))
def test_getPyPAMetadata_validPackageData(packageData: dict[str, str | list[str] | dict[str, str]],
	expected: tuple[str, str, dict[str, str], str | None]
) -> None:
	metadata: Metadata = getPyPAMetadata(packageData)
	assertEqualTo((metadata.name, str(metadata.version), metadata.project_urls, metadata.license_expression), expected
		, getPyPAMetadata.__name__, packageData)

@pytest.mark.parametrize('projectURLTargets, expected', (
	pytest.param({'homepage', 'license', 'repository'}, ('https://example.test', 'https://example.test/license'
		, 'https://github.com/owner/repo'), id='allURLTargets'),
	pytest.param({'homepage'}, ('https://example.test', None, None), id='homepage'),
	pytest.param(set[str](), (None, None, None), id='noURLTargets'),
))
def test_addPyPAMetadata(nexusCitation: CitationNexus, projectURLTargets: set[str],
	expected: tuple[str | None, str | None, str | None]
) -> None:
	tomlPackageData: dict[str, str | list[str] | dict[str, str]] = {
		'name': 'Citation-Diamond',
		'version': '2.3.5',
		'keywords': ['citation', 'metadata'],
		'license': 'MIT',
		'urls': {'Homepage': 'https://example.test', 'License': 'https://example.test/license', 'Repository': 'https://github.com/owner/repo'},
	}
	citation: CitationNexus = addPyPAMetadata(nexusCitation, tomlPackageData, projectURLTargets)
	assert citation is nexusCitation
	assertEqualTo((citation.url, citation.licenseDASHurl, citation.repository), expected
		, addPyPAMetadata.__name__, tomlPackageData, projectURLTargets)
	assertEqualTo((citation.version, citation.keywords, citation.license), ('2.3.5', ['citation', 'metadata'], 'MIT')
		, addPyPAMetadata.__name__, tomlPackageData, projectURLTargets)

@pytest.mark.parametrize('comparand, comparator, expected', (
	pytest.param('1.0rc1', '1.0', -1, id='prereleasePrecedesFinal'),
	pytest.param('1.10', '1.2', 1, id='numericVersionOrder'),
	pytest.param('v1.2.0', '1.2', 0, id='equivalentVersions'),
))
def test_compareVersions(comparand: str, comparator: str, expected: int) -> None:
	assertEqualTo(compareVersions(comparand, comparator), expected, compareVersions.__name__, comparand, comparator)

def test_compareVersionsError() -> None:
	with pytest.raises(InvalidVersion, match='not_a_version'):
		compareVersions('not_a_version', '1.0')
