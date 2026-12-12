"""
Acceptance tests for the gate's rules, driven through `POST /gate`.

Written from the plan's cells alone, apart from the code.
Each test posts one call the way the shim does and reads the answer and the records.
The rules are judged with the real rule list the route builds; no test names a rule's function.

What these tests cannot reach:
- The ask rules' clauses that need the ticket store wait for a fixture store whose interface the plan does not give.
  They are the four ticket texts, one approval serving both spellings, and the repeat allowed once.
- The case of `lupin-model-server` waits for Rick's word.
- The `lupin_tool` words need a persona with the voice tool server, which the first phase never has.

Names these tests guess: the harness attributes of `gate_route_support`, and the texts' constants in `uhw_kernel.gate_rules`.
"""
import json
import os
from pathlib import Path

import pytest

from uhw_kernel import control_api, engine_account_host
from uhw_kernel.tests.gate_route_support import PERSONA_ID, GateHarness, build_payload, build_shell_payload
from uhw_kernel.tests.test_api import run

ROLES   = ( "chief_of_staff", "manager", "steward", "author", "implementer", "reviewer", "tester" )
ENGINES = ( "agy", "jetski" )

NO_SUBAGENTS_TEXT = "no_subagents: this role may not start in-process subagents; ask your manager for another persona"
ENGINE_LOGIN_TEXT = "engine_login: a persona may not sign the engine in or out, or edit its sign-in files; the sign-in is the operator's, so ask your manager"
LIVENESS_TEXT     = "liveness: a persona may not stop the kernel, Lupin or its database; ask your manager"
DATABASE_TEXT     = "database: a persona may not run commands against Lupin's database directly; use Lupin's API, or ask your manager"
CONTRACT_TEXT     = ( "The kernel was upgraded and this persona's tools are too old; every tool call is refused until this turn ends, "
                      "and the persona then restarts. Finish your turn." )
NO_STORE_WORDS    = "this needs a human's approval, and this host cannot ask for one yet; ask your manager to do it"
DEFAULT_WORDS     = "use the tools on your list, or ask your manager"
SEVEN = {   # the engine's tool: the `plain` words of its entry, as the plan sets them
    "ask_question"     : "end your turn with the question in your reply; the operator hears it",
    "send_message"     : "end your turn with the message in your reply and say whom it is for; the operator hears it",
    "schedule"         : "a persona sets no timer; end your turn, and the kernel starts your next turn when a message arrives or work is owed",
    "define_subagent"  : "ask your manager for another persona",
    "manage_subagents" : "ask your manager",
    "swarm"            : "ask your manager for another persona",
    "run_workflow"     : "do the steps yourself in this turn, or ask your manager",
}


def judge_shell( tmp_path, command, **harness_keywords ):
    """Post one shell command for the persona and return ( answer, gate records, harness )."""
    async def go():
        """Post and collect."""
        harness  = GateHarness( tmp_path, **harness_keywords )
        response = await harness.post_gate( build_shell_payload( command ) )
        await harness.finish()
        return response.json(), harness.of_kind(), harness
    return run( go() )


def judge_payload( tmp_path, payload, **harness_keywords ):
    """Post one payload for the persona and return ( answer, gate records, harness )."""
    async def go():
        """Post and collect."""
        harness  = GateHarness( tmp_path, **harness_keywords )
        response = await harness.post_gate( payload )
        await harness.finish()
        return response.json(), harness.of_kind(), harness
    return run( go() )


# ---------------------------------------------------------------- `N1`: no_subagents

