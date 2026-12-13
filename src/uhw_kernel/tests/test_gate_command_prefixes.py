"""
Tools-4 cases for prefix words, shell options and unclosed quotes.

Each rule that reads a command line gets its refused command in three forms. The forms are after a prefix word, handed to a shell after an option, and after an unclosed quote.
"""
import pytest

from uhw_kernel.tests.test_gate_command_forms import REFUSED, assert_judged
from uhw_kernel.tests.test_gate_rules import decide_shell

FORMS = {
    "timeout"        : lambda command: f"timeout 5 {command}",
    "sudo_user"      : lambda command: f"sudo -u bob {command}",
    "bash_c_option"  : lambda command: f"bash -c -e '{command}'",
    "unclosed_quote" : lambda command: f"echo \" ; {command}",
}

CASES = [ ( rule, form ) for rule in REFUSED for form in FORMS ]


@pytest.mark.parametrize( "rule, form", CASES )
def test_a_refused_command_is_refused_in_each_added_form( rule, form ):
    """Verify each rule judges its command after a prefix, a shell option and an unclosed quote."""
    mode, command = REFUSED[ rule ]
    assert_judged( FORMS[ form ]( command ), rule, mode )


@pytest.mark.parametrize( "line, rule", [
    ( "timeout 5 psql lupin",               "database" ),
    ( "nice psql lupin",                    "database" ),
    ( "sudo -u bob psql lupin",             "database" ),
    ( "timeout 5 pkill -f lupin_kernel",    "liveness" ),
] )
def test_the_planners_finds_with_a_prefix_word_are_refused( line, rule ):
    """Verify each command found behind a prefix word at `1e0f82e` is refused."""
    assert_judged( line, rule, "enforce" )


@pytest.mark.parametrize( "word", [ "sudo", "env", "exec", "nohup", "time", "command", "timeout 5", "nice", "ionice", "setsid", "stdbuf -o0", "xargs" ] )
def test_every_prefix_word_reaches_the_program_after_it( word ):
    """Verify a refused command after each prefix word of the amendment is refused."""
    mode, command = REFUSED[ "database" ]
    assert_judged( f"{word} {command}", "database", mode )


def test_a_word_that_is_no_prefix_does_not_run_what_follows_it():
    """Verify a part with no prefix word runs its first word only."""
    decision = decide_shell( "echo kill" )
    assert decision.allowed and decision.rule is None, decision


def test_a_prefix_word_makes_every_later_word_a_candidate_program():
    """Verify a part that begins with a prefix word is judged as `kill`, erring toward refusing."""
    decision = decide_shell( "sudo echo kill" )
    assert not decision.allowed, decision


@pytest.mark.parametrize( "shell", [ "bash", "sh", "dash", "zsh", "rbash", "/bin/bash" ] )
def test_each_listed_shell_hands_over_its_text_after_an_option( shell ):
    """Verify each shell of the amendment gives its text to the rules."""
    mode, command = REFUSED[ "database" ]
    assert_judged( f"{shell} -c -e '{command}'", "database", mode )


@pytest.mark.parametrize( "line", [ "busybox sh -c 'psql lupin'", "bash < run.sh", "bash ./run.sh", "echo 'psql lupin' | sh" ] )
def test_the_forms_the_amendment_leaves_unjudged_are_not_refused( line ):
    """Verify the forms the amendment lists as not judged pass the database rule."""
    assert decide_shell( line ).rule != "database", line
