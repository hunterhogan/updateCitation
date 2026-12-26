from __future__ import annotations

from pathlib import Path
from typing import Any
import attrs
import operator

cffDASHversionDefaultHARDCODED: str = '1.2.0'
messageDefaultHARDCODED: str = "Cite this software with the metadata in this file."
CitationNexusFieldsRequiredHARDCODED: set[str] = {"title"}

filename_pyprojectDOTtomlDEFAULT: str = 'pyproject.toml'  # used by other processes before `SettingsPackage` is instantiated to help instantiate `SettingsPackage`
formatDateCFF: str = "%Y-%m-%d"
gitUserEmailFALLBACK: str = 'action@github.com'
indentHARDCODED: int = 2
indent: int = indentHARDCODED
lineWidthHARDCODED: int = 60
lineWidth: int = lineWidthHARDCODED
metadataVersionPyPAHARDCODED: str = "2.4"
metadataVersionPyPA: str = metadataVersionPyPAHARDCODED

CitationNexusFieldsRequired: set[str] = CitationNexusFieldsRequiredHARDCODED

@attrs.define(slots=False)
class SettingsPackage:
	pathRepository: Path = attrs.field(default=Path.cwd(), converter=Path)
	filename_pyprojectDOTtoml: str = filename_pyprojectDOTtomlDEFAULT

	def _makePathFilenamePackageSSOT(self) -> Path:
		return Path(self.pathRepository, self.filename_pyprojectDOTtoml)

	pathFilenamePackageSSOT: Path = attrs.field(
		default=attrs.Factory(_makePathFilenamePackageSSOT, takes_self=True), converter=Path)

	filenameCitationDOTcff: str = 'CITATION.cff'

	def _makePathFilenameCitationDOTcffRepository(self) -> Path:
		return Path(self.filenameCitationDOTcff)

	pathFilenameCitationDOTcffRepository: Path = attrs.field(
		default=attrs.Factory(_makePathFilenameCitationDOTcffRepository, takes_self=True), converter=Path)

	pathFilenameCitationSSOT: Path = attrs.field(
		default=attrs.Factory(operator.attrgetter('pathFilenameCitationDOTcffRepository'), takes_self=True), converter=Path)

	addGitHubRelease: bool = True
	addPyPIrelease: bool = True

	def _makePathReferences(self) -> Path:
		return Path(self.pathRepository, 'citations')

	pathReferences: Path = attrs.field(default=attrs.Factory(_makePathReferences, takes_self=True), converter=Path)

	projectURLTargets: set[str] = {"homepage", "license", "repository"}  # ruff: ignore[mutable-dataclass-field-default]

	gitCommitMessage: str = "Update citations [skip ci]"
	gitUserName: str = "updateCitation"
	gitUserEmail: str = ""
	gitAmendFromGitHubAction: bool = True
	tomlPackageData: dict[str, Any] = attrs.field(factory=dict[str, Any])

	GITHUB_TOKEN: str | None = None
