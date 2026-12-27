from __future__ import annotations

from tests import assertEqualTo
from typing import TYPE_CHECKING
from updateCitation._dataBaskets import CitationNexus
from updateCitation._pypi import addPyPIrelease, getPyPIrelease
import pytest

if TYPE_CHECKING:
	from responses import RequestsMock
	from updateCitation._theSSOT import SettingsPackage

markParametrizeRelease: pytest.MarkDecorator = pytest.mark.parametrize('title, version, expected', (
	pytest.param('numpy', '1.23.5', 'https://pypi.org/project/numpy/1.23.5/', id='numpy'),
	pytest.param('scikit-learn', '1.2.2', 'https://pypi.org/project/scikit-learn/1.2.2/', id='scikitLearn'),
	pytest.param('Requests', '2.28.2', 'https://pypi.org/project/requests/2.28.2/', id='Requests'),
	pytest.param('Orion', '5.7.11', 'https://pypi.org/project/orion/5.7.11/', id='Orion'),
	pytest.param('Taurus', '11.13.17', 'https://pypi.org/project/taurus/11.13.17/', id='Taurus'),
	pytest.param('Citation_Package.Name', '1.0rc1', 'https://pypi.org/project/citation-package-name/1.0rc1/', id='citationPackageName'),
))

@markParametrizeRelease
def test_getPyPIrelease(gitHubHTTP: RequestsMock, truth: SettingsPackage, title: str, version: str, expected: str) -> None:
	truth.tomlPackageData = {'name': title, 'version': version}
	truth.addPyPIrelease = True
	nexusCitation: CitationNexus = CitationNexus(title=title, version=version)
	assertEqualTo(getPyPIrelease(nexusCitation, truth), expected, getPyPIrelease.__name__, nexusCitation)

@markParametrizeRelease
def test_addPyPIrelease(gitHubHTTP: RequestsMock, truth: SettingsPackage, title: str, version: str, expected: str) -> None:
	truth.tomlPackageData = {'name': title, 'version': version}
	truth.addPyPIrelease = True
	nexusCitation: CitationNexus = CitationNexus(title=title, version=version)
	citation: CitationNexus = addPyPIrelease(nexusCitation, truth)
	assert citation is nexusCitation
	assertEqualTo(citation.repositoryDASHartifact, expected, addPyPIrelease.__name__, nexusCitation)

@pytest.mark.parametrize('status, info, expected', (
	pytest.param(200, {'author_email': 'A. Reader <reader@example.org>'}, (url := 'https://pypi.org/project/sample/3.5/'), id='authorEmail'),
	pytest.param(200, {'maintainer_email': 'reader@example.org'}, url, id='maintainerEmail'),
	pytest.param(200, {'project_urls': {'Source': 'https://example.org/sample'}}, url, id='sharedURL'),
	pytest.param(200, {'name': 'sample', 'author_email': 'other@example.org'}, None, id='nameAlone'),
	pytest.param(404, {}, None, id='missingRelease'),
))
def test_getPyPIreleaseOwnership(gitHubHTTP: RequestsMock, truth: SettingsPackage, status: int,
	info: dict[str, object], expected: str | None
) -> None:
	truth.tomlPackageData = {'name': 'sample', 'version': '3.5', 'maintainers': [{'email': 'reader@example.org'}],
		'urls': {'Repository': 'https://example.org/sample'}}
	gitHubHTTP.get('https://pypi.org/pypi/sample/3.5/json', status=status, json={'info': info})
	nexusCitation = CitationNexus(title='sample', version='3.5', repositoryDASHartifact='https://pypi.org/project/sample/3.4/')
	assertEqualTo(getPyPIrelease(nexusCitation, truth), expected, getPyPIrelease.__name__, nexusCitation, truth)

@pytest.mark.parametrize('artifact', (
	pytest.param('https://pypi.org/project/sample/3.4/', id='previousPyPI'),
	pytest.param('https://archive.example.org/item', id='otherArchive'),
	pytest.param(None, id='artifactAbsent'),
))
def test_getPyPIreleaseError(gitHubHTTP: RequestsMock, truth: SettingsPackage, artifact: str | None) -> None:
	truth.tomlPackageData = {'name': 'sample', 'version': '3.5'}
	gitHubHTTP.get('https://pypi.org/pypi/sample/3.5/json', status=503)
	nexusCitation = CitationNexus(title='sample', version='3.5', repositoryDASHartifact=artifact)
	with pytest.warns(UserWarning, match='PyPI'):
		assertEqualTo(getPyPIrelease(nexusCitation, truth), artifact, getPyPIrelease.__name__, nexusCitation, truth)

@pytest.mark.parametrize('project, addPyPIrelease, expected', (
	pytest.param({'name': 'sample'}, None, (artifact := 'https://pypi.org/project/sample/3.4/'), id='missingVersion'),
	pytest.param({'name': 'sample', 'version': '3.5'}, False, artifact, id='disabled'),
	pytest.param((private := {'name': 'sample', 'version': '3.5', 'classifiers': ['Private :: Do Not Upload']}), None, None, id='private'),
	pytest.param(private, True, None, id='private-True'),
))
def test_getPyPIreleaseOffline(gitHubHTTP: RequestsMock, truth: SettingsPackage, project: dict[str, object],
	addPyPIrelease: bool | None, expected: str | None
) -> None:
	truth.tomlPackageData = project
	truth.addPyPIrelease = addPyPIrelease
	nexusCitation = CitationNexus(title='sample', version='3.5', repositoryDASHartifact='https://pypi.org/project/sample/3.4/')
	assertEqualTo(getPyPIrelease(nexusCitation, truth), expected, getPyPIrelease.__name__, nexusCitation, truth)
	assert len(gitHubHTTP.calls) == 0
