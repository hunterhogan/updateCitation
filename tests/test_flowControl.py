from __future__ import annotations

from base64 import b64encode
from importlib.metadata import EntryPoint
from operator import attrgetter
from pathlib import Path
from re import compile as compileRegex
from requests.exceptions import ConnectionError as ConnectionErrorHTTP
from tests import assertEqualTo
from typing import TYPE_CHECKING
from unittest.mock import ANY, call, patch
from updateCitation._citationFileFormat import getCitation
from updateCitation._flowControl import here
import json
import os
import pytest
import tomllib

if TYPE_CHECKING:
	from responses import BaseResponse, RequestsMock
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
@pytest.mark.parametrize('citationSources, warning, expected', (
	pytest.param(('citationWithoutVersion.cff', 'citationMalformed.cff'), r'citations[/\\]+CITATION\.cff', '1.2.0', id='malformedSource'),
	pytest.param(('citationWithoutVersion.cff', 'citationFuture.cff'), 'just a string', '7.0.0', id='futureSource'),
), indirect=['citationSources'])
def test_hereKeepsRootFields(citationSources: None, pathFilenameCFFRoot: Path, pathFilenameCFFSource: Path,
	gitHubHTTP: RequestsMock, warning: str, expected: str
) -> None:
	with pytest.warns(UserWarning, match=warning):
		here()
	citation = getCitation(pathFilenameCFFRoot)
	assertEqualTo(getCitation(pathFilenameCFFSource)['title'], 'packageAlpha', here.__name__, pathFilenameCFFSource)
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

@pytest.mark.parametrize('pathWorkingDirectory, warning, field', (
	pytest.param('tool = 17\n' + (projectNamed := '[project]\nname = "packageAlpha"\nkeywords = ["software"]\n')
		, r'\btool\b', 'tool', id='toolInteger'),
	pytest.param('tool.updateCitation = 17\n' + projectNamed, 'updateCitation', 'updateCitation', id='updateCitationInteger'),
	pytest.param(projectNamed + 'authors = 17', 'authors.*17', 'authors', id='authorsInteger'),
	pytest.param(projectNamed + 'maintainers = 17', 'maintainers.*17', 'contact', id='maintainersInteger'),
	pytest.param(projectNamed + 'urls = 17', 'urls.*17', 'url', id='urlsInteger'),
), indirect=['pathWorkingDirectory'])
def test_hereIgnoresMalformedFields(pathWorkingDirectory: Path, pathFilenameCFFRoot: Path, gitHubHTTP: RequestsMock,
	warning: str, field: str
) -> None:
	with pytest.warns(UserWarning, match=warning):
		here()
	citation = getCitation(pathFilenameCFFRoot)
	assertEqualTo(citation['title'], 'packageAlpha', here.__name__, pathFilenameCFFRoot)
	assertEqualTo(citation['keywords'], ['software'], here.__name__, pathFilenameCFFRoot)
	assert field not in citation

@pytest.mark.parametrize('pathWorkingDirectory, warning', (
	pytest.param((projectLicense := '[project]\nname = "packageAlpha"\nlicense = ') + '17', 'license.*17', id='licenseInteger'),
	pytest.param(projectLicense + '{ file = "LICENSE" }', 'license.*LICENSE', id='licenseFile'),
), indirect=['pathWorkingDirectory'])
@pytest.mark.parametrize('citationSources', (('citationWithoutVersion.cff', None),), indirect=True, ids=['licenseMIT'])
def test_hereKeepsLicense(citationSources: None, pathFilenameCFFRoot: Path, gitHubHTTP: RequestsMock, warning: str) -> None:
	with pytest.warns(UserWarning, match=warning):
		here()
	citation = getCitation(pathFilenameCFFRoot)
	assertEqualTo(citation['title'], 'packageAlpha', here.__name__, pathFilenameCFFRoot)
	assertEqualTo(citation['license'], 'MIT', here.__name__, pathFilenameCFFRoot)

