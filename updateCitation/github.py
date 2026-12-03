from __future__ import annotations

from contextlib import contextmanager
from github import GithubException
from github.InputGitAuthor import InputGitAuthor
from pathlib import Path
from typing import TYPE_CHECKING
from updateCitation import (
	CitationNexus, comparandPrecedesComparator, compareVersions, formatDateCFF, FREAKOUT, gitUserEmailFALLBACK, Identifier, SettingsPackage)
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
	from updateCitation import GitHubReleaseData

@contextmanager
def GitHubClient(tokenAsStr: str | None) -> Generator[github.Github]:
	gitHubAuthToken: github.Auth.Token | None = github.Auth.Token(tokenAsStr) if tokenAsStr else None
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
		gitUserEmailGitHubActor: str | None = f"{gitHubActor}@users.noreply.github.com" if gitHubActor else None
		truth.gitUserEmail = gitUserEmailFromGitHubUser or gitUserEmailGitHubActor or gitUserEmailFALLBACK

	return truth

@contextmanager
def GitHubRepository(nexusCitation: CitationNexus, truth: SettingsPackage) -> Generator[Repository]:
	if not nexusCitation.repository:
		raise FREAKOUT

	with GitHubClient(truth.GITHUB_TOKEN) as gitHubClient:
		full_name_or_id: str = nexusCitation.repository.replace("https://github.com/", "").replace(".git", "")
		yield gitHubClient.get_repo(full_name_or_id)

def gittyUpGitAmendGitHub(truth: SettingsPackage, nexusCitation: CitationNexus, pathFilenameCitationSSOT: Path, pathFilenameCitationDOTcffRepository: Path) -> None:
	environmentIsGitHubAction: bool = bool(os.environ.get("GITHUB_ACTIONS") and os.environ.get("GITHUB_WORKFLOW"))
	if not environmentIsGitHubAction or not nexusCitation.repository:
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
	if nexusCitation.repository:

		# TODO I think my goal here is to get the information, but carry on if there is an exception. I
		# suspect I should use contextlib instead.
		try:  # NOTE releaseLatest.tag_name == nexusCitation.version  # ruff: ignore[too-many-statements-in-try-clause]
			if not nexusCitation.version:
				raise FREAKOUT  # ruff: ignore[raise-within-try]

			with GitHubRepository(nexusCitation, truth) as gitHubRepository:
				releaseLatest: GitRelease = gitHubRepository.get_latest_release()
				tagObject: GitObject = gitHubRepository.get_git_ref(f'tags/{releaseLatest.tag_name}').object
				if tagObject.type == 'tag':
					commitReleaseLatest: str = gitHubRepository.get_git_tag(tagObject.sha).object.sha
				else:
					commitReleaseLatest: str = tagObject.sha

			urlRelease: str = releaseLatest.html_url

			dictionaryRelease: GitHubReleaseData = {
				"commit": commitReleaseLatest,
				"dateDASHreleased": releaseLatest.published_at.strftime(formatDateCFF),
				"identifiers": [{
					"type": "url",
					"value": urlRelease,
					"description": f"The URL for {nexusCitation.title} {releaseLatest.tag_name}."
				}] if urlRelease else [],
				"repositoryDASHcode": urlRelease,
			}

			if compareVersions(releaseLatest.tag_name, nexusCitation.version) == comparandPrecedesComparator:
				dictionaryReleaseHypothetical: GitHubReleaseData = {
					"dateDASHreleased": datetime.datetime.now(datetime.timezone.utc).strftime(formatDateCFF),
					"identifiers": [{
						"type": "url",
						"value": urlRelease.replace(releaseLatest.tag_name, nexusCitation.version),
						"description": f"The URL for {nexusCitation.title} {nexusCitation.version}."
					}] if urlRelease else [],
					"repositoryDASHcode": urlRelease.replace(releaseLatest.tag_name, nexusCitation.version),
				}
				dictionaryRelease.update(dictionaryReleaseHypothetical)

			return dictionaryRelease

		except Exception as ERRORmessage:
			warnings.warn(f"Failed to get GitHub release information. {ERRORmessage}", UserWarning, stacklevel=2)
			return None
	return None

def addGitHubRelease(nexusCitation: CitationNexus, truth: SettingsPackage) -> CitationNexus:
	gitHubReleaseData: GitHubReleaseData | None = getGitHubRelease(nexusCitation, truth)

	if gitHubReleaseData:
		commitSherpa: str | None = gitHubReleaseData.get("commit")
		if commitSherpa:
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
