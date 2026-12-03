"""
The test account never reaches pytest's output (reviews of 0ba20f3, finding 1, and c78675f, findings 1 to 5): `does_mention_account`
decides from the content of a value, `redact_account` rewrites a text, and the folder's two hooks apply them to a failed comparison
and to a failed report. A made-up address and password stand in for the account; no real value is read.
"""
import dataclasses
import os
import subprocess
import sys
import textwrap
import urllib.parse

from uhw_kernel.tests import conftest
from uhw_kernel.tests.signed_in_client import WithheldText
from uhw_kernel.tests.start_support import ACCOUNT_VARIABLES, WITHHELD, does_mention_account, redact_account
from uhw_kernel.tests.test_kernel_testvm import SOURCE_ROOT

EMAIL       = "Made.Up.Tester@example.org"
PASSWORD    = 'pa\'ss\\wo"rd-123'
ENVIRONMENT = { ACCOUNT_VARIABLES[ 0 ]: f"  {EMAIL}\n", ACCOUNT_VARIABLES[ 1 ]: PASSWORD }


@dataclasses.dataclass
class Credentials:
    user     : str
    password : str = dataclasses.field( repr=False )


def test_a_withheld_text_and_every_plain_string_derived_from_it_are_caught():
    email = WithheldText( EMAIL )
    for value in ( email, str( email ), email.strip(), f"to {email}", email.lower(), email.encode() ):
        assert does_mention_account( value, ENVIRONMENT ), value


def test_every_spelling_of_the_account_is_caught_in_a_container():
    assert does_mention_account( { "target_user": EMAIL.lower() }, ENVIRONMENT )
    assert does_mention_account( [ "x", PASSWORD ], ENVIRONMENT )                                # repr escapes the quotes and the backslash
    assert does_mention_account( "target_user=" + urllib.parse.quote_plus( EMAIL ), ENVIRONMENT )
    assert does_mention_account( "/x?u=" + urllib.parse.quote( EMAIL, safe="" ), ENVIRONMENT )
    assert does_mention_account( '{"password": "pa\'ss\\\\wo\\"rd-123"}', ENVIRONMENT )           # JSON's escapes


def test_a_dataclass_field_hidden_from_its_repr_is_caught():
    assert does_mention_account( Credentials( "someone", PASSWORD ), ENVIRONMENT )
    assert not does_mention_account( Credentials( "someone", "other" ), ENVIRONMENT )


def test_values_without_the_account_and_an_unset_account_are_not_caught():
    assert not does_mention_account( "owner@example.org", ENVIRONMENT )
    assert not does_mention_account( { "delivered": True, "delivery_path": "queue" }, ENVIRONMENT )
    assert not does_mention_account( EMAIL, {} )
    assert not does_mention_account( EMAIL, { ACCOUNT_VARIABLES[ 0 ]: "  ", ACCOUNT_VARIABLES[ 1 ]: "" } )


def test_an_object_whose_repr_fails_is_withheld():
    class Unprintable:
        def __repr__( self ): raise RuntimeError( "no repr" )
    assert does_mention_account( Unprintable(), ENVIRONMENT )


def test_redact_account_replaces_every_spelling_and_leaves_other_text():
    text     = f"to {EMAIL.lower()} with {PASSWORD!r} at ?u={urllib.parse.quote( EMAIL, safe='' )}; owner@example.org"
    redacted = redact_account( text, ENVIRONMENT )
    assert EMAIL.lower() not in redacted.lower() and "%40" not in redacted and "rd-123" not in redacted
    assert redacted.count( WITHHELD ) == 3 and redacted.endswith( "owner@example.org" )
    assert redact_account( text, {} ) == text


def test_the_comparison_hook_withholds_a_derived_string_and_leaves_other_comparisons_to_pytest( monkeypatch ):
    for name, value in ENVIRONMENT.items(): monkeypatch.setenv( name, value )
    explained = conftest.pytest_assertrepr_compare( None, "==", WithheldText( EMAIL ).strip(), "someone@example.org" )
    assert explained is not None and len( explained ) == 1
    assert EMAIL not in explained[ 0 ] and "withheld" in explained[ 0 ]
    assert conftest.pytest_assertrepr_compare( None, "==", "a", "b" ) is None


FAILING_TESTS = '''
import dataclasses, os, urllib.parse, pytest

EMAIL, PASSWORD = os.environ[ "LUPIN_TEST_EMAIL" ], os.environ[ "LUPIN_TEST_PASSWORD" ]

def test_where_line_and_message():
    sent = [ { "target_user": EMAIL } ] * 2
    assert len( sent ) == 1, sent

def test_lowercased_answer():
    assert { "user": EMAIL.lower() } == { "user": "someone" }

def test_url_encoded():
    assert "u=" + urllib.parse.quote( EMAIL, safe="" ) == "u=someone"

def test_fail_text():
    print( "kernel said", EMAIL )
    pytest.fail( "the kernel ended: owner " + EMAIL + " password " + PASSWORD )

def test_show_locals():
    held = EMAIL.strip()
    assert held == "someone"

def test_unrelated():
    assert "alpha" == "beta"
'''


def test_a_real_pytest_run_prints_no_spelling_of_the_account( tmp_path ):
    """The two hooks, run by pytest itself on six failing tests, under `-l` and `-rA` (review of c78675f, finding 5)."""
    ( tmp_path / "conftest.py" ).write_text( "from uhw_kernel.tests.conftest import pytest_assertrepr_compare, pytest_runtest_makereport  # noqa: F401\n" )
    ( tmp_path / "test_leaks.py" ).write_text( textwrap.dedent( FAILING_TESTS ) )
    environment = { key: value for key, value in os.environ.items() if key not in ACCOUNT_VARIABLES }
    environment.update( ENVIRONMENT, PYTHONPATH=SOURCE_ROOT )
    finished = subprocess.run( [ sys.executable, "-m", "pytest", "-q", "-l", "-rA", "-p", "no:cacheprovider", str( tmp_path ) ],
                               cwd=tmp_path, env=environment, capture_output=True, text=True, timeout=120 )
    output   = finished.stdout + finished.stderr
    assert "6 failed" in output, output[ -3000: ]
    for spelling in ( EMAIL.lower(), "rd-123", urllib.parse.quote( EMAIL, safe="" ).lower() ):
        assert spelling not in output.lower(), f"a spelling of the made-up account printed: {spelling}"
    assert WITHHELD in output and "'alpha' == 'beta'" in output
