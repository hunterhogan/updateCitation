from __future__ import annotations

from typing import Any, TYPE_CHECKING
import packaging.utils

if TYPE_CHECKING:
	from updateCitation import CitationNexus

def getPyPIrelease(nexusCitation: CitationNexus) -> dict[str, Any]:
	if not nexusCitation.title:
		message = "Package name (title) is required to get PyPI release info."
		raise ValueError(message)
	if not nexusCitation.version:
		message = "Package version is required to get PyPI release info."
		raise ValueError(message)

	packageName: str = packaging.utils.canonicalize_name(nexusCitation.title)
	version = str(nexusCitation.version)
	return {"repositoryDASHartifact": f"https://pypi.org/project/{packageName}/{version}/"}

def addPyPIrelease(nexusCitation: CitationNexus) -> CitationNexus:
	pypiReleaseData: dict[str, Any] = getPyPIrelease(nexusCitation)
	nexusCitation.repositoryDASHartifact = pypiReleaseData.get("repositoryDASHartifact")

	nexusCitation.setInStone("PyPI")
	return nexusCitation
