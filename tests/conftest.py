from __future__ import annotations

from re import compile as compileRegex
from string import Template
from typing import TYPE_CHECKING
from unittest.mock import create_autospec, patch
from updateCitation._dataBaskets import CitationNexus
from updateCitation._theSSOT import filename_pyprojectDOTtomlDEFAULT, SettingsPackage
import json
import os
import pytest
import responses
import updateCitation._flowControl as flowControl

if TYPE_CHECKING:
	from collections.abc import Iterator
	from pathlib import Path
	from unittest.mock import MagicMock

@pytest.fixture
def nexusCitation() -> CitationNexus:
	"""Give each test its own citation and field-protection set.

	(AI generated docstring)
	"""
	return CitationNexus()

@pytest.fixture
def pathWorkingDirectory(
	request: pytest.FixtureRequest
	, tmp_path: Path
	, monkeypatch: pytest.MonkeyPatch
	, pathDataSamples: Path
) -> Path:
	"""Return a temporary working directory with the supplied project configuration.

	(AI generated docstring)
	"""
	settings: dict[str, str] | str = request.param
	if isinstance(settings, str):
		configuration: str = settings
	else:
		configuration = Template((pathDataSamples / 'pyprojectOffline.toml.template').read_text(encoding='utf-8')).substitute({
			'projectName': 'name = "packageAlpha"',
			'version': '0.1.0',
			'projectURLs': '',
			'addGitHubRelease': 'false',
			'addPyPIrelease': 'false',
			'gitAmendFromGitHubAction': 'false',
			'citationPaths': '',
		} | settings)
	(tmp_path / filename_pyprojectDOTtomlDEFAULT).write_text(configuration, encoding='utf-8')
	monkeypatch.chdir(tmp_path)
	return tmp_path

@pytest.fixture
def citationSources(
	request: pytest.FixtureRequest
	, pathWorkingDirectory: Path
	, pathFilenameCFFRoot: Path
	, pathFilenameCFFSource: Path
	, pathDataSamples: Path
) -> None:
	"""Write the source citation files into the test's working directory.

	(AI generated docstring)
	"""
	citationRoot, citationSource = request.param
	if citationRoot is not None:
		pathFilenameCFFRoot.write_bytes((pathDataSamples / citationRoot).read_bytes())
	if citationSource is not None:
		pathFilenameCFFSource.parent.mkdir()
		pathFilenameCFFSource.write_bytes((pathDataSamples / citationSource).read_bytes())

@pytest.fixture
def pathFilenameCFFRoot(tmp_path: Path) -> Path:
	"""Return the path for the repository-root citation.

	(AI generated docstring)
	"""
	return tmp_path / 'CITATION.cff'

@pytest.fixture
def pathFilenameCFFSource(tmp_path: Path) -> Path:
	"""Return the path for the citation in the citations directory.

	(AI generated docstring)
	"""
	return tmp_path / 'citations' / 'CITATION.cff'

@pytest.fixture
def pathsCitation(
	request: pytest.FixtureRequest
	, pathWorkingDirectory: Path
	, pathFilenameCFFRoot: Path
	, pathFilenameCFFSource: Path
	, pathDataSamples: Path
	, content: bytes | None
) -> tuple[Path, Path]:
	"""Return the unreadable citation path and the path with handwritten metadata.

	(AI generated docstring)
	"""
	pathFilenameCFFSource.parent.mkdir()
	pathUnreadable, pathReadable = pathFilenameCFFRoot, pathFilenameCFFSource
	if request.param == 'source':
		pathUnreadable, pathReadable = pathFilenameCFFSource, pathFilenameCFFRoot
	pathReadable.write_bytes((pathDataSamples / 'citationWithoutVersion.cff').read_bytes())
	if content is None:
		pathUnreadable.mkdir()
	else:
		pathUnreadable.write_bytes(content)
	return pathUnreadable, pathReadable

@pytest.fixture
def pathDataSamples(pytestconfig: pytest.Config) -> Path:
	"""Return the directory containing the checked-in input files.

	(AI generated docstring)
	"""
	return pytestconfig.rootpath / 'tests' / 'dataSamples'

@pytest.fixture
def pathFilenameCFFAlpha(pathDataSamples: Path, tmp_path: Path) -> Path:
	"""Return a temporary copy of the mapFolding citation sample.

	(AI generated docstring)
	"""
	pathFilename: Path = tmp_path / 'citationAlpha.cff'
	pathFilename.write_bytes((pathDataSamples / 'citationAlpha.cff').read_bytes())
	return pathFilename

@pytest.fixture
def pathFilenamePackage(tmp_path: Path) -> Path:
	"""Return the path for a project file in the test's temporary directory.

	(AI generated docstring)
	"""
	return tmp_path / filename_pyprojectDOTtomlDEFAULT

@pytest.fixture
def pathFilenameAlternate(pathWorkingDirectory: Path, pathFilenamePackage: Path) -> Path:
	"""Move the project configuration to the filename passed to the entrypoint.

	(AI generated docstring)
	"""
	return pathFilenamePackage.rename(pathWorkingDirectory / 'package.toml')

@pytest.fixture
def truth(pathFilenamePackage: Path) -> SettingsPackage:
	"""Give each test its own settings with Git email already configured.

	(AI generated docstring)
	"""
	return SettingsPackage(pathFilenamePackageSSOT=pathFilenamePackage, gitUserEmail='test@example.com')