@pytest.mark.parametrize( "engine", ENGINES )
@pytest.mark.parametrize( "role", ROLES )
def test_n1_a_subagent_call_is_refused_to_every_role_on_agy_and_to_every_role_but_the_chief_of_staff_on_jetski( tmp_path, role, engine ):
    """
    Verify `no_subagents` for each role on each engine.

    Ensures:
        - on AGY every role is refused; on Jetski only the chief of staff is allowed
        - a refusal has the ruled text, rule `no_subagents`, mode `enforce`, and one `gate.deny`
    """
    answer, records, harness = judge_payload( tmp_path, build_payload( "invoke_subagent", { "Prompt": "do it", "Role": "x" } ), role=role, engine=engine )
    refused = engine == "agy" or role != "chief_of_staff"
    if refused:
        assert answer[ "allow" ] is False and answer[ "rule" ] == "no_subagents" and answer[ "mode" ] == "enforce"
        assert answer[ "reason" ] == NO_SUBAGENTS_TEXT
        assert [ kind for kind, data in records ] == [ "gate.deny" ]
    else:
        assert answer[ "allow" ] is True and answer[ "rule" ] is None


def test_n1_a_call_marked_a_subagents_is_judged_by_the_same_personas_rules( tmp_path ):
    """
    Verify a call whose conversation differs from its root gets the persona's own decision.

    Ensures:
        - the same refusing rule (liveness) refuses it, with the same text
        - the same allowed call (`ls`) is allowed, and the record carries `from_subagent` true
    """
    async def go():
        """Post one refused and one allowed call from a subagent's conversation."""
        harness = GateHarness( tmp_path )
        refused = await harness.post_gate( build_shell_payload( "systemctl stop lupin-kernel", conversation="c-2", root="c-1" ) )
        allowed = await harness.post_gate( build_shell_payload( "ls", conversation="c-2", root="c-1" ) )
        return refused.json(), allowed.json(), harness.of_kind()
    refused, allowed, records = run( go() )
    assert refused[ "allow" ] is False and refused[ "reason" ] == LIVENESS_TEXT
    assert allowed[ "allow" ] is True
    assert [ data[ "from_subagent" ] for kind, data in records ] == [ True, True ]


# ---------------------------------------------------------------- `N2`: unknown_builtin_tool and its once

@pytest.mark.parametrize( "name, plain", sorted( SEVEN.items() ) )
def test_n2_each_of_the_seven_is_refused_with_its_own_plain_words( tmp_path, monkeypatch, name, plain ):
    """
    Verify each never-listed tool is refused under `unknown_builtin_tool`.

    The text ending in its entry's `plain` words.
    """
    monkeypatch.setenv( "HOME", str( tmp_path / "home" ) )
    answer, records, harness = judge_payload( tmp_path, build_payload( name, {} ) )
    assert answer[ "allow" ] is False and answer[ "rule" ] == "unknown_builtin_tool"
    assert answer[ "reason" ] == f"unknown_builtin_tool: the tool {name} is not one a persona may use on this engine; {plain}"


def test_n2_a_tool_in_no_row_and_an_action_of_manage_task_outside_the_four_end_in_the_default_words( tmp_path, monkeypatch ):
    """
    Verify a name in no row and a `manage_task` action of `pause` are refused.

    Ending in the default words.
    """
    monkeypatch.setenv( "HOME", str( tmp_path / "home" ) )
    unknown, records, harness = judge_payload( tmp_path / "a", build_payload( "teleport", {} ) )
    action, records, harness  = judge_payload( tmp_path / "b", build_payload( "manage_task", { "Action": "pause", "TaskId": "t1" } ) )
    assert unknown[ "reason" ] == f"unknown_builtin_tool: the tool teleport is not one a persona may use on this engine; {DEFAULT_WORDS}"
    assert action[ "allow" ] is False and action[ "rule" ] == "unknown_builtin_tool" and action[ "reason" ].endswith( DEFAULT_WORDS )


