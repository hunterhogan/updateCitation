from __future__ import annotations

from packaging.version import InvalidVersion
from tests import assertEqualTo
from typing import TYPE_CHECKING
from updateCitation._pypa import addPyPAMetadata, compareVersions, getPyPAMetadata
import pytest

if TYPE_CHECKING:
	from packaging.metadata import Metadata
	from updateCitation._dataBaskets import CitationNexus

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
	pytest.param({'homepage', 'license', 'repository'}, (
		(urlHomepage := 'https://example.test'), (urlLicense := 'https://example.test/license'), (urlRepository := 'https://github.com/owner/repo')
	), id='allURLTargets'),
	pytest.param({'homepage', 'license'}, (urlHomepage, urlLicense, None), id='homepageAndLicense'),
	pytest.param({'homepage', 'repository'}, (urlHomepage, None, urlRepository), id='homepageAndRepository'),
	pytest.param({'license', 'repository'}, (None, urlLicense, urlRepository), id='licenseAndRepository'),
	pytest.param({'homepage'}, (urlHomepage, None, None), id='homepage'),
	pytest.param({'license'}, (None, urlLicense, None), id='license'),
	pytest.param({'repository'}, (None, None, urlRepository), id='repository'),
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
	comparison: int = compareVersions(comparand, comparator)
	assert type(comparison) is int
	assertEqualTo(comparison, expected, compareVersions.__name__, comparand, comparator)

@pytest.mark.parametrize('comparand, comparator', (
	pytest.param('not_a_version', '1.0', id='comparandInvalid'),
	pytest.param('1.0', 'not_a_version', id='comparatorInvalid'),
))
def test_compareVersionsError(comparand: str, comparator: str) -> None:
	with pytest.raises(InvalidVersion, match='not_a_version'):
		compareVersions(comparand, comparator)
