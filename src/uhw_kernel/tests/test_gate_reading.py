"""
The bounds, the rules' call, a call's table and the deciding pass: TG-Rules-6 and 7.
"""
import asyncio
import builtins
import os
import subprocess
import threading
from types import SimpleNamespace

import pytest

from uhw_kernel import gate, gate_reader, gate_reading, gate_rules
from uhw_kernel.tests.gate_route_support import GateHarness, build_shell_payload

HOME, FOLDER = "/home/persona", "/w"
ROW = SimpleNamespace( persona_id="p1", role="implementer", engine="agy", client_api=1, workspace=FOLDER, project="x", cgroup_path=None, boxed=False )
Match = gate_reader.RuleMatch


def read_fake( line, folder, home ):
    """Stand in for the trust gate's reader: one act per `;`."""
    return [ gate_reader.Act( part.strip(), tuple( part.split() ), ( part.split()[ 0 ], ), (), (), "", folder ) for part in line.split( ";" ) if part.strip() ]


def build_reading( match_acts=lambda acts, bounds: [], read_acts=read_fake, cap=65536, records=None, cards=None ):
    """Build a `GateReading` at `acts` on a fake trust gate."""
    trust = SimpleNamespace( read_acts=read_acts, match_acts=match_acts )
    records, cards = [] if records is None else records, [] if cards is None else cards
    return gate_reading.GateReading( "acts", trust, cap, HOME, "~/k.key", lambda row: "/main", lambda kind, data: records.append( ( kind, data ) ), cards.append )


def build_call( command, name="run_command", with_acts=False ):
    """Build a call of one command line, by default with no acts."""
    key = { "run_command": "CommandLine" }[ name ]
    return gate_rules.build_gate_call( "agy", name, { key: command }, FOLDER, with_acts=with_acts )


def build_typed_call( text ):
    """Build a call that sends text to a running command."""
    return gate_rules.build_gate_call( "agy", "manage_task", { "Action": "send_input", "TaskId": "t1", "Input": text }, FOLDER, with_acts=False )


def judge( reading, call ):
    """Judge one call and give ( call, matches )."""
    return asyncio.run( reading.judge_call( call, ROW ) )


def build_rules():
    """Return the start's rules."""
    return gate_rules.build_rules( HOME, "~/k.key", "http://localhost:8000", "/s.sock", 1 )


def decide_with( matches, command="ls", store=None ):
    """Decide one command with the trust gate's matches in the table."""
    call = build_call( command, with_acts=True )
    return gate.decide( gate_rules.build_call_table( build_rules(), call, matches, store ), call, ROW )


# the bounds

def test_the_bounds_hold_the_rows_values_and_the_key_file_as_written():
    """Six values from the row and the caller."""
    bounds = gate_reader.build_persona_bounds( ROW, HOME, "~/.lupin/k", "/main" )
    assert ( bounds.persona_id, bounds.role, bounds.worktree, bounds.main_checkout, bounds.home, bounds.key_file ) == ( "p1", "implementer", FOLDER, "/main", HOME, "~/.lupin/k" )


def build_checkout( folder, head ):
    """Make a normal checkout folder whose `.git/HEAD` reads `head`."""
    ( folder / ".git" ).mkdir( parents=True )
    ( folder / ".git" / "HEAD" ).write_text( head )
    return str( folder )


def build_linked_tree( folder, head, pointer ):
    """Make a linked tree: a `.git` file reading `pointer`, and the folder it names, with `head`."""
    folder.mkdir( parents=True )
    ( folder / ".git" ).write_text( pointer )
    return str( folder )


def test_building_the_bounds_reads_nothing_and_each_function_reads_when_called( tmp_path, monkeypatch ):
    """Nothing is read at the build; processes and branch are read on the call, with no program."""
    def refuse( *a, **k ):
        """Fail if anything is read."""
        raise AssertionError( "read at build" )
    monkeypatch.setattr( subprocess, "run", refuse )
    monkeypatch.setattr( builtins, "open", refuse )
    asked = []
    main  = tmp_path / "main"
    ( main / ".git" / "worktrees" / "p1" ).mkdir( parents=True )
    texts = { "/g/cgroup.procs": "12\n34\n", f"{FOLDER}/.git": f"gitdir: {main}/.git/worktrees/p1\n", "HEAD": "ref: refs/heads/wip\n" }
    row    = SimpleNamespace( **{ **vars( ROW ), "cgroup_path": "/g" } )
    bounds = gate_reader.build_persona_bounds( row, HOME, "k", str( main ), read_text=lambda path, folder=None: asked.append( path ) or texts[ path ] )
    assert asked == []
    assert bounds.list_own_processes() == [ 12, 34 ] and bounds.find_branch() == "wip"
    assert asked == [ "/g/cgroup.procs", f"{FOLDER}/.git", "HEAD" ]


def test_the_branch_of_a_normal_checkout_is_read_from_its_git_folder_and_no_program_is_started( tmp_path, monkeypatch ):
    """TG-Git-1: a `.git` folder; a branch name keeps its slashes."""
    monkeypatch.setattr( subprocess, "run", lambda *a, **k: pytest.fail( "a program was started" ) )
    row = SimpleNamespace( **{ **vars( ROW ), "workspace": build_checkout( tmp_path / "a", "ref: refs/heads/wip/one\n" ) } )
    assert gate_reader.build_persona_bounds( row, HOME, "k", "/main" ).find_branch() == "wip/one"


