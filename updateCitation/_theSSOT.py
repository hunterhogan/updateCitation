from __future__ import annotations

from functools import partial
from pathlib import Path
from typing import Any
from updateCitation._semiotics import Z0Z_mappingFieldsURLFromPyPAMetadataToCFF
import attrs
import operator

cffDASHversionDefaultHARDCODED: str = '1.2.0'
messageDefaultHARDCODED: str = "Cite this software with the metadata in this file."

filename_pyprojectDOTtomlDEFAULT: str = 'pyproject.toml'  # used by other processes before `SettingsPackage` is instantiated to help instantiate `SettingsPackage`
formatDateCFF: str = "%Y-%m-%d"
gitUserEmailFALLBACK: str = 'action@github.com'
indentHARDCODED: int = 2
indent: int = indentHARDCODED
lineWidthHARDCODED: int = 80
lineWidth: int = lineWidthHARDCODED
metadataVersionPyPAHARDCODED: str = "2.4"
metadataVersionPyPA: str = metadataVersionPyPAHARDCODED

@attrs.define(slots=False)
class SettingsPackage:
	pathRepository: Path = attrs.field(factory=Path, converter=Path)

	def _makePathFilenamePackageSSOT(self) -> Path:
		return Path(self.pathRepository, filename_pyprojectDOTtomlDEFAULT)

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
	addPyPIrelease: bool | None = None

	def _makePathReferences(self) -> Path:
		return Path(self.pathRepository, 'citations')

	pathReferences: Path = attrs.field(default=attrs.Factory(_makePathReferences, takes_self=True), converter=Path)

	projectURLTargets: set[str] = attrs.field(factory=partial(set, Z0Z_mappingFieldsURLFromPyPAMetadataToCFF), converter=set)

	gitCommitMessage: str = "Update citations [skip ci]"
	gitUserName: str = "updateCitation"
	gitUserEmail: str = ""
	gitAmendFromGitHubAction: bool = True
	tomlPackageData: dict[str, Any] = attrs.field(factory=dict[str, Any])

	GITHUB_TOKEN: str | None = None

	def __attrs_post_init__(self) -> None:
		self.pathFilenameCitationDOTcffRepository = self.pathRepository / self.pathFilenameCitationDOTcffRepository
		self.pathFilenameCitationSSOT = self.pathRepository / self.pathFilenameCitationSSOT

settingsInternal: set[str] = {"pathFilenamePackageSSOT", "tomlPackageData"}
