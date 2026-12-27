from __future__ import annotations

from email.utils import getaddresses
from operator import itemgetter
from typing import TYPE_CHECKING
from urllib.parse import quote
import packaging.utils
import re as regex
import requests
import warnings

if TYPE_CHECKING:
	from typing import Any
	from updateCitation._dataBaskets import CitationNexus
	from updateCitation._theSSOT import SettingsPackage

def sharesProject吗(project: dict[str, Any], info: dict[str, Any]) -> bool:
	urls = project.get('urls', {})
	if isinstance(urls, dict):
		urlsPyPI = (info.get('project_urls') or {}).values()
		if not set(filter(None, urlsPyPI)).isdisjoint(filter(isURL吗, urls.values())):
			return True

	def getEmails(people: object) -> set[str]:
		if not isinstance(people, list):
			return set()

		def getEmail(person: object) -> str:
			if isinstance(person, dict) and isinstance(email := person.get('email'), str):
				return email
			return ''
		return set(filter(None, map(getEmail, people)))

	emails = getEmails(project.get('authors')) | getEmails(project.get('maintainers'))
	headers = (info.get('author_email') or '', info.get('maintainer_email') or '')
	return not emails.isdisjoint(map(itemgetter(1), getaddresses(headers)))

def isURL吗(url: object) -> bool:
	return isinstance(url, str) and bool(url.strip())

def getPyPIrelease(nexusCitation: CitationNexus, truth: SettingsPackage) -> str | None:
	project = truth.tomlPackageData
	version = nexusCitation.version
	if truth.addPyPIrelease is False or not isinstance(version, str) or not version or not project.get('version'):
		return nexusCitation.repositoryDASHartifact
	packageName: str = quote(packaging.utils.canonicalize_name(project['name']), safe='')
	version = quote(version, safe='')
	url = f"https://pypi.org/project/{packageName}/{version}/"

	artifact = nexusCitation.repositoryDASHartifact
	alternative = artifact
	if isinstance(artifact, str) and regex.match(r'https?://pypi\.org(?:/|$)', artifact, regex.IGNORECASE):
		alternative = None

	classifiers = project.get('classifiers', [])
	if not isinstance(classifiers, list):
		message: str = f"I could not determine whether to contact PyPI because I received `{classifiers = }` instead of an array."
		warnings.warn(message, UserWarning, stacklevel=2)
		return artifact
	if 'Private :: Do Not Upload' in classifiers:
		return alternative
	if truth.addPyPIrelease is True:
		return url

	#=SIN= `try`: only a reply from PyPI can establish whether to replace the artifact.
	try:
		response = requests.get(f"https://pypi.org/pypi/{packageName}/{version}/json", timeout=5)
		if response.status_code != 404:
			response.raise_for_status()
			if sharesProject吗(project, response.json()['info']):
				alternative = url
	except (requests.RequestException, ValueError, KeyError, AttributeError, TypeError) as ERRORmessage:
		message = f"I could not get release information for `{url}` from PyPI. {ERRORmessage}"
		warnings.warn(message, UserWarning, stacklevel=2)
		return artifact
	return alternative

def addPyPIrelease(nexusCitation: CitationNexus, truth: SettingsPackage) -> CitationNexus:
	nexusCitation.repositoryDASHartifact = getPyPIrelease(nexusCitation, truth)
	nexusCitation.setInStone("PyPI")
	return nexusCitation
