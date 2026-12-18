from __future__ import annotations

from pathlib import Path
from tests import assertEqualTo
from typing import TYPE_CHECKING
from unittest.mock import ANY, call
from updateCitation import here
from updateCitation.citationFileFormat import getCitation
import pytest

if TYPE_CHECKING:
	from responses import RequestsMock
	from unittest.mock import MagicMock

@pytest.mark.parametrize('pathWorkingDirectory, expected', (
	pytest.param({}, ('CITATION.cff', 'pyproject.toml'), id='settingsDefault'),
	pytest.param({'citationPaths': (citationSSOT := 'pathFilenameCitationSSOT = "citations/CITATION.cff"\n')}
		, ('CITATION.cff', 'citations', 'citations/CITATION.cff', 'pyproject.toml'), id='citationSSOTSubdirectory'),
	pytest.param({'citationPaths': (citationFilename := 'filenameCitationDOTcff = "OTHER.cff"\n')}
		, ('OTHER.cff', 'pyproject.toml'), id='filenameCitationOther'),
	pytest.param({'citationPaths': citationSSOT + citationFilename}
		, ('OTHER.cff', 'citations', 'citations/CITATION.cff', 'pyproject.toml'), id='citationSSOTSubdirectory-filenameCitationOther'),
), indirect=['pathWorkingDirectory'])
def test_here(pathWorkingDirectory: Path, gitHubHTTP: RequestsMock, expected: tuple[str, ...]) -> None:
	here()
	assertEqualTo(set(pathWorkingDirectory.rglob('*')), set(map(pathWorkingDirectory.joinpath, expected)), here.__name__)

@pytest.mark.parametrize('pathWorkingDirectory', ({},), indirect=True, ids=['packageAlpha'])
def test_hereExplicitPath(pathFilenameAlternate: Path, pathFilenameCFFRoot: Path, gitHubHTTP: RequestsMock) -> None:
	here(pathFilename_pyprojectDOTtoml=pathFilenameAlternate)
	assertEqualTo(getCitation(pathFilenameCFFRoot)['title'], 'packageAlpha', here.__name__, pathFilenameAlternate)

@pytest.mark.parametrize('pathWorkingDirectory', ({'citationPaths': 'pathFilenameCitationSSOT = "citations/CITATION.cff"\n'},)
	, indirect=True, ids=['citationSSOTSubdirectory'])
@pytest.mark.parametrize('citationSources, expected', (
	pytest.param(((citationRoot := 'citationRoot.cff'), None), 'Cite the root citation.', id='citationRoot'),
	pytest.param((None, (citationAuthoritative := 'citationAuthoritative.cff')), 'Cite the authoritative citation.', id='citationAuthoritative'),
	pytest.param((citationRoot, citationAuthoritative), 'Cite the authoritative citation.', id='citationsRootAndAuthoritative'),
), indirect=['citationSources'])
def test_herePreservesCitationMetadata(citationSources: None, pathFilenameCFFSource: Path, pathFilenameCFFRoot: Path,
	gitHubHTTP: RequestsMock, expected: str
) -> None:
	here()
	citation: dict[str, object] = getCitation(pathFilenameCFFSource)
	assertEqualTo(getCitation(pathFilenameCFFRoot), citation, here.__name__, pathFilenameCFFRoot)
	assertEqualTo(citation['message'], expected, here.__name__, pathFilenameCFFSource)
	assertEqualTo(citation['repository-artifact'], 'https://zenodo.org/records/3153', here.__name__, pathFilenameCFFSource)
	assertEqualTo(citation['title'], 'packageAlpha', here.__name__, pathFilenameCFFSource)
	assertEqualTo(citation['version'], '0.1.0', here.__name__, pathFilenameCFFSource)
	assertEqualTo(citation['keywords'], ['citation', 'software'], here.__name__, pathFilenameCFFSource)

@pytest.mark.parametrize('pathWorkingDirectory', ({'projectName': ''},)
	, indirect=True, ids=['projectNameMissing'])
def test_hereMissingTitleError(pathWorkingDirectory: Path, pathFilenameCFFRoot: Path, gitHubHTTP: RequestsMock) -> None:
	with pytest.raises(ValueError, match=r"pyprojectDOTtoml.*required Citation File Format field 'title'"):
		here()
	assert not pathFilenameCFFRoot.exists()