def build_admin( main, head, name="p1" ):
    """Ensures: the git folder a linked tree names is under the main `.git/worktrees/`."""
    folder = main / ".git" / "worktrees" / name
    folder.mkdir( parents=True )
    ( folder / "HEAD" ).write_text( head )
    return folder


def find_branch_of( workspace, main ):
    """Ensures: the branch the bounds of this workspace find."""
    row = SimpleNamespace( **{ **vars( ROW ), "workspace": str( workspace ) } )
    return gate_reader.build_persona_bounds( row, HOME, "k", str( main ) ).find_branch()


def test_the_branch_of_a_linked_tree_follows_the_git_file_absolute_or_relative( tmp_path, monkeypatch ):
    """TG-Git-2: `gitdir:` as an absolute path and as a path relative to the workspace."""
    monkeypatch.setattr( subprocess, "run", lambda *a, **k: pytest.fail( "a program was started" ) )
    admin    = build_admin( tmp_path / "main", "ref: refs/heads/linked\n" )
    absolute = build_linked_tree( tmp_path / "t1", "", f"gitdir: {admin}\n" )
    relative = build_linked_tree( tmp_path / "t2", "", "gitdir: ../main/.git/worktrees/p1\n" )
    for workspace in ( absolute, relative ):
        assert find_branch_of( workspace, tmp_path / "main" ) == "linked"


OUTSIDE = ( "elsewhere", "climbing", "the folder itself", "a link out", "another checkout", "a sibling of worktrees" )


@pytest.mark.parametrize( "case", OUTSIDE )
def test_a_gitdir_outside_the_main_checkouts_worktrees_is_refused_and_not_quoted( tmp_path, case ):
    """Ensures: part 9; nothing of what the `.git` file holds is in the error."""
    build_admin( tmp_path / "main", "ref: refs/heads/linked\n" )
    secret = tmp_path / "made-up-secret"
    secret.mkdir()
    ( secret / "HEAD" ).write_text( "ref: refs/heads/stolen\n" )
    os.symlink( secret, tmp_path / "main" / ".git" / "worktrees" / "made-up-secret-link" )
    sibling = tmp_path / "main" / ".git" / "worktrees-evil" / "made-up-secret"     # its path starts as `worktrees` does
    sibling.mkdir( parents=True )
    ( sibling / "HEAD" ).write_text( "ref: refs/heads/stolen\n" )
    pointer = {
        "elsewhere"              : str( secret ),
        "climbing"               : f"{tmp_path}/main/.git/worktrees/../../../made-up-secret",
        "the folder itself"      : f"{tmp_path}/main/.git/worktrees",
        "a link out"             : f"{tmp_path}/main/.git/worktrees/made-up-secret-link",
        "another checkout"       : str( build_admin( tmp_path / "made-up-secret-checkout", "ref: refs/heads/other\n" ) ),
        "a sibling of worktrees" : str( sibling ),
    }[ case ]
    tree = build_linked_tree( tmp_path / "t", "", f"gitdir: {pointer}\n" )
    with pytest.raises( RuntimeError ) as caught: find_branch_of( tree, tmp_path / "main" )
    assert "made-up-secret" not in str( caught.value ) and "worktrees/.." not in str( caught.value )


@pytest.mark.parametrize( "case", ( "a link to a file", "a link to a folder", "a pipe" ) )
def test_a_git_entry_that_is_a_link_or_a_pipe_is_refused( tmp_path, case ):
    """Ensures: `.git` is read as the mandates files are."""
    admin = build_admin( tmp_path / "main", "ref: refs/heads/linked\n" )
    tree  = tmp_path / "t"
    tree.mkdir()
    ( tmp_path / "pointer" ).write_text( f"gitdir: {admin}\n" )
    ( tmp_path / "real" / ".git" ).mkdir( parents=True )
    ( tmp_path / "real" / ".git" / "HEAD" ).write_text( "ref: refs/heads/other\n" )
    if case == "a link to a file": os.symlink( tmp_path / "pointer", tree / ".git" )
    elif case == "a link to a folder": os.symlink( tmp_path / "real" / ".git", tree / ".git" )
    else: os.mkfifo( tree / ".git" )
    with pytest.raises( RuntimeError ): find_branch_of( tree, tmp_path / "main" )


@pytest.mark.parametrize( "case", ( "link", "pipe", "folder" ) )
@pytest.mark.parametrize( "kind", ( "normal", "linked" ) )
def test_a_head_that_is_no_plain_file_is_refused( tmp_path, kind, case ):
    """Ensures: `HEAD` is read as the mandates files are, in both forms of a tree."""
    if kind == "normal":
        tree = tmp_path / "t"
        build_checkout( tree, "" )
        head = tree / ".git" / "HEAD"
    else:
        head = build_admin( tmp_path / "main", "" ) / "HEAD"
        tree = build_linked_tree( tmp_path / "t", "", f"gitdir: {head.parent}\n" )
    head.unlink()
    ( tmp_path / "key" ).write_text( "ref: refs/heads/stolen\n" )
    if case == "link": os.symlink( tmp_path / "key", head )
    elif case == "pipe": os.mkfifo( head )
    else: head.mkdir()
    with pytest.raises( RuntimeError ): find_branch_of( tree, tmp_path / "main" )


