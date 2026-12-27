from __future__ import annotations

from importlib.metadata import EntryPoint
from pathlib import Path
from re import compile as compileRegex
from tests import assertEqualTo
from typing import TYPE_CHECKING
from unittest.mock import ANY, call
from updateCitation._citationFileFormat import getCitation
from updateCitation._flowControl import here
import json
import pytest
import tomllib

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

@pytest.mark.parametrize('pathWorkingDirectory', (
	pytest.param({'projectName': ''}, id='projectNameMissing'),
	pytest.param('project = {name = 5}', id='projectNameInteger'),
	pytest.param('', id='projectMissing'),
), indirect=True)
def test_hereMissingTitleError(pathWorkingDirectory: Path, pathFilenameCFFRoot: Path, gitHubHTTP: RequestsMock) -> None:
	with pytest.raises(ValueError, match=r"pyprojectDOTtoml.*required Citation File Format field 'title'"):
		here()
	assert not pathFilenameCFFRoot.exists()

@pytest.mark.parametrize('pathWorkingDirectory', (
	pytest.param('[project]\nname = "packageAlpha"\nversion = "0.1.0"\nauthors = [{ email = "ada@example.org" }]\n'
		, id='defaultsWithoutToolTable'),
), indirect=True)
def test_hereAddsPyPIRelease(pathWorkingDirectory: Path, pathFilenameCFFRoot: Path, gitHubHTTP: RequestsMock) -> None:
	gitHubHTTP.get('https://pypi.org/pypi/packagealpha/0.1.0/json', json={'info': {'author_email': 'Ada <ada@example.org>'}})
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
		, [call(ANY, ANY, {Path('citations/CITATION.cff'): ANY, Path('CITATION.cff'): ANY})], id='gitAmendEnabled'),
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

@pytest.mark.parametrize('pathWorkingDirectory', ({},), indirect=True, ids=['packageAlpha'])
@pytest.mark.parametrize('citationSources', (
	pytest.param(('citationAuthorAffiliation.cff', None), id='citationAuthorAffiliation'),
), indirect=True)
def test_herePreservesAuthorDetails(citationSources: None, pathFilenameCFFRoot: Path, gitHubHTTP: RequestsMock) -> None:
	here()
	authors: list[dict[str, str]] = getCitation(pathFilenameCFFRoot)['authors']
	author, = authors
	assertEqualTo(author['given-names'], 'Ada', here.__name__)
	assertEqualTo(author['family-names'], 'Lovelace', here.__name__)
	affiliation: str | None = author.get('affiliation')
	assert affiliation == 'Analytical Engine', f"here() wrote {affiliation!r} for Ada Lovelace's affiliation."

@pytest.mark.parametrize('pathWorkingDirectory', ({'citationPaths': 'pathFilenameCitationSSOT = "citations/CITATION.cff"\n'},)
	, indirect=True, ids=['citationSSOTSubdirectory'])
@pytest.mark.parametrize('citationSources, expected', (
	pytest.param(('citationWithoutVersion.cff', 'citationMalformed.cff'), '1.2.0', id='malformedSource'),
	pytest.param(('citationWithoutVersion.cff', 'citationFuture.cff'), '7.0.0', id='futureSource'),
), indirect=['citationSources'])
def test_hereKeepsRootFields(citationSources: None, pathFilenameCFFRoot: Path, pathFilenameCFFSource: Path,
	gitHubHTTP: RequestsMock, expected: str
) -> None:
	with pytest.warns(UserWarning):
		here()
	citation = getCitation(pathFilenameCFFRoot)
	assertEqualTo(citation['abstract'], 'A hand-written abstract.', here.__name__, pathFilenameCFFRoot)
	assertEqualTo(citation['cff-version'], expected, here.__name__, pathFilenameCFFSource)
	assertEqualTo(pathFilenameCFFRoot.read_bytes(), pathFilenameCFFSource.read_bytes(), here.__name__, pathFilenameCFFRoot)

@pytest.mark.parametrize('pathWorkingDirectory', ({},), indirect=True, ids=['packageAlpha'])
@pytest.mark.parametrize('citationSources', (('citationFuture.cff', None),), indirect=True, ids=['futureFields'])
def test_herePreservesFutureFields(citationSources: None, pathFilenameCFFRoot: Path, gitHubHTTP: RequestsMock) -> None:
	with pytest.warns(UserWarning, match='just a string'):
		here()
	citation = getCitation(pathFilenameCFFRoot)
	assertEqualTo(citation['future-field'], {'published': False, 'copies': 0, 'notes': []}, here.__name__, pathFilenameCFFRoot)
	assertEqualTo(citation['authors'], [{'given-names': 'Ada', 'family-names': 'Lovelace', 'affiliation': 'Analytical Engine'}],
		here.__name__, pathFilenameCFFRoot)

@pytest.mark.parametrize('pathWorkingDirectory', (
	pytest.param('\ufeff[project]\nname = "not a package!"\nlicense = "not SPDX"\n', id='invalidMetadata'),
), indirect=True)
def test_hereWithoutAuthors(pathWorkingDirectory: Path, pathFilenameCFFRoot: Path, gitHubHTTP: RequestsMock) -> None:
	here()
	citation = getCitation(pathFilenameCFFRoot)
	assertEqualTo(citation['title'], 'not a package!', here.__name__, pathFilenameCFFRoot)
	assertEqualTo(citation['license'], 'not SPDX', here.__name__, pathFilenameCFFRoot)
	assert 'authors' not in citation
	assert len(gitHubHTTP.calls) == 0

