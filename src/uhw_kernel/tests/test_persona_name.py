"""The kernel's part of the canonical persona name spec's reference tests: key form, and the refusal body (Name-1's unit half)."""
import pytest

from uhw_kernel import persona_name as pn
from uhw_kernel.persona_name import NameRefused


def test_key_form():
    for good in ( "maria", "mr radio", "r2 d2" ):
        assert pn.is_key_form( good )
    for bad in ( "", "Rachel", "maría", "mr  radio", " maria", "mr-radio", "mr. radio", None ):
        assert not pn.is_key_form( bad )


def test_accepts_only_key_form_and_never_normalizes():
    assert pn.kernel_accepts( "mr radio" ) == "mr radio"
    for sent in ( "Mr. Radio", "María", "mr-radio", "" ):
        with pytest.raises( NameRefused ) as caught:
            pn.kernel_accepts( sent )
        body = pn.build_error_body( caught.value )[ "error" ]
        assert body[ "code" ] == "invalid_value" and body[ "detail" ][ "rule" ] == "key_form" and body[ "detail" ][ "value" ] == sent
        assert body[ "retryable" ] is False and body[ "detail" ][ "field" ] == "voice_persona"


def test_the_message_is_one_sentence_naming_the_field_and_the_value():
    with pytest.raises( NameRefused ) as caught: pn.kernel_accepts( "Mr. Radio" )
    assert caught.value.message == "The voice_persona 'Mr. Radio' is not in key form (lowercase letters and digits, single spaces)."
    with pytest.raises( NameRefused ) as caught: pn.kernel_accepts( "X", field="topic_name" )
    assert caught.value.detail[ "field" ] == "topic_name"


def test_a_trailing_newline_is_not_key_form():
    assert not pn.is_key_form( "maria\n" )                                         # `$` alone would let it through