@pytest.mark.parametrize( "case", ( "a second name", "over 1 MiB" ) )
@pytest.mark.parametrize( "name", ( ".git", "a normal HEAD", "a linked HEAD" ) )
def test_a_git_file_with_a_second_name_or_over_one_mebibyte_is_refused( tmp_path, name, case ):
    """Ensures: `.git` and `HEAD` are held to the mandates files' two limits."""
    if name == "a normal HEAD":
        tree = tmp_path / "t"
        build_checkout( tree, "ref: refs/heads/wip\n" )
        target = tree / ".git" / "HEAD"
    else:
        admin  = build_admin( tmp_path / "main", "ref: refs/heads/wip\n" )
        tree   = build_linked_tree( tmp_path / "t", "", f"gitdir: {admin}\n" )
        target = tmp_path / "t" / ".git" if name == ".git" else admin / "HEAD"
    assert find_branch_of( tree, tmp_path / "main" ) == "wip"
    if case == "a second name": os.link( target, tmp_path / "second" )
    else: target.write_text( target.read_text() + " " * 1_048_576 )
    with pytest.raises( RuntimeError, match="second name" if case == "a second name" else "larger than 1 MiB" ):
        find_branch_of( tree, tmp_path / "main" )


@pytest.mark.parametrize( "pointer, head", (
    ( b"made-up-secret\n", None ), ( b"made-up-secret\xff", None ), ( b"gitdir: made-up-secret\x00\n", None ),
    ( None, b"made-up-secret\n" ), ( None, b"made-up-secret\xff" ) ) )
def test_no_error_quotes_what_was_read( tmp_path, pointer, head ):
    """Ensures: neither file's content is in the error, and no chained error holds it."""
    tree = tmp_path / "t"
    ( tree if head is None else tree / ".git" ).mkdir( parents=True )
    if head is None: ( tree / ".git" ).write_bytes( pointer )
    else: ( tree / ".git" / "HEAD" ).write_bytes( head )
    with pytest.raises( RuntimeError ) as caught: find_branch_of( tree, tmp_path / "main" )
    assert "made-up-secret" not in str( caught.value ) and caught.value.__cause__ is None


def test_a_detached_head_gives_none_and_a_ref_outside_heads_gives_its_text( tmp_path ):
    """TG-Git-3: a bare commit is None; `ref: refs/remotes/o/x` gives `refs/remotes/o/x`."""
    detached = SimpleNamespace( **{ **vars( ROW ), "workspace": build_checkout( tmp_path / "d", "0123456789abcdef0123456789abcdef01234567\n" ) } )
    other    = SimpleNamespace( **{ **vars( ROW ), "workspace": build_checkout( tmp_path / "o", "ref: refs/remotes/o/x\n" ) } )
    assert gate_reader.build_persona_bounds( detached, HOME, "k", "/main" ).find_branch() is None
    assert gate_reader.build_persona_bounds( other, HOME, "k", "/main" ).find_branch() == "refs/remotes/o/x"


def test_a_missing_or_malformed_git_or_head_raises_runtime_error( tmp_path ):
    """TG-Git-4: no `.git`, a `.git` naming no folder, no HEAD, or a HEAD of neither form raises."""
    ( tmp_path / "bare" ).mkdir()
    ( tmp_path / "nohead" / ".git" ).mkdir( parents=True )
    bad_pointer = build_linked_tree( tmp_path / "pointer", "", "nonsense\n" )
    bad_head    = build_checkout( tmp_path / "head", "what is this\n" )
    for workspace in ( str( tmp_path / "bare" ), str( tmp_path / "nohead" ), bad_pointer, bad_head ):
        row = SimpleNamespace( **{ **vars( ROW ), "workspace": workspace } )
        with pytest.raises( RuntimeError ): gate_reader.build_persona_bounds( row, HOME, "k", "/main" ).find_branch()


def test_no_scope_gives_no_processes():
    """A row with no control group has no processes to list."""
    bounds = gate_reader.build_persona_bounds( ROW, HOME, "k", "/main" )
    assert bounds.list_own_processes() is None


# the rules' call

def call_once( match_acts, seconds=1.0 ):
    """Run one guarded rules' call."""
    async def run():
        """Run the guarded calls on the loop."""
        return await gate_reader.call_rules( match_acts, [], None, gate_reader.GuardPool( 4, "t" ), seconds )
    return asyncio.run( run() )


def test_a_good_answer_passes_through():
    """A list of matches with known modes, another package's record among them."""
    assert call_once( lambda a, b: [ Match( "history", "ask", "x", ( "history", ) ) ] ) == [ Match( "history", "ask", "x", ( "history", ) ) ]


@pytest.mark.parametrize( "function, word", [ ( lambda a, b: 1 / 0, "ZeroDivisionError" ), ( lambda a, b: None, gate_reader.NO_MATCHES ),
                                             ( lambda a, b: [ Match( "x", "warn", "y", None ) ], gate_reader.NO_MATCHES ), ( lambda a, b: [ ( "x", ) ], gate_reader.NO_MATCHES ) ] )
