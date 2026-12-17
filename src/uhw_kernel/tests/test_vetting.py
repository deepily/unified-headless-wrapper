"""
Tests of vetting.py: the vetted-versions file's path, reader, one writer and entry.

They pin what the file needs of the parts it reuses. Two fail for a writer that saves what it read before a trial.
The guard keeps a test off the account's own file, and every field of an entry is checked after a verdict.
No test here touches the account's own file: the guard's own test points the guard at a file in a temporary folder.
"""
import asyncio
import json
import os
import pwd
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from uhw_kernel import kernel_service, vetting
from uhw_kernel.tests import vetted_file_guard
from uhw_kernel.tests.fakes.program_support import install_program, read_program_key, replace_program

ZONE  = ZoneInfo( "America/New_York" )
TOOLS = { "granted": [ "run_command" ], "reported": [ "run_command" ], "not_delivered": [], "unexpected": [] }


def build_path( tmp_path ):
    """Return the vetted-versions file's path under a temporary home."""
    return vetting.find_vetted_engines_path( str( tmp_path ) )


def read_file( path ):
    """Return the vetted-versions file's document."""
    return json.loads( Path( path ).read_text() )


def store_verdict( path, engine="agy", version="1.5.27", verdict="passed", cause="", **overrides ):
    """Store one verdict with plain values, any replaced by a keyword."""
    fields = dict( detail="ok", vetted_seconds=1_800_000_000, zone=ZONE, run_directory=f"{engine}-{version}",
                   program_key=vetting.build_program_key( "/opt/agy", 11, 1000.0 ), tools=TOOLS, asked_model="m", reported_model="m", protocol_interrupt="refused" )
    fields.update( overrides )
    return vetting.record_verdict( path, engine, version, verdict, cause, **fields )


def mark_changed( **fields ):
    """Return a `change` function that sets fields on the entry and says it altered it."""
    def alter_entry( entry ):
        """Set the fields."""
        entry.update( fields )
        return True
    return alter_entry


# ---- X1, what vetting.py needs from the parts it reuses ----

def test_an_absent_file_reads_as_an_empty_document( tmp_path ):
    """Verify an absent path gives `{}` and creates nothing."""
    assert vetting.read_vetted_engines( build_path( tmp_path ) ) == {} and list( tmp_path.iterdir() ) == []


def test_a_file_that_is_not_a_json_object_raises_and_is_never_read_as_empty( tmp_path ):
    """Verify a damaged file raises `ValueError` and is left as it was."""
    path = Path( build_path( tmp_path ) )
    path.parent.mkdir( parents=True )
    for text in ( "[1, 2]", "{ not json" ):
        path.write_text( text )
        with pytest.raises( ValueError ): vetting.read_vetted_engines( str( path ) )
        with pytest.raises( ValueError ): vetting.change_entry( str( path ), "agy", "1", mark_changed() )
        assert path.read_text() == text


def test_a_path_that_cannot_be_examined_raises_and_nothing_is_written( tmp_path ):
    """Verify a path that cannot be examined raises `OSError` and nothing is written."""
    blocker = tmp_path / ".lupin"
    blocker.write_text( "plain" )
    path = build_path( tmp_path )
    with pytest.raises( OSError ): vetting.read_vetted_engines( path )
    with pytest.raises( OSError ): vetting.change_entry( path, "agy", "1", mark_changed() )
    assert blocker.read_text() == "plain" and [ child.name for child in tmp_path.iterdir() ] == [ ".lupin" ]


def test_the_write_makes_the_files_folders( tmp_path ):
    """Verify a home with no `.lupin` folder gets the file and its folders."""
    path = build_path( tmp_path )
    assert not ( tmp_path / ".lupin" ).exists()
    assert vetting.change_entry( path, "agy", "1", mark_changed( k=1 ) ) is True
    assert read_file( path ) == { "agy": { "1": { "k": 1 } } }


def test_the_write_is_whole_and_leaves_no_temporary_file( tmp_path ):
    """Verify no file but the vetted-versions file is left beside it after a write."""
    path = build_path( tmp_path )
    vetting.change_entry( path, "agy", "1", mark_changed() )
    assert [ child.name for child in Path( path ).parent.iterdir() ] == [ "vetted-engines.json" ]


