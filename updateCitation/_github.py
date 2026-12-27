from __future__ import annotations

from contextlib import contextmanager, suppress
from functools import partial
from github import GithubException, UnknownObjectException
from github.InputGitAuthor import InputGitAuthor
from typing import TYPE_CHECKING
from updateCitation._pypa import compareVersions
from updateCitation._semiotics import comparandPrecedesComparator, FREAKOUT
from updateCitation._theSSOT import formatDateCFF, gitUserEmailFALLBACK, SettingsPackage
import datetime
import github
import os
import warnings

if TYPE_CHECKING:
	from collections.abc import Generator
	from github.AuthenticatedUser import AuthenticatedUser as GitHubAuthenticatedUser
	from github.Branch import Branch
	from github.ContentFile import ContentFile
	from github.GitObject import GitObject
	from github.GitRelease import GitRelease
	from github.NamedUser import NamedUser as GitHubNamedUser
	from github.Repository import Repository
	from pathlib import Path
	from updateCitation._dataBaskets import CitationNexus
	from updateCitation._theTypes import GitHubReleaseData, Identifier

@contextmanager
def GitHubClient(tokenAsStr: str | None) -> Generator[github.Github]:
	gitHubAuthToken: github.Auth.Token | None = None
	if tokenAsStr:  # ty: ignore[truthiness-test-of-none-union]
		gitHubAuthToken = github.Auth.Token(tokenAsStr)

	gitHubClient: github.Github = github.Github(auth=gitHubAuthToken, retry=None, timeout=5)
	try:
		yield gitHubClient
	finally:
		gitHubClient.close()

def getGitHubToken(truth: SettingsPackage) -> str | None:
	token: str = (truth.GITHUB_TOKEN or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "").strip()
	if not (token.isascii() and token.isprintable()):
		message: str = "I ignored the GitHub token: it has a character that I cannot send to GitHub."
		warnings.warn(message, UserWarning, stacklevel=2)
		token = ""
	return token or None

def addGitHubSettings(truth: SettingsPackage) -> SettingsPackage:
	truth.GITHUB_TOKEN = getGitHubToken(truth)

	if not truth.gitUserEmail:
		with GitHubClient(truth.GITHUB_TOKEN) as gitHubClient:
			#=SIN= `try`: without a GitHub user, the email address comes from the environment or the fallback.
			try:
				userGitHub: GitHubAuthenticatedUser | GitHubNamedUser = gitHubClient.get_user()
				gitUserEmailFromGitHubUser: str | None = f"{userGitHub.id}+{userGitHub.login}@users.noreply.github.com"
			except Exception as ERRORmessage:  # ruff: ignore[catch-exception-or-base-exception]
				if not isinstance(ERRORmessage, GithubException) or ERRORmessage.status != 401:
					message: str = f"I could not ask GitHub for the commit author. {type(ERRORmessage).__name__}"
					warnings.warn(message, UserWarning, stacklevel=2)
				gitUserEmailFromGitHubUser = None

		gitHubActor: str | None = os.environ.get("GITHUB_ACTOR")
		gitUserEmailGitHubActor: str | None = None
		if gitHubActor:  # ty: ignore[truthiness-test-of-none-union]
			gitUserEmailGitHubActor = f"{gitHubActor}@users.noreply.github.com"

		truth.gitUserEmail = gitUserEmailFromGitHubUser or gitUserEmailGitHubActor or gitUserEmailFALLBACK

	return truth

@contextmanager
def GitHubRepository(nexusCitation: CitationNexus, truth: SettingsPackage) -> Generator[Repository]:
	if not nexusCitation.repository:  # ty: ignore[truthiness-test-of-none-union]
		raise FREAKOUT

	with GitHubClient(getGitHubToken(truth)) as gitHubClient:
		full_name_or_id: str = nexusCitation.repository.removeprefix("https://github.com/").rstrip('/').removesuffix(".git")
		yield gitHubClient.get_repo(full_name_or_id)

def makeGitTreeElement(gitHubRepository: Repository, branchName: str, pathRepository: Path, pathFilename: Path,
	contentCitation: str
) -> github.InputGitTreeElement | None:
	#=SIN= `try`: each path has its own remote state and can be committed independently.
	try:
		pathFilenameGitHub: str = pathFilename.resolve().relative_to(pathRepository.resolve()).as_posix()
		contentFile: ContentFile | list[ContentFile] | None = None
		#=SIN= `suppress`: a missing file is a new tree entry.
		with suppress(UnknownObjectException):
			contentFile = gitHubRepository.get_contents(pathFilenameGitHub, ref=branchName)
	except (GithubException, ValueError, OSError) as ERRORmessage:
		message: str = f"I could not compare `{pathFilename}` with GitHub. {type(ERRORmessage).__name__}"
		warnings.warn(message, UserWarning, stacklevel=2)
		return None
	if isinstance(contentFile, list):
		message = f"I cannot commit `{pathFilenameGitHub}` because it is a directory on GitHub."
		warnings.warn(message, UserWarning, stacklevel=2)
		return None
	if contentFile is not None and contentFile.decoded_content == contentCitation.encode('utf-8'):
		return None
	return github.InputGitTreeElement(pathFilenameGitHub, "100644", "blob", content=contentCitation)

def isGitHubRepository吗(repository: str | None) -> bool:
	return isinstance(repository, str) and repository.startswith('https://github.com/')

