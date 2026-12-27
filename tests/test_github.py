from __future__ import annotations

from datetime import datetime, UTC
from functools import partial
from itertools import compress
from operator import attrgetter, eq, methodcaller
from ruamel.yaml import YAML
from tests import assertEqualTo
from typing import TYPE_CHECKING
from updateCitation._github import addGitHubRelease, addGitHubSettings, getGitHubRelease
import pytest

if TYPE_CHECKING:
	from pathlib import Path
	from responses import RequestsMock
	from updateCitation._dataBaskets import CitationNexus
	from updateCitation._theSSOT import SettingsPackage
	from updateCitation._theTypes import GitHubReleaseData

@pytest.mark.parametrize('gitHubEnvironment, token, expected', (
	pytest.param({'GITHUB_TOKEN': 'github', 'GH_TOKEN': 'gh'}, 'configured', 'configured', id='configuredToken'),
	pytest.param({'GITHUB_TOKEN': 'github', 'GH_TOKEN': 'gh'}, None, 'github', id='GITHUB_TOKEN'),
	pytest.param({'GH_TOKEN': 'gh'}, None, 'gh', id='GH_TOKEN'),
	pytest.param({}, None, None, id='tokenAbsent'),
), indirect=['gitHubEnvironment'])
def test_addGitHubSettings_readsGitHubTokenEnvironment(gitHubEnvironment: None, gitHubHTTP: RequestsMock,
	truth: SettingsPackage, token: str | None, expected: str | None
) -> None:
	truth.GITHUB_TOKEN = token
	settings: SettingsPackage = addGitHubSettings(truth)
	assert settings is truth
	assertEqualTo(settings.GITHUB_TOKEN, expected, addGitHubSettings.__name__, token)
	assertEqualTo(settings.gitUserEmail, 'test@example.com', addGitHubSettings.__name__, token)

@pytest.mark.parametrize('gitHubUserHTTP, gitHubEnvironment, expected', (
	pytest.param(
		(userAuthenticated := (200, {'id': 3153, 'login': 'authenticatedAuthor'}))
		, {'GITHUB_TOKEN': 'github', 'GITHUB_ACTOR': 'citationAuthor'}
		, (emailAuthenticated := '3153+authenticatedAuthor@users.noreply.github.com')
		, id='authenticatedUser-githubActor'
	),
	pytest.param(userAuthenticated, {'GITHUB_TOKEN': 'github'}, emailAuthenticated, id='authenticatedUser-actorAbsent'),
	pytest.param((userUnauthorized := (401, {'message': 'Requires authentication'})), {'GITHUB_ACTOR': 'citationAuthor'}
		, 'citationAuthor@users.noreply.github.com', id='userUnauthorized-githubActor'),
	pytest.param(userUnauthorized, {}, 'action@github.com', id='userUnauthorized-actorAbsent'),
), indirect=['gitHubUserHTTP', 'gitHubEnvironment'])
def test_addGitHubSettingsEmail(gitHubUserHTTP: None, gitHubEnvironment: None, truth: SettingsPackage, expected: str) -> None:
	truth.gitUserEmail = ''
	assertEqualTo(addGitHubSettings(truth).gitUserEmail, expected, addGitHubSettings.__name__, truth)

@pytest.mark.parametrize('gitHubEnvironment', (
	pytest.param({'GITHUB_TOKEN': 'privateMarker\nsuffix'}, id='tokenNewline'),
	pytest.param({'GH_TOKEN': 'privateMarker火suffix'}, id='tokenUnicode'),
), indirect=True)
def test_addGitHubSettingsTokenError(gitHubEnvironment: None, truth: SettingsPackage) -> None:
	with pytest.warns(UserWarning, match='GitHub token') as boxOfWarnings:
		settings = addGitHubSettings(truth)
	assert settings.GITHUB_TOKEN is None
	assert 'privateMarker' not in '\n'.join(map(str, map(attrgetter('message'), boxOfWarnings)))

def test_updateCitationWorkflow(pathFilenameWorkflow: Path) -> None:
	workflow = YAML(typ='safe').load(pathFilenameWorkflow)
	steps = workflow['jobs']['updateCitation']['steps']
	step = next(compress(steps, map(partial(eq, 'Run updateCitation'), map(methodcaller('get', 'name'), steps))))
	assert step['env']['GITHUB_TOKEN'] == '${{ github.token }}'  # ruff: ignore[hardcoded-password-string]
	assert step['run'].strip() == 'env --unset=GITHUB_ACTIONS pipx run updateCitation'
	assert workflow['permissions']['contents'] == 'write'

