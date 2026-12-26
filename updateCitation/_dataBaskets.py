from __future__ import annotations

from typing import Any, override
from updateCitation._theSSOT import cffDASHversionDefaultHARDCODED, CitationNexusFieldsRequired, messageDefaultHARDCODED
from updateCitation._theTypes import Identifier
import attrs
import warnings

"""
Long term:
    - `fieldsSSOT` will be something more like, the SSOT for this field is: ____
    - `addGitHubRelease` will be unnecessary. The flow will cycle through the SSOTs for each field. If
		the SSOT for a field is GitHub, then the flow will add the GitHub release.
"""

@attrs.define(slots=False)
class CitationNexus:
	abstract: str | None = None
	authors: list[dict[str, str]] = attrs.field(factory=list[dict[str, str]])
	cffDASHversion: str = cffDASHversionDefaultHARDCODED
	commit: str | None = None
	contact: list[dict[str, str]] = attrs.field(factory=list[dict[str, str]])
	dateDASHreleased: str | None = None
	doi: str | None = None
	identifiers: list[Identifier] = attrs.field(factory=list[Identifier])
	keywords: list[str] = attrs.field(factory=list[str])
	license: str | None = None
	licenseDASHurl: str | None = None
	message: str = messageDefaultHARDCODED
	preferredDASHcitation: dict[str, Any] | None = None
	references: list[dict[str, Any]] = attrs.field(factory=list[dict[str, Any]])  # `cffconvert` also doesn't convert references yet
	repository: str | None = None
	repositoryDASHartifact: str | None = None
	repositoryDASHcode: str | None = None
	title: str | None = None
	type: str | None = None
	url: str | None = None
	version: str | None = None

	def __attrs_pre_init__(self) -> None:
		"""Initialize field protection before attrs assigns the citation fields.

		(AI generated docstring)
		"""
		self.fieldsProtected: set[str] = set()

	@override
	def __setattr__(self, name: str, value: Any, *, warn: bool | None = True) -> None:
		if name != 'fieldsProtected' and name in self.fieldsProtected:
			if warn:  # ty: ignore[truthiness-test-of-none-union]
				message: str = f"A process tried to change the field '{name}' after the authoritative source set the field's value.\n"
				warnings.warn(message, UserWarning, stacklevel=2)
			return
		super().__setattr__(name, value)

	def setInStone(self, prophet: str) -> None:
		match prophet:
			case "Citation":
				fieldsSSOT: set[str] = {"abstract", "cffDASHversion", "doi", "message", "preferredDASHcitation", "type"}
			case "GitHub":
				fieldsSSOT = {"commit", "dateDASHreleased", "identifiers", "repositoryDASHcode"}
			case "PyPA":
				fieldsSSOT = {"keywords", "license", "licenseDASHurl", "repository", "url", "version"}
			case "PyPI":
				fieldsSSOT = {"repositoryDASHartifact"}
			case "pyprojectDOTtoml":
				fieldsSSOT = {"authors", "contact", "title"}
			case _:
				fieldsSSOT = set()

		for fieldName in fieldsSSOT.intersection(CitationNexusFieldsRequired):
			if not getattr(self, fieldName, None):
				message: str = f"{prophet} is the authoritative source for required Citation File Format field '{fieldName}', but it did not provide a value."
				raise ValueError(message)

		self.fieldsProtected.update(fieldsSSOT)
