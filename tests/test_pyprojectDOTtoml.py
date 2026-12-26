from __future__ import annotations

from tests import assertEqualTo
from typing import TYPE_CHECKING
from updateCitation._pyprojectDOTtoml import add_pyprojectDOTtoml, getSettingsPackage
import pytest

if TYPE_CHECKING:
	from pathlib import Path
	from updateCitation._dataBaskets import CitationNexus
	from updateCitation._theSSOT import SettingsPackage

@pytest.mark.parametrize('pathWorkingDirectory', ({'citationPaths': 'filenameCitationDOTcff = "OTHER.cff"\n'},)
	, indirect=True, ids=['packageAlpha'])
def test_getSettingsPackage(pathWorkingDirectory: Path, pathFilenamePackage: Path) -> None:
	truth: SettingsPackage = getSettingsPackage(pathFilenamePackage)
	assertEqualTo(truth.tomlPackageData['name'], 'packageAlpha', getSettingsPackage.__name__, pathFilenamePackage)
	assertEqualTo(truth.tomlPackageData['version'], '0.1.0', getSettingsPackage.__name__, pathFilenamePackage)
	assertEqualTo(truth.filenameCitationDOTcff, 'OTHER.cff', getSettingsPackage.__name__, pathFilenamePackage)
	assert truth.addPyPIrelease is False

def test_add_pyprojectDOTtoml(nexusCitation: CitationNexus, truth: SettingsPackage) -> None:
	truth.tomlPackageData = {
		'name': 'packageAlpha',
		'authors': [{'name': 'Ada Lovelace', 'email': 'ada@example.test'}],
		'maintainers': [{'email': 'maintainer@example.test'}],
	}
	citation: CitationNexus = add_pyprojectDOTtoml(nexusCitation, truth)
	assert citation is nexusCitation
	assertEqualTo(citation.title, 'packageAlpha', add_pyprojectDOTtoml.__name__, truth.tomlPackageData)
	assertEqualTo(citation.authors, [{'given-names': 'Ada', 'family-names': 'Lovelace', 'email': 'ada@example.test'}]
		, add_pyprojectDOTtoml.__name__, truth.tomlPackageData)
	assertEqualTo(citation.contact, [{'email': 'maintainer@example.test'}], add_pyprojectDOTtoml.__name__, truth.tomlPackageData)