@pytest.mark.parametrize('pathWorkingDirectory, expected', (
	pytest.param((projectAuthors := '[project]\nname = "packageAlpha"\nauthors = [{name = "Ada Lovelace"}, ') + '17]'
		, [(authorAda := {'given-names': 'Ada', 'family-names': 'Lovelace'})], id='authorInteger'),
	pytest.param(projectAuthors + '{name = 17, email = "grace@example.org"}]'
		, [authorAda, {'email': 'grace@example.org'}], id='authorNameInteger'),
), indirect=['pathWorkingDirectory'])
def test_hereKeepsAuthorDetails(pathWorkingDirectory: Path, pathFilenameCFFRoot: Path, gitHubHTTP: RequestsMock,
	expected: list[dict[str, str]]
) -> None:
	with pytest.warns(UserWarning, match=r'(person|author).*17'):
		here()
	assertEqualTo(getCitation(pathFilenameCFFRoot)['authors'], expected, here.__name__, pathFilenameCFFRoot)

@pytest.mark.parametrize('pathWorkingDirectory', ('[project]\nname = "packageAlpha"\nkeywords = [07:32:00]',), indirect=True, ids=['timeTOML'])
def test_hereWritesTime(pathWorkingDirectory: Path, pathFilenameCFFRoot: Path, gitHubHTTP: RequestsMock, recwarn: pytest.WarningsRecorder) -> None:
	here()
	assertEqualTo(getCitation(pathFilenameCFFRoot)['keywords'], ['07:32:00'], here.__name__, pathFilenameCFFRoot)
	assertEqualTo(list(recwarn), [], here.__name__)

markParametrizeCitationPaths: pytest.MarkDecorator = pytest.mark.parametrize('pathWorkingDirectory', (
	{'citationPaths': 'pathFilenameCitationSSOT = "citations/CITATION.cff"'},
), indirect=True, ids=['citationSSOTSubdirectory'])
markParametrizeUnreadable: pytest.MarkDecorator = pytest.mark.parametrize('pathsCitation, warning', (
	pytest.param('root', r'(?<![/\\])CITATION\.cff', id='root'),
	pytest.param('source', r'citations[/\\]+CITATION\.cff', id='source'),
), indirect=['pathsCitation'])

@markParametrizeCitationPaths
@markParametrizeUnreadable
@pytest.mark.parametrize('content', (None,))
def test_hereSkipsDirectory(pathsCitation: tuple[Path, Path], gitHubHTTP: RequestsMock, warning: str) -> None:
	pathUnreadable, pathReadable = pathsCitation
	with pytest.warns(UserWarning, match=warning):
		here()
	assert pathUnreadable.is_dir()
	citation = getCitation(pathReadable)
	assertEqualTo(citation['title'], 'packageAlpha', here.__name__, pathReadable)
	assertEqualTo(citation['abstract'], 'A hand-written abstract.', here.__name__, pathReadable)

@markParametrizeCitationPaths
@markParametrizeUnreadable
@pytest.mark.parametrize('content', (b'title: \xff\n',), ids=['invalidUTF8'])
def test_hereKeepsUnreadableFile(pathsCitation: tuple[Path, Path], gitHubHTTP: RequestsMock, warning: str, content: bytes) -> None:
	pathUnreadable, pathReadable = pathsCitation
	with pytest.warns(UserWarning, match=warning):
		here()
	assertEqualTo(pathUnreadable.read_bytes(), content, here.__name__, pathUnreadable)
	citation = getCitation(pathReadable)
	assertEqualTo(citation['title'], 'packageAlpha', here.__name__, pathReadable)
	assertEqualTo(citation['abstract'], 'A hand-written abstract.', here.__name__, pathReadable)

@pytest.mark.parametrize('pathWorkingDirectory', ({'gitAmendFromGitHubAction': 'true'},), indirect=True, ids=['gitAmendEnabled'])
@pytest.mark.parametrize('citationSources', (('citationRoot.cff', None),), indirect=True, ids=['citationRoot'])
def test_hereWritePermissionError(citationSources: None, pathFilenameCFFRoot: Path, gitHubAmend: MagicMock, gitHubHTTP: RequestsMock) -> None:
	content: bytes = pathFilenameCFFRoot.read_bytes()
	with patch.object(Path, 'write_text', side_effect=PermissionError), pytest.warns(UserWarning, match=r'write.*CITATION\.cff'):
		here()
	assertEqualTo(pathFilenameCFFRoot.read_bytes(), content, here.__name__, pathFilenameCFFRoot)
	gitHubAmend.assert_not_called()

