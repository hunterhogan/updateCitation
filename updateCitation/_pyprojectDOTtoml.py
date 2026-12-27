from __future__ import annotations

from functools import partial
from itertools import compress, filterfalse
from pathlib import Path
from typing import get_origin, get_type_hints, TYPE_CHECKING
from updateCitation._semiotics import mapNexusCitation2pyprojectDOTtoml, Z0Z_mappingFieldsURLFromPyPAMetadataToCFF
from updateCitation._theSSOT import settingsInternal, SettingsPackage
import tomllib
import warnings

if TYPE_CHECKING:
	from typing import Any
	from updateCitation._dataBaskets import CitationNexus

def filterSettings(table: dict[str, Any]) -> dict[str, Any]:
	lookupSettingsTypes = get_type_hints(SettingsPackage)

	def useSetting吗(name: str) -> bool:
		if name in settingsInternal or name not in lookupSettingsTypes:
			message: str = f"I ignored `{name}` in `[tool.updateCitation]` because it is not a setting."
		else:
			annotation = lookupSettingsTypes[name]
			if annotation is Path:
				annotation = str
			elif get_origin(annotation) is set:
				annotation = list
			if isinstance(table[name], annotation):
				return True
			message = f"I ignored `{name}` in `[tool.updateCitation]` because I received {type(table[name]).__name__} instead of {annotation}."
		warnings.warn(message, UserWarning, stacklevel=2)
		return False

	settings: dict[str, Any] = dict(compress(table.items(), map(useSetting吗, table)))
	boxOfURLTargets: list[str] = list(Z0Z_mappingFieldsURLFromPyPAMetadataToCFF)
	urlTargetsIgnored = list(filterfalse(boxOfURLTargets.__contains__, settings.get("projectURLTargets", [])))
	if urlTargetsIgnored:
		message: str = f"I ignored {urlTargetsIgnored} in `projectURLTargets` in `[tool.updateCitation]`. I support only {boxOfURLTargets}."
		warnings.warn(message, UserWarning, stacklevel=2)
		settings["projectURLTargets"] = list(filter(boxOfURLTargets.__contains__, settings["projectURLTargets"]))
	return settings

def getSettingsPackage(pathFilename: Path) -> SettingsPackage:
	Z0Z_tomlSherpa = tomllib.loads(pathFilename.read_text(encoding="utf-8-sig"))

	def getTable(table: dict[str, Any], name: str) -> dict[str, Any]:
		value = table.get(name, {})
		if isinstance(value, dict):
			return value
		message: str = f"I ignored `{name}` in `{pathFilename}` because I received {type(value).__name__} instead of a table."
		warnings.warn(message, UserWarning, stacklevel=2)
		return {}

	Z0Z_SettingsPackage = getTable(getTable(Z0Z_tomlSherpa, 'tool'), 'updateCitation')
	return SettingsPackage(**filterSettings(Z0Z_SettingsPackage), pathFilenamePackageSSOT=pathFilename
		, tomlPackageData=getTable(Z0Z_tomlSherpa, 'project'))

def isPersonTable吗(person: object) -> bool:
	return isinstance(person, dict)

def mergePersonCFF(person: dict[str, str], boxOfPersonsCFF: list[dict[str, str]]) -> dict[str, str]:
	identity = person.copy()
	if 'given-names' in identity:
		identity.pop('email', None)

	def isPerson吗(record: dict[str, str]) -> bool:
		return identity.items() <= record.items()

	return next(filter(isPerson吗, boxOfPersonsCFF), {}) | person

def add_pyprojectDOTtoml(nexusCitation: CitationNexus, truth: SettingsPackage) -> CitationNexus:
	def Z0Z_ImaNotValidatingNoNames(person: object) -> dict[str, str]:
		cffPerson: dict[str, str] = {}
		if isinstance(person, dict):
			name = person.get('name')
			if isinstance(name, str) and name:
				cffPerson.update(zip(('given-names', 'family-names'), name.split(' ', 1), strict=False))
			email = person.get('email')
			if isinstance(email, str) and email:
				cffPerson['email'] = email
			if cffPerson and (name is None or isinstance(name, str)) and (email is None or isinstance(email, str)):
				return cffPerson
		message: str = f"I could not use all the details of `{person = }` in `[project]`."
		warnings.warn(message, UserWarning, stacklevel=2)
		return cffPerson

	nexusCitation.title = truth.tomlPackageData['name']

	for keyNexusCitation, key_pyprojectDOTtoml in mapNexusCitation2pyprojectDOTtoml:
		listPersonsTOML = truth.tomlPackageData.get(key_pyprojectDOTtoml, [])
		if not isinstance(listPersonsTOML, list):
			message: str = f"I ignored `{key_pyprojectDOTtoml} = {listPersonsTOML!r}` in `[project]` because I need an array."
			warnings.warn(message, UserWarning, stacklevel=2)
			continue
		listPersonsCFF = list(filter(None, map(Z0Z_ImaNotValidatingNoNames, listPersonsTOML)))
		if listPersonsCFF:
			persons = getattr(nexusCitation, keyNexusCitation)
			if not isinstance(persons, list):
				persons = [persons]
			boxOfPersonsCFF = list(filter(isPersonTable吗, persons))
			if len(boxOfPersonsCFF) != len(persons):
				message = f"I could not merge these entries in `{keyNexusCitation}` from the citation file. {persons!r}"
				warnings.warn(message, UserWarning, stacklevel=2)
			setattr(nexusCitation, keyNexusCitation, list(map(partial(mergePersonCFF, boxOfPersonsCFF=boxOfPersonsCFF), listPersonsCFF)))

	nexusCitation.setInStone("pyprojectDOTtoml")
	return nexusCitation
