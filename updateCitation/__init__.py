"""Update `CITATION.cff` from the metadata that a Python project already publishes.

(AI generated docstring)

You can use this package to keep the citation file of a Python project up to date. A `CITATION.cff`
file tells people how to cite software, but much of its content, such as the version, the authors,
and the release date, is also in other places. The package collects those values from
`pyproject.toml` and the latest GitHub release, and it makes a link to the release on PyPI. It then
writes the values in the citation file and keeps the fields that those sources do not provide, such
as an abstract that you wrote.

The console script `updateCitation` does the same work as the function `here`. Neither one needs
any configuration. To change what they do, add a `[tool.updateCitation]` table to `pyproject.toml`.

Contents
--------
Functions
    here
        Update the citation files of one project.
"""
from __future__ import annotations

from updateCitation._flowControl import here as here
