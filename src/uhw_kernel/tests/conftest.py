"""
Pytest hooks that keep the test account's address and password out of test output.

Failed comparisons touching the account are explained without showing either value. The
comparison hook inspects content, withholding `WithheldText`, derived strings, containers,
and dataclass fields. Every failed report and captured section is also redacted before
printing, covering assertion messages, `--showlocals`, `pytest.fail` text, and captured
output. This module imports no test modules, so unit runs do not load the test VM tests.
"""
import pytest

from uhw_kernel.tests.start_support import does_mention_account, redact_account


def pytest_assertrepr_compare( config, op, left, right ):
    """
    Withhold assertion failure details when a compared value mentions the test account.

    Ensures:
        - returns a redacted explanation list when either side holds the test account's address or password (`does_mention_account`)
        - returns None otherwise, letting pytest format the comparison itself

    Raises:
        - nothing
    """
    if does_mention_account( left ) or does_mention_account( right ):
        return [ f"a comparison ({op}) with the test account's address or password failed; both sides are withheld" ]
    return None


@pytest.hookimpl( hookwrapper=True )
def pytest_runtest_makereport( item, call ):
    """
    Redact account identifiers from pytest failure reports and captured sections.

    Ensures:
        - Failed report `longrepr` text is redacted via `redact_account` when it matches the account.
        - Every captured section's content is redacted via `redact_account`.
        - Reports without the account, and passed or skipped report reasons, remain unchanged.

    Raises:
        - nothing
    """
    outcome = yield
    report  = outcome.get_result()
    if report.failed and report.longrepr is not None:
        text     = str( report.longrepr )
        redacted = redact_account( text )
        if redacted != text: report.longrepr = redacted
    report.sections = [ ( title, redact_account( content ) ) for title, content in report.sections ]