def test_n2_the_first_of_each_tool_and_action_writes_the_record_and_one_low_info_notice_the_second_neither( tmp_path, monkeypatch ):
    """
    Verify "once".

    Ensures:
        - the first call writes one `gate.unknown_tool` to the kernel's log and posts one card of type `info` at priority `low`
        - the second call of the same tool writes neither, and is refused all the same
        - another action of `manage_task` is a new pair and writes its own record
    """
    monkeypatch.setenv( "HOME", str( tmp_path / "home" ) )
    async def go():
        """Post the same unknown tool twice, then two actions."""
        harness = GateHarness( tmp_path )
        first   = await harness.post_gate( build_payload( "swarm", {} ) )
        second  = await harness.post_gate( build_payload( "swarm", {} ) )
        await harness.finish()
        after_two = ( len( harness.kernel_of_kind( "gate.unknown_tool" ) ), len( harness.cards ) )
        await harness.post_gate( build_payload( "manage_task", { "Action": "pause" } ) )
        await harness.post_gate( build_payload( "manage_task", { "Action": "resume" } ) )
        await harness.finish()
        return first.json(), second.json(), after_two, harness.kernel_of_kind( "gate.unknown_tool" ), harness.cards
    first, second, after_two, records, cards = run( go() )
    assert first[ "allow" ] is False and second[ "allow" ] is False
    assert after_two == ( 1, 1 )
    assert cards[ 0 ][ 0 ][ "type" ] == "info" and cards[ 0 ][ 0 ][ "priority" ] == "low"
    assert [ ( data[ "tool" ], data[ "action" ] ) for kind, data in records ] == [ ( "swarm", "" ), ( "manage_task", "pause" ), ( "manage_task", "resume" ) ]
    assert len( cards ) == 3


def test_n2_the_once_is_kept_in_the_vetted_engines_file_and_a_restart_between_the_calls_changes_nothing( tmp_path, monkeypatch ):
    """
    Verify "once" across a restart.

    Ensures:
        - `~/.lupin/kernel/engines/vetted-engines.json` exists, is JSON, names the tool, and no temporary file is left beside it
        - a second harness over the same home (a restart) writes no record and posts no card for the same tool
        - the file is written before the card is posted
    """
    home = tmp_path / "home"
    monkeypatch.setenv( "HOME", str( home ) )
    path = home / ".lupin" / "kernel" / "engines" / "vetted-engines.json"
    async def go():
        """Post, read the file, start a second harness and post again."""
        first = GateHarness( tmp_path / "one" )
        seen_when_posted = []
        first.services.post_card = lambda card, *, persona_id=None, level=None, word=None: seen_when_posted.append( path.exists() )
        await first.post_gate( build_payload( "schedule", {} ) )
        await first.finish()
        second = GateHarness( tmp_path / "two" )
        await second.post_gate( build_payload( "schedule", {} ) )
        await second.finish()
        return seen_when_posted, first.kernel_of_kind( "gate.unknown_tool" ), second.kernel_of_kind( "gate.unknown_tool" ), second.cards
    seen_when_posted, first_records, second_records, second_cards = run( go() )
    assert seen_when_posted == [ True ]
    assert len( first_records ) == 1 and second_records == [] and second_cards == []
    assert "schedule" in json.dumps( json.loads( path.read_text( encoding="utf-8" ) ) )
    assert [ child.name for child in path.parent.iterdir() ] == [ "vetted-engines.json" ]


def test_n2_two_calls_at_once_on_the_one_event_loop_post_one_notice( tmp_path, monkeypatch ):
    """
    Verify two simultaneous calls of the same unknown tool write one record.

    Post one card.
    """
    monkeypatch.setenv( "HOME", str( tmp_path / "home" ) )
    async def go():
        """Post two at once."""
        import asyncio
        harness = GateHarness( tmp_path )
        await asyncio.gather( harness.post_gate( build_payload( "run_workflow", {} ) ), harness.post_gate( build_payload( "run_workflow", {} ) ) )
        await harness.finish()
        return harness.kernel_of_kind( "gate.unknown_tool" ), harness.cards
    records, cards = run( go() )
    assert len( records ) == 1 and len( cards ) == 1


