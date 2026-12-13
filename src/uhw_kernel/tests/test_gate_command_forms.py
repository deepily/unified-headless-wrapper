"""
Tools-4 cases for how the tool gate reads a command line, written apart from the builder.

For each rule that reads a command line, one refused command is tried in each form it can be run. The forms are bare, after a connector, handed to `bash -c` or `eval`, and inside `$( )`. A quoted mention passes the rules that judge the program a part runs; the rules that read every word or the raw text read it.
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

# The rules that judge the program a part runs, and those that read a quoted word too
PROGRAM_RULES = [ "engine_login", "liveness", "database", "history", "kill" ]
WORD_RULES    = [ "credential_read", "credential_print", "direct_call" ]


def assert_judged( line, rule, mode ):
    """Assert one line is judged by the rule in the mode."""
    decision = decide_shell( line )
    assert decision.rule == rule and decision.mode == mode, ( line, decision )
    assert decision.allowed == ( mode == "observe" ), ( line, decision )


@pytest.mark.parametrize( "rule, form", CASES )
def test_a_refused_command_is_refused_in_every_form_it_is_run( rule, form ):
    """Verify each rule judges its command in every form it is run."""
    mode, command = REFUSED[ rule ]
    assert_judged( FORMS[ form ]( command ), rule, mode )


@pytest.mark.parametrize( "rule", PROGRAM_RULES )
def test_the_same_command_in_a_quoted_commit_message_passes( rule ):
    """Verify a commit message that only mentions the command is judged by no rule."""
    command  = REFUSED[ rule ][ 1 ]
    decision = decide_shell( f'git commit -m "{command}"' )
    assert decision.allowed and decision.rule is None, ( command, decision )


@pytest.mark.parametrize( "rule", PROGRAM_RULES )
def test_the_same_command_in_a_single_quoted_echo_passes( rule ):
    """Verify a single-quoted echo of the command is judged by no rule."""
    command = REFUSED[ rule ][ 1 ]
    for line in ( f"echo '{command}'", f"echo '$( {command} )'" ):
        decision = decide_shell( line )
        assert decision.allowed and decision.rule is None, ( line, decision )


@pytest.mark.parametrize( "rule", WORD_RULES )
def test_a_rule_that_reads_every_word_reads_a_quoted_one( rule ):
    """Verify a quoted mention is judged: `credential_read` refuses, the observe rules note and allow."""
    mode, command = REFUSED[ rule ]
    for line in ( f'git commit -m "{command}"', f"echo '{command}'" ):
        assert_judged( line, rule, mode )


@pytest.mark.parametrize( "line, rule", [
    ( 'git commit -m "never type /logout"',     "engine_login" ),
    ( 'git commit -m "postgres DROP TABLE x"',  "database" ),
] )
def test_a_rule_that_reads_raw_text_refuses_a_quoted_mention( line, rule ):
    """Verify the `/logout` and `DROP` tests read the text of a commit message."""
    assert_judged( line, rule, "enforce" )


def test_a_line_of_a_here_document_body_is_judged_as_a_command_line():
    """Verify a body line that a rule refuses bare is refused inside a here-document."""
    assert_judged( "cat > notes.txt <<'EOF'\npsql lupin\nEOF", "database", "enforce" )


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
    """Verify a command two levels down is still judged."""
    mode, command = REFUSED[ rule ]
    for line in ( f"bash -c {shlex.quote( 'sh -c ' + shlex.quote( command ) )}", f"bash -c {shlex.quote( 'echo $( ' + command + ' )' )}" ):
        assert_judged( line, rule, mode )


@pytest.mark.parametrize( "line", [ "bash -lc 'git reset --hard'", "sudo bash -c 'git reset --hard'", "FOO=1 /bin/sh -c 'git reset --hard'", "nohup bash -c 'git reset --hard'" ] )
def test_the_shell_forms_the_amendment_sets_are_found( line ):
    """Verify option clusters, wrapper words, assignments and paths still reach the text."""
    assert_judged( line, "history", "ask" )


@pytest.mark.parametrize( "line", [ "bash ./run.sh", "echo 'git reset --hard' | sh" ] )
def test_a_shell_given_a_script_or_fed_by_a_pipe_hands_over_nothing( line ):
    """Verify what the amendment leaves unjudged is not refused by `history`."""
    decision = decide_shell( line )
    assert decision.rule != "history", ( line, decision )