def test_the_write_is_flushed_before_the_rename_and_goes_through_write_launch_files_alone( tmp_path, monkeypatch ):
    """
    Verify the order of the disk calls, and the one writer.

    Ensures:
        - `os.fsync` is called before `os.replace` in a write of the file
        - `change_entry` writes through `write_launch_files` and no other writer; a spy on it sees the path and the whole document
    """
    order, written = [], []
    real_fsync, real_replace, real_write = os.fsync, os.replace, vetting.write_launch_files
    monkeypatch.setattr( os, "fsync", lambda descriptor: order.append( "fsync" ) or real_fsync( descriptor ) )
    monkeypatch.setattr( os, "replace", lambda source, target: order.append( "replace" ) or real_replace( source, target ) )
    monkeypatch.setattr( vetting, "write_launch_files", lambda files: written.append( dict( files ) ) or real_write( files ) )
    path = build_path( tmp_path )
    vetting.change_entry( path, "agy", "1", mark_changed( k=1 ) )
    assert order == [ "fsync", "replace" ] and list( written[ 0 ] ) == [ path ] and json.loads( written[ 0 ][ path ] ) == { "agy": { "1": { "k": 1 } } }


def test_other_engines_versions_and_fields_are_kept_and_a_missing_one_is_created( tmp_path ):
    """Verify a change touches one entry and keeps every other engine, version and field."""
    path = Path( build_path( tmp_path ) )
    path.parent.mkdir( parents=True )
    path.write_text( json.dumps( { "agy": { "1": { "verdict": "passed", "x": 1 } }, "other": { "9": { "y": 2 } } } ) )
    assert vetting.change_entry( str( path ), "agy", "2", mark_changed( z=3 ) ) is True
    assert read_file( path ) == { "agy": { "1": { "verdict": "passed", "x": 1 }, "2": { "z": 3 } }, "other": { "9": { "y": 2 } } }
    before = path.read_text()
    assert vetting.change_entry( str( path ), "new", "1", lambda entry: False ) is False
    assert path.read_text() == before


# ---- X1, the two tests that fail for a writer that saves what it read before the trial ----

def test_the_gates_change_during_a_trial_survives_the_verdict_write( tmp_path ):
    """
    Verify a verdict is written from a second read, after the trial.

    A writer that saves the document it read before the trial would drop the tool gate's entry written meanwhile.

    Ensures:
        - the tool gate's `unknown_tools_seen`, written on the same version while the fake trial ran, is in the file after the verdict, beside the verdict
        - the same holds for another version's entry written meanwhile
    """
    path = build_path( tmp_path )
    vetting.change_entry( path, "agy", "1.5.27", mark_changed( unknown_tools_seen=[] ) )
    read_before_the_trial = vetting.read_vetted_engines( path )                      # what a careless writer would save back
    vetting.change_entry( path, "agy", "1.5.27", mark_changed( unknown_tools_seen=[ [ "swarm", "" ] ] ) )          # the gate, during the trial
    vetting.change_entry( path, "agy", "1.5.28", mark_changed( unknown_tools_seen=[ [ "x", "" ] ] ) )
    store_verdict( path )
    after = read_file( path )
    assert read_before_the_trial[ "agy" ][ "1.5.27" ][ "unknown_tools_seen" ] == [], "the first read must differ from the file, or the test shows nothing"
    assert after[ "agy" ][ "1.5.27" ][ "unknown_tools_seen" ] == [ [ "swarm", "" ] ] and after[ "agy" ][ "1.5.27" ][ "verdict" ] == "passed"
    assert after[ "agy" ][ "1.5.28" ][ "unknown_tools_seen" ] == [ [ "x", "" ] ]


