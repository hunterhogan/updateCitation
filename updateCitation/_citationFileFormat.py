from __future__ import annotations

from cffconvert.behavior_1_2_x.citation import Citation_1_2_x
from io import StringIO
from pathlib import Path
from ruamel.yaml.error import YAMLError
from typing import TYPE_CHECKING
from updateCitation._theSSOT import cffDASHversionDefaultHARDCODED, indent, lineWidth
import attrs
import datetime
import ruamel.yaml
import warnings

if TYPE_CHECKING:
	from ruamel.yaml.nodes import ScalarNode
	from ruamel.yaml.representer import RoundTripRepresenter
	from typing import Any
	from updateCitation._dataBaskets import CitationNexus

def getCitation(pathFilenameCitationSSOT: Path) -> dict[str, Any]:
	# NOTE `cffconvert.Citation` rejects each `cff-version` that it doesn't know. `Citation_1_2_x` parses the file without that check.
	return Citation_1_2_x(Path(pathFilenameCitationSSOT).read_text(encoding="utf-8"), cffDASHversionDefaultHARDCODED).cffobj

def addCitation(nexusCitation: CitationNexus, pathFilenameCitationSSOT: Path) -> CitationNexus | None:
	#=SIN= `try`: a missing or malformed file can be created, an unreadable file must be left untouched.
	try:
		cffobj: dict[str, Any] = getCitation(pathFilenameCitationSSOT)
	except FileNotFoundError:
		return nexusCitation
	except (OSError, UnicodeError) as ERRORmessage:
		message: str = f"I could not read `{pathFilenameCitationSSOT = }` and will leave it unchanged. {ERRORmessage}"
		warnings.warn(message, UserWarning, stacklevel=2)
		return None
	except (YAMLError, ValueError, TypeError) as ERRORmessage:
		message = f"I could not parse `{pathFilenameCitationSSOT = }` as a citation and will replace it. {ERRORmessage}"
		warnings.warn(message, UserWarning, stacklevel=2)
		return nexusCitation

	nexusCitation.cffobj.update(cffobj)
	for nexusCitationField in iter(attrs.fields(type(nexusCitation))):
		cffobjKeyName: str = nexusCitationField.name.replace("DASH", "-")
		if cffobjKeyName in cffobj:
			setattr(nexusCitation, nexusCitationField.name, cffobj[cffobjKeyName])
	return nexusCitation

def writeCitation(nexusCitation: CitationNexus, *paths: Path) -> dict[Path, str]:
	yamlWorkhorse: ruamel.yaml.YAML = ruamel.yaml.YAML()
	yamlWorkhorse.indent(mapping=indent, sequence=indent * 2, offset=indent)
	yamlWorkhorse.width = lineWidth

	def representTime(representer: RoundTripRepresenter, timeTOML: datetime.time) -> ScalarNode:
		return representer.represent_str(str(timeTOML))

	yamlWorkhorse.representer.add_representer(datetime.time, representTime)

	dictionaryCitation: dict[str, Any] = nexusCitation.cffobj.copy()
	for keyName, value in attrs.asdict(nexusCitation, recurse=False).items():
		key: str = keyName.replace("DASH", "-")
		if value is None and dictionaryCitation.get(key) is not None:
			dictionaryCitation.pop(key)
		elif value or key in dictionaryCitation:
			dictionaryCitation[key] = value

	streamCitation: StringIO = StringIO()
	#=SIN= `try`: a serialization failure must leave both files intact.
	try:
		yamlWorkhorse.dump(dictionaryCitation, streamCitation)
	except (YAMLError, ValueError, TypeError, RecursionError) as ERRORmessage:
		message: str = f"I could not serialize the citation. I left the files unchanged. {ERRORmessage}"
		warnings.warn(message, UserWarning, stacklevel=2)
		return {}
	cffstr: str = streamCitation.getvalue()

	def writeStream(pathFilename: Path) -> bool:
		#=SIN= `try`: a path that I can't write must not stop the run or prevent writing the other file.
		try:
			pathFilename.parent.mkdir(parents=True, exist_ok=True)
			pathFilename.write_text(cffstr, encoding="utf-8")
		except (OSError, ValueError) as ERRORmessage:
			message: str = f"I could not write `{pathFilename = }`. {ERRORmessage!r}"
			warnings.warn(message, UserWarning, stacklevel=2)
			return False
		return True

	return dict.fromkeys(filter(writeStream, paths), cffstr)
