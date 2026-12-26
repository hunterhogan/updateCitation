from __future__ import annotations

from cffconvert.behavior_1_2_x.citation import Citation_1_2_x
from contextlib import suppress
from io import StringIO
from itertools import repeat
from operator import truth
from pathlib import Path
from ruamel.yaml.error import YAMLError
from typing import TYPE_CHECKING
from updateCitation._semiotics import mapNexusCitation2pyprojectDOTtoml
from updateCitation._theSSOT import cffDASHversionDefaultHARDCODED, indent, lineWidth
import attrs
import ruamel.yaml
import warnings

if TYPE_CHECKING:
	from typing import Any
	from updateCitation._dataBaskets import CitationNexus

def getCitation(pathFilenameCitationSSOT: Path) -> dict[str, Any]:
	# NOTE `cffconvert.Citation` rejects each `cff-version` that it doesn't know. `Citation_1_2_x` parses the file without that check.
	return Citation_1_2_x(Path(pathFilenameCitationSSOT).read_text(encoding="utf-8"), cffDASHversionDefaultHARDCODED).cffobj

def mergePersonCFF(person: dict[str, str], boxOfPersonsCFF: list[dict[str, str]]) -> dict[str, str]:
	identity: set[tuple[str, str]] = person.items() - {("email", person.get("email"))} or set(person.items())
	return dict(next(filter(identity.issubset, map(dict.items, boxOfPersonsCFF)), ())) | person

def addCitation(nexusCitation: CitationNexus, pathFilenameCitationSSOT: Path) -> CitationNexus:
	cffobj: dict[str, Any] = {}
	#=SIN= `try`: a citation file that isn't valid YAML must not stop the run.
	try:
		cffobj = getCitation(pathFilenameCitationSSOT)
	except (YAMLError, ValueError) as ERRORmessage:
		message: str = f"I could not read `{pathFilenameCitationSSOT = }` as YAML, so I will replace the file without keeping its fields. {ERRORmessage}"
		warnings.warn(message, UserWarning, stacklevel=2)

	for nexusCitationField in iter(attrs.fields(type(nexusCitation))):
		cffobjKeyName: str = nexusCitationField.name.replace("DASH", "-")
		cffobjValue = cffobj.get(cffobjKeyName)
		if cffobjValue:  # An empty list will be False
			if cffobjKeyName in dict(mapNexusCitation2pyprojectDOTtoml):
				boxOfPersons: list[dict[str, str]] = getattr(nexusCitation, cffobjKeyName)
				#=SIN= `suppress`: a malformed person in the citation file must not stop the run.
				with suppress(TypeError):
					boxOfPersons[:] = map(mergePersonCFF, boxOfPersons, repeat(cffobjValue))
				if not boxOfPersons:
					nexusCitation.fieldsProtected.discard(nexusCitationField.name)
			nexusCitation.__setattr__(nexusCitationField.name, cffobjValue, warn=False)

	nexusCitation.setInStone("Citation")
	return nexusCitation

def writeCitation(nexusCitation: CitationNexus, pathFilenameCitationSSOT: Path, pathFilenameCitationDOTcffRepo: Path | None = None) -> None:
	yamlWorkhorse: ruamel.yaml.YAML = ruamel.yaml.YAML()
	yamlWorkhorse.indent(mapping=indent, sequence=indent * 2, offset=indent)
	yamlWorkhorse.width = lineWidth

	def fieldValueIsTruthy(_Z0Z_field: Any, Z0Z_value: Any) -> bool:
		return truth(Z0Z_value)

	dictionaryCitation: dict[str, Any] = attrs.asdict(nexusCitation, filter=fieldValueIsTruthy)

	for keyName in list(dictionaryCitation.keys()):
		dictionaryCitation[keyName.replace("DASH", "-")] = dictionaryCitation.pop(keyName)

	streamCitation: StringIO = StringIO()
	yamlWorkhorse.dump(dictionaryCitation, streamCitation)
	cffstr: str = streamCitation.getvalue()

	def writeStream(pathFilename: Path) -> None:
		pathFilename = Path(pathFilename)
		pathFilename.parent.mkdir(parents=True, exist_ok=True)
		pathFilename.write_text(cffstr, encoding="utf-8")

	writeStream(pathFilenameCitationSSOT)
	if pathFilenameCitationDOTcffRepo is not None and pathFilenameCitationDOTcffRepo != pathFilenameCitationSSOT:
		writeStream(pathFilenameCitationDOTcffRepo)
