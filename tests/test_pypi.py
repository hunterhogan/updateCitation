from __future__ import annotations

from tests import assertEqualTo
from updateCitation.pypi import addPyPIrelease, getPyPIrelease
from updateCitation.variables import CitationNexus
import pytest

markParametrizeRelease: pytest.MarkDecorator = pytest.mark.parametrize('title, version, expected', (
	pytest.param('numpy', '1.23.5', 'https://pypi.org/project/numpy/1.23.5/', id='numpy'),
	pytest.param('scikit-learn', '1.2.2', 'https://pypi.org/project/scikit-learn/1.2.2/', id='scikitLearn'),
	pytest.param('Requests', '2.28.2', 'https://pypi.org/project/requests/2.28.2/', id='Requests'),
	pytest.param('Orion', '5.7.11', 'https://pypi.org/project/orion/5.7.11/', id='Orion'),
	pytest.param('Taurus', '11.13.17', 'https://pypi.org/project/taurus/11.13.17/', id='Taurus'),
	pytest.param('Citation_Package.Name', '1.0rc1', 'https://pypi.org/project/citation-package-name/1.0rc1/', id='citationPackageName'),
))

@pytest.mark.usefixtures('fieldsProtected')
@markParametrizeRelease
def test_getPyPIrelease(title: str, version: str, expected: str) -> None:
	nexusCitation: CitationNexus = CitationNexus(title=title, version=version)
	assertEqualTo(getPyPIrelease(nexusCitation), {'repositoryDASHartifact': expected}, getPyPIrelease.__name__, nexusCitation)

@pytest.mark.usefixtures('fieldsProtected')
@markParametrizeRelease
def test_addPyPIrelease(title: str, version: str, expected: str) -> None:
	nexusCitation: CitationNexus = CitationNexus(title=title, version=version)
	citation: CitationNexus = addPyPIrelease(nexusCitation)
	assert citation is nexusCitation
	assertEqualTo(citation.repositoryDASHartifact, expected, addPyPIrelease.__name__, nexusCitation)

@pytest.mark.usefixtures('fieldsProtected')
@pytest.mark.parametrize('title, version, expected', (
	pytest.param(None, '1.0.0', (messageTitle := r'Package name \(title\) is required'), id='titleMissing'),
	pytest.param('pandas', None, r'Package version is required', id='versionMissing'),
	pytest.param(None, None, messageTitle, id='titleAndVersionMissing'),
))
def test_getPyPIreleaseError(title: str | None, version: str | None, expected: str) -> None:
	with pytest.raises(ValueError, match=expected):
		getPyPIrelease(CitationNexus(title=title, version=version))