def test_two_interleaved_changes_to_different_entries_both_survive( tmp_path ):
    """
    Verify two interleaved changes to different entries both leave their entry in the file.

    Ensures:
        - nothing is awaited between a change's read and its write, so the second change reads what the first wrote
    """
    path = build_path( tmp_path )

    async def change_after_pause( version ):
        """Wait one turn of the loop, then change one entry."""
        await asyncio.sleep( 0 )
        vetting.change_entry( path, "agy", version, mark_changed( who=version ) )

    async def run_both_changes():
        """Run the two changes together."""
        await asyncio.gather( change_after_pause( "1" ), change_after_pause( "2" ) )
    asyncio.run( run_both_changes() )
    assert { version: entry[ "who" ] for version, entry in read_file( path )[ "agy" ].items() } == { "1": "1", "2": "2" }


# ---- X4, the path and the guard ----

def test_the_path_is_the_kernels_folder_plus_the_engines_file( tmp_path ):
    """Verify the path is the kernel's folder plus `engines/vetted-engines.json`."""
    assert vetting.find_vetted_engines_path( str( tmp_path ) ) == os.path.join( kernel_service.get_kernel_directory( str( tmp_path ) ), "engines", "vetted-engines.json" )


def test_a_test_kernels_file_is_never_the_accounts( tmp_path ):
    """Verify a test home's file is never the account's, which is found under the real home."""
    assert vetting.find_vetted_engines_path( str( tmp_path ) ) != vetted_file_guard.find_account_file()
    assert vetted_file_guard.find_account_file() == vetting.find_vetted_engines_path( pwd.getpwuid( os.getuid() ).pw_dir )


def test_the_guard_trips_on_an_open_a_rename_and_a_remove_of_the_watched_file( tmp_path, monkeypatch, guard_the_accounts_vetted_file ):
    """
    Verify the autouse fixture's audit hook sees each way of touching the watched file.

    The guard is pointed at a file in the temporary folder, so the account's own file is never touched.

    Ensures:
        - an open for reading, a rename from and to the path, a replace from and to it, and a remove each record a touch
        - the touches are cleared here, so the fixture does not fail this test
    """
    touched = guard_the_accounts_vetted_file
    watched = str( tmp_path / "engines" / "vetted-engines.json" )
    other   = str( tmp_path / "engines" / "other.json" )
    Path( watched ).parent.mkdir( parents=True )
    Path( watched ).write_text( "{}" )
    monkeypatch.setitem( vetted_file_guard.state, "watched", watched )                  # after the file is made, so making it records nothing
    open( watched ).close()
    os.rename( watched, other )
    os.rename( other, watched )
    os.replace( watched, other )                                                         # the call the production writer makes
    os.replace( other, watched )
    os.remove( watched )
    assert [ event for event, _ in touched ] == [ "open", "os.rename", "os.rename", "os.rename", "os.rename", "os.remove" ]
    touched.clear()


def test_the_guard_leaves_other_paths_alone( tmp_path, guard_the_accounts_vetted_file ):
    """Verify a file of the same name under a test home records no touch."""
    path = build_path( tmp_path )
    vetting.change_entry( path, "agy", "1", mark_changed() )
    vetting.read_vetted_engines( path )
    assert guard_the_accounts_vetted_file == []


# ---- X5, the entry's layout ----

def test_a_judged_entry_has_every_field_with_its_own_assertion( tmp_path ):
    """Verify each field of the layout is on one entry after a verdict, one assertion each."""
    path = build_path( tmp_path )
    vetting.change_entry( path, "agy", "1.5.27", mark_changed( unknown_tools_seen=[ [ "swarm", "" ] ] ) )
    store_verdict( path )
    entry = read_file( path )[ "agy" ][ "1.5.27" ]
    for name in vetting.ENTRY_FIELDS: assert name in entry, f"the field `{name}` is missing from a judged entry"
    assert entry[ "verdict" ] == "passed", "verdict"
    assert entry[ "cause" ] == "", "cause is empty on a pass"
    assert entry[ "detail" ] == "ok", "detail"
    assert entry[ "run_directory" ] == "agy-1.5.27", "run_directory"
    assert entry[ "program_path" ] == "/opt/agy", "program_path"
    assert entry[ "program_inode" ] == 11, "program_inode"
    assert entry[ "program_modified_time" ] == 1000.0, "program_modified_time"
    assert entry[ "asked_model" ] == "m", "asked_model"
    assert entry[ "reported_model" ] == "m", "reported_model"
    assert entry[ "protocol_interrupt" ] == "refused", "protocol_interrupt"
    assert entry[ "unknown_tools_seen" ] == [ [ "swarm", "" ] ], "unknown_tools_seen is kept by a verdict"
    for part in vetting.TOOLS_FIELDS: assert part in entry[ "tools" ], f"the part `{part}` is missing from `tools`"
    assert set( entry ) == set( vetting.ENTRY_FIELDS ), "the layout and the entry hold the same fields"


