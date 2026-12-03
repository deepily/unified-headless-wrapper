"""
One hook for the whole test folder: a failed comparison that touches the test account's address or password is explained without
either value (seat 3's report, fault 2). pytest diffs two texts by their content, which a repr cannot hide, so the explanation
of any comparison with a `WithheldText` on either side is replaced. Every other comparison is explained as pytest explains it.
"""
from uhw_kernel.tests.signed_in_client import WithheldText


def pytest_assertrepr_compare( config, op, left, right ):
    """
    Ensures:
        - returns the lines of a withheld explanation when either side is a WithheldText; None otherwise, so pytest's own follows
    """
    if isinstance( left, WithheldText ) or isinstance( right, WithheldText ):
        return [ f"a comparison ({op}) with the test account's address or password failed; both sides are withheld" ]
    return None
