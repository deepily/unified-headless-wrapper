"""
Tools-4 cases for how the tool gate reads a command line (row 343, row c2380d4b), written by a tester apart from the builder.

For each rule that reads a command line, one refused command is refused bare, after a connector, handed to `bash -c`, handed to `eval`, and inside `$( )`; the same command inside a quoted commit message passes.
"""
import shlex

import pytest

from uhw_kernel import lupin_compat
from uhw_kernel.tests.test_gate_rules import decide_shell

TEST_SERVER = lupin_compat.CONTAINERS[ "test_server" ]

# rule name : ( mode, one command that rule refuses, or for an observe rule, matches )
REFUSED = {
    "engine_login"    : ( "enforce", "agy login" ),
    "credential_read" : ( "enforce", "cat ~/.lupin/notification-api.key" ),
    "liveness"        : ( "enforce", "docker stop lupin-rest-dev" ),
    "database"        : ( "enforce", "psql lupin" ),
    "history"         : ( "ask",     "git reset --hard" ),
    "kill"            : ( "ask",     f"docker stop {TEST_SERVER}" ),
    "credential_print": ( "observe", "printenv" ),
    "direct_call"     : ( "observe", "curl http://localhost:8000/api/notify" ),
}

FORMS = {
    "bare"       : lambda command: command,
    "connector"  : lambda command: f"git status; {command}",
    "and_then"   : lambda command: f"git status && {command}",
    "bash_c"     : lambda command: f"bash -c {shlex.quote( command )}",
    "eval"       : lambda command: f"eval {shlex.quote( command )}",
    "substitute" : lambda command: f"echo $( {command} )",
    "backticks"  : lambda command: f"echo `{command}`",
}

CASES = [ ( rule, form ) for rule in REFUSED for form in FORMS ]


def assert_judged( line, rule, mode ):
    """Assert one line is judged by the rule in the mode."""
    decision = decide_shell( line )
    assert decision.rule == rule and decision.mode == mode, ( line, decision )
    assert decision.allowed == ( mode == "observe" ), ( line, decision )


@pytest.mark.parametrize( "rule, form", CASES )
def test_a_refused_command_is_refused_in_every_form_it_is_run( rule, form ):
    """Verify each rule judges its command bare, after a connector, handed to a shell or `eval`, and inside a substitution."""
    mode, command = REFUSED[ rule ]
    assert_judged( FORMS[ form ]( command ), rule, mode )


@pytest.mark.parametrize( "rule", list( REFUSED ) )
def test_the_same_command_in_a_quoted_commit_message_passes( rule ):
    """Verify a commit message that only mentions the command is judged by no rule."""
    command  = REFUSED[ rule ][ 1 ]
    decision = decide_shell( f'git commit -m "{command}"' )
    assert decision.allowed and decision.rule is None, ( command, decision )


@pytest.mark.parametrize( "rule", list( REFUSED ) )
def test_the_same_command_in_a_single_quoted_echo_passes( rule ):
    """Verify an echo of the command in single quotes, even inside `$( )` marks, is judged by no rule."""
    command = REFUSED[ rule ][ 1 ]
    for line in ( f"echo '{command}'", f"echo '$( {command} )'" ):
        decision = decide_shell( line )
        assert decision.allowed and decision.rule is None, ( line, decision )


@pytest.mark.parametrize( "line, rule, mode", [
    ( 'bash -c "docker rm -f lupin-postgres"', "liveness",        "enforce" ),
    ( 'bash -c "psql lupin"',                  "database",        "enforce" ),
    ( 'bash -c "cat ~/.ssh/id_rsa"',           "credential_read", "enforce" ),
    ( 'bash -c "agy login"',                   "engine_login",    "enforce" ),
] )
def test_the_planners_finds_are_refused_now( line, rule, mode ):
    """Verify each command found handed to a shell at `1e0f82e` is refused."""
    assert_judged( line, rule, mode )


def test_a_commit_message_that_holds_a_connector_and_a_refused_command_passes():
    """Verify the message of a commit is never divided at its `;`."""
    decision = decide_shell( 'git commit -m "a; git reset --hard"' )
    assert decision.allowed and decision.rule is None, decision


@pytest.mark.parametrize( "rule", [ "history", "liveness", "database" ] )
def test_text_handed_to_a_shell_is_judged_to_any_depth( rule ):
    """Verify a command two shells down, and one in a substitution inside a shell's text, is still judged."""
    mode, command = REFUSED[ rule ]
    for line in ( f"bash -c {shlex.quote( 'sh -c ' + shlex.quote( command ) )}", f"bash -c {shlex.quote( 'echo $( ' + command + ' )' )}" ):
        assert_judged( line, rule, mode )


@pytest.mark.parametrize( "line", [ "bash -lc 'git reset --hard'", "sudo bash -c 'git reset --hard'", "FOO=1 /bin/sh -c 'git reset --hard'", "nohup bash -c 'git reset --hard'" ] )
def test_the_shell_forms_the_amendment_sets_are_found( line ):
    """Verify a cluster of options, a wrapper word, an assignment and a path before the shell's name each still reach the text."""
    assert_judged( line, "history", "ask" )


@pytest.mark.parametrize( "line", [ "bash ./run.sh", "echo 'git reset --hard' | sh" ] )
def test_a_shell_given_a_script_or_fed_by_a_pipe_hands_over_nothing( line ):
    """Verify what the amendment leaves unjudged is not refused by the history rule."""
    decision = decide_shell( line )
    assert decision.rule != "history", ( line, decision )