def test_a_failed_function_gives_gate_rules_failed_in_enforce( function, word ):
    """A raise, a wrong return and an unknown mode refuse under `gate_rules_failed`."""
    found = call_once( function )
    assert [ ( match.rule, match.mode ) for match in found ] == [ ( "gate_rules_failed", "enforce" ) ]
    assert word in found[ 0 ].text and "do not rephrase it: tell your manager" in found[ 0 ].text


def test_a_late_function_gives_gate_rules_failed():
    """The budget's end refuses."""
    release = threading.Event()
    found = call_once( lambda a, b: release.wait(), seconds=0.05 )
    release.set()
    assert gate_reader.LATE_RULES in found[ 0 ].text


# the table of a call

def test_matches_are_read_after_the_kernels_rules_of_their_mode():
    """A kernel rule's text wins; a trust match decides where no kernel rule does."""
    failed = gate_reader.build_failed_match( "x" )
    assert decide_with( [ failed ], "psql -h x" ).rule == "database"
    assert decide_with( [ failed ], "ls" ).reason == f"gate_rules_failed: {failed.text}"
    assert decide_with( [ Match( "opaque", "enforce", "no", None ) ] ).reason == "opaque: no"
    observed = decide_with( [ Match( "credential_print", "observe", "note", None ) ] )
    assert ( observed.allowed, observed.reason ) == ( True, "credential_print: note" )


def test_each_match_keeps_its_own_text_and_key():
    """Two matches of different rules, each bound when its rule is made."""
    matches = [ Match( "history", "ask", "first", ( "history", "a" ) ), Match( "other", "ask", "second", ( "other", "b" ) ) ]
    table   = gate_rules.build_call_table( [], build_call( "ls", with_acts=True ), matches, store=object() )
    assert [ rule.match( None, ROW ) for rule in table ] == [ "first", "second" ]
    keys = [ cell.cell_contents for rule in table for cell in rule.consult.__closure__ if callable( cell.cell_contents ) ]
    assert [ find( None, ROW ) for find in keys ] == [ ( "history", "a" ), ( "other", "b" ) ]


def test_an_ask_match_with_no_store_refuses_plainly_and_with_one_opens_a_ticket():
    """The kernel's own sentence; with a store the ticket carries the match's key."""
    ask = [ Match( "history", "ask", "history rewrite", ( "history", FOLDER, "rebase", "main" ) ) ]
    assert decide_with( ask ).reason == f"history: {gate.NO_STORE_REASON}"
    opened = []

    class Store:
        """A ticket store that keeps what it opens."""
        def find( self, persona_id, rule, key ):
            """Find no ticket."""
            return None

        def open( self, persona_id, rule, key, question ):
            """Open a ticket."""
            opened.append( ( persona_id, rule, key ) )
            return gate_rules.Ticket( "t-1", "pending" )

        def has_open_ticket( self, persona_id ):
            """Say whether the persona has a ticket."""
            return any( entry[ 0 ] == persona_id for entry in opened )

    store = Store()
    assert decide_with( ask, store=store ).ticket == "t-1" and opened == [ ( "p1", "history", ask[ 0 ].key ) ]
    assert store.has_open_ticket( "p1" )


def test_a_call_with_a_command_and_no_acts_is_refused():
    """The kernel's own mistake fails closed."""
    call = build_call( "ls" )
    decision = gate.decide( gate_rules.build_call_table( build_rules(), call, [] ), call, ROW )
    assert ( decision.allowed, decision.rule ) == ( False, "gate_rules_failed" )


# the deciding pass

def test_match_acts_is_called_once_for_each_line_and_a_repeated_rule_keeps_its_first():
    """Both shapes, a command and typed text; a rule named for two lines is kept once."""
    seen = []
    def match_acts( acts, bounds ):
        """Note the lines given and match history."""
        seen.append( [ act.text for act in acts ] )
        return [ Match( "history", "ask", f"line {len( seen )}", ( "history", ) ) ]
    reading = build_reading( match_acts )
    for call, line in ( ( build_call( "ls; pwd" ), [ "ls", "pwd" ] ), ( build_typed_call( "whoami" ), [ "whoami" ] ) ):
        del seen[ : ]
        judged, matches = judge( reading, call )
        assert seen == [ line ] and [ act.text for act in judged.acts[ 0 ] ] == line and matches[ 0 ].text == "line 1"
    assert gate_reader.join_matches( [ [ Match( "a", "enforce", "one", None ) ], [ Match( "a", "enforce", "two", None ), Match( "b", "enforce", "x", None ) ] ] ) == [
        Match( "a", "enforce", "one", None ), Match( "b", "enforce", "x", None ) ]


def test_a_line_over_the_cap_is_one_opaque_act_and_the_reader_is_not_called():
    """A line at the cap is read; one byte over is opaque with the reason."""
    read = []
    reading = build_reading( read_acts=lambda *a: read.append( a ) or read_fake( *a ), cap=8 )
    judge( reading, build_call( "ls abcde" ) )
    judged, _ = judge( reading, build_call( "ls abcdef" ) )
    assert len( read ) == 1 and [ act.opaque for act in judged.acts[ 0 ] ] == [ "the command line is longer than 8 bytes" ]


