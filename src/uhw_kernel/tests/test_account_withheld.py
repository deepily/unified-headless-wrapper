"""
The test account never reaches an assertion's explanation (review of 0ba20f3, finding 1): `does_mention_account` decides from the
content of a value, and the folder's `pytest_assertrepr_compare` hook withholds every comparison it flags. A made-up address and
password stand in for the account; no real value is read.
"""
from uhw_kernel.tests import conftest
from uhw_kernel.tests.signed_in_client import WithheldText
from uhw_kernel.tests.start_support import ACCOUNT_VARIABLES, does_mention_account

EMAIL       = "made.up.tester@example.org"
PASSWORD    = "pa'ss\\word-123"
ENVIRONMENT = { ACCOUNT_VARIABLES[ 0 ]: f"  {EMAIL}\n", ACCOUNT_VARIABLES[ 1 ]: PASSWORD }


def test_a_withheld_text_and_every_plain_string_derived_from_it_are_caught():
    email = WithheldText( EMAIL )
    for value in ( email, str( email ), email.strip(), f"to {email}" ):
        assert does_mention_account( value, ENVIRONMENT ), value


def test_a_container_holding_the_account_is_caught_even_where_its_repr_escapes_the_password():
    assert does_mention_account( { "target_user": EMAIL }, ENVIRONMENT )
    assert does_mention_account( [ "x", PASSWORD ], ENVIRONMENT )                 # repr doubles the backslash and changes the quotes


def test_values_without_the_account_and_an_unset_account_are_not_caught():
    assert not does_mention_account( "owner@example.org", ENVIRONMENT )
    assert not does_mention_account( { "delivered": True, "delivery_path": "queue" }, ENVIRONMENT )
    assert not does_mention_account( EMAIL, {} )
    assert not does_mention_account( EMAIL, { ACCOUNT_VARIABLES[ 0 ]: "  ", ACCOUNT_VARIABLES[ 1 ]: "" } )


def test_an_object_whose_repr_fails_is_withheld():
    class Unprintable:
        def __repr__( self ): raise RuntimeError( "no repr" )
    assert does_mention_account( Unprintable(), ENVIRONMENT )


def test_the_hook_withholds_a_derived_string_and_leaves_other_comparisons_to_pytest( monkeypatch ):
    for name, value in ENVIRONMENT.items(): monkeypatch.setenv( name, value )
    explained = conftest.pytest_assertrepr_compare( None, "==", WithheldText( EMAIL ).strip(), "someone@example.org" )
    assert explained is not None and len( explained ) == 1
    assert EMAIL not in explained[ 0 ] and "withheld" in explained[ 0 ]
    assert conftest.pytest_assertrepr_compare( None, "==", "a", "b" ) is None