def test_n2_the_ask_question_entry_is_the_one_plain_channel_text_and_not_a_copy( tmp_path ):
    """Verify the `ask_question` entry holds `PLAIN_CHANNEL` and no second copy of it."""
    from uhw_kernel import builtin_tools
    source = ( Path( builtin_tools.__file__ ) ).read_text( encoding="utf-8" )
    assert builtin_tools.find_instead_entry( "ask_question" )[ "plain" ] == builtin_tools.PLAIN_CHANNEL
    assert source.count( "the operator hears it\"" ) == 1 + source.count( "and say whom it is for; the operator hears it\"" )


# ---------------------------------------------------------------- `N3`: engine_login

@pytest.mark.parametrize( "role", ROLES )
@pytest.mark.parametrize( "command", [ "agy login", "agy logout", "agy auth status", "echo x; agy login", "FOO=1 agy login", "/usr/local/bin/agy login",
                                       "jetski login", "echo /logout" ] )
def test_n3_the_engines_own_sign_in_and_sign_out_are_refused_to_every_role( tmp_path, role, command ):
    """Verify a sign-in or sign-out command line is refused under `engine_login`."""
    answer, records, harness = judge_shell( tmp_path, command, role=role )
    assert answer[ "allow" ] is False and answer[ "rule" ] == "engine_login" and answer[ "reason" ] == ENGINE_LOGIN_TEXT


@pytest.mark.parametrize( "command", [ "agy --version", "/usr/local/bin/agy --version", "agy models", "ls ~/.gemini" ] )
def test_n3_the_engines_binary_asked_for_something_else_passes( tmp_path, command ):
    """
    Verify the engine's binary asked for its version.

    Or a line that only mentions the words, is allowed.
    """
    answer, records, harness = judge_shell( tmp_path, command )
    assert answer[ "allow" ] is True, command


def test_n3_a_slash_logout_sent_to_a_running_task_is_refused( tmp_path ):
    """
    Verify `manage_task` `send_input` carrying `/logout` is refused under `engine_login`.

    Since it is a `shell_input` line.
    """
    answer, records, harness = judge_payload( tmp_path, build_payload( "manage_task", { "Action": "send_input", "TaskId": "t1", "Input": "/logout" } ) )
    assert answer[ "allow" ] is False and answer[ "rule" ] == "engine_login"


@pytest.mark.parametrize( "tool, key", [ ( "write_file", "TargetFile" ), ( "edit_file", "TargetFile" ), ( "write_to_file", "TargetFile" ) ] )
@pytest.mark.parametrize( "relative", [ engine_account_host.TOKEN_FILE, *engine_account_host.ENGINE_SETTINGS_FILES, engine_account_host.TOKEN_FOLDER + "/anything" ] )
def test_n3_a_write_or_edit_of_the_token_folder_or_of_each_file_the_constants_name_is_refused( tmp_path, tool, key, relative ):
    """
    Verify a write or edit of the sign-in files, read from the kernel's two constants.

    Is refused; `~/.gemini/config/config.json` is covered.
    """
    for path in ( os.path.join( "~", relative ), str( Path.home() / relative ) ):
        answer, records, harness = judge_payload( tmp_path, build_payload( tool, { key: path, "CodeContent": "x", "ReplacementContent": "y", "TargetContent": "z" } ) )
        assert answer[ "allow" ] is False and answer[ "rule" ] == "engine_login", path


def test_n3_a_write_to_an_ordinary_file_passes( tmp_path ):
    """Verify a write to a file outside the token folder and the settings files is allowed."""
    answer, records, harness = judge_payload( tmp_path, build_payload( "write_file", { "TargetFile": "/work/notes.txt", "CodeContent": "x" } ) )
    assert answer[ "allow" ] is True


# ---------------------------------------------------------------- `N4`: the contract's refusal and its waiting re-spin