def test_a_refusal_stores_its_cause_for_each_of_the_three_words( tmp_path ):
    """Verify `refused` with each cause word is stored as given and the entry reads as judged."""
    path = build_path( tmp_path )
    for number, cause in enumerate( ( vetting.HOOK_SILENT, vetting.NO_TOOL_NAMED, vetting.CORE_TOOL_MISSING ) ):
        store_verdict( path, version=str( number ), verdict="refused", cause=cause )
        entry = read_file( path )[ "agy" ][ str( number ) ]
        assert entry[ "verdict" ] == "refused" and entry[ "cause" ] == cause and vetting.is_judged( entry )


def test_vetted_at_is_in_the_zone_of_app_timezone( tmp_path ):
    """Verify the time of the verdict is local time in the given zone, with its offset."""
    path = build_path( tmp_path )
    store_verdict( path, zone=ZoneInfo( "America/New_York" ) )
    store_verdict( path, version="2", zone=ZoneInfo( "Asia/Tokyo" ) )
    data = read_file( path )[ "agy" ]
    assert data[ "1.5.27" ][ "vetted_at" ] == "2027-01-15T03:00:00-05:00" and data[ "2" ][ "vetted_at" ] == "2027-01-15T17:00:00+09:00"


def test_an_entry_the_tool_gate_wrote_reads_as_an_unseen_version( tmp_path ):
    """Verify an entry with `unknown_tools_seen` alone has no verdict and is not judged."""
    path = build_path( tmp_path )
    vetting.change_entry( path, "agy", "1", mark_changed( unknown_tools_seen=[ [ "swarm", "" ] ] ) )
    entry = read_file( path )[ "agy" ][ "1" ]
    assert set( entry ) == { "unknown_tools_seen" } and not vetting.is_judged( entry ) and not vetting.is_judged( {} )


def test_a_replaced_file_reporting_a_judged_version_keeps_its_verdict_and_has_its_key_rewritten( tmp_path ):
    """
    Verify the cache's key follows a program file replaced under a version already judged.

    Ensures:
        - a stored refusal keeps verdict, cause, detail, tools and every other field when the key is rewritten
        - only the three key fields change, to those of the file as `read_program_key` finds it
        - rewriting the key already stored writes nothing; an entry with no verdict is left alone, and none is created
    """
    folder = tmp_path / "bin"; folder.mkdir()
    path   = build_path( tmp_path )
    install_program( folder, "agy", "1.5.27", 1000.0 )
    store_verdict( path, verdict="refused", cause=vetting.CORE_TOOL_MISSING, program_key=read_program_key( folder, "agy" ) )
    before = read_file( path )[ "agy" ][ "1.5.27" ]
    replace_program( folder, "agy", "1.5.27", 2000.0 )
    new_key = read_program_key( folder, "agy" )
    assert { name: before[ name ] for name in vetting.KEY_FIELDS } != new_key
    assert vetting.rewrite_program_key( path, "agy", "1.5.27", new_key ) is True
    after = read_file( path )[ "agy" ][ "1.5.27" ]
    assert { name: value for name, value in after.items() if name not in vetting.KEY_FIELDS } == { name: value for name, value in before.items() if name not in vetting.KEY_FIELDS }
    assert { name: after[ name ] for name in vetting.KEY_FIELDS } == new_key
    stored = Path( path ).read_text()
    assert vetting.rewrite_program_key( path, "agy", "1.5.27", new_key ) is False and Path( path ).read_text() == stored
    vetting.change_entry( path, "agy", "2.0", mark_changed( unknown_tools_seen=[] ) )
    assert vetting.rewrite_program_key( path, "agy", "2.0", new_key ) is False and "program_path" not in read_file( path )[ "agy" ][ "2.0" ]
