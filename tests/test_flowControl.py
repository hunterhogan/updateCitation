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

pytestmark: pytest.MarkDecorator = pytest.mark.usefixtures('fieldsProtected')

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

@pytest.mark.parametrize('pathWorkingDirectory', (
	pytest.param({}, id='packageAlpha', marks=(
		pytest.mark.filterwarnings('ignore:^A process tried to change the field:UserWarning'),
		pytest.mark.xfail(
			strict=True
			, raises=pytest.RaisesExc(ValueError, match=r"^pyprojectDOTtoml.*required Citation File Format field '(authors|title)'")
			, reason='Issue #17: the protected fields from the first call prevent initialization of the second citation.'
		),
	)),
), indirect=True)
def test_hereRepeated(pathWorkingDirectory: Path, pathFilenameCFFRoot: Path, gitHubHTTP: RequestsMock) -> None:
	here()
	citation: dict[str, object] = getCitation(pathFilenameCFFRoot)
	here()
	assertEqualTo(getCitation(pathFilenameCFFRoot), citation, here.__name__)

@pytest.mark.parametrize('pathWorkingDirectory', ({},), indirect=True, ids=['packageAlpha'])
@pytest.mark.parametrize('citationSources', (
	pytest.param(('citationAuthorAffiliation.cff', None), id='citationAuthorAffiliation', marks=pytest.mark.xfail(
		strict=True
		, raises=pytest.RaisesExc(AssertionError, match=r"^here\(\) wrote None for Ada Lovelace's affiliation\.")
		, reason='Issue #16: field protection drops author details that pyproject.toml cannot express.'
	)),
), indirect=True)
def test_herePreservesAuthorDetails(citationSources: None, pathFilenameCFFRoot: Path, gitHubHTTP: RequestsMock) -> None:
	here()
	authors: list[dict[str, str]] = getCitation(pathFilenameCFFRoot)['authors']
	author, = authors
	assertEqualTo(author['given-names'], 'Ada', here.__name__)
	assertEqualTo(author['family-names'], 'Lovelace', here.__name__)
	affiliation: str | None = author.get('affiliation')
	assert affiliation == 'Analytical Engine', f"here() wrote {affiliation!r} for Ada Lovelace's affiliation."
