"""
The string reader, the choice of readers and a deciding reader's guard: TG-Reader-2 to 4.
"""
import asyncio
import threading

import pytest

from uhw_kernel import gate_reader, gate_rules
from uhw_kernel.command_parts import list_judged_parts, list_program_words, split_words

HOME, FOLDER = "/home/persona", "/w"
LINES = ( "ls -la", "cd /x && git push -f", 'bash -c "env; rm -rf ~"', "echo `whoami` $(id)", "sudo timeout 5 kill 1", "cat '~/.ssh/x" )


def read_fake( line, folder, home ):
    """Stand in for either reader: one act per `;`, one program each."""
    return [ gate_reader.Act( part.strip(), tuple( part.split() ), ( part.split()[ 0 ], ), (), (), "", folder ) for part in line.split( ";" ) if part.strip() ]


def read_once( read, line="ls", seconds=1.0, pool=None ):
    """Run one guarded read on a pool of its own and give the acts."""
    async def run():
        """Run the guarded calls on the loop."""
        return await gate_reader.read_guarded( read, line, FOLDER, HOME, pool or gate_reader.GuardPool( 4, "test" ), seconds )
    return asyncio.run( run() )


@pytest.mark.parametrize( "line", LINES )
def test_each_string_act_holds_todays_part_words_and_programs( line ):
    """The acts are `list_judged_parts` part for part; the other three fields are empty."""
    acts = gate_reader.read_strings( line, FOLDER, HOME )
    assert [ act.text for act in acts ] == list_judged_parts( line )
    for act in acts:
        assert act.words == tuple( split_words( act.text ) )
        assert act.programs == tuple( program for program, arguments in list_program_words( act.text ) )
        assert ( act.targets, act.redirects, act.opaque, act.folder ) == ( (), (), "", FOLDER )


def test_a_built_call_holds_one_list_of_acts_for_each_command_line():
    """The acts follow `find_command_texts`, in the call's own folder; a read holds none."""
    call = gate_rules.build_gate_call( "agy", "run_command", { "CommandLine": "ls; pwd", "Cwd": "/own" }, FOLDER )
    assert [ [ act.folder for act in acts ] for acts in call.acts ] == [ [ "/own", "/own" ] ]
    assert gate_rules.build_gate_call( "agy", "view_file", { "AbsolutePath": "/w/a" }, FOLDER ).acts == ()
    assert gate_rules.build_gate_call( "agy", "run_command", { "CommandLine": "ls" }, FOLDER, with_acts=False ).acts is None


def test_a_good_reader_is_passed_through_as_the_kernels_acts():
    """A list of acts comes back as it was read."""
    assert [ act.programs for act in read_once( read_fake, "git fetch; ls" ) ] == [ ( "git", ), ( "ls", ) ]


def test_another_packages_own_act_record_is_accepted():
    """The trust gate's own seven-field dataclass is copied into the kernel's `Act`."""
    import dataclasses
    Theirs = dataclasses.make_dataclass( "Act", [ item.name for item in dataclasses.fields( gate_reader.Act ) ] )
    acts = read_once( lambda line, folder, home: [ Theirs( line, (), (), (), (), "", folder ) ] )
    assert acts == [ gate_reader.Act( "ls", (), (), (), (), "", FOLDER ) ]


def test_a_reader_that_raises_gives_one_opaque_act_with_the_folder():
    """A raise is one opaque act over the whole line."""
    def read( line, folder, home ):
        """Stand in for a reader that raises."""
        raise RuntimeError( "boom" )
    acts = read_once( read, "rm -rf ~; ls" )
    assert [ ( act.text, act.programs, act.folder ) for act in acts ] == [ ( "rm -rf ~; ls", (), FOLDER ) ] and "RuntimeError" in acts[ 0 ].opaque


@pytest.mark.parametrize( "wrong", [ None, "ls", [ "ls" ], [ ( "ls", ) ], [ gate_reader.RuleMatch( "a", "enforce", "b", None ) ], [ gate_reader.Act( "ls", None, (), (), (), "", None ) ] ] )
def test_a_wrong_return_gives_one_opaque_act( wrong ):
    """Anything but a list of acts is one opaque act with the folder."""
    acts = read_once( lambda line, folder, home: wrong )
    assert [ ( act.opaque, act.folder ) for act in acts ] == [ ( gate_reader.NO_ACTS, FOLDER ) ]


