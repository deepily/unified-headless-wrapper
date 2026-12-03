"""
One hook for the whole test folder: a failed comparison that touches the test account's address or password is explained without
either value (seat 3's report, fault 2). pytest diffs two texts by their content, which a repr cannot hide, so the hook decides from
the content of each side and not from its type: a `WithheldText`, a plain string derived from one, and a dict or list holding either
are all withheld (review of 0ba20f3, finding 1). Every other comparison is explained as pytest explains it. It imports no test
module, so a unit run does not import the test VM tests (review of 0ba20f3, finding 3).
"""
from uhw_kernel.tests.start_support import does_mention_account


def pytest_assertrepr_compare( config, op, left, right ):
    """
    Ensures:
        - returns the lines of a withheld explanation when either side holds the test account's address or password
          (`does_mention_account`); None otherwise, so pytest's own follows
    """
    if does_mention_account( left ) or does_mention_account( right ):
        return [ f"a comparison ({op}) with the test account's address or password failed; both sides are withheld" ]
    return None
