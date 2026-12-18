"""Assert value equality on the Python versions that precede hunterMakesPy's minimum version.

(AI generated docstring)
"""
from __future__ import annotations

def assertEqualTo(actual: object, expected: object, function: str, *arguments: object, **keywordArguments: object) -> None:
	assert actual == expected, f'{function} with arguments {arguments!r} and keywords {keywordArguments!r}'