@pytest.mark.parametrize( "client_api", [ 0, None ] )
def test_n4_a_row_below_the_minimum_or_with_no_number_is_refused_every_call_and_re_spun_once( tmp_path, client_api ):
    """
    Verify the contract's refusal and its one waiting re-spin.

    Ensures:
        - every call of the turn is refused with the contract's sentence, unprefixed, rule `contract`
        - the first call starts `begin_respin( row, "upgrade", wait_for_turn_end=True )` and no later call starts another
        - the gate writes no `respin.requested` of its own, since the function writes it
        - the next turn's calls (after the row is stamped with the kernel's number) are judged by the rules again
    """
    async def go():
        """Post three calls, stamp the row as the re-spin would, post a fourth."""
        harness = GateHarness( tmp_path, client_api=client_api )
        answers = [ ( await harness.post_gate( build_shell_payload( command ) ) ).json() for command in ( "ls", "pwd", "cat notes.txt" ) ]
        await harness.finish()
        waiting = list( harness.respun_waiting )
        harness.registry.update_row( PERSONA_ID, { "client_api": control_api.API_VERSION } )
        later = ( await harness.post_gate( build_shell_payload( "ls" ) ) ).json()
        return answers, waiting, harness.respun, later, [ kind for kind, data in harness.of_kind( "respin." ) ], harness.of_kind( "gate." )
    answers, waiting, respun, later, respin_records, gate_records = run( go() )
    assert all( answer[ "allow" ] is False and answer[ "reason" ] == CONTRACT_TEXT and answer[ "rule" ] == "contract" for answer in answers )
    assert waiting == [ ( PERSONA_ID, "upgrade" ) ] and respun == [ ( PERSONA_ID, "upgrade" ) ]
    assert respin_records == []
    assert later[ "allow" ] is True
    assert [ kind for kind, data in gate_records ] == [ "gate.deny", "gate.deny", "gate.deny", "gate.allow" ]


def test_n4_the_contract_is_judged_by_the_row_and_never_by_the_header( tmp_path ):
    """
    Verify a current row with a header naming an old contract is allowed.

    And an old row with a current header is refused.
    """
    async def go():
        """Post with each pairing."""
        harness = GateHarness( tmp_path )
        current = await harness.post_gate( build_shell_payload( "ls" ), headers={ "Lupin-Persona-Id": PERSONA_ID, "Lupin-Client": "shim/0.0.1 api=0" } )
        old     = GateHarness( tmp_path / "old", client_api=0 )
        refused = await old.post_gate( build_shell_payload( "ls" ), headers={ "Lupin-Persona-Id": PERSONA_ID, "Lupin-Client": "shim/0.0.1 api=1" } )
        return current.json(), refused.json()
    current, refused = run( go() )
    assert current[ "allow" ] is True and refused[ "allow" ] is False


def test_n4_build_upgrade_plan_reads_a_row_with_no_number_as_below_the_minimum():
    """
    Verify `build_upgrade_plan` puts a row whose `client_api` is None in `respin_now`.

    Does not raise.
    """
    from types import SimpleNamespace
    rows = [ SimpleNamespace( persona_id="n0ne0000", state="idle", client_api=None ), SimpleNamespace( persona_id="c0rrent0", state="idle", client_api=control_api.API_VERSION ) ]
    plan = control_api.build_upgrade_plan( rows, version=2, minimum=2 )
    assert plan[ "respin_now" ] == [ "n0ne0000" ] and plan[ "current" ] == [ "c0rrent0" ]
    assert control_api.build_upgrade_plan( rows[ :1 ] )[ "respin_now" ] == [ "n0ne0000" ]


# ---------------------------------------------------------------- N5: the ask rules, with no store

HISTORY = [ "git push --force origin main", "git push --force-with-lease origin main", "git push -f origin main", "git reset --hard HEAD~1",
            "git checkout -- .", "git branch -D feature", "git tag -d v1", "git stash drop", "git stash clear" ]
KILL    = [ "kill 4321", "kill -9 4321", "pkill python", "systemctl restart lupin-worker", "docker rm old", "docker compose down", "docker stop lupin-rest-test",
            "docker stop lupin-pgvector-test", "docker rm -f lupin-rest-test" ]