def test_a_late_reader_gives_the_opaque_act_and_the_rules_are_not_called( monkeypatch ):
    """A line past the budget is one opaque act, refused as the gate's own failure."""
    monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 0.1 )
    release, matched = threading.Event(), []
    reading = build_reading( lambda a, b: matched.append( a ) or [], read_acts=lambda *a: release.wait() )
    judged, matches = judge( reading, build_call( "ls" ) )
    release.set()
    assert [ act.opaque for act in judged.acts[ 0 ] ] == [ gate_reader.LATE_READER ] and matched == []
    assert [ ( match.rule, match.mode ) for match in matches ] == [ ( "gate_rules_failed", "enforce" ) ] and gate_reader.NOT_ASKED in matches[ 0 ].text


def test_the_budget_is_one_for_every_line( monkeypatch ):
    """The second line of a call whose first spends the budget is not read."""
    monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 0.1 )
    release, read = threading.Event(), []
    def read_acts( line, folder, home ):
        """Note the line, then hang."""
        read.append( line )
        release.wait()
    reading = build_reading( read_acts=read_acts )
    call = gate_rules.GateCall( "agy", "run_command", "run_command", False,
                                tuple( { "shape": "shell", "tool": "run_command", "arguments": { "command": line, "cwd": None } } for line in ( "first", "second" ) ) )
    judged, _ = judge( reading, call )
    release.set()
    assert read == [ "first" ] and [ acts[ 0 ].opaque for acts in judged.acts ] == [ gate_reader.LATE_READER ] * 2


def test_a_slow_match_acts_within_the_budget_refuses( monkeypatch ):
    """A fast reader and a slow function: the budget ends in the rules."""
    monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 0.1 )
    release = threading.Event()
    _, matches = judge( build_reading( lambda a, b: release.wait() ), build_call( "ls" ) )
    release.set()
    assert [ match.rule for match in matches ] == [ "gate_rules_failed" ]


def test_a_stuck_pool_is_told_once_with_one_card_and_refuses_the_rules( monkeypatch ):
    """Four held workers: an opaque act, `gate_rules_failed`, one record and one card."""
    monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 0.05 )
    release, records, cards = threading.Event(), [], []
    reading = build_reading( read_acts=lambda *a: release.wait(), records=records, cards=cards )

    async def run():
        """Hold the four workers, then judge two more calls."""
        for _ in range( 4 ): await reading.judge_call( build_call( "ls" ), ROW )
        monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 3 )
        began = asyncio.get_running_loop().time()
        found = [ await reading.judge_call( build_call( "ls" ), ROW ) for _ in range( 2 ) ]
        return found, asyncio.get_running_loop().time() - began

    found, took = asyncio.run( run() )
    release.set()
    judged, matches = found[ 0 ]
    assert took < 1 and [ act.opaque for act in judged.acts[ 0 ] ] == [ gate_reader.LATE_READER ] and [ match.rule for match in matches ] == [ "gate_rules_failed" ]
    assert records == [ ( "gate.reader_stuck", { "workers": 4 } ) ]
    assert cards == [ { "message": "The tool gate's reader is stuck. Every shell command is refused until the kernel is restarted.", "priority": "high", "type": "alert" } ]


# the route

def post( tmp_path, monkeypatch, reading, command ):
    """Post one shell call to a harness whose gate reads by `reading`."""
    monkeypatch.setenv( "HOME", str( tmp_path ) )
    harness = GateHarness( tmp_path )
    harness.services.gate_reading = reading
    return asyncio.run( harness.post_gate( build_shell_payload( command ) ) ).json()


def test_under_acts_the_route_decides_with_the_trust_gates_matches( tmp_path, monkeypatch ):
    """The match of the fake refuses the call with its rule's name."""
    reply = post( tmp_path, monkeypatch, build_reading( lambda a, b: [ Match( "opaque", "enforce", "no", None ) ] ), "ls" )
    assert ( reply[ "allow" ], reply[ "rule" ], reply[ "reason" ] ) == ( False, "opaque", "opaque: no" )


def test_a_call_the_first_rules_refuse_is_still_matched_once_for_each_line( tmp_path, monkeypatch ):
    """The contract's rule refuses old tools, and `match_acts` was still called for the line."""
    monkeypatch.setenv( "HOME", str( tmp_path ) )
    seen    = []
    harness = GateHarness( tmp_path, client_api=0 )
    harness.services.gate_reading = build_reading( lambda a, b: seen.append( a ) or [] )
    reply = asyncio.run( harness.post_gate( build_shell_payload( "ls" ) ) ).json()
    assert reply[ "rule" ] == "contract" and len( seen ) == 1


# the table under each setting

def test_the_table_under_each_reader():
    """Eleven rules under `strings`; under `acts` the three stood-in line rules leave."""
    strings = [ rule.name for rule in build_rules() ]
    acts    = [ rule.name for rule in gate_rules.build_rules( HOME, "~/k.key", "http://localhost:8000", "/s.sock", 1, decides="acts" ) ]
    assert len( strings ) == 11
    assert acts == [ "contract", "unknown_builtin_tool", "no_subagents", "engine_login", "credential_read", "liveness", "database", "kill", "direct_call" ]
    assert gate_rules.list_line_rules( "strings" )[ 1 ] is False and gate_rules.list_line_rules( "acts" )[ 1 ] is True


