"""Run online only through the dedicated SSC worker."""

import pytest

from ssc.verification.acquisition import CHECKS


@pytest.mark.parametrize("stage", list(CHECKS))
def test_acquisition(stage, request):
    session = getattr(request.config, "ssc_acquisition", None)
    if session is None:
        pytest.skip("Use ssc.self_test() for acquisition verification")
    status, note = session.check(stage)
    if status == "failed":
        pytest.fail(note, pytrace=False)
    if status != "passed":
        pytest.skip(note)
