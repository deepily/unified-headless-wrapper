"""
Unit tests for kernel persona name validation and refusal bodies.

Covers key-form matching, rejection of non-key-form inputs without normalization, and the refusal error payload.
"""
import pytest

from uhw_kernel import persona_name as pn
from uhw_kernel.persona_name import NameRefused


def test_key_form():
    """
    Verify that is_key_form accepts valid key forms and rejects malformed inputs.

    Ensures:
        - Lowercase alphanumeric names with single spaces pass is_key_form.
        - Empty strings, uppercase, accents, extra spaces, punctuation, and None fail.

    Raises:
        - AssertionError when is_key_form returns an unexpected result.
    """
    for good in ( "maria", "mr radio", "r2 d2" ):
        assert pn.is_key_form( good )
    for bad in ( "", "Rachel", "maría", "mr  radio", " maria", "mr-radio", "mr. radio", None ):
        assert not pn.is_key_form( bad )


def test_accepts_only_key_form_and_never_normalizes():
    """
    Verify kernel_accepts accepts only key-form names and rejects unnormalized inputs.

    Ensures:
        - `pn.kernel_accepts` returns a valid key-form name unchanged.
        - Non-key-form inputs raise `NameRefused` with an `invalid_value` error body.
        - Each error body reports `key_form`, `voice_persona`, the rejected value, and `retryable` as `False`.

    Raises:
        - nothing
    """
    assert pn.kernel_accepts( "mr radio" ) == "mr radio"
    for sent in ( "Mr. Radio", "María", "mr-radio", "" ):
        with pytest.raises( NameRefused ) as caught:
            pn.kernel_accepts( sent )
        body = pn.build_error_body( caught.value )[ "error" ]
        assert body[ "code" ] == "invalid_value" and body[ "detail" ][ "rule" ] == "key_form" and body[ "detail" ][ "value" ] == sent
        assert body[ "retryable" ] is False and body[ "detail" ][ "field" ] == "voice_persona"


def test_the_message_is_one_sentence_naming_the_field_and_the_value():
    """
    Verify NameRefused formats a one-sentence message naming the field and value.

    Ensures:
        - pn.kernel_accepts raises NameRefused with the expected message for "Mr. Radio".
        - NameRefused.detail["field"] records the custom field argument when provided.

    Raises:
        - nothing
    """
    with pytest.raises( NameRefused ) as caught: pn.kernel_accepts( "Mr. Radio" )
    assert caught.value.message == "The voice_persona 'Mr. Radio' is not in key form (lowercase letters and digits, single spaces)."
    with pytest.raises( NameRefused ) as caught: pn.kernel_accepts( "X", field="topic_name" )
    assert caught.value.detail[ "field" ] == "topic_name"


def test_a_trailing_newline_is_not_key_form():
    """
    Verify that a trailing newline fails the key-form check.

    Guards against regex anchors that match before a trailing newline.

    Ensures:
        - `pn.is_key_form` returns `False` for `"maria\n"`.

    Raises:
        - AssertionError when `pn.is_key_form` accepts a trailing newline.
    """
    assert not pn.is_key_form( "maria\n" )                                         # `$` alone would let it through