def test_under_acts_the_key_file_rule_judges_a_file_read_and_no_command_line():
    """The file-reading tool is still refused; a command line is the trust gate's."""
    table = gate_rules.build_rules( HOME, "~/k.key", "http://localhost:8000", "/s.sock", 1, decides="acts" )
    read  = gate_rules.build_gate_call( "agy", "view_file", { "AbsolutePath": f"{HOME}/.ssh/id" }, FOLDER )
    assert gate.decide( table, read, ROW ).rule == "credential_read"
    assert gate.decide( table, build_call( f"cat {HOME}/.ssh/id", with_acts=True ), ROW ).allowed


# the witness

def build_witnessed( tmp_path, monkeypatch, setting="observe", match_acts=lambda acts, bounds: [], read_acts=read_fake, cap=65536 ):
    """Build a harness whose gate runs a witness, and the fake's calls."""
    monkeypatch.setenv( "HOME", str( tmp_path ) )
    harness = GateHarness( tmp_path )
    trust   = SimpleNamespace( read_acts=read_acts, match_acts=match_acts )
    other   = build_rules() if setting == "acts" else gate_rules.build_rules( HOME, "~/k.key", "http://localhost:8000", "/s.sock", 1, decides="acts" )
    reading = gate_reading.GateReading( setting, trust, cap, HOME, "~/k.key", lambda row: "/main", harness.write_kernel, harness.cards.append, other, harness.write_persona )
    harness.services.gate_reading = reading
    if setting == "acts": harness.services.gate_rules = gate_rules.build_rules( HOME, "~/k.key", "http://localhost:8000", "/s.sock", 1, decides="acts" )
    return harness, reading


def post_and_finish( harness, reading, command="ls" ):
    """Post a call, wait for its witness, and give ( reply, disagreements, records )."""
    async def run():
        """Post and let the witness end."""
        reply = ( await harness.post_gate( build_shell_payload( command ) ) ).json()
        await asyncio.gather( *reading.witness_tasks )
        return reply
    reply = asyncio.run( run() )
    return reply, harness.of_kind( "gate.reader_disagreement" ), harness.of_kind()


def test_agreement_writes_nothing( tmp_path, monkeypatch ):
    """The same verdict, no record."""
    reply, found, _ = post_and_finish( *build_witnessed( tmp_path, monkeypatch ) )
    assert reply[ "allow" ] and found == []


def test_a_difference_of_rule_is_recorded_with_the_call_and_no_text( tmp_path, monkeypatch ):
    """A note only the act side makes; the record shares `call_id` and holds no command."""
    harness, reading = build_witnessed( tmp_path, monkeypatch, match_acts=lambda a, b: [ Match( "credential_print", "observe", "n", None ) ] )
    reply, found, records = post_and_finish( harness, reading, "echo secret-marker" )
    ( _, data ), = found
    assert reply[ "allow" ] and ( data[ "decided_rule" ], data[ "witness_rule" ], data[ "decided_mode" ], data[ "witness_mode" ] ) == ( None, "credential_print", "allow", "observe" )
    assert data[ "call_id" ] == records[ 0 ][ 1 ][ "call_id" ] and data[ "args_sha256" ] == records[ 0 ][ 1 ][ "args_sha256" ]
    assert "secret-marker" not in repr( data )


def test_a_difference_of_mode_is_recorded_and_the_same_verdict_with_other_text_is_not():
    """Only the rule and its mode are compared."""
    assert gate_reader.find_witness_difference( ( "a", "enforce" ), ( "a", "ask" ) ) is not None
    assert gate_reader.find_witness_difference( ( "a", "enforce" ), ( "a", "enforce" ) ) is None
    assert gate_reader.find_witness_difference( ( None, "allow" ), ( "a", "observe" ) ) is not None


@pytest.mark.parametrize( "keywords, word", [ ( { "read_acts": lambda *a: 1 / 0 }, "ZeroDivisionError" ), ( { "read_acts": lambda *a: None }, gate_reader.NO_ACTS ),
                                              ( { "match_acts": lambda *a: None }, gate_reader.NO_MATCHES ), ( { "cap": 1 }, "longer than 1 bytes" ) ] )
def test_a_failed_witness_is_recorded_and_changes_nothing( tmp_path, monkeypatch, keywords, word ):
    """A raise, a wrong return and a line over the cap; the verdict stands."""
    reply, found, _ = post_and_finish( *build_witnessed( tmp_path, monkeypatch, **keywords ) )
    assert reply[ "allow" ] and len( found ) == 1 and word in found[ 0 ][ 1 ][ "failure" ] and "witness_rule" not in found[ 0 ][ 1 ]