@pytest.mark.parametrize('pathWorkingDirectory, expected', (
	pytest.param({'citationPaths': 'pathRepository = "other"\nnotASetting = true'}, 'notASetting', id='unknownSetting'),
	pytest.param({'citationPaths': 'pathRepository = "other"\npathFilenamePackageSSOT = "ignored"'}, 'pathFilenamePackageSSOT', id='internalSetting'),
	pytest.param({'citationPaths': 'pathRepository = "other"\npathFilenameCitationSSOT = 5'}, 'pathFilenameCitationSSOT', id='integerPath'),
	pytest.param({'citationPaths': 'pathRepository = "other"\nprojectURLTargets = ["homepage", "unknown"]'}, 'unknown', id='unknownTarget'),
), indirect=['pathWorkingDirectory'])
def test_hereKeepsSettings(pathWorkingDirectory: Path, gitHubHTTP: RequestsMock, expected: str) -> None:
	with pytest.warns(UserWarning, match=expected):
		here()
	assertEqualTo(getCitation(pathWorkingDirectory / 'other' / 'CITATION.cff')['title'], 'packageAlpha', here.__name__)
	assert not (pathWorkingDirectory / 'CITATION.cff').exists()

@pytest.mark.parametrize('pathWorkingDirectory', ({
	'citationPaths': 'pathFilenameCitationSSOT = "pyproject.toml/CITATION.cff"',
	'gitAmendFromGitHubAction': 'true',
},), indirect=True, ids=['parentIsFile'])
def test_herePublishesWrittenFiles(pathWorkingDirectory: Path, pathFilenameCFFRoot: Path, gitHubAmend: MagicMock, gitHubHTTP: RequestsMock) -> None:
	with pytest.warns(UserWarning, match='pyproject.toml'):
		here()
	assertEqualTo(gitHubAmend.call_args_list, [call(ANY, ANY, {Path('CITATION.cff'): pathFilenameCFFRoot.read_text(encoding='utf-8')})], here.__name__)

def test_hereConsoleScript(pytestconfig: pytest.Config) -> None:
	pathFilename = pytestconfig.inipath
	assert pathFilename is not None
	value = tomllib.loads(pathFilename.read_text(encoding='utf-8'))['project']['scripts']['updateCitation']
	assert EntryPoint(name='updateCitation', value=value, group='console_scripts').load() is here

@pytest.mark.parametrize('pathWorkingDirectory', ({
	'projectURLs': '[project.urls]\nRepository = "https://github.com/owner/repo.git"\n',
	'citationPaths': 'pathRepository = "other"\npathFilenameCitationSSOT = "citations/CITATION.cff"',
	'gitAmendFromGitHubAction': 'true',
},), indirect=True, ids=['repositorySubdirectory'])
@pytest.mark.parametrize('gitHubEnvironment', ({
	'GITHUB_ACTIONS': 'true', 'GITHUB_WORKFLOW': 'citation', 'GITHUB_REF_TYPE': 'branch', 'GITHUB_REF_NAME': 'main', 'GITHUB_HEAD_REF': '',
},), indirect=True, ids=['branch'])
def test_hereCommitsNewFiles(pathWorkingDirectory: Path, gitHubEnvironment: None, gitHubHTTP: RequestsMock) -> None:
	api = 'https://api.github.com/repos/owner/repo'
	pattern = r'^https://api\.github\.com(?::443)?/repos/owner/repo'
	gitHubHTTP.get(compileRegex(f'{pattern}$'), json={'full_name': 'owner/repo', 'url': api})
	gitHubHTTP.get(compileRegex(f'{pattern}/branches/main$'), json={
		'name': 'main', 'commit': {'sha': 'before', 'commit': {'sha': 'before', 'message': 'update', 'tree': {'sha': 'base'}}},
	})
	gitHubHTTP.get(compileRegex(rf'{pattern}/contents/CITATION\.cff\?ref=main$'), status=404, json={'message': 'Not Found'})
	gitHubHTTP.get(compileRegex(rf'{pattern}/contents/citations/CITATION\.cff\?ref=main$'), status=404, json={'message': 'Not Found'})
	tree = gitHubHTTP.post(compileRegex(f'{pattern}/git/trees$'), status=201, json={'sha': 'tree'})
	gitHubHTTP.post(compileRegex(f'{pattern}/git/commits$'), status=201, json={'sha': 'after'})
	gitHubHTTP.get(compileRegex(f'{pattern}/git/refs?/heads/main$'), json={'url': f'{api}/git/refs/heads/main', 'ref': 'refs/heads/main'})
	gitHubHTTP.patch(compileRegex(f'{pattern}/git/refs/heads/main$'), json={'ref': 'refs/heads/main'})
	here()
	content = (pathWorkingDirectory / 'other' / 'CITATION.cff').read_text(encoding='utf-8')
	assertEqualTo((pathWorkingDirectory / 'other' / 'citations' / 'CITATION.cff').read_text(encoding='utf-8'), content, here.__name__)
	body = tree.calls[0].request.body
	assert isinstance(body, str | bytes)
	assertEqualTo(json.loads(body)['tree'], [
		{'path': 'CITATION.cff', 'mode': '100644', 'type': 'blob', 'content': content}
		, {'path': 'citations/CITATION.cff', 'mode': '100644', 'type': 'blob', 'content': content}
	], here.__name__)