@pytest.fixture
def gitHubEnvironment(request: pytest.FixtureRequest, gitHubHTTP: responses.RequestsMock) -> Iterator[None]:
	"""Set the GitHub environment variables supplied by a test.

	(AI generated docstring)
	"""
	settings: dict[str, str] = request.param
	with patch.dict(os.environ, settings):
		yield

@pytest.fixture
def gitHubHTTP(monkeypatch: pytest.MonkeyPatch) -> Iterator[responses.RequestsMock]:
	"""Give each test an HTTP transport that serves only its registered responses.

	(AI generated docstring)
	"""
	monkeypatch.delenv('GITHUB_TOKEN', raising=False)
	monkeypatch.delenv('GH_TOKEN', raising=False)
	monkeypatch.delenv('GITHUB_ACTOR', raising=False)
	monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
	monkeypatch.delenv('GITHUB_WORKFLOW', raising=False)
	with responses.RequestsMock() as transport:
		yield transport

@pytest.fixture
def gitHubUserHTTP(request: pytest.FixtureRequest, gitHubHTTP: responses.RequestsMock) -> None:
	"""Serve the configured response for the GitHub user endpoint.

	(AI generated docstring)
	"""
	response: tuple[int, dict[str, int | str]] | None = request.param
	if response is not None:
		status, user = response
		gitHubHTTP.get(compileRegex(r'^https://api\.github\.com(?::443)?/user$'), status=status, json=user)

@pytest.fixture
def gitHubReleaseHTTP(request: pytest.FixtureRequest, gitHubHTTP: responses.RequestsMock, pathDataSamples: Path) -> None:
	"""Serve a release whose Git ref points to a commit or an annotated tag.

	(AI generated docstring)
	"""
	tag: str = request.param
	patternRepository: str = r'^https://api\.github\.com(?::443)?/repos/owner/repo'
	shaCommit: str = '0123456789abcdef0123456789abcdef01234567'
	gitHubHTTP.get(compileRegex(f'{patternRepository}$')
		, json={'full_name': 'owner/repo', 'url': 'https://api.github.com/repos/owner/repo'})
	gitHubHTTP.get(compileRegex(f'{patternRepository}/releases/latest$')
		, json=json.loads((pathDataSamples / 'releaseGitHub.json').read_text(encoding='utf-8')))
	sha: str = shaCommit
	if tag == 'tag':
		sha = '876543210fedcba9876543210fedcba9876543210'
		gitHubHTTP.get(compileRegex(f'{patternRepository}/git/tags/{sha}$'), json={'object': {'type': 'commit', 'sha': shaCommit}})
	gitHubHTTP.get(compileRegex(rf'{patternRepository}/git/refs?/tags/1\.0\.0$'), json={'object': {'type': tag, 'sha': sha}})

@pytest.fixture
def gitHubBranchHTTP(gitHubHTTP: responses.RequestsMock) -> str:
	"""Serve the latest commit on `main` and return the URL pattern for the repository.

	(AI generated docstring)
	"""
	pattern: str = r'^https://api\.github\.com(?::443)?/repos/owner/repo'
	gitHubHTTP.get(compileRegex(f"{pattern}$"), json={'full_name': 'owner/repo', 'url': 'https://api.github.com/repos/owner/repo'})
	gitHubHTTP.get(compileRegex(f"{pattern}/branches/main$"), json={
		'name': 'main', 'commit': {'sha': 'before', 'commit': {'sha': 'before', 'message': 'update', 'tree': {'sha': 'base'}}},
	})
	return pattern

@pytest.fixture
def gitHubCommitHTTP(gitHubBranchHTTP: str, gitHubHTTP: responses.RequestsMock) -> tuple[responses.BaseResponse, responses.BaseResponse]:
	"""Accept a new root citation and return the tree and commit responses for inspection.

	(AI generated docstring)
	"""
	gitHubHTTP.get(compileRegex(rf"{gitHubBranchHTTP}/contents/CITATION\.cff\?ref=main$"), status=404, json={'message': 'Not Found'})
	tree = gitHubHTTP.post(compileRegex(f"{gitHubBranchHTTP}/git/trees$"), status=201, json={'sha': 'tree'})
	commit = gitHubHTTP.post(compileRegex(f"{gitHubBranchHTTP}/git/commits$"), status=201, json={'sha': 'after'})
	gitHubHTTP.get(compileRegex(f"{gitHubBranchHTTP}/git/refs?/heads/main$"), json={
		'url': 'https://api.github.com/repos/owner/repo/git/refs/heads/main', 'ref': 'refs/heads/main',
	})
	gitHubHTTP.patch(compileRegex(f"{gitHubBranchHTTP}/git/refs/heads/main$"), json={'ref': 'refs/heads/main'})
	return tree, commit

@pytest.fixture
def gitHubAmend(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
	"""Record when the entrypoint hands its citation files to the GitHub amend step.

	(AI generated docstring)
	"""
	amend: MagicMock = create_autospec(flowControl.gittyUpGitAmendGitHub)
	monkeypatch.setattr(flowControl, 'gittyUpGitAmendGitHub', amend)
	return amend

@pytest.fixture
def pathFilenameWorkflow(pytestconfig: pytest.Config) -> Path:
	"""Return the checked-in GitHub Actions workflow.

	(AI generated docstring)
	"""
	return pytestconfig.rootpath / '.github' / 'workflows' / 'updateCitation.yml'