def test_a_late_witness_and_a_full_pool_are_failed_witnesses( tmp_path, monkeypatch ):
    """Two hung calls hold the pool: a third is late at once; deciding is unaffected."""
    monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 0.05 )
    release = threading.Event()
    harness, reading = build_witnessed( tmp_path, monkeypatch, read_acts=lambda *a: release.wait() )

    async def run():
        """Hang two witnesses, then post two more calls."""
        for _ in range( 2 ): await harness.post_gate( build_shell_payload( "ls" ) )
        await asyncio.gather( *reading.witness_tasks )
        monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 3 )
        began = asyncio.get_running_loop().time()
        reply = ( await harness.post_gate( build_shell_payload( "ls" ) ) ).json()
        await asyncio.gather( *reading.witness_tasks )
        return reply, asyncio.get_running_loop().time() - began

    reply, took = asyncio.run( run() )
    release.set()
    failures = [ data[ "failure" ] for _, data in harness.of_kind( "gate.reader_disagreement" ) ]
    assert reply[ "allow" ] and took < 1 and failures == [ gate_reading.LATE_WITNESS ] * 3


def test_the_witness_does_not_delay_the_answer( tmp_path, monkeypatch ):
    """The reply is given while the witness still hangs."""
    release = threading.Event()
    harness, reading = build_witnessed( tmp_path, monkeypatch, read_acts=lambda *a: release.wait() )

    async def run():
        """Post, look at the witness, then free it."""
        reply = ( await harness.post_gate( build_shell_payload( "ls" ) ) ).json()
        pending = [ task for task in reading.witness_tasks if not task.done() ]
        release.set()
        await asyncio.gather( *reading.witness_tasks )
        return reply, len( pending )

    assert asyncio.run( run() )[ 1 ] == 1


def test_under_observe_match_acts_is_not_called_before_the_reply( tmp_path, monkeypatch ):
    """The witness's work follows the reply."""
    order = []
    harness, reading = build_witnessed( tmp_path, monkeypatch, match_acts=lambda a, b: order.append( "match" ) or [] )
    seen  = harness.services.write_persona_record

    def write( persona_id, kind, data ):
        """Note when the call's record is written."""
        order.append( kind )
        return seen( persona_id, kind, data )

    harness.services.write_persona_record = write
    post_and_finish( harness, reading )
    assert order == [ "gate.allow", "match" ]


def test_under_observe_a_function_that_raises_refuses_nothing( tmp_path, monkeypatch ):
    """The verdict is today's and the failure is recorded."""
    reply, found, _ = post_and_finish( *build_witnessed( tmp_path, monkeypatch, match_acts=lambda a, b: 1 / 0 ) )
    assert reply[ "allow" ] and len( found ) == 1


def test_under_acts_the_witness_is_the_strings_gate_and_calls_no_match_acts( tmp_path, monkeypatch ):
    """A rewrite the string table refuses is a difference; the fake is called once."""
    seen = []
    harness, reading = build_witnessed( tmp_path, monkeypatch, "acts", match_acts=lambda a, b: seen.append( a ) or [] )
    reply, found, _ = post_and_finish( harness, reading, "git rebase main" )
    assert reply[ "allow" ] and len( seen ) == 1 and found[ 0 ][ 1 ][ "witness_rule" ] == "history"


def test_the_witness_opens_no_ticket_and_settles_nothing( tmp_path, monkeypatch ):
    """A kill the witness refuses writes no second call record and settles nothing."""
    settled = []
    harness, reading = build_witnessed( tmp_path, monkeypatch, "acts" )

    async def settle( *a ):
        """Count the settlements."""
        settled.append( a )

    harness.services.settle_gate = settle
    _, found, records = post_and_finish( harness, reading, "git rebase main" )
    assert len( found ) == 1 and len( settled ) == 1 and [ kind for kind, _ in records ] == [ "gate.allow", "gate.reader_disagreement" ]


def test_under_observe_the_witness_reads_the_acts_table( tmp_path, monkeypatch ):
    """The kernel's `history` decides; the witness's table has no such rule."""
    reply, found, _ = post_and_finish( *build_witnessed( tmp_path, monkeypatch ), command="git rebase main" )
    assert reply[ "rule" ] == "history" and found[ 0 ][ 1 ][ "witness_rule" ] is None


def refuse_opaque( acts, bounds ):
    """Stand in for the trust gate's matcher: refuse an opaque act."""
    return [ Match( "opaque", "enforce", "n", None ) ] if any( act.opaque for act in acts ) else []


def test_under_observe_the_witness_judges_a_line_read_to_nothing_as_one_opaque_act( tmp_path, monkeypatch ):
    """
    Verify the witness gives a line the reader reads to nothing the verdict `acts` gives it.

    Ensures:
        - with a reader that returns `[]` for `>> ~/.bashrc` and a matcher that refuses an opaque act, the witness's verdict is that rule in its mode
        - one `gate.reader_disagreement` is written, carrying the witness's rule and mode
        - for a blank line nothing is written
    """
    harness, reading = build_witnessed( tmp_path, monkeypatch, match_acts=refuse_opaque, read_acts=lambda line, folder, home: [] )
    _, found, _ = post_and_finish( harness, reading, ">> ~/.bashrc" )
    assert len( found ) == 1 and ( found[ 0 ][ 1 ][ "witness_rule" ], found[ 0 ][ 1 ][ "witness_mode" ] ) == ( "opaque", "enforce" )
    harness, reading = build_witnessed( tmp_path / "blank", monkeypatch, match_acts=refuse_opaque, read_acts=lambda line, folder, home: [] )
    ( tmp_path / "blank" ).mkdir( exist_ok=True )
    _, found, _ = post_and_finish( harness, reading, "   " )
    assert found == []


