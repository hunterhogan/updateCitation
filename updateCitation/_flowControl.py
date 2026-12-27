from __future__ import annotations

from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING
from updateCitation._citationFileFormat import addCitation, writeCitation
from updateCitation._dataBaskets import CitationNexus
from updateCitation._github import addGitHubRelease, gittyUpGitAmendGitHub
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
	values from `pyproject.toml` and the latest GitHub release, makes a link to the release on PyPI,
	and writes the values in the citation file. When a source has no value for a field, the field
	keeps the value from the existing citation file, except that `here` can remove an old link to
	PyPI and the commit of an earlier release. When there is no citation file, `here` creates one.

	The `[tool.updateCitation]` table in `pyproject.toml` can change which sources `here` uses and
	where the citation files are. If `pathFilenameCitationSSOT` in the table is not the citation file
	in the top directory of the repository, `here` reads both files and writes the same content to
	both. When both files have a field, `here` uses the value in `pathFilenameCitationSSOT`.

	In GitHub Actions, `here` also commits new and changed citation files to the GitHub repository,
	unless `gitAmendFromGitHubAction` is `false` in the table or a tag started the workflow.
	Everywhere else, `here` changes only the local files, and you make the commit.

	Parameters
	----------
	pathFilename_pyprojectDOTtoml : str | PathLike[Any] = Path.cwd() / 'pyproject.toml'
		The `pyproject.toml` file that has the project metadata and the settings. The location of this
		file does not change the location of the citation files: a relative path to a citation file
		starts at `pathRepository` in the `[tool.updateCitation]` table, which is the current working
		directory by default.

	Raises
	------
	ValueError
		The `[project]` table does not have a `name`, which is the title of the citation.

	Warns
	-----
	UserWarning
		`here` found something that it cannot use, or could not finish a step. The warning says what
		happened, and `here` continues.

		In `pyproject.toml`, `here` ignores a value in `[project]` that it cannot use, such as
		`authors` that is not an array. In `[tool.updateCitation]`, it ignores a name that is not a
		setting, a setting with a value of the wrong type, and a URL target that it does not support.

		When an existing citation file is not valid YAML, `here` replaces the whole file. When `here`
		cannot read an existing citation file, it does not change the file. `here` also warns when it
		cannot keep a person from a citation file, and when it cannot write a citation file.

		When `here` cannot get the GitHub release or an answer from PyPI, the fields from that source
		keep their values. When `here` ignores a GitHub token because the token has a character that
		`here` cannot send, it continues without a token. When `here` makes a commit, it warns if it
		cannot reach GitHub to get the user who is the author, and if it cannot commit the citation
		files to GitHub.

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

	packageName = truth.tomlPackageData.get("name")
	if not isinstance(packageName, str) or not packageName:
		message: str = "pyprojectDOTtoml is the authoritative source for required Citation File Format field 'title', but it did not provide a value."
		raise ValueError(message)

	nexusCitation: CitationNexus = CitationNexus()

	paths = dict.fromkeys((truth.pathFilenameCitationDOTcffRepository, truth.pathFilenameCitationSSOT))
	destinations: tuple[Path, ...] = tuple(filter(partial(addCitation, nexusCitation), paths))
	nexusCitation.setInStone("Citation")

	add_pyprojectDOTtoml(nexusCitation, truth)
	addPyPAMetadata(nexusCitation, truth.tomlPackageData, truth.projectURLTargets)
	if truth.addGitHubRelease:
		addGitHubRelease(nexusCitation, truth)
	if truth.addPyPIrelease is not False:
		addPyPIrelease(nexusCitation, truth)

	written: dict[Path, str] = writeCitation(nexusCitation, *destinations)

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

	if written and truth.gitAmendFromGitHubAction:
		gittyUpGitAmendGitHub(truth, nexusCitation, written)
