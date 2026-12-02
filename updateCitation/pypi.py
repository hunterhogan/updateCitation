"""Construct the PyPI release URL for citation metadata.

(AI generated docstring)

You can use this module to populate the `repositoryDASHartifact` field of a `CitationNexus` [1] object with the URL of
a PyPI release that exists. The module uses `packaging.utils.canonicalize_name` [2] to normalize the package name and
the PyPI JSON API [3] to learn whether PyPI has the release.

Contents
--------
Functions
	addPyPIrelease
		Populate a `CitationNexus` with the URL of the package's PyPI release.
	getPyPIrelease
		Retrieve the metadata of one release from the PyPI JSON API.
	isSameProject吗
		Answer whether a PyPI release and `pyproject.toml` share an email address or a URL.

References
----------
[1] updateCitation.variables.CitationNexus
	Internal package reference
[2] packaging.utils.canonicalize_name - PyPA
	https://packaging.pypa.io/en/stable/utils.html#packaging.utils.canonicalize_name
[3] PyPI JSON API
	https://docs.pypi.org/api/json/

"""
from __future__ import annotations

from http import HTTPStatus
from typing import Any, TYPE_CHECKING
import email.utils
import json
import operator
import packaging.utils
import urllib.error
import urllib.request
import warnings

if TYPE_CHECKING:
	from updateCitation import CitationNexus, SettingsPackage

urlPyPIHARDCODED: str = 'https://pypi.org'
urlPyPI: str = urlPyPIHARDCODED

# A pre-commit hook must not wait indefinitely for PyPI.
timeoutPyPIHARDCODED: float = 10
timeoutPyPI: float = timeoutPyPIHARDCODED

def getPyPIrelease(packageName: str, version: str) -> dict[str, Any]:
	# ruff: ignore[suspicious-url-open-usage]
	with urllib.request.urlopen(f'{urlPyPI}/pypi/{packageName}/{version}/json', timeout=timeoutPyPI) as response:
		return json.load(response)['info']

def isSameProject吗(releasePyPI: dict[str, Any], tomlPackageData: dict[str, Any]) -> bool:
	return (not set(map(operator.methodcaller('get', 'email'), (*tomlPackageData.get('authors', []), *tomlPackageData.get('maintainers', []))))
			.isdisjoint(map(operator.itemgetter(1), email.utils.getaddresses(filter(None, (releasePyPI['author_email'], releasePyPI['maintainer_email'])))))
		or not set(tomlPackageData.get('urls', {}).values())
			.isdisjoint((*(releasePyPI['project_urls'] or {}).values(), releasePyPI['home_page'])))

def addPyPIrelease(nexusCitation: CitationNexus, truth: SettingsPackage) -> CitationNexus:
	"""Populate a `CitationNexus` with the URL of the package's PyPI release.

	(AI generated docstring)

	You can use `addPyPIrelease` to set the `repositoryDASHartifact` field on `nexusCitation` to the URL of the PyPI
	release of `nexusCitation.version`. If `truth.addPyPIrelease` is `True`, the function writes the URL without asking
	PyPI. If `truth.addPyPIrelease` is `None`, the function writes the URL only if PyPI has the release and the release
	shares an email address or a URL with `pyproject.toml`; otherwise, the function removes a PyPI URL and keeps any
	other URL. The classifier `Private :: Do Not Upload` means that PyPI does not have the release. If PyPI does not
	answer, the function emits a `UserWarning` and does not change the field. After populating, the function calls
	`nexusCitation.setInStone("PyPI")` [1] to freeze the PyPI-owned field.

	Parameters
	----------
	nexusCitation : CitationNexus
		The citation object to populate.
	truth : SettingsPackage
		The settings object containing `addPyPIrelease` and `tomlPackageData`.

	Returns
	-------
	nexusCitationPopulated : CitationNexus
		The `nexusCitation` object with `repositoryDASHartifact` populated.

	Examples
	--------
	Real usage from updateCitation.flowControl module:

		nexusCitation = addPyPIrelease(nexusCitation, truth)

	References
	----------
	[1] updateCitation.variables.CitationNexus.setInStone
		Internal package reference

	"""
	if nexusCitation.title and nexusCitation.version:
		packageName: str = packaging.utils.canonicalize_name(nexusCitation.title)
		releasedOnPyPI吗: bool | None = truth.addPyPIrelease

		if releasedOnPyPI吗 is None and 'Private :: Do Not Upload' in truth.tomlPackageData.get('classifiers', []):
			releasedOnPyPI吗 = False

		if releasedOnPyPI吗 is None:
			#=SIN= `try`: only a missing `title` may stop updateCitation, and `urlopen` reports a missing release with `HTTPError`.
			try:
				releasePyPI: dict[str, Any] = getPyPIrelease(packageName, nexusCitation.version)
			except urllib.error.HTTPError as ERRORmessage:
				ERRORmessage.close()
				if ERRORmessage.code == HTTPStatus.NOT_FOUND:
					releasedOnPyPI吗 = False
				else:
					message: str = (
						f"I could not get the release from PyPI, so I did not change `repositoryDASHartifact`. "
						f"{packageName = }, {nexusCitation.version = }, {ERRORmessage = }"
					)
					warnings.warn(message, UserWarning, stacklevel=2)
			except OSError as ERRORmessage:
				message = (
					f"I could not get the release from PyPI, so I did not change `repositoryDASHartifact`. "
					f"{packageName = }, {nexusCitation.version = }, {ERRORmessage = }"
				)
				warnings.warn(message, UserWarning, stacklevel=2)
			else:
				releasedOnPyPI吗 = isSameProject吗(releasePyPI, truth.tomlPackageData)

		if releasedOnPyPI吗:
			nexusCitation.repositoryDASHartifact = f'{urlPyPI}/project/{packageName}/{nexusCitation.version}/'
		elif releasedOnPyPI吗 is False and (nexusCitation.repositoryDASHartifact or '').startswith(urlPyPI):
			nexusCitation.repositoryDASHartifact = None

	nexusCitation.setInStone('PyPI')
	return nexusCitation
