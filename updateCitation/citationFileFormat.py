"""Read, write, and validate CITATION.cff file.

(AI generated docstring)

You can use this module to parse an existing CITATION.cff file into a
`CitationNexus` [1] object, and to serialize a `CitationNexus` back to a
validated CITATION.cff file. The module uses `cffconvert` [2] for parsing
and validation, and `ruamel.yaml` [3] for YAML serialization.

Contents
--------
Functions
	addCitation
		Populate a `CitationNexus` with field from an existing CITATION.cff file.
	getCitation
		Parse a CITATION.cff file and return the raw dictionary.
	writeCitation
		Serialize a `CitationNexus` to a validated CITATION.cff file.

References
----------
[1] updateCitation.variables.CitationNexus
	Internal package reference
[2] cffconvert - Citation File Format converter
	https://github.com/citation-file-format/cffconvert
[3] ruamel.yaml - YAML parser and emitter
	https://yaml.readthedocs.io/en/latest/

"""
from __future__ import annotations

from cffconvert import Citation as cffCitation
from operator import truth
from pathlib import Path
from typing import Any, TYPE_CHECKING
import attrs
import io
import jsonschema
import re as regex
import ruamel.yaml
import warnings

if TYPE_CHECKING:
	from updateCitation import CitationNexus

def getCitation(pathFilenameCitationSSOT: Path, cffDASHversion: str) -> dict[str, Any]:
	"""Parse a CITATION.cff file and return the raw dictionary.

	(AI generated docstring)

	You can use `getCitation` to read and parse a CITATION.cff file into a
	raw dictionary using the `cffconvert` [1] parser. The function delegates
	parsing to `cffconvert.Citation` [1] and `ruamel.yaml` [2] internally. If the
	file has no `cff-version`, the function adds `cff-version: {cffDASHversion}`
	before parsing, because `cffconvert` needs it to select a schema.

	Parameters
	----------
	pathFilenameCitationSSOT : Path
		The full path to the CITATION.cff file to parse.
	cffDASHversion : str
		The CFF version to assume if the file has no `cff-version`.

	Returns
	-------
	cffobj : dict[str, Any]
		The parsed citation data as a dictionary with CFF field name as key.

	References
	----------
	[1] cffconvert - Citation File Format converter
		https://github.com/citation-file-format/cffconvert
	[2] ruamel.yaml - YAML parser and emitter
		https://yaml.readthedocs.io/en/latest/

	"""
	# Try to converge with cffconvert when possible.
	cffstr: str = pathFilenameCitationSSOT.read_text(encoding="utf-8")
	if not regex.search(r'^cff-version:', cffstr, regex.MULTILINE):
		cffstr = f'cff-version: {cffDASHversion}\n{cffstr}'
	return cffCitation(cffstr, src=str(pathFilenameCitationSSOT)).cffobj

def addCitation(nexusCitation: CitationNexus, pathFilenameCitationSSOT: Path) -> CitationNexus:
	"""Populate a `CitationNexus` with field from an existing CITATION.cff file.

	(AI generated docstring)

	You can use `addCitation` to read an existing CITATION.cff file and
	merge the field value into `nexusCitation`. The function iterates over
	all `attrs` [1] field of `CitationNexus` [2], looks up the corresponding
	CFF key, and sets the value if the CFF file contains a truthy value for
	that key. After populating, the function calls
	`nexusCitation.setInStone("Citation")` [3] to freeze the Citation-owned field.

	Parameters
	----------
	nexusCitation : CitationNexus
		The citation object to populate.
	pathFilenameCitationSSOT : Path
		The full path to the CITATION.cff file to read.

	Returns
	-------
	nexusCitationPopulated : CitationNexus
		The `nexusCitation` object with CITATION.cff field value merged in.

	Examples
	--------
	Real usage from updateCitation.flowControl module:

		nexusCitation = addCitation(nexusCitation, pathFilenameCitationSSOT)

	Real usage from test suite:

		nexusCitation = addCitation(nexusCitationTesting, citationAlphaDOTcff)
		assert isinstance(nexusCitation, CitationNexus)

	References
	----------
	[1] attrs - Classes Without Boilerplate
		https://www.attrs.org/en/stable/
	[2] updateCitation.variables.CitationNexus
		Internal package reference
	[3] updateCitation.variables.CitationNexus.setInStone
		Internal package reference

	"""
	cffobj: dict[str, Any] = getCitation(pathFilenameCitationSSOT, nexusCitation.cffDASHversion)

	# This step is designed to prevent deleting fields that are populated in the current CFF file,
	# but for whatever reason do not get added to the CitationNexus object.

	for nexusCitationField in iter(attrs.fields(type(nexusCitation))):
		cffobjKeyName: str = nexusCitationField.name.replace("DASH", "-")
		cffobjValue = cffobj.get(cffobjKeyName)
		if cffobjValue:  # An empty list will be False
			nexusCitation.__setattr__(nexusCitationField.name, cffobjValue, warn=False)

	nexusCitation.setInStone("Citation")
	return nexusCitation