def gittyUpGitAmendGitHub(truth: SettingsPackage, nexusCitation: CitationNexus, written: dict[Path, str]) -> None:
	environmentIsGitHubAction: bool = bool(os.environ.get("GITHUB_ACTIONS") and os.environ.get("GITHUB_WORKFLOW"))
	if not environmentIsGitHubAction or not isGitHubRepository吗(nexusCitation.repository):
		return
	if os.environ.get("GITHUB_REF_TYPE") == "tag":
		return

	#=SIN= `try`: a failure to commit must not stop the run.
	try:  # ruff: ignore[too-many-statements-in-try-clause]
		with GitHubRepository(nexusCitation, truth) as gitHubRepository:
			branchName: str = os.environ.get("GITHUB_HEAD_REF") or os.environ.get("GITHUB_REF_NAME") or gitHubRepository.default_branch
			branch: Branch = gitHubRepository.get_branch(branchName)
			previousCommitMessage: str = branch.commit.commit.message.strip().partition('\n')[0].strip()

			# Only append if the previous message doesn't already contain citation update text
			if "Update CITATION.cff" not in previousCommitMessage:
				combinedCommitMessage: str = f"{previousCommitMessage} + Update CITATION.cff [skip ci]"
			else:
				combinedCommitMessage = truth.gitCommitMessage

			inputGitTreeElements: list[github.InputGitTreeElement] = list(filter(None, map(
				partial(makeGitTreeElement, gitHubRepository, branchName, truth.pathRepository)
				, written, written.values()
			)))

			if inputGitTreeElements:
				addGitHubSettings(truth)
				gitAuthor: InputGitAuthor = InputGitAuthor(truth.gitUserName, truth.gitUserEmail)
				gitTreeCitationFiles = gitHubRepository.create_git_tree(
					inputGitTreeElements
					, base_tree=branch.commit.commit.tree
				)
				gitCommitCitationFiles = gitHubRepository.create_git_commit(
					combinedCommitMessage
					, gitTreeCitationFiles
					, [branch.commit.commit]
					, author=gitAuthor
					, committer=gitAuthor
				)
				gitHubRepository.get_git_ref(f"heads/{branchName}").edit(gitCommitCitationFiles.sha)
	except Exception as ERRORmessage:  # ruff: ignore[catch-exception-or-base-exception]
		message: str = f"I could not commit the citation files to `{nexusCitation.repository = }`. {type(ERRORmessage).__name__}"
		warnings.warn(message, UserWarning, stacklevel=2)

def getGitHubRelease(nexusCitation: CitationNexus, truth: SettingsPackage) -> GitHubReleaseData | None:
	if not isGitHubRepository吗(nexusCitation.repository):
		return None

	if not nexusCitation.version:  # ty: ignore[truthiness-test-of-none-union]
		message: str = f"Failed to get GitHub release information. I received `{nexusCitation.version = }`, but I need a version to compare to the latest release."
		warnings.warn(message, UserWarning, stacklevel=2)
		return None

	try:  # NOTE releaseLatest.tag_name == nexusCitation.version  # ruff: ignore[too-many-statements-in-try-clause]
		with GitHubRepository(nexusCitation, truth) as gitHubRepository:
			releaseLatest: GitRelease = gitHubRepository.get_latest_release()
			tagObject: GitObject = gitHubRepository.get_git_ref(f"tags/{releaseLatest.tag_name}").object
			commitReleaseLatest: str = tagObject.sha
			if tagObject.type == 'tag':
				commitReleaseLatest = gitHubRepository.get_git_tag(tagObject.sha).object.sha

		urlRelease: str = releaseLatest.html_url

		dictionaryRelease: GitHubReleaseData = {
			"commit": commitReleaseLatest,
			"dateDASHreleased": releaseLatest.published_at.strftime(formatDateCFF),
			"identifiers": [{
				"type": "url",
				"value": urlRelease,
				"description": f"The URL for {nexusCitation.title} {releaseLatest.tag_name}."
			}],
			"repositoryDASHcode": urlRelease,
		}

		comparison = compareVersions(releaseLatest.tag_name, nexusCitation.version)
		if comparison > 0:
			return None
		if comparison == comparandPrecedesComparator:
			urlRelease = f"{urlRelease.rpartition('/')[0]}/{nexusCitation.version}"
			dictionaryReleaseHypothetical: GitHubReleaseData = {
				"dateDASHreleased": datetime.datetime.now(datetime.UTC).strftime(formatDateCFF),
				"identifiers": [{
					"type": "url",
					"value": urlRelease,
					"description": f"The URL for {nexusCitation.title} {nexusCitation.version}."
				}],
				"repositoryDASHcode": urlRelease,
			}
			if nexusCitation.commit == commitReleaseLatest:
				dictionaryReleaseHypothetical["commit"] = None
			dictionaryRelease = dictionaryReleaseHypothetical
	except Exception as ERRORmessage:  # ruff: ignore[catch-exception-or-base-exception]
		message = f"Failed to get GitHub release information for `{nexusCitation.repository}`. {type(ERRORmessage).__name__}"
		warnings.warn(message, UserWarning, stacklevel=2)
		return None
	else:
		return dictionaryRelease

def addGitHubRelease(nexusCitation: CitationNexus, truth: SettingsPackage) -> CitationNexus:
	gitHubReleaseData: GitHubReleaseData | None = getGitHubRelease(nexusCitation, truth)

	if gitHubReleaseData:
		if "commit" in gitHubReleaseData:
			nexusCitation.commit = gitHubReleaseData["commit"]
		nexusCitation.dateDASHreleased = gitHubReleaseData["dateDASHreleased"]
		nexusCitation.identifiers = gitHubReleaseData["identifiers"]
		nexusCitation.repositoryDASHcode = gitHubReleaseData["repositoryDASHcode"]

	nexusCitation.setInStone("GitHub")
	return nexusCitation
