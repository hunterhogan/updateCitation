from __future__ import annotations

class FREAKOUT(Exception):
	pass

comparandPrecedesComparator: int = -1
"""Return value of `compareVersions` when `comparand` version is older than `comparator` version."""

mapNexusCitation2pyprojectDOTtoml: list[tuple[str, str]] = [("authors", "authors"), ("contact", "maintainers")]

Z0Z_mappingFieldsURLFromPyPAMetadataToCFF: dict[str, str] = {
	"homepage": "url",
	"license": "licenseDASHurl",
	"repository": "repository",
}