def writeCitation(nexusCitation: CitationNexus, pathFilenameCitationSSOT: Path, pathFilenameCitationDOTcffRepo: Path | None = None, *, writeCitationInvalid: bool = True) -> bool:
	"""Serialize a `CitationNexus` to a validated CITATION.cff file.

	(AI generated docstring)

	You can use `writeCitation` to convert a `CitationNexus` [1] object into
	a YAML file conforming to the Citation File Format specification [2].
	The function validates the citation using `cffconvert` [3] and writes the
	CITATION.cff file. If validation fails, the function emits a `UserWarning`,
	and it writes the file only if `writeCitationInvalid` is `True`. The function
	optionally writes a second copy to a different path.

	Parameters
	----------
	nexusCitation : CitationNexus
		The citation object to serialize.
	pathFilenameCitationSSOT : Path
		The full path for the primary CITATION.cff output file.
	pathFilenameCitationDOTcffRepo : Path | None = None
		The full path for an optional second copy of the CITATION.cff file.
	writeCitationInvalid : bool = True
		Whether to write the file when `cffconvert` validation fails.

	Returns
	-------
	citationWritten吗 : bool
		`True` if the function wrote the file.

	Examples
	--------
	Real usage from updateCitation.flowControl module:

		validationStatus: bool = writeCitation(
			nexusCitation, truth.pathFilenameCitationSSOT,
			truth.pathFilenameCitationDOTcffRepository)

	References
	----------
	[1] updateCitation.variables.CitationNexus
		Internal package reference
	[2] Citation File Format (CFF) specification
		https://citation-file-format.github.io/
	[3] cffconvert - Citation File Format converter
		https://github.com/citation-file-format/cffconvert

	"""
	# TODO format the output
	# parameterIndent: int = 2  # ruff: ignore[commented-out-code]
	# parameterLineWidth: int = 60  # ruff: ignore[commented-out-code]

	# use `ruamel.yaml` because using the same packages and identifiers as `cffconvert` and other CFF ecosystem tools has benefits
	yamlWorkhorse: ruamel.yaml.YAML = ruamel.yaml.YAML()

	def fieldValueIsTruthy(_Z0Z_field: Any, Z0Z_value: Any) -> bool:
		return truth(Z0Z_value)  # empty lists and empty strings will be False

	def fieldIsCitation吗(field: attrs.Attribute[Any], value: Any) -> bool:
		return field is not attrs.fields(type(nexusCitation)).fieldsProtected and fieldValueIsTruthy(field, value)

	# Convert the attrs object to a dictionary.
	dictionaryCitation: dict[str, Any] = attrs.asdict(nexusCitation, filter=fieldIsCitation吗)

	# Rename the keys to match the CFF format.
	for keyName in list(dictionaryCitation.keys()):
		dictionaryCitation[keyName.replace("DASH", "-")] = dictionaryCitation.pop(keyName)

	streamCitation: io.StringIO = io.StringIO()
	yamlWorkhorse.dump(dictionaryCitation, streamCitation)  # pyright: ignore[reportUnknownMemberType]
	cffstr: str = streamCitation.getvalue()

	citationValid吗: bool = True
	#=SIN= `try`: only a missing `title` may stop updateCitation, and `cffconvert` reports an invalid citation with `ValidationError`.
	try:
		cffCitation(cffstr).validate()
	except jsonschema.ValidationError as ERRORmessage:
		citationValid吗 = False
		message: str = (
			"I found that the citation does not follow the Citation File Format schema. "
			"If `writeCitationInvalid` is `True`, I write it anyway. "
			f"To see every problem in the written file, run `cffconvert --validate --infile {pathFilenameCitationSSOT}`. "
			f"{writeCitationInvalid = }, {ERRORmessage.message = }"
		)
		warnings.warn(message, UserWarning, stacklevel=2)

	def writeText(pathFilename: Path) -> None:
		pathFilename = Path(pathFilename)
		pathFilename.parent.mkdir(parents=True, exist_ok=True)
		pathFilename.write_text(cffstr, encoding="utf-8")

	if citationValid吗 or writeCitationInvalid:
		writeText(pathFilenameCitationSSOT)
		if pathFilenameCitationDOTcffRepo is not None and pathFilenameCitationDOTcffRepo != pathFilenameCitationSSOT:
			writeText(pathFilenameCitationDOTcffRepo)
		return True

	return False