@pytest.mark.parametrize('pathWorkingDirectory', ({
	'citationPaths': 'pathFilenameCitationSSOT = "pyproject.toml/CITATION.cff"',
	'gitAmendFromGitHubAction': 'true',
},), indirect=True, ids=['parentIsFile'])
def test_herePublishesWrittenFiles(pathWorkingDirectory: Path, pathFilenameCFFRoot: Path, gitHubAmend: MagicMock, gitHubHTTP: RequestsMock) -> None:
	with pytest.warns(UserWarning, match=r'pyproject\.toml[/\\]+CITATION\.cff'):
		here()
	assertEqualTo(getCitation(pathFilenameCFFRoot)['title'], 'packageAlpha', here.__name__, pathFilenameCFFRoot)
	assertEqualTo(gitHubAmend.call_args_list, [call(ANY, ANY, {Path('CITATION.cff'): pathFilenameCFFRoot.read_text(encoding='utf-8')})], here.__name__)

def test_hereConsoleScript(pytestconfig: pytest.Config) -> None:
	pathFilename = pytestconfig.inipath
	assert pathFilename is not None
	value = tomllib.loads(pathFilename.read_text(encoding='utf-8'))['project']['scripts']['updateCitation']
	assert EntryPoint(name='updateCitation', value=value, group='console_scripts').load() is here

markParametrizeGitHubBranch: pytest.MarkDecorator = pytest.mark.parametrize('gitHubEnvironment', ({
	'GITHUB_ACTIONS': 'true', 'GITHUB_WORKFLOW': 'citation', 'GITHUB_REF_TYPE': 'branch', 'GITHUB_REF_NAME': 'main', 'GITHUB_HEAD_REF': '',
},), indirect=True, ids=['branch'])
markParametrizeGitHubProject: pytest.MarkDecorator = pytest.mark.parametrize('pathWorkingDirectory', (
	('[project]\nname = "packageAlpha"\n[project.urls]\nRepository = "https://github.com/owner/repo.git"\n'
	'[tool.updateCitation]\naddGitHubRelease = false\n'),
), indirect=True, ids=['gitUserEmailAbsent'])

@markParametrizeGitHubProject
@pytest.mark.parametrize('gitHubEnvironment', ({
	'GITHUB_ACTIONS': 'true', 'GITHUB_WORKFLOW': 'citation', 'GITHUB_REF_TYPE': 'tag', 'GITHUB_REF_NAME': 'v1.0', 'GITHUB_HEAD_REF': '',
},), indirect=True, ids=['tag'])
def test_hereSkipsTag(pathWorkingDirectory: Path, pathFilenameCFFRoot: Path, gitHubEnvironment: None, gitHubHTTP: RequestsMock) -> None:
	here()
	assertEqualTo(getCitation(pathFilenameCFFRoot)['title'], 'packageAlpha', here.__name__, pathFilenameCFFRoot)
	assertEqualTo(len(gitHubHTTP.calls), 0, here.__name__)

@markParametrizeGitHubProject
@markParametrizeGitHubBranch
def test_hereSkipsUnchangedFile(pathWorkingDirectory: Path, pathFilenameCFFRoot: Path, gitHubEnvironment: None,
	gitHubHTTP: RequestsMock, gitHubBranchHTTP: str
) -> None:
	with patch.dict(os.environ, GITHUB_ACTIONS=''):
		here()
	content: str = pathFilenameCFFRoot.read_text(encoding='utf-8')
	gitHubHTTP.get(compileRegex(rf"{gitHubBranchHTTP}/contents/CITATION\.cff\?ref=main$"), json={
		'type': 'file', 'encoding': 'base64', 'content': b64encode(content.encode('utf-8')).decode('ascii'),
	})
	here()
	assertEqualTo(getCitation(pathFilenameCFFRoot)['title'], 'packageAlpha', here.__name__, pathFilenameCFFRoot)
	assertEqualTo(pathFilenameCFFRoot.read_text(encoding='utf-8'), content, here.__name__, pathFilenameCFFRoot)
	assertEqualTo(set(map(attrgetter('request.method'), gitHubHTTP.calls)), {'GET'}, here.__name__)