@pytest.mark.parametrize('pathWorkingDirectory, gitHubUserHTTP', (
	pytest.param({'addPyPIrelease': 'true'}, None, id='addPyPIrelease'),
	pytest.param(
		'[project]\nname = "packageAlpha"\nversion = "0.1.0"\nauthors = [{ name = "Ada Lovelace" }]\n'
		, (401, {'message': 'Requires authentication'})
		, id='defaultsWithoutToolTable'
	),
), indirect=True)
def test_hereAddsPyPIRelease(pathWorkingDirectory: Path, pathFilenameCFFRoot: Path, gitHubUserHTTP: None) -> None:
	here()
	assertEqualTo(getCitation(pathFilenameCFFRoot)['repository-artifact'], 'https://pypi.org/project/packagealpha/0.1.0/'
		, here.__name__, pathFilenameCFFRoot)

@pytest.mark.parametrize('pathWorkingDirectory', ({
	'version': '1.0.0',
	'projectURLs': '[project.urls]\nRepository = "https://github.com/owner/repo.git"\n',
	'addGitHubRelease': 'true',
},), indirect=True, ids=['addGitHubRelease'])
@pytest.mark.parametrize('gitHubReleaseHTTP', ('commit', 'tag'), indirect=True)
def test_hereAddsGitHubRelease(pathWorkingDirectory: Path, pathFilenameCFFRoot: Path, gitHubReleaseHTTP: None) -> None:
	here()
	citation: dict[str, object] = getCitation(pathFilenameCFFRoot)
	assertEqualTo(citation['commit'], '0123456789abcdef0123456789abcdef01234567', here.__name__, pathFilenameCFFRoot)
	assertEqualTo(citation['repository-code'], 'https://github.com/owner/repo/releases/tag/1.0.0', here.__name__, pathFilenameCFFRoot)
	assertEqualTo(citation['date-released'], '2025-06-02', here.__name__, pathFilenameCFFRoot)

@pytest.mark.parametrize('pathWorkingDirectory, expected', (
	pytest.param({'citationPaths': (citationSSOTAmend := 'pathFilenameCitationSSOT = "citations/CITATION.cff"\n')}
		, [], id='gitAmendDisabled'),
	pytest.param({'citationPaths': citationSSOTAmend, 'gitAmendFromGitHubAction': 'true'}
		, [call(ANY, ANY, Path('citations/CITATION.cff'), Path('CITATION.cff'))], id='gitAmendEnabled'),
), indirect=['pathWorkingDirectory'])
def test_hereAmendsGitHub(pathWorkingDirectory: Path, gitHubAmend: MagicMock, gitHubHTTP: RequestsMock,
	expected: list[tuple[object, ...]]
) -> None:
	here()
	assertEqualTo(gitHubAmend.call_args_list, expected, here.__name__)

@pytest.mark.parametrize('pathWorkingDirectory', ({},), indirect=True, ids=['packageAlpha'])
def test_hereRepeated(pathWorkingDirectory: Path, pathFilenameCFFRoot: Path, gitHubHTTP: RequestsMock) -> None:
	here()
	citation: dict[str, object] = getCitation(pathFilenameCFFRoot)
	here()
	assertEqualTo(getCitation(pathFilenameCFFRoot), citation, here.__name__)

@pytest.mark.parametrize('pathWorkingDirectory, expectedFamilyName, expectedContactName', (
	pytest.param({}, 'Lovelace', 'Analytical Engine Society', id='matchName'),
	pytest.param(
		"""[project]
name = "packageAlpha"
version = "0.1.0"
authors = [{ name = "Ada Byron", email = "ada@example.test" }]
maintainers = [{ name = "Analytical Engine Team", email = "team@example.test" }]

[tool.updateCitation]
addGitHubRelease = false
addPyPIrelease = false
gitAmendFromGitHubAction = false
gitUserEmail = "test@example.com"
"""
		, 'Byron', 'Analytical Engine Team', id='matchEmail'),
), indirect=['pathWorkingDirectory'])
@pytest.mark.parametrize('citationSources', (('citationAuthorAffiliation.cff', None),), indirect=True, ids=['citationAuthorAffiliation'])
def test_herePreservesAuthorDetails(citationSources: None, pathFilenameCFFRoot: Path, gitHubHTTP: RequestsMock,
	expectedFamilyName: str, expectedContactName: str
) -> None:
	here()
	citation: dict[str, object] = getCitation(pathFilenameCFFRoot)
	assertEqualTo(citation['authors'], [{
		'given-names': 'Ada',
		'family-names': expectedFamilyName,
		'email': 'ada@example.test',
		'affiliation': 'Analytical Engine',
		'orcid': 'https://orcid.org/0000-0002-1825-0097',
	}], here.__name__)
	assertEqualTo(citation['contact'], [{
		'name': expectedContactName,
		'email': 'team@example.test',
		'website': 'https://example.test/analytical-engine',
	}], here.__name__)
