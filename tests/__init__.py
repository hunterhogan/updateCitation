from __future__ import annotations

import sys

# ruff: ignore[non-empty-init-module]
if sys.version_info >= (3, 12):
	from hunterMakesPy.tests import assertEqualTo as assertEqualTo
else:
	import pytest

	pytest.register_assert_rewrite('tests.conftestAnnex')

	from tests.conftestAnnex import assertEqualTo as assertEqualTo
