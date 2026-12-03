from __future__ import annotations

from tomli import loads as tomli_loads
from typing import Any, TYPE_CHECKING
from updateCitation import CitationNexus, mapNexusCitation2pyprojectDOTtoml, SettingsPackage

if TYPE_CHECKING:
	from pathlib import Path

def getSettingsPackage(pathFilename: Path) -> SettingsPackage:
	Z0Z_tomlSherpa: dict[str, Any] = tomli_loads(pathFilename.read_text(encoding="utf-8"))
	Z0Z_SettingsPackage: dict[str, Any] = {}
	if Z0Z_tomlSherpa.get("tool"):
		Z0Z_SettingsPackage = Z0Z_tomlSherpa["tool"].get("updateCitation", {})
	truth = SettingsPackage(**Z0Z_SettingsPackage, pathFilenamePackageSSOT=pathFilename)
	return get_pyprojectDOTtoml(truth)

def get_pyprojectDOTtoml(truth: SettingsPackage) -> SettingsPackage:
	truth.tomlPackageData = tomli_loads(truth.pathFilenamePackageSSOT.read_text(encoding="utf-8"))['project']
	return truth

def add_pyprojectDOTtoml(nexusCitation: CitationNexus, truth: SettingsPackage) -> CitationNexus:
	def Z0Z_ImaNotValidatingNoNames(person: dict[str, str]) -> dict[str, str]:
		cffPerson: dict[str, str] = {}
		if person.get('name'):
			cffPerson['given-names'], cffPerson['family-names'] = person['name'].split(' ', 1)
		if person.get('email'):
			cffPerson['email'] = person['email']
		return cffPerson

	packageName: str | None = truth.tomlPackageData.get("name", None)
	nexusCitation.title = packageName

	for keyNexusCitation, key_pyprojectDOTtoml in mapNexusCitation2pyprojectDOTtoml:
		listPersonsTOML = truth.tomlPackageData.get(key_pyprojectDOTtoml, None)
		if listPersonsTOML:
			listPersonsCFF: list[dict[str, str]] = [
				Z0Z_ImaNotValidatingNoNames(person) for person in listPersonsTOML
			]
			setattr(nexusCitation, keyNexusCitation, listPersonsCFF)

	nexusCitation.setInStone("pyprojectDOTtoml")
	return nexusCitation
