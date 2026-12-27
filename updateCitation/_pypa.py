from __future__ import annotations

from contextlib import suppress
from packaging.metadata import InvalidMetadata, Metadata as PyPAMetadata
from typing import TYPE_CHECKING
from updateCitation._semiotics import comparandPrecedesComparator, Z0Z_mappingFieldsURLFromPyPAMetadataToCFF
from updateCitation._theSSOT import metadataVersionPyPA
import packaging
import packaging.metadata
import packaging.utils
import packaging.version
import warnings

if TYPE_CHECKING:
	from packaging.metadata import RawMetadata
	from typing import Any
	from updateCitation._dataBaskets import CitationNexus

def compareVersions(comparand: str, comparator: str) -> int:
	versionComparand: packaging.version.Version = packaging.version.Version(comparand)
	versionComparator: packaging.version.Version = packaging.version.Version(comparator)
	if versionComparand < versionComparator:
		return comparandPrecedesComparator
	elif versionComparator < versionComparand:
		return 1
	elif versionComparand == versionComparator:
		return 0
	else:
		return 3153

def getPyPAMetadata(packageData: dict[str, Any]) -> PyPAMetadata:
	dictionaryPackageDataURLs = packageData.get("urls", {})
	if not isinstance(dictionaryPackageDataURLs, dict):
		message: str = f"I ignored `[project].urls = {dictionaryPackageDataURLs!r}` because I need a table."
		warnings.warn(message, UserWarning, stacklevel=2)
		dictionaryPackageDataURLs = dict[str, str]()
	dictionaryProjectURLs: dict[str, str] = {}
	for urlName, url in dictionaryPackageDataURLs.items():
		#=SIN= `lower`: the project URL labels are case insensitive.
		urlName = urlName.lower()
		dictionaryProjectURLs[urlName] = url

# NOTE Handle polymorphic license field (str or dict) per PEP 621 / PEP 639
	packageDataLicense = packageData.get("license", "")
	match packageDataLicense:
		case str() as licenseExpression:
			pass
		case {"text": str() as licenseExpression}:
			pass
		case _:
			message = f"I ignored `[project].license = {packageDataLicense!r}` because I need a string or a table with `text`."
			warnings.warn(message, UserWarning, stacklevel=2)
			licenseExpression = ""

	metadataRaw: RawMetadata = packaging.metadata.RawMetadata(
		keywords=packageData.get("keywords", []),
		license=licenseExpression,
		license_expression=licenseExpression,
		metadata_version=metadataVersionPyPA,
# NOTE packaging.metadata.InvalidMetadata: 'name' is a required field
		name=packaging.utils.canonicalize_name(packageData["name"]),
		project_urls=dictionaryProjectURLs,
		version=packageData.get("version", ""),
	)
	if not licenseExpression:
		del metadataRaw["license_expression"]

	return PyPAMetadata().from_raw(metadataRaw, validate=False)

def addPyPAMetadata(nexusCitation: CitationNexus, tomlPackageData: dict[str, Any], projectURLTargets: set[str]) -> CitationNexus:
	pypaMetadata: PyPAMetadata = getPyPAMetadata(tomlPackageData)

	if tomlPackageData.get("version"):
		nexusCitation.version = packaging.utils.canonicalize_version(tomlPackageData["version"], strip_trailing_zero=False)
	if pypaMetadata.keywords:  # ty: ignore[truthiness-test-of-none-union]
		nexusCitation.keywords = pypaMetadata.keywords
	if pypaMetadata.license:  # ty: ignore[truthiness-test-of-none-union]
		nexusCitation.license = pypaMetadata.license
		#=SIN= `suppress`: `packaging` can only raise for a license expression that it rejects.
		with suppress(InvalidMetadata):
			nexusCitation.license = pypaMetadata.license_expression

	if pypaMetadata.project_urls:  # ty: ignore[truthiness-test-of-none-union]
		for urlTarget in projectURLTargets:
			url: str | None = pypaMetadata.project_urls.get(urlTarget, None)
			if url:  # ty: ignore[truthiness-test-of-none-union]
				setattr(nexusCitation, Z0Z_mappingFieldsURLFromPyPAMetadataToCFF[urlTarget], url)

	nexusCitation.setInStone("PyPA")
	return nexusCitation
