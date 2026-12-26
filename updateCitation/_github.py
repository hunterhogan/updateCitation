from __future__ import annotations

from contextlib import contextmanager
from github import GithubException
from github.InputGitAuthor import InputGitAuthor
from pathlib import Path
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
	from updateCitation._dataBaskets import CitationNexus
	from updateCitation._theTypes import GitHubReleaseData, Identifier

@contextmanager
def GitHubClient(tokenAsStr: str | None) -> Generator[github.Github]:
	gitHubAuthToken: github.Auth.Token | None = None
	if tokenAsStr:  # ty: ignore[truthiness-test-of-none-union]
		gitHubAuthToken = github.Auth.Token(tokenAsStr)

	gitHubClient: github.Github = github.Github(auth=gitHubAuthToken)
	try:
		yield gitHubClient
	finally:
		gitHubClient.close()

def addGitHubSettings(truth: SettingsPackage) -> SettingsPackage:
	truth.GITHUB_TOKEN = truth.GITHUB_TOKEN or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

	if not truth.gitUserEmail:
		with GitHubClient(truth.GITHUB_TOKEN) as gitHubClient:
			try:
				userGitHub: GitHubAuthenticatedUser | GitHubNamedUser = gitHubClient.get_user()
				gitUserEmailFromGitHubUser: str | None = f"{userGitHub.id}+{userGitHub.login}@users.noreply.github.com"
			except GithubException:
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

	with GitHubClient(truth.GITHUB_TOKEN) as gitHubClient:
		full_name_or_id: str = nexusCitation.repository.replace("https://github.com/", "").replace(".git", "")
		yield gitHubClient.get_repo(full_name_or_id)

def gittyUpGitAmendGitHub(truth: SettingsPackage, nexusCitation: CitationNexus, pathFilenameCitationSSOT: Path, pathFilenameCitationDOTcffRepository: Path) -> None:
	environmentIsGitHubAction: bool = bool(os.environ.get("GITHUB_ACTIONS") and os.environ.get("GITHUB_WORKFLOW"))
	if not environmentIsGitHubAction or not nexusCitation.repository:  # ty: ignore[truthiness-test-of-none-union]
		return

	with GitHubRepository(nexusCitation, truth) as gitHubRepository:
		branchName: str = os.environ.get("GITHUB_HEAD_REF") or os.environ.get("GITHUB_REF_NAME") or gitHubRepository.default_branch
		branch: Branch = gitHubRepository.get_branch(branchName)
		previousCommitMessage: str = branch.commit.commit.message.strip().splitlines()[0].strip()
		gitAuthor: InputGitAuthor = InputGitAuthor(truth.gitUserName, truth.gitUserEmail)

		# Only append if the previous message doesn't already contain citation update text
		if "Update CITATION.cff" not in previousCommitMessage:
			combinedCommitMessage: str = f"{previousCommitMessage} + Update CITATION.cff [skip ci]"
		else:
			combinedCommitMessage = truth.gitCommitMessage

		inputGitTreeElements: list[github.InputGitTreeElement] = []

		contentFileCitationSSOT: list[ContentFile] | ContentFile = gitHubRepository.get_contents(str(pathFilenameCitationSSOT), ref=branchName)
		if isinstance(contentFileCitationSSOT, list):
			raise FREAKOUT

		contentCitationSSOT: str = Path(pathFilenameCitationSSOT).read_text(encoding="utf-8")
		if contentFileCitationSSOT.decoded_content.decode("utf-8") != contentCitationSSOT:
			inputGitTreeElements.append(
				github.InputGitTreeElement(
					str(pathFilenameCitationSSOT)
					, "100644"
					, "blob"
					, content=contentCitationSSOT
				)
			)

		contentFileCitationDOTcffRepository: list[ContentFile] | ContentFile = gitHubRepository.get_contents(str(pathFilenameCitationDOTcffRepository), ref=branchName)
		if isinstance(contentFileCitationDOTcffRepository, list):
			raise FREAKOUT

		contentCitationDOTcffRepository: str = Path(pathFilenameCitationDOTcffRepository).read_text(encoding="utf-8")
		if contentFileCitationDOTcffRepository.decoded_content.decode("utf-8") != contentCitationDOTcffRepository:
			inputGitTreeElements.append(
				github.InputGitTreeElement(
					str(pathFilenameCitationDOTcffRepository)
					, "100644"
					, "blob"
					, content=contentCitationDOTcffRepository
				)
			)

		if inputGitTreeElements:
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

def getGitHubRelease(nexusCitation: CitationNexus, truth: SettingsPackage) -> GitHubReleaseData | None:
	if not nexusCitation.repository:  # ty: ignore[truthiness-test-of-none-union]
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

		if compareVersions(releaseLatest.tag_name, nexusCitation.version) == comparandPrecedesComparator:
			urlRelease = urlRelease.replace(releaseLatest.tag_name, nexusCitation.version)
			dictionaryReleaseHypothetical: GitHubReleaseData = {
				"dateDASHreleased": datetime.datetime.now(datetime.UTC).strftime(formatDateCFF),
				"identifiers": [{
					"type": "url",
					"value": urlRelease,
					"description": f"The URL for {nexusCitation.title} {nexusCitation.version}."
				}],
				"repositoryDASHcode": urlRelease,
			}
			dictionaryRelease.update(dictionaryReleaseHypothetical)
	except Exception as ERRORmessage:  # ruff: ignore[catch-exception-or-base-exception]
		message = f"Failed to get GitHub release information. {ERRORmessage}"
		warnings.warn(message, UserWarning, stacklevel=2)
		return None
	else:
		return dictionaryRelease

def addGitHubRelease(nexusCitation: CitationNexus, truth: SettingsPackage) -> CitationNexus:
	gitHubReleaseData: GitHubReleaseData | None = getGitHubRelease(nexusCitation, truth)

	if gitHubReleaseData:
		commitSherpa: str | None = gitHubReleaseData.get("commit")
		if commitSherpa is not None:
			nexusCitation.commit = commitSherpa

		dateDASHreleasedSherpa: str | None = gitHubReleaseData.get("dateDASHreleased")
		if dateDASHreleasedSherpa:
			nexusCitation.dateDASHreleased = dateDASHreleasedSherpa

		identifiersSherpa: list[Identifier] | None = gitHubReleaseData.get("identifiers")
		if identifiersSherpa:
			nexusCitation.identifiers = identifiersSherpa

		repositoryDASHcodeSherpa: str | None = gitHubReleaseData.get("repositoryDASHcode")
		if repositoryDASHcodeSherpa:
			nexusCitation.repositoryDASHcode = repositoryDASHcodeSherpa

	nexusCitation.setInStone("GitHub")
	return nexusCitation
