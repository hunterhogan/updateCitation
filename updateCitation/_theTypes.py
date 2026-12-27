from __future__ import annotations

from typing import Literal, NotRequired, TypedDict

class Identifier(TypedDict, total=False):
	description: str
	type: Literal["doi", "url", "swh", "other"]
	value: str

class GitHubReleaseData(TypedDict):
	"""GitHub release metadata returned by `getGitHubRelease`."""

	commit: NotRequired[str | None]
	dateDASHreleased: str
	identifiers: list[Identifier]
	repositoryDASHcode: str