def test_getGitHubRelease_noRepository(gitHubHTTP: RequestsMock, nexusCitation: CitationNexus, truth: SettingsPackage) -> None:
	assert getGitHubRelease(nexusCitation, truth) is None

def test_addGitHubRelease_noRepository(gitHubHTTP: RequestsMock, nexusCitation: CitationNexus, truth: SettingsPackage) -> None:
	nexusCitation.commit = 'commitFromCitation'
	assert addGitHubRelease(nexusCitation, truth) is nexusCitation
	assertEqualTo(nexusCitation.commit, 'commitFromCitation', addGitHubRelease.__name__, nexusCitation, truth)

markParametrizeGitHubRelease: pytest.MarkDecorator = pytest.mark.parametrize('gitHubReleaseHTTP', ('commit', 'tag'), indirect=True)

@markParametrizeGitHubRelease
def test_getGitHubRelease_successfulResponse(gitHubReleaseHTTP: None, nexusCitation: CitationNexus, truth: SettingsPackage) -> None:
	nexusCitation.repository = 'https://github.com/owner/repo.git'
	nexusCitation.title = 'packageAlpha'
	nexusCitation.version = '1.0.0'
	urlGitHubRelease: str = 'https://github.com/owner/repo/releases/tag/1.0.0'
	expected: GitHubReleaseData = {
		'commit': '0123456789abcdef0123456789abcdef01234567',
		'dateDASHreleased': '2025-06-02',
		'identifiers': [{'type': 'url', 'value': urlGitHubRelease, 'description': 'The URL for packageAlpha 1.0.0.'}],
		'repositoryDASHcode': urlGitHubRelease,
	}
	assertEqualTo(getGitHubRelease(nexusCitation, truth), expected, getGitHubRelease.__name__, nexusCitation, truth)

@markParametrizeGitHubRelease
def test_addGitHubRelease_withValidReleaseData(gitHubReleaseHTTP: None, nexusCitation: CitationNexus, truth: SettingsPackage) -> None:
	nexusCitation.repository = 'https://github.com/owner/repo.git'
	nexusCitation.title = 'packageAlpha'
	nexusCitation.version = '1.0.0'
	assert addGitHubRelease(nexusCitation, truth) is nexusCitation
	urlGitHubRelease: str = 'https://github.com/owner/repo/releases/tag/1.0.0'
	assertEqualTo(nexusCitation.commit, '0123456789abcdef0123456789abcdef01234567', addGitHubRelease.__name__, nexusCitation, truth)
	assertEqualTo(nexusCitation.dateDASHreleased, '2025-06-02', addGitHubRelease.__name__, nexusCitation, truth)
	assertEqualTo(nexusCitation.identifiers, [{'type': 'url', 'value': urlGitHubRelease, 'description': 'The URL for packageAlpha 1.0.0.'}]
		, addGitHubRelease.__name__, nexusCitation, truth)
	assertEqualTo(nexusCitation.repositoryDASHcode, urlGitHubRelease, addGitHubRelease.__name__, nexusCitation, truth)

@markParametrizeGitHubRelease
def test_addGitHubRelease_hypotheticalVersion(gitHubReleaseHTTP: None, nexusCitation: CitationNexus, truth: SettingsPackage) -> None:
	nexusCitation.repository = 'https://github.com/owner/repo.git'
	nexusCitation.title = 'packageAlpha'
	nexusCitation.version = '9.9.9'
	nexusCitation.commit = '0123456789abcdef0123456789abcdef01234567'
	dateUTC: str = datetime.now(UTC).date().isoformat()
	citation = addGitHubRelease(nexusCitation, truth)
	assert citation is nexusCitation
	assertEqualTo(citation.commit, None, addGitHubRelease.__name__, nexusCitation, truth)
	assert nexusCitation.dateDASHreleased in {dateUTC, datetime.now(UTC).date().isoformat()}
	assertEqualTo(nexusCitation.repositoryDASHcode, 'https://github.com/owner/repo/releases/tag/9.9.9'
		, addGitHubRelease.__name__, nexusCitation, truth)

def test_getGitHubReleaseMissingVersion(gitHubHTTP: RequestsMock, nexusCitation: CitationNexus, truth: SettingsPackage) -> None:
	nexusCitation.repository = 'https://github.com/owner/repo.git'
	with pytest.warns(UserWarning, match='^Failed to get GitHub release information'):
		assert getGitHubRelease(nexusCitation, truth) is None
	assert len(gitHubHTTP.calls) == 0
