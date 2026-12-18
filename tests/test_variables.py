from __future__ import annotations

from tests import assertEqualTo
from typing import TYPE_CHECKING
from updateCitation import CitationNexus, SettingsPackage
from updateCitation.variables import cffDASHversionDefaultHARDCODED, messageDefaultHARDCODED
import pytest

if TYPE_CHECKING:
	from pathlib import Path

def test_CitationNexus_requiredFields(nexusCitation: CitationNexus) -> None:
	assertEqualTo(nexusCitation.cffDASHversion, cffDASHversionDefaultHARDCODED, CitationNexus.__name__)
	assertEqualTo(nexusCitation.message, messageDefaultHARDCODED, CitationNexus.__name__)
	assertEqualTo(nexusCitation.authors, [], CitationNexus.__name__)
	assert nexusCitation.title is None

def test_SettingsPackage_initialization(pathFilenamePackage: Path) -> None:
	settings: SettingsPackage = SettingsPackage(pathFilenamePackageSSOT=pathFilenamePackage)
	assertEqualTo(settings.pathFilenamePackageSSOT, pathFilenamePackage, SettingsPackage.__name__, pathFilenamePackageSSOT=pathFilenamePackage)
	assertEqualTo(settings.filenameCitationDOTcff, 'CITATION.cff', SettingsPackage.__name__, pathFilenamePackageSSOT=pathFilenamePackage)
	assertEqualTo(settings.tomlPackageData, {}, SettingsPackage.__name__, pathFilenamePackageSSOT=pathFilenamePackage)

def test_setInStone(nexusCitation: CitationNexus) -> None:
	nexusCitation.repositoryDASHartifact = 'https://pypi.org/project/packagealpha/1.0.0/'
	nexusCitation.setInStone('PyPI')
	with pytest.warns(UserWarning, match="tried to change the field 'repositoryDASHartifact'"):
		nexusCitation.repositoryDASHartifact = 'https://zenodo.org/records/3153'
	assertEqualTo(nexusCitation.repositoryDASHartifact, 'https://pypi.org/project/packagealpha/1.0.0/'
		, CitationNexus.setInStone.__name__, 'PyPI')