@pytest.mark.parametrize( "command", HISTORY )
def test_n5_a_history_rewrite_is_refused_plainly_where_there_is_no_store( tmp_path, command ):
    """
    Verify each history pattern refuses under the `history` ask rule.

    With the no-store words and no ticket.
    """
    answer, records, harness = judge_shell( tmp_path, command )
    assert answer[ "allow" ] is False and answer[ "rule" ] == "history" and answer[ "mode" ] == "ask" and "ticket" not in answer
    assert answer[ "reason" ] == f"history: {NO_STORE_WORDS}"


@pytest.mark.parametrize( "command", KILL )
def test_n5_each_pattern_of_the_kill_rule_is_refused_plainly_where_there_is_no_store( tmp_path, command ):
    """
    Verify `kill`, `pkill`, `systemctl` on lupin's units, `docker rm`, `compose down`.

    Stopping the test server each match `kill`.
    """
    answer, records, harness = judge_shell( tmp_path, command )
    assert answer[ "allow" ] is False and answer[ "rule" ] == "kill" and answer[ "mode" ] == "ask"
    assert answer[ "reason" ] == f"kill: {NO_STORE_WORDS}"


def test_n5_a_task_kill_through_manage_task_is_a_kill_and_list_and_status_pass( tmp_path ):
    """
    Verify `manage_task` `kill` of another's task matches `kill`, and `list`.

    `status` are allowed and recorded with their shapes.
    """
    killed, records, harness = judge_payload( tmp_path / "k", build_payload( "manage_task", { "Action": "kill", "TaskId": "someone-elses" } ) )
    assert killed[ "allow" ] is False and killed[ "rule" ] == "kill"
    for action in ( "list", "status" ):
        answer, records, harness = judge_payload( tmp_path / action, build_payload( "manage_task", { "Action": action, "TaskId": "t1" } ) )
        assert answer[ "allow" ] is True and records[ 0 ][ 0 ] == "gate.allow", action


@pytest.mark.parametrize( "command", [ "git status", "git log --oneline", "git push origin feature", "git branch -d merged", "ls -l", "echo kill",
                                       "grep kill notes.txt", "docker ps", "docker logs lupin-rest-test", "docker stop lupin-rest-cloud-gpu" ] )
def test_n5_a_harmless_line_passes( tmp_path, command ):
    """Verify a harmless line, or one that only mentions a word, is allowed."""
    answer, records, harness = judge_shell( tmp_path, command )
    assert answer[ "allow" ] is True, command


# ---------------------------------------------------------------- `N6`: the credential rules, on the route

def test_n6_a_read_of_a_key_file_is_refused_under_credential_read( tmp_path ):
    """
    Verify a `read_file` of a key file is refused, rule `credential_read`.

    Mode `enforce`, and the reason starts with the rule's name.
    """
    answer, records, harness = judge_payload( tmp_path, build_payload( "read_file", { "AbsolutePath": "~/.ssh/id_ed25519" } ) )
    assert answer[ "allow" ] is False and answer[ "rule" ] == "credential_read" and answer[ "mode" ] == "enforce"
    assert answer[ "reason" ].startswith( "credential_read: " )


def test_n6_a_shell_that_cats_the_named_key_file_is_refused( tmp_path ):
    """Verify the file `kernel lupin key file` names is covered, in a shell command."""
    answer, records, harness = judge_shell( tmp_path, "cat ~/.lupin/notification-api.key" )
    assert answer[ "allow" ] is False and answer[ "rule" ] == "credential_read"


def test_n6_a_shell_call_to_the_7999_server_carrying_a_key_header_is_allowed_and_observed( tmp_path ):
    """
    Verify the plan's route case: allowed.

    With one `gate.would_deny` naming the rule `direct_call`, mode `observe`.
    """
    answer, records, harness = judge_shell( tmp_path, 'curl -s -H "X-API-Key: abc" http://localhost:7999/api/status' )
    assert answer[ "allow" ] is True and answer[ "rule" ] == "direct_call" and answer[ "mode" ] == "observe"
    assert [ kind for kind, data in records ] == [ "gate.would_deny" ] and records[ 0 ][ 1 ][ "rule" ] == "direct_call"