def test_a_reader_that_never_returns_is_late_while_the_loop_goes_on():
    """The bound gives the opaque act, and another call on the loop is answered meanwhile."""
    release = threading.Event()

    async def run():
        """Run the guarded calls on the loop."""
        pool = gate_reader.GuardPool( 4, "test" )
        hung = asyncio.ensure_future( gate_reader.read_guarded( lambda *a: release.wait(), "ls", FOLDER, HOME, pool, 0.3 ) )
        other = await gate_reader.read_guarded( read_fake, "pwd", FOLDER, HOME, pool, 1 )
        return other, hung.done(), await hung

    other, done_first, late = asyncio.run( run() )
    release.set()
    assert [ act.text for act in other ] == [ "pwd" ] and not done_first
    assert [ ( act.opaque, act.folder ) for act in late ] == [ ( gate_reader.LATE_READER, FOLDER ) ]


def test_a_pool_held_by_late_calls_refuses_at_once_and_reports_it():
    """Four held workers: the fifth call is late at once, and a freed worker serves again."""
    release, stuck = threading.Event(), []

    async def run():
        """Run the guarded calls on the loop."""
        pool = gate_reader.GuardPool( 4, "test", report_stuck=lambda: stuck.append( True ) )
        for _ in range( 4 ): await gate_reader.read_guarded( lambda *a: release.wait(), "ls", FOLDER, HOME, pool, 0.05 )
        began = asyncio.get_running_loop().time()
        acts  = await gate_reader.read_guarded( read_fake, "ls", FOLDER, HOME, pool, 3 )
        took  = asyncio.get_running_loop().time() - began
        release.set()
        while pool.abandoned: await asyncio.sleep( 0.01 )
        return acts, took, await gate_reader.read_guarded( read_fake, "ls", FOLDER, HOME, pool, 1 )

    acts, took, after = asyncio.run( run() )
    assert acts[ 0 ].opaque == gate_reader.LATE_READER and took < 1 and stuck == [ True ] and after[ 0 ].opaque == ""


def test_no_time_left_is_late_without_calling_the_reader():
    """A spent budget never calls the reader."""
    called = []
    acts = read_once( lambda *a: called.append( a ), seconds=0 )
    assert called == [] and acts[ 0 ].opaque == gate_reader.LATE_READER


def test_which_reader_decides_and_which_witnesses():
    """The three values, and a ValueError for any other."""
    assert [ gate_reader.choose_readers( value ) for value in gate_reader.READER_VALUES ] == [ ( "strings", None ), ( "strings", "acts" ), ( "acts", "strings" ) ]
    with pytest.raises( ValueError ): gate_reader.choose_readers( "parser" )


def test_a_blocked_reader_module_fails_the_route_harness_import():
    """With `gate_reader` blocked, `gate_route_support` raises instead of running no rules."""
    import subprocess, sys
    script = "import sys; sys.modules['uhw_kernel.gate_reader'] = None\nimport uhw_kernel.tests.gate_route_support"
    run = subprocess.run( [ sys.executable, "-c", script ], capture_output=True, text=True, cwd=str( gate_rules.__file__ ).rsplit( "/", 2 )[ 0 ] )
    assert run.returncode != 0 and "gate_reader" in run.stderr


def list_gate_test_lines():
    """Return every string the existing gate and credential tests write, as command lines."""
    import ast, pathlib
    found = set()
    for pattern in ( "test_gate_rules*.py", "test_gate_command_*.py", "test_gate_history_compound.py", "test_credential_rules*.py", "test_command_parts.py" ):
        for path in pathlib.Path( __file__ ).parent.glob( pattern ):
            found.update( node.value for node in ast.walk( ast.parse( path.read_text() ) ) if isinstance( node, ast.Constant ) and isinstance( node.value, str ) )
    return sorted( found )


def test_over_the_existing_gate_tests_lines_each_act_holds_todays_words_and_programs():
    """Each act's words and programs are today's; the other three fields are empty."""
    lines = list_gate_test_lines()
    assert len( lines ) > 300
    for line in lines:
        acts = gate_reader.read_strings( line, FOLDER, HOME )
        assert [ act.text for act in acts ] == list_judged_parts( line ), line
        for act in acts:
            assert act.words == tuple( split_words( act.text ) ), line
            assert act.programs == tuple( program for program, arguments in list_program_words( act.text ) ), line
            assert ( act.targets, act.redirects, act.opaque ) == ( (), (), "" ), line
