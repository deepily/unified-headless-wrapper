"""
Unit tests for the history rule on compound command lines, written apart from the fix.

Each case joins a harmless git part to a git rewrite with one shell connector, and the rule must find the rewrite.
"""
import pytest

from uhw_kernel import gate_rules as rules
from uhw_kernel.tests.test_gate_rules import ROW, build_call, decide_shell


def find_key( command ):
    """Return the history rule's key for one command line, or None."""
    return rules.find_history_key( build_call( "agy", "run_command", { "CommandLine": command }, "/w" ), ROW )


@pytest.mark.parametrize( "command", [ "git status; git reset --hard",
                                       "git status && git reset --hard",
                                       "git fetch || git reset --hard",
                                       "git log | git reset --hard",
                                       "git status\ngit reset --hard",
                                       "(git status) && git reset --hard",
                                       "(cd /w; git reset --hard)",
                                       "( git reset --hard )",
                                       "echo a; FOO=1 git reset --hard",
                                       "FOO=1 git status; git reset --hard",
                                       "git commit -m \"a;b\" && git reset --hard",
                                       "echo one; git status; git rev-parse HEAD; git reset --hard; echo \"exit=$?\"" ] )
def test_a_reset_after_a_connector_is_found( command ):
    """Verify a reset after any connector, subshell or assignment gives the reset key."""
    key = find_key( command )
    assert key is not None and key[ 2 ] == "reset_hard", ( command, key )


@pytest.mark.parametrize( "command, act", [ ( "git status; git rebase main", "rebase" ),
                                            ( "git status && git checkout -- .", "checkout_discard" ),
                                            ( "git fetch || git tag -d v1", "tag_delete" ),
                                            ( "git log | git stash drop", "stash_drop" ),
                                            ( "git status; git stash clear", "stash_clear" ),
                                            ( "git status\ngit push --force origin main", "push_force" ),
                                            ( "(git status) && git branch -D old", "branch_delete" ) ] )
def test_each_other_act_after_a_connector_is_found( command, act ):
    """Verify every other history act gives its own key after a connector."""
    key = find_key( command )
    assert key is not None and key[ 0 ] == "history" and key[ 2 ] == act, ( command, key )


@pytest.mark.parametrize( "command", [ "git status; git reset --hard",
                                       "git status && git push --force origin main",
                                       "git status || git branch -D old",
                                       "git status\ngit stash clear" ] )
def test_the_whole_gate_asks_about_a_compound_rewrite( command ):
    """Verify the full gate asks, by the history rule, about a compound rewrite."""
    decision = decide_shell( command )
    assert not decision.allowed and decision.rule == "history" and decision.mode == "ask", ( command, decision )


@pytest.mark.parametrize( "command", [ "git status; git log -1",
                                       "git commit -m \"fix; tidy\"",
                                       "echo \"a && b\"; git status",
                                       "(git status) && git fetch",
                                       "FOO=1 git status; git push origin main",
                                       "git status || echo \"git reset is not run\"" ] )
def test_a_compound_line_with_no_rewrite_gives_no_key( command ):
    """Verify a compound line with no rewrite in any part gives no history key."""
    assert find_key( command ) is None, command
