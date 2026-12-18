from __future__ import annotations

from cffconvert.cli.create_citation import create_citation
from operator import truth
from pathlib import Path
from typing import Any, TYPE_CHECKING
import attrs
import ruamel.yaml

if TYPE_CHECKING:
	from cffconvert import Citation as cffCitation
	from updateCitation import CitationNexus

def getCitation(pathFilenameCitationSSOT: Path) -> dict[str, Any]:
	# Try to converge with cffconvert when possible.
	citationObject: cffCitation = create_citation(infile=str(pathFilenameCitationSSOT), url=None)
# NOTE `._parse()` is `ruamel.yaml.YAML` loader
	return citationObject._parse()  # ruff: ignore[private-member-access]

def _getPersonName(person: dict[str, str]) -> str:
	return person.get('name') or ' '.join(filter(None, (person.get('given-names'), person.get('family-names'))))

def _makePeopleMerged(boxOfPeopleTOML: list[dict[str, str]], boxOfPeopleCFF: list[dict[str, str]]) -> list[dict[str, str]]:
	def makePersonMerged(personTOML: dict[str, str]) -> dict[str, str]:
		email: str = personTOML.get('email', '')
		name: str = _getPersonName(personTOML)

		def emailMatches吗(personCFF: dict[str, str]) -> bool:
			return personCFF.get('email') == email

		def nameMatches吗(personCFF: dict[str, str]) -> bool:
			return _getPersonName(personCFF) == name

		boxOfMatches: list[dict[str, str]] = []
		if email:
			boxOfMatches = list(filter(emailMatches吗, boxOfPeopleCFF))
		if not boxOfMatches and name:
			boxOfMatches = list(filter(nameMatches吗, boxOfPeopleCFF))
		if len(boxOfMatches) != 1:
			return personTOML

		personCFF, = boxOfMatches
		if 'name' in personCFF:
			personMerged: dict[str, str] = personCFF.copy()
			if name:
				personMerged['name'] = name
			if email:
				personMerged['email'] = email
			return personMerged
		return personCFF | personTOML

	return list(map(makePersonMerged, boxOfPeopleTOML))

def addCitation(nexusCitation: CitationNexus, pathFilenameCitationSSOT: Path) -> CitationNexus:
	cffobj: dict[str, Any] = getCitation(pathFilenameCitationSSOT)

	# This step is designed to prevent deleting fields that are populated in the current CFF file,
	# but for whatever reason do not get added to the CitationNexus object.

	for nexusCitationField in iter(attrs.fields(type(nexusCitation))):
		if nexusCitationField.name == 'fieldsProtected':
			continue
		cffobjKeyName: str = nexusCitationField.name.replace("DASH", "-")
		cffobjValue = cffobj.get(cffobjKeyName)
		if cffobjValue:  # An empty list will be False
			if cffobjKeyName in {'authors', 'contact'} and cffobjKeyName in nexusCitation.fieldsProtected:
				boxOfPeopleTOML: list[dict[str, str]] = getattr(nexusCitation, cffobjKeyName)
				if boxOfPeopleTOML:
					boxOfPeopleTOML[:] = _makePeopleMerged(boxOfPeopleTOML, cffobjValue)
				else:
					boxOfPeopleTOML.extend(cffobjValue)
			else:
				nexusCitation.__setattr__(nexusCitationField.name, cffobjValue, warn=False)

	nexusCitation.setInStone("Citation")
	return nexusCitation

def writeCitation(nexusCitation: CitationNexus, pathFilenameCitationSSOT: Path, pathFilenameCitationDOTcffRepo: Path | None = None) -> bool:
	# NOTE embarrassingly hacky process to follow

	# TODO format the output
	# parameterIndent: int = 2  # ruff: ignore[commented-out-code]
	# parameterLineWidth: int = 60  # ruff: ignore[commented-out-code]

	# use `ruamel.yaml` because using the same packages and identifiers as `cffconvert` and other CFF ecosystem tools has benefits
	yamlWorkhorse: ruamel.yaml.YAML = ruamel.yaml.YAML()

	def fieldValueIsTruthy(field: attrs.Attribute[Any], Z0Z_value: Any) -> bool:
		return field.name != 'fieldsProtected' and truth(Z0Z_value)  # empty lists and empty strings will be False

	# Convert the attrs object to a dictionary.
	dictionaryCitation: dict[str, Any] = attrs.asdict(nexusCitation, filter=fieldValueIsTruthy)

	# Rename the keys to match the CFF format.
	for keyName in list(dictionaryCitation.keys()):
		dictionaryCitation[keyName.replace("DASH", "-")] = dictionaryCitation.pop(keyName)

	# This function and this context manager only exist to work around the fact that `ruamel.yaml` does not support `Path` objects.
	def writeStream(pathFilename: Path) -> None:
		pathFilename = Path(pathFilename)
		pathFilename.parent.mkdir(parents=True, exist_ok=True)
		with open(pathFilename, 'w', encoding="utf-8") as pathlibIsAStealthContextManagerThatRuamelCannotDetectAndRefusesToWorkWith:  # ruff: ignore[builtin-open]
			yamlWorkhorse.dump(dictionaryCitation, pathlibIsAStealthContextManagerThatRuamelCannotDetectAndRefusesToWorkWith)  # pyright: ignore[reportUnknownMemberType]

	# Write the validation file because I haven't figured out how to validate it as a stream yet.
	pathFilenameForValidation: Path = Path(pathFilenameCitationSSOT).with_stem('validation')
	writeStream(pathFilenameForValidation)
	citationObject: cffCitation = create_citation(infile=str(pathFilenameForValidation), url=None)
	pathFilenameForValidation.unlink()

	# If the validation succeeds, write the CFF file and the CFF repo file.
	if citationObject.validate() is None:
		writeStream(pathFilenameCitationSSOT)
		if pathFilenameCitationDOTcffRepo is not None and pathFilenameCitationDOTcffRepo != pathFilenameCitationSSOT:
			writeStream(pathFilenameCitationDOTcffRepo)
		return True

	return False
