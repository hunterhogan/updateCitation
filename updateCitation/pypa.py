from __future__ import annotations

from packaging.metadata import Metadata as PyPAMetadata
from typing import Any, cast
from updateCitation import CitationNexus, Z0Z_mappingFieldsURLFromPyPAMetadataToCFF
import packaging
import packaging.metadata
import packaging.utils
import packaging.version

def compareVersions(comparand: str, comparator: str) -> int:
	versionComparand: packaging.version.Version = packaging.version.Version(comparand)
	versionComparator: packaging.version.Version = packaging.version.Version(comparator)
	if versionComparand < versionComparator:
		return -1
	elif versionComparator < versionComparand:
		return 1
	elif versionComparand == versionComparator:
		return 0
	else:
		return 3153

def getPyPAMetadata(packageData: dict[str, Any]) -> PyPAMetadata:
	dictionaryPackageDataURLs: dict[str, str] = packageData.get("urls", {})
	dictionaryProjectURLs: dict[str, str] = {}
	for urlName, url in dictionaryPackageDataURLs.items():
		urlName: str = urlName.lower()
		dictionaryProjectURLs[urlName] = url

# NOTE Handle polymorphic license field (str or dict) per PEP 621 / PEP 639
	packageDataLicense: str | dict[str, str] = packageData.get("license", {})
	licenseExpression: str = ""

	if isinstance(packageDataLicense, str):
		licenseExpression = packageDataLicense
	elif isinstance(packageDataLicense, dict):
		licenseExpression = packageDataLicense.get("text", "")

	metadataRaw = packaging.metadata.RawMetadata(
		keywords=packageData.get("keywords", []),
		license_expression=licenseExpression,
		# TODO This looks like a hardcoded value.
		metadata_version="2.4",
# NOTE packaging.metadata.InvalidMetadata: 'name' is a required field
		name=packaging.utils.canonicalize_name(packageData["name"], validate=True),
		project_urls=dictionaryProjectURLs,
		version=cast("str", packageData.get("version")),  # pyright: ignore[reportArgumentType]
	)
	if not licenseExpression:
		del metadataRaw["license_expression"]

	return PyPAMetadata().from_raw(metadataRaw)

def addPyPAMetadata(nexusCitation: CitationNexus, tomlPackageData: dict[str, Any], projectURLTargets: set[str]) -> CitationNexus:
	pypaMetadata: PyPAMetadata = getPyPAMetadata(tomlPackageData)

	if pypaMetadata.version:
		nexusCitation.version = str(pypaMetadata.version)
	if pypaMetadata.keywords:
		nexusCitation.keywords = pypaMetadata.keywords
	if pypaMetadata.license_expression:
		nexusCitation.license = pypaMetadata.license_expression

	if pypaMetadata.project_urls:
		for urlTarget in projectURLTargets:
			url: str | None = pypaMetadata.project_urls.get(urlTarget, None)
			if url:
				setattr(nexusCitation, Z0Z_mappingFieldsURLFromPyPAMetadataToCFF[urlTarget], url)

	nexusCitation.setInStone("PyPA")
	return nexusCitation
