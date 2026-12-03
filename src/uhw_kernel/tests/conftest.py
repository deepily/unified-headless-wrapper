"""
Two hooks for the whole test folder, so that the test account's address and password never reach pytest's output (seat 3's
report, fault 2):

- a failed comparison that touches the account is explained without either value: the hook decides from the content of each side,
  not from its type, so a `WithheldText`, a plain string derived from one, a dict or list holding either and a dataclass field are
  all withheld (reviews of 0ba20f3, finding 1, and c78675f, finding 3);
- every failure's report is redacted before it is printed: the "where" lines, an assertion's message, `--showlocals`, a
  `pytest.fail` text such as the kernel's output, and the captured output, none of which passes through the first hook (review of
  c78675f, findings 1 and 4).

It imports no test module, so a unit run does not import the test VM tests (review of 0ba20f3, finding 3).
"""
import pytest

from uhw_kernel.tests.start_support import does_mention_account, redact_account


def pytest_assertrepr_compare( config, op, left, right ):
    """
    Ensures:
        - returns the lines of a withheld explanation when either side holds the test account's address or password
          (`does_mention_account`); None otherwise, so pytest's own follows
    """
    if does_mention_account( left ) or does_mention_account( right ):
        return [ f"a comparison ({op}) with the test account's address or password failed; both sides are withheld" ]
    return None


@pytest.hookimpl( hookwrapper=True )
def pytest_runtest_makereport( item, call ):
    """
    Ensures:
        - a failed report's text and every captured section are redacted (`redact_account`); a report that holds no spelling of
          the account, and every passed or skipped report's reason, is left as pytest made it
    """
    outcome = yield
    report  = outcome.get_result()
    if report.failed and report.longrepr is not None:
        text     = str( report.longrepr )
        redacted = redact_account( text )
        if redacted != text: report.longrepr = redacted
    report.sections = [ ( title, redact_account( content ) ) for title, content in report.sections ]
