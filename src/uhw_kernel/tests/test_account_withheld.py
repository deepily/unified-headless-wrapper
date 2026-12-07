"""
Tests that the test account never reaches pytest output.

Checks `does_mention_account` on value contents and `redact_account` on text.
Verifies that the pytest hooks apply both to failed comparisons and failed reports.
A made-up address and password stand in for the account, so no real credentials are read.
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
    """
    Store a username and password with the password omitted from repr output.
    """
    user     : str
    password : str = dataclasses.field( repr=False )


def test_a_withheld_text_and_every_plain_string_derived_from_it_are_caught():
    """
    Verify that a withheld text and its derived string and byte values match the account.

    Checks `does_mention_account` against a `WithheldText` instance, its `str`, `strip`, formatted, `lower`, and `encode` forms.

    Ensures:
        - Each tested representation is detected as mentioning the account.

    Raises:
        - AssertionError when any representation is not detected.
    """
    email = WithheldText( EMAIL )
    for value in ( email, str( email ), email.strip(), f"to {email}", email.lower(), email.encode() ):
        assert does_mention_account( value, ENVIRONMENT ), value


def test_every_spelling_of_the_account_is_caught_in_a_container():
    """
    Verify that does_mention_account detects account values across common encodings.

    Checks lowercase email in a dict, repr-escaped password in a list, URL-encoded emails, and JSON-escaped password strings.

    Ensures:
        - does_mention_account returns truthy for dict, list, URL-encoded, and JSON-escaped forms.

    Raises:
        - AssertionError when does_mention_account misses any tested spelling.
    """
    assert does_mention_account( { "target_user": EMAIL.lower() }, ENVIRONMENT )
    assert does_mention_account( [ "x", PASSWORD ], ENVIRONMENT )                                # repr escapes the quotes and the backslash
    assert does_mention_account( "target_user=" + urllib.parse.quote_plus( EMAIL ), ENVIRONMENT )
    assert does_mention_account( "/x?u=" + urllib.parse.quote( EMAIL, safe="" ), ENVIRONMENT )
    assert does_mention_account( '{"password": "pa\'ss\\\\wo\\"rd-123"}', ENVIRONMENT )           # JSON's escapes


def test_a_dataclass_field_hidden_from_its_repr_is_caught():
    """
    Verify that `does_mention_account` inspects dataclass fields hidden from `repr`.

    Ensures:
        - `does_mention_account` returns True when the hidden field matches the environment secret.
        - `does_mention_account` returns False when the hidden field holds an unrelated value.

    Raises:
        - AssertionError when either assertion fails.
    """
    assert does_mention_account( Credentials( "someone", PASSWORD ), ENVIRONMENT )
    assert not does_mention_account( Credentials( "someone", "other" ), ENVIRONMENT )


def test_values_without_the_account_and_an_unset_account_are_not_caught():
    """
    Verify does_mention_account ignores unrelated values and unset account variables.

    Ensures:
        - Unrelated strings and dictionaries return False for the configured environment.
        - Missing or blank account variables return False even for the account email.

    Raises:
        - AssertionError when any negative case is flagged as mentioning the account.
    """
    assert not does_mention_account( "owner@example.org", ENVIRONMENT )
    assert not does_mention_account( { "delivered": True, "delivery_path": "queue" }, ENVIRONMENT )
    assert not does_mention_account( EMAIL, {} )
    assert not does_mention_account( EMAIL, { ACCOUNT_VARIABLES[ 0 ]: "  ", ACCOUNT_VARIABLES[ 1 ]: "" } )


def test_an_object_whose_repr_fails_is_withheld():
    """
    Verify that an object with a failing repr is treated as mentioning an account.

    Ensures:
        - `does_mention_account` returns a truthy value for an object whose `__repr__` raises `RuntimeError`.

    Raises:
        - AssertionError when `does_mention_account` returns a falsy value.
    """
    class Unprintable:
        """
        Test helper whose `__repr__` raises a RuntimeError.
        """
        def __repr__( self ):
            """
            Raise RuntimeError unconditionally when repr is called.

            Raises:
                - RuntimeError when called, with the message "no repr".
            """
            raise RuntimeError( "no repr" )
    assert does_mention_account( Unprintable(), ENVIRONMENT )


def test_redact_account_replaces_every_spelling_and_leaves_other_text():
    """
    Verify that account redaction replaces credential spellings and preserves other text.

    Ensures:
        - Lowercase email, repr-formatted password, and URL-encoded email are each replaced once.
        - Unrelated text at the end of the string remains unchanged.
        - Calling `redact_account` with an empty environment returns the input text unchanged.

    Raises:
        - AssertionError when any redaction or preservation check fails.
    """
    text     = f"to {EMAIL.lower()} with {PASSWORD!r} at ?u={urllib.parse.quote( EMAIL, safe='' )}; owner@example.org"
    redacted = redact_account( text, ENVIRONMENT )
    assert EMAIL.lower() not in redacted.lower() and "%40" not in redacted and "rd-123" not in redacted
    assert redacted.count( WITHHELD ) == 3 and redacted.endswith( "owner@example.org" )
    assert redact_account( text, {} ) == text


def test_the_comparison_hook_withholds_a_derived_string_and_leaves_other_comparisons_to_pytest( monkeypatch ):
    """
    Verify the comparison hook redacts derived withheld text and ignores plain strings.

    Requires:
        - monkeypatch is a pytest MonkeyPatch fixture.

    Ensures:
        - Comparing a stripped WithheldText returns one redacted line that excludes the email.
        - Comparing two plain strings returns None so pytest uses its default output.

    Raises:
        - AssertionError when the hook leaks the email or formats plain string comparisons.
    """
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
    """
    Verify pytest with the two hooks redacts account strings across six failing tests.

    Runs pytest in a subprocess under `-l` and `-rA` with both hooks loaded.

    Ensures:
        - All six tests fail and no spelling of the account appears in the output.
        - The redaction marker and non-account assertion output still appear.

    Raises:
        - AssertionError when the output leaks an account spelling or omits expected text.
    """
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