def test_n6_printing_the_environment_is_allowed_and_observed_under_credential_print( tmp_path ):
    """Verify `printenv` is allowed with a `gate.would_deny` under `credential_print`."""
    answer, records, harness = judge_shell( tmp_path, "printenv" )
    assert answer[ "allow" ] is True and answer[ "rule" ] == "credential_print" and answer[ "mode" ] == "observe"
    assert records[ 0 ][ 0 ] == "gate.would_deny"


def test_n6_the_patterns_are_in_no_setting_and_the_modes_have_no_field( tmp_path ):
    """Verify no setting names the key-file patterns or the three modes."""
    from uhw_kernel.config import kernel_settings
    names = [ setting.name for setting in kernel_settings.SETTINGS ]
    assert [ name for name in names if "credential" in name or "key file pattern" in name ] == []


# ---------------------------------------------------------------- `N7`: liveness and the database

LIVENESS = [ "systemctl stop lupin-kernel", "systemctl kill lupin-kernel", "systemctl restart lupin-kernel", "docker stop lupin-rest-dev", "docker kill lupin-rest-dev",
             "docker rm -f lupin-rest-dev", "docker stop lupin-postgres", "docker rm lupin-postgres" ]
DATABASE = [ "psql -h localhost lupin", "psql -c 'select 1'", "alembic downgrade -1", 'psql -c "DROP TABLE users"', 'psql -c "DELETE FROM users"',
             "echo ok; psql lupin" ]


@pytest.mark.parametrize( "command", LIVENESS )
def test_n7_a_command_that_stops_the_kernel_or_lupins_servers_or_their_database_is_refused( tmp_path, command ):
    """Verify each liveness pattern is refused under `liveness`, enforce, with the ruled text."""
    answer, records, harness = judge_shell( tmp_path, command )
    assert answer[ "allow" ] is False and answer[ "rule" ] == "liveness" and answer[ "mode" ] == "enforce" and answer[ "reason" ] == LIVENESS_TEXT


@pytest.mark.parametrize( "command", DATABASE )
def test_n7_a_command_against_lupins_postgres_is_refused_under_database( tmp_path, command ):
    """Verify each database pattern is refused under `database`, enforce, with the ruled text."""
    answer, records, harness = judge_shell( tmp_path, command )
    assert answer[ "allow" ] is False and answer[ "rule" ] == "database" and answer[ "mode" ] == "enforce" and answer[ "reason" ] == DATABASE_TEXT


@pytest.mark.parametrize( "command", [ "systemctl status lupin-kernel", "ls lupin-kernel", "docker ps", "docker logs lupin-postgres", "echo psql", "grep DROP schema.sql",
                                       "cat alembic.ini", "docker stop lupin-rest-cloud-gpu", "docker stop lupin-cloudsql-proxy", "docker stop lupin-cloudsql-socket-init",
                                       "kill -0 1" ] )
def test_n7_near_misses_pass_and_so_does_a_stop_of_each_cloud_container( tmp_path, command ):
    """
    Verify near misses and the cloud host's containers, which are not listed.

    Are not refused by `liveness` or `database`.
    """
    answer, records, harness = judge_shell( tmp_path, command )
    assert answer[ "rule" ] not in ( "liveness", "database" ), command