def test_two_hung_witness_calls_leave_the_deciding_call_judged_as_ever():
    """The witness's pool is its own."""
    release = threading.Event()
    reading = build_reading()

    async def run():
        """Hold both witness workers, then decide one call."""
        for _ in range( 2 ):
            with pytest.raises( gate_reader.LateCall ): await reading.witnessing.run_call( release.wait, 0.05 )
        return await reading.judge_call( build_call( "ls" ), ROW )

    judged, matches = asyncio.run( run() )
    release.set()
    assert [ act.opaque for act in judged.acts[ 0 ] ] == [ "" ] and matches == []


def test_a_hung_reader_does_not_delay_a_post_on_the_loops_own_pool( monkeypatch ):
    """A call on the default pool, which the kernel's Lupin posts use, answers at once."""
    monkeypatch.setattr( gate_reading, "BUDGET_SECONDS", 1 )
    release = threading.Event()
    reading = build_reading( read_acts=lambda *a: release.wait() )

    async def run():
        """Time a default-pool call while the reader hangs."""
        judging = asyncio.ensure_future( reading.judge_call( build_call( "ls" ), ROW ) )
        await asyncio.sleep( 0.05 )
        began = asyncio.get_running_loop().time()
        await asyncio.to_thread( lambda: None )
        took = asyncio.get_running_loop().time() - began
        release.set()
        await judging
        return took

    assert asyncio.run( run() ) < 0.5


def test_the_same_allowed_verdict_from_another_rule_is_recorded( tmp_path, monkeypatch ):
    """One observe rule decides and another witnesses: both allow, and the rules differ."""
    harness, reading = build_witnessed( tmp_path, monkeypatch, match_acts=lambda a, b: [ Match( "another_note", "observe", "n", None ) ] )
    reply, found, _ = post_and_finish( harness, reading, "env" )
    ( _, data ), = found
    assert reply[ "allow" ] and ( data[ "decided_rule" ], data[ "decided_mode" ] ) == ( "credential_print", "observe" )
    assert ( data[ "witness_rule" ], data[ "witness_mode" ] ) == ( "another_note", "observe" )


def build_swap_case( tmp_path, kind ):
    """Ensures: returns ( the tree, its git folder, a folder holding another `HEAD` )."""
    secret = tmp_path / "secret"
    secret.mkdir()
    ( secret / "HEAD" ).write_text( "ref: refs/heads/stolen\n" )
    if kind == "normal":
        tree = tmp_path / "t"
        build_checkout( tree, "ref: refs/heads/wip\n" )
        return tree, tree / ".git", secret
    admin = build_admin( tmp_path / "main", "ref: refs/heads/wip\n" )
    return build_linked_tree( tmp_path / "t", "", f"gitdir: {admin}\n" ), admin, secret


@pytest.mark.parametrize( "kind", ( "normal", "linked" ) )
def test_head_is_read_from_the_checked_git_folder_though_the_path_is_swapped_before_the_read( tmp_path, kind ):
    """Ensures: `HEAD` is opened through the descriptor, so the checked folder answers."""
    tree, folder, secret = build_swap_case( tmp_path, kind )

    def swap_then_read( name, descriptor=None ):
        """Swap the git folder for a link before `HEAD` is read."""
        if os.path.basename( name ) == "HEAD":
            os.rename( folder, tmp_path / "moved" )
            os.symlink( secret, folder )
        return gate_reader.read_text_file( name, descriptor )

    row = SimpleNamespace( **{ **vars( ROW ), "workspace": str( tree ) } )
    assert gate_reader.build_persona_bounds( row, HOME, "k", str( tmp_path / "main" ), read_text=swap_then_read ).find_branch() == "wip"


@pytest.mark.parametrize( "swapped", ( "the git folder", "the folder of worktrees" ) )
@pytest.mark.parametrize( "kind", ( "normal", "linked" ) )
def test_a_git_folder_swapped_after_its_check_is_not_followed( tmp_path, monkeypatch, kind, swapped ):
    """Ensures: a link put at or above the folder between check and open is refused."""
    if kind == "normal" and swapped == "the folder of worktrees": pytest.skip( "a normal checkout has no folder of worktrees" )
    tree, folder, secret = build_swap_case( tmp_path, kind )
    checked              = "is_real_folder" if kind == "normal" else "resolve_linked_git_folder"
    check                = getattr( gate_reader, checked )

    def check_then_swap( *words ):
        """Give the check's answer, then swap."""
        answer = check( *words )
        if swapped == "the git folder":
            os.rename( folder, tmp_path / "moved" )
            os.symlink( secret, folder )
        else:
            ( tmp_path / "other" ).mkdir()
            os.rename( secret, tmp_path / "other" / "p1" )
            os.rename( folder.parent, tmp_path / "moved" )
            os.symlink( tmp_path / "other", folder.parent )
        return answer

    monkeypatch.setattr( gate_reader, checked, check_then_swap )
    with pytest.raises( RuntimeError ): find_branch_of( tree, tmp_path / "main" )