@markParametrizeGitHubProject
@markParametrizeGitHubBranch
def test_hereGitHubOfflineError(pathWorkingDirectory: Path, pathFilenameCFFRoot: Path, gitHubEnvironment: None,
	gitHubHTTP: RequestsMock
) -> None:
	gitHubHTTP.get(compileRegex(r'^https://api\.github\.com(?::443)?/repos/owner/repo$'), body=ConnectionErrorHTTP('offline'))
	with pytest.warns(UserWarning, match='commit.*owner/repo'):
		here()
	assertEqualTo(getCitation(pathFilenameCFFRoot)['title'], 'packageAlpha', here.__name__, pathFilenameCFFRoot)

@markParametrizeGitHubProject
@markParametrizeGitHubBranch
def test_hereCommitAuthorOfflineError(pathWorkingDirectory: Path, pathFilenameCFFRoot: Path, gitHubEnvironment: None,
	gitHubHTTP: RequestsMock, gitHubCommitHTTP: tuple[BaseResponse, BaseResponse]
) -> None:
	_, commit = gitHubCommitHTTP
	gitHubHTTP.get(compileRegex(r'^https://api\.github\.com(?::443)?/user$'), body=ConnectionErrorHTTP('offline'))
	with pytest.warns(UserWarning, match='GitHub.*author'):
		here()
	assertEqualTo(getCitation(pathFilenameCFFRoot)['title'], 'packageAlpha', here.__name__, pathFilenameCFFRoot)
	body = commit.calls[0].request.body
	assert isinstance(body, str | bytes)
	assertEqualTo(json.loads(body)['author']['email'], 'action@github.com', here.__name__)

@markParametrizeGitHubProject
@markParametrizeGitHubBranch
@pytest.mark.parametrize('gitHubUserHTTP', ((401, {'message': 'Requires authentication'}),), indirect=True, ids=['anonymous'])
def test_hereCommitRefusedError(pathWorkingDirectory: Path, pathFilenameCFFRoot: Path, gitHubEnvironment: None,
	gitHubHTTP: RequestsMock, gitHubBranchHTTP: str, gitHubUserHTTP: None
) -> None:
	gitHubHTTP.get(compileRegex(rf"{gitHubBranchHTTP}/contents/CITATION\.cff\?ref=main$"), status=404, json={'message': 'Not Found'})
	gitHubHTTP.post(compileRegex(f"{gitHubBranchHTTP}/git/trees$"), status=201, json={'sha': 'tree'})
	commit = gitHubHTTP.post(compileRegex(f"{gitHubBranchHTTP}/git/commits$"), status=403, json={'message': 'Forbidden'})
	with pytest.warns(UserWarning, match='commit.*owner/repo'):
		here()
	assertEqualTo(getCitation(pathFilenameCFFRoot)['title'], 'packageAlpha', here.__name__, pathFilenameCFFRoot)
	assertEqualTo(gitHubHTTP.calls[-1].request.url, commit.calls[0].request.url, here.__name__)

@pytest.mark.parametrize('pathWorkingDirectory', ({
	'projectURLs': '[project.urls]\nRepository = "https://github.com/owner/repo.git"\n',
	'citationPaths': 'pathRepository = "other"\npathFilenameCitationSSOT = "citations/CITATION.cff"',
	'gitAmendFromGitHubAction': 'true',
},), indirect=True, ids=['repositorySubdirectory'])
@markParametrizeGitHubBranch
def test_hereCommitsNewFiles(pathWorkingDirectory: Path, gitHubEnvironment: None, gitHubHTTP: RequestsMock,
	gitHubBranchHTTP: str, gitHubCommitHTTP: tuple[BaseResponse, BaseResponse]
) -> None:
	tree, _ = gitHubCommitHTTP
	gitHubHTTP.get(compileRegex(rf"{gitHubBranchHTTP}/contents/citations/CITATION\.cff\?ref=main$"), status=404, json={'message': 'Not Found'})
	here()
	content = (pathWorkingDirectory / 'other' / 'CITATION.cff').read_text(encoding='utf-8')
	assertEqualTo((pathWorkingDirectory / 'other' / 'citations' / 'CITATION.cff').read_text(encoding='utf-8'), content, here.__name__)
	body = tree.calls[0].request.body
	assert isinstance(body, str | bytes)
	assertEqualTo(json.loads(body)['tree'], [
		{'path': 'CITATION.cff', 'mode': '100644', 'type': 'blob', 'content': content}
		, {'path': 'citations/CITATION.cff', 'mode': '100644', 'type': 'blob', 'content': content}
	], here.__name__)