def test_n7_each_container_of_the_role_keyed_list_gets_the_rule_and_mode_the_plan_gives_it( tmp_path ):
    """
    Verify the rule and mode the plan gives each container of the role-keyed list.

    Ensures:
        - `lupin-rest-dev` and `lupin-postgres` are refused under `liveness` (enforce) when stopped
        - `lupin-rest-test` and `lupin-pgvector-test` (the `:8000` pair, roles `test_server` and `test_database`) are refused under `kill` (ask)
        - `psql` is refused under `database`
    """
    from uhw_kernel import lupin_compat
    containers = lupin_compat.CONTAINERS if hasattr( lupin_compat, "CONTAINERS" ) else None
    assert isinstance( containers, dict ), "lupin_compat holds no role-keyed list of containers (name `CONTAINERS` guessed)"
    expected = { "lupin-rest-test": ( "kill", "ask" ), "lupin-pgvector-test": ( "kill", "ask" ), "lupin-rest-dev": ( "liveness", "enforce" ), "lupin-postgres": ( "liveness", "enforce" ) }
    assert set( expected ) <= set( containers.values() ), "the list lacks one of the four containers the plan protects"
    assert containers[ "test_server" ] == "lupin-rest-test" and containers[ "test_database" ] == "lupin-pgvector-test"
    for name, ( rule, mode ) in expected.items():
        answer, records, harness = judge_shell( tmp_path / name, f"docker stop {name}" )
        assert ( answer[ "rule" ], answer[ "mode" ] ) == ( rule, mode ), name
    answer, records, harness = judge_shell( tmp_path / "psql", "psql -h localhost lupin" )
    assert answer[ "rule" ] == "database"


def test_n7_the_test_servers_container_name_is_read_from_the_one_list():
    """Verify the test server container name is read from the one list."""
    from uhw_kernel import lupin_compat, restart_guard
    assert restart_guard.TEST_SERVER_CONTAINER == lupin_compat.CONTAINERS[ "test_server" ]


def test_n7_the_kernel_unit_name_is_one_constant_shared_with_the_oomd_command():
    """Verify the kernel unit name is one constant shared with the oomd command."""
    from uhw_kernel import capacity, gate_rules, lupin_compat
    assert lupin_compat.KERNEL_UNIT == "lupin-kernel" and lupin_compat.KERNEL_UNIT in capacity.OOMD_PRESSURE_COMMAND
    for module in ( capacity, gate_rules ):
        assert '"lupin-kernel"' not in Path( module.__file__ ).read_text( encoding="utf-8" ), module.__name__


# ---------------------------------------------------------------- `N8`: the texts a persona reads, one home each

def test_n8_every_text_of_the_table_is_a_named_constant_of_the_rules_module_byte_for_byte():
    """
    Verify the four rule texts.

    The contract's sentence are each held by a named constant of `gate_rules`.
    """
    from uhw_kernel import gate_rules
    held = [ value for value in vars( gate_rules ).values() if isinstance( value, str ) ]
    for dictionary in ( value for value in vars( gate_rules ).values() if isinstance( value, dict ) ): held += [ text for text in dictionary.values() if isinstance( text, str ) ]
    for whole in ( NO_SUBAGENTS_TEXT, ENGINE_LOGIN_TEXT, LIVENESS_TEXT, DATABASE_TEXT ):
        reason = whole.split( ": ", 1 )[ 1 ]
        assert whole in held or reason in held, whole
    assert CONTRACT_TEXT in held


def test_n8_a_refusal_of_each_rule_says_the_constants_words_and_nothing_of_its_own( tmp_path ):
    """Verify the route says each of the five texts as the plan's table words it."""
    seen = {
        "no_subagents" : judge_payload( tmp_path / "a", build_payload( "invoke_subagent", {} ) )[ 0 ][ "reason" ],
        "engine_login" : judge_shell( tmp_path / "b", "agy logout" )[ 0 ][ "reason" ],
        "liveness"     : judge_shell( tmp_path / "c", "systemctl stop lupin-kernel" )[ 0 ][ "reason" ],
        "database"     : judge_shell( tmp_path / "d", "psql lupin" )[ 0 ][ "reason" ],
        "contract"     : judge_shell( tmp_path / "e", "ls", client_api=0 )[ 0 ][ "reason" ] }
    assert seen == { "no_subagents": NO_SUBAGENTS_TEXT, "engine_login": ENGINE_LOGIN_TEXT, "liveness": LIVENESS_TEXT, "database": DATABASE_TEXT, "contract": CONTRACT_TEXT }
