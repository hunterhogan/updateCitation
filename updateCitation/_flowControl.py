from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING
from updateCitation._citationFileFormat import addCitation, writeCitation
from updateCitation._dataBaskets import CitationNexus
from updateCitation._github import addGitHubRelease, addGitHubSettings, gittyUpGitAmendGitHub
from updateCitation._pypa import addPyPAMetadata
from updateCitation._pypi import addPyPIrelease
from updateCitation._pyprojectDOTtoml import add_pyprojectDOTtoml, getSettingsPackage
from updateCitation._theSSOT import filename_pyprojectDOTtomlDEFAULT, SettingsPackage

if TYPE_CHECKING:
	from os import PathLike
	from typing import Any

def here(pathFilename_pyprojectDOTtoml: str | PathLike[Any] | None = None) -> None:
	"""Update the citation files of a Python project from the metadata that the project publishes.

	(AI generated docstring)

	You can call `here` without arguments from the top directory of a repository. `here` collects
	values from `pyproject.toml` and the latest GitHub release, makes a link to the project on PyPI,
	and writes the values in the citation file. When a source has no value for a field, the field
	keeps the value from the existing citation file. When there is no citation file, `here` creates
	one.

	The `[tool.updateCitation]` table in `pyproject.toml` can change which sources `here` uses and
	where the citation files are. If `pathFilenameCitationSSOT` in the table is not the citation file
	in the top directory of the repository, `here` reads `pathFilenameCitationSSOT` and writes the
	same content to both files.

	In GitHub Actions, `here` also commits the changed citation files to the GitHub repository, unless
	`gitAmendFromGitHubAction` is `false` in the table. Everywhere else, `here` changes only the local
	files, and you make the commit.

	Parameters
	----------
	pathFilename_pyprojectDOTtoml : str | PathLike[Any] = Path.cwd() / 'pyproject.toml'
		The `pyproject.toml` file that has the project metadata and the settings. The location of this
		file does not change the location of the citation files: a relative path to a citation file
		starts at the current working directory.

	Raises
	------
	ValueError
		The `[project]` table does not have a `name`, which is the title of the citation.

	Warns
	-----
	UserWarning
		The existing citation file is not valid YAML, so `here` replaces the whole file. `here` also
		warns when it cannot get the GitHub release, and then the fields that describe the release
		keep their values.

	Examples
	--------
	Update the citation files of the project in the current working directory.

		```python
		import updateCitation

		updateCitation.here()
		```
	"""
	pathFilenameSettingsSSOT: Path = Path(pathFilename_pyprojectDOTtoml or Path.cwd() / filename_pyprojectDOTtomlDEFAULT)
	truth: SettingsPackage = getSettingsPackage(pathFilenameSettingsSSOT)

	nexusCitation: CitationNexus = CitationNexus()

	nexusCitation = add_pyprojectDOTtoml(nexusCitation, truth)

	if not nexusCitation.title:  # ty: ignore[truthiness-test-of-none-union]
		message = "Package name is required."
		raise ValueError(message)

	if Path(truth.pathFilenameCitationSSOT).exists():
		pathFilenameCitationSSOT: Path = truth.pathFilenameCitationSSOT
	elif Path(truth.pathFilenameCitationDOTcffRepository).exists():
		pathFilenameCitationSSOT = truth.pathFilenameCitationDOTcffRepository
	else:
		truth.pathFilenameCitationSSOT.parent.mkdir(parents=True, exist_ok=True)
		truth.pathFilenameCitationSSOT.write_text(f"cff-version: {nexusCitation.cffDASHversion}\n")
		pathFilenameCitationSSOT = truth.pathFilenameCitationSSOT

	nexusCitation = addCitation(nexusCitation, pathFilenameCitationSSOT)
	nexusCitation = addPyPAMetadata(nexusCitation, truth.tomlPackageData, truth.projectURLTargets)
	truth = addGitHubSettings(truth)
	if truth.addGitHubRelease:
		nexusCitation = addGitHubRelease(nexusCitation, truth)
	if truth.addPyPIrelease:
		nexusCitation = addPyPIrelease(nexusCitation)

	writeCitation(nexusCitation, truth.pathFilenameCitationSSOT, truth.pathFilenameCitationDOTcffRepository)

	"""# TODO remove the second push
	TODO figure out the sha paradox
	TODO possibly related: fix the `commitLatestRelease` value in `getGitHubRelease`
	- allegedly, `commitInProgress = os.environ.get("GITHUB_SHA")`
	- so the citation could 1) have the correct commit hash in the same file as the release,
	and 2) the up-to-date citation file could be in the release it references.

	During some commits, I intentionally make both `dictionaryRelease` and `dictionaryReleaseHypothetical`.
	But I don't know how to conditionally use `dictionaryReleaseHypothetical` only if the Python Tests pass
	(and the release actions are successful).

	I guess I could wait to see the outcome of the tests,
	then choose the correct dictionary. I don't want to prevent the commit: I just want to put accurate information
	in the citation file.

	"""

	if truth.gitAmendFromGitHubAction:
		gittyUpGitAmendGitHub(truth, nexusCitation, truth.pathFilenameCitationSSOT, truth.pathFilenameCitationDOTcffRepository)
