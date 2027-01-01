"""
Which memento record a fresh conversation starts from (AM1, AM2, AM7).
"""
import hashlib
import os
import types
from pathlib import Path

import pytest

from uhw_kernel import memento_files
from uhw_kernel.lifecycle import find_memento_mirror_path, read_newest_memento_times
from uhw_kernel.memento_files import build_memento_slug, find_memento_record, find_seed_record
from uhw_kernel.tests.test_first_turn_block import read_written
from uhw_kernel.tests.test_persona_host import Kit, read_persona_records, run

ME, OTHER, SLUG = "a1b2c3d4", "b2c3d4e5", "mr-radio"


class Places:
    """A persona's worktree and its repository's mirror folder, under one home."""

    def __init__( self, tmp_path ):
        """Ensures: the three folders exist."""
        self.home      = tmp_path / "home"
        self.workspace = tmp_path / "tree"
        self.mirror    = self.home / ".lupin" / "mementos" / "main"
        for folder in ( self.workspace, self.mirror ): folder.mkdir( parents=True )

    def find( self, seed=None ):
        """Ensures: what the resolver gives for this persona."""
        return find_memento_record( str( self.workspace ), str( self.mirror ) + "/", ME, SLUG, seed, str( self.home ) )


def build_line( persona_id=ME, key="persona_id", persona="mr radio", written_at="2026-12-30T21:40:12-05:00" ):
    """Ensures: a record's first line."""
    return f"<!-- memento-record: persona={persona} {key}={persona_id} written_at={written_at} slot=root -->"


def write( folder, name, line=None, body="Carry this.", time=1000.0 ):
    """Ensures: a file of the given first line and modification time."""
    folder.mkdir( parents=True, exist_ok=True )
    path = folder / name
    path.write_text( ( build_line() if line is None else line ) + "\n" + body + "\n", encoding="utf-8" )
    os.utime( path, ( time, time ) )
    return path


def write_root( places, slug=SLUG, sid="11111111", **record ):
    """Ensures: a record in the worktree's slot."""
    return write( places.workspace, f".claude-memento-{slug}-{sid}.md", **record )


def write_mirror( places, slug=SLUG, persona_id=ME, **record ):
    """Ensures: a record in the mirror."""
    return write( places.mirror, f"{slug}-{persona_id}.md", **record )


def test_no_record_gives_none( tmp_path ):
    """Ensures: empty places and absent places are alike."""
    assert Places( tmp_path ).find() is None
    assert find_memento_record( str( tmp_path / "no" ), str( tmp_path / "none" ), ME, SLUG, None, str( tmp_path ) ) is None


def test_the_id_beats_a_newer_slug_match( tmp_path ):
    """Ensures: id first, whatever the times."""
    places = Places( tmp_path )
    mine   = write_root( places, slug="renamed", time=10.0 )
    write_root( places, line=build_line( OTHER, key="session_id" ), time=99.0 )
    found  = places.find()
    assert ( found.path, found.match, found.slot, found.persona_id, found.modified_at ) == ( str( mine ), "id", "root", ME, 10.0 )


def test_the_slug_is_taken_when_no_id_matches( tmp_path ):
    """Ensures: the newest of the slug, in the worktree and in the mirror."""
    places = Places( tmp_path )
    write_root( places, line=build_line( OTHER, key="session_id" ), time=10.0 )
    newer  = write_mirror( places, persona_id=OTHER, line=build_line( OTHER ), time=20.0 )
    found  = places.find()
    assert ( found.path, found.match, found.slot, found.persona_id ) == ( str( newer ), "slug", "mirror", OTHER )


@pytest.mark.parametrize( "root_time, mirror_time, slot", [ ( 20.0, 10.0, "root" ), ( 10.0, 20.0, "mirror" ), ( 10.0, 10.0, "root" ) ] )
def test_newer_is_strictly_greater( tmp_path, root_time, mirror_time, slot ):
    """Ensures: of equal times the worktree's record stays."""
    places = Places( tmp_path )
    write_root( places, time=root_time )
    write_mirror( places, time=mirror_time )
    assert places.find().slot == slot


def test_the_modification_time_orders_records_not_the_stamps_claim( tmp_path ):
    """Ensures: `written_at` is carried and never compared."""
    places = Places( tmp_path )
    write_root( places, line=build_line( written_at="2030-01-01T00:00:00-05:00" ), time=10.0 )
    write_root( places, sid="22222222", line=build_line( written_at="2020-01-01T00:00:00-05:00" ), time=20.0 )
    assert places.find().written_at == "2020-01-01T00:00:00-05:00"


def test_a_record_of_another_persona_id_is_not_taken_by_name( tmp_path ):
    """Ensures: in the worktree a foreign `persona_id` never resolves."""
    places = Places( tmp_path )
    write_root( places, line=build_line( OTHER ) )
    assert places.find() is None


def test_in_the_mirror_the_files_name_decides( tmp_path ):
    """Ensures: another's name is not mine whatever its stamp says."""
    places = Places( tmp_path )
    write_mirror( places, slug="sam", persona_id=OTHER, line=build_line( ME ) )
    assert places.find() is None


@pytest.mark.parametrize( "name", [ ".claude-memento-rescued-mr-radio-11111111.md", ".claude-memento-mr-radio-bis-11111111.md",
                                    ".claude-memento-mr-radio-1111111.md", ".claude-memento-mr-radio-1111111A.md",
                                    ".claude-memento-mr-radio-11111111.md.bak", ".claude-memento-mr-radio.md", ".claude-memento.md" ] )
def test_a_name_that_only_looks_like_the_slug_is_not_matched( tmp_path, name ):
    """Ensures: the name is parsed whole; pointers and the legacy file are not read."""
    places = Places( tmp_path )
    write( places.workspace, name, line=build_line( OTHER, key="session_id" ) )
    assert places.find() is None


def test_io_tmp_and_other_places_are_not_read( tmp_path ):
    """Ensures: only the worktree's root and the repository's mirror folder."""
    places = Places( tmp_path )
    write( places.workspace / "io" / "mementos", f"{SLUG}-11111111.md" )
    write( tmp_path / "tmp-slot" / "main", f"{SLUG}-11111111.md" )
    write( places.mirror.parent / "another", f"{SLUG}-{ME}.md" )
    write( places.home / ".claude" / "mementos" / "main", f"{SLUG}-{ME}.md" )
    assert places.find() is None


def test_a_file_whose_first_line_is_no_records_is_not_a_record( tmp_path ):
    """Ensures: a pointer under a record's name is left."""
    places = Places( tmp_path )
    write_root( places, line="<!-- MEMENTO POINTER persona_id=a1b2c3d4 -->" )
    assert places.find() is None


def test_a_bad_byte_is_tolerated_and_the_text_is_the_files( tmp_path ):
    """Ensures: the record is read with the byte replaced."""
    places = Places( tmp_path )
    write_root( places ).write_bytes( build_line().encode() + b"\n\xff\n" )
    assert places.find().content == build_line() + "\n\ufffd\n"


# ---------------------------------------------------------------- the strict read, not ruled (question 63)


@pytest.mark.parametrize( "kind", [ "link", "hard link", "pipe", "folder" ] )
def test_only_a_plain_file_of_one_name_is_read( tmp_path, kind ):
    """Ensures: nothing else is read, and nothing is waited for."""
    places = Places( tmp_path )
    secret = write( tmp_path / "keys", "key" )
    name   = places.workspace / f".claude-memento-{SLUG}-11111111.md"
    if kind == "link":      name.symlink_to( secret )
    if kind == "hard link": os.link( secret, name )
    if kind == "pipe":      os.mkfifo( name )
    if kind == "folder":    name.mkdir()
    assert places.find() is None


def test_a_large_record_is_read_whole( tmp_path ):
    """Ensures: no bound on a record's content (detail 394)."""
    places = Places( tmp_path )
    write_root( places, body="x" * 3_000_000 )
    assert len( places.find().content ) > 3_000_000


def test_a_linked_mirror_folder_is_not_listed( tmp_path ):
    """Ensures: the folder itself is opened with no link followed."""
    places = Places( tmp_path )
    write( tmp_path / "outside", f"{SLUG}-{ME}.md" )
    places.mirror.rmdir()
    places.mirror.symlink_to( tmp_path / "outside" )
    assert places.find() is None


# ---------------------------------------------------------------- the seed


def test_a_seed_is_taken_first( tmp_path ):
    """Ensures: the seed beats a newer id match."""
    places = Places( tmp_path )
    seed   = write_mirror( places, slug="sam", persona_id=OTHER, line=build_line( OTHER ), time=1.0 )
    write_root( places, time=99.0 )
    found  = places.find( seed=str( seed ) )
    assert ( found.match, found.slot, found.persona_id ) == ( "seed", "mirror", OTHER )
    assert places.find( seed="~/.lupin/mementos/main/" + seed.name ).match == "seed"


@pytest.mark.parametrize( "where", [ "outside", "io", "sibling", "traversal", "link out", "relative", "hard link", "wrong name", "not a record", "missing" ] )
def test_a_seed_outside_the_two_places_is_not_opened( tmp_path, monkeypatch, where ):
    """Ensures: None, and no file outside the two places is opened."""
    places = Places( tmp_path )
    name   = f".claude-memento-{SLUG}-11111111.md"
    if where == "outside":      seed = write( tmp_path / "keys", name )
    if where == "io":           seed = write( places.workspace / "io" / "mementos", name )
    if where == "sibling":      seed = write( tmp_path / "tree-evil", name )
    if where == "traversal":    write( tmp_path / "keys", name ); seed = f"{places.workspace}/../keys/{name}"
    if where == "link out":     seed = places.workspace / name; seed.symlink_to( write( tmp_path / "keys", name ) )
    if where == "relative":     write_root( places ); seed = name
    if where == "not a record": seed = write_root( places, line="secret" )
    if where == "missing":      seed = places.workspace / name
    if where == "hard link":    seed = places.workspace / name; os.link( write( tmp_path / "keys", name ), seed )
    if where == "wrong name":   seed = write( places.workspace, "notes.md" )
    opened = []
    real   = memento_files.read_memento_file
    monkeypatch.setattr( memento_files, "read_memento_file", lambda folder, file: opened.append( file ) or real( folder, file ) )
    assert find_seed_record( str( seed ), str( places.workspace ), str( places.mirror ), str( places.home ) ) is None
    assert opened == ( [ name ] if where in ( "hard link", "not a record", "missing" ) else [] )


def test_a_seed_that_has_gone_falls_back_to_the_personas_own_record( tmp_path ):
    """Ensures: the id's record, as with no seed."""
    places = Places( tmp_path )
    write_root( places )
    assert places.find( seed=str( places.workspace / f".claude-memento-{SLUG}-99999999.md" ) ).match == "id"


# ---------------------------------------------------------------- the walk and the names


def test_the_verify_job_reads_through_the_same_walk( tmp_path ):
    """Ensures: every repository's folder, both keys; a link is no record."""
    root = tmp_path / "mementos"
    write( root / "one", "a.md", time=10.0 )
    write( root / "two" / "deeper", "b.md", line=build_line( OTHER, key="session_id" ), time=20.0 )
    ( root / "one" / "c.md" ).symlink_to( write( tmp_path, "c", line=build_line( "c3d4e5f6" ) ) )
    newest = read_newest_memento_times( str( root ), None )
    assert { persona_id: time.timestamp() for persona_id, time in newest.items() } == { ME: 10.0, OTHER: 20.0 }


@pytest.mark.parametrize( "voice_persona, role, slug", [ ( "maria", "manager", "maria" ), ( "mr radio", "author", "mr-radio" ), ( None, "chief_of_staff", "chief-of-staff" ) ] )
def test_the_slug_comes_from_the_row( voice_persona, role, slug ):
    """Ensures: the key, or the role."""
    assert build_memento_slug( voice_persona, role ) == slug


def test_the_mirrors_root_is_below_the_home():
    """Ensures: one function gives it."""
    assert find_memento_mirror_path( "/home/k" ) == "/home/k/.lupin/mementos"


# ---------------------------------------------------------------- AM7, in the host


def test_a_respin_rehydrates_from_the_new_record_not_the_seed( tmp_path ):
    """Ensures: the seed at the spawn only, then the persona's record, each one logged."""
    kit    = Kit( tmp_path, first_turn=True )
    mirror = Path( kit.host.find_repository_mirror_path( kit.host.state.root ) )
    seed   = write( mirror, f"sam-{OTHER}.md", line=build_line( OTHER ), body="SEEDED", time=1000.0 )

    async def go():
        """Ensures: a spawn with a seed, a record written, a re-spin."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client, overrides={ "seed_memento": str( seed ) } )
            await kit.finish()
            row  = kit.registry.get_row( persona_id )
            mine = write( Path( row.workspace ), f".claude-memento-chief-of-staff-11111111.md", line=build_line( persona_id ), body="MINE" )
            await kit.host.begin_respin( row, "operator", now=True )        # no handshake: the resolver picks the record
            await kit.finish()
            written = read_written( kit, persona_id )
            records = read_persona_records( kit, persona_id, "memento.rehydrated" )
            await kit.stop_all()
            return mine, written, records
    mine, written, records = run( go() )
    assert "SEEDED" in written[ 0 ] and "MINE" in written[ -1 ] and "SEEDED" not in written[ -1 ] and "; STALE" in written[ -1 ]
    data = records
    assert [ ( item[ "match" ], item[ "slot" ], item[ "record_path" ] ) for item in data ] == [ ( "seed", "mirror", str( seed ) ), ( "id", "root", str( mine ) ) ]
    assert data[ 1 ][ "record_sha256" ] == hashlib.sha256( mine.read_bytes() ).hexdigest() and data[ 1 ][ "stale" ] and data[ 1 ][ "age_seconds" ] > 86400


def test_a_cold_spawn_writes_memento_none_with_the_slug( tmp_path ):
    """Ensures: no prior context."""
    kit = Kit( tmp_path, first_turn=True )

    async def go():
        """Ensures: one spawn."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            records = read_persona_records( kit, persona_id, "memento.none" )
            await kit.stop_all()
            return records
    assert run( go() ) == [ { "slug": "chief-of-staff" } ]


def test_a_seed_that_may_not_be_read_fails_the_spawn( tmp_path ):
    """Ensures: `configuration`, no engine, and nothing of the file in the row."""
    kit  = Kit( tmp_path, first_turn=True )
    seed = write( tmp_path / "keys", "key", body="SECRET" )

    async def go():
        """Ensures: one spawn."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client, overrides={ "seed_memento": str( seed ) } )
            await kit.finish()
            row = kit.registry.get_row( persona_id )
            await kit.stop_all()
            return row
    row = run( go() )
    assert ( row.state, row.spawn[ "reason" ], kit.launches ) == ( "closed", "configuration", 0 )
    assert "SECRET" not in str( row ) and str( seed ) not in str( row )


def test_a_persona_with_no_voice_persona_takes_no_record_by_name( tmp_path ):
    """Ensures: by id only; the narrower way, not ruled (question 67)."""
    kit    = Kit( tmp_path, first_turn=True )
    mirror = Path( kit.host.find_repository_mirror_path( kit.host.state.root ) )
    write( mirror, f"chief-of-staff-{OTHER}.md", line=build_line( OTHER ) )

    async def go():
        """Ensures: one spawn with no voice persona."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            records = read_persona_records( kit, persona_id, "memento.none" )
            await kit.stop_all()
            return records
    assert run( go() ) == [ { "slug": "chief-of-staff" } ]


@pytest.mark.parametrize( "answered, expected", [ ( False, "seed" ), ( True, "id" ) ] )
def test_a_seed_counts_for_the_first_first_turn_whenever_it_is_written( tmp_path, answered, expected ):
    """Ensures: a spawn with no first turn seeds the next one, unless a new record answered."""
    kit    = Kit( tmp_path, first_turn=True )
    mirror = Path( kit.host.find_repository_mirror_path( kit.host.state.root ) )
    seed   = write( mirror, f"sam-{OTHER}.md", line=build_line( OTHER ), body="SEEDED" )

    async def go():
        """Ensures: a spawn whose first turn is lost, as by a restart, then a re-spin."""
        async with kit.client() as client:
            queue                     = kit.host.queue_first_turn
            kit.host.queue_first_turn = lambda *facts: None
            persona_id                = await kit.spawn( client, overrides={ "seed_memento": str( seed ) } )
            await kit.finish()
            kit.host.queue_first_turn = queue
            row                       = kit.registry.get_row( persona_id )
            write( Path( row.workspace ), ".claude-memento-chief-of-staff-11111111.md", line=build_line( persona_id ), body="MINE" )
            if answered:
                async def ask_for_memento( *facts ):
                    """Ensures: a handshake that found a new record."""
                    return types.SimpleNamespace( ended_by=None, record=object() )
                kit.host.is_asked_for_memento = lambda *facts: True
                kit.host.ask_for_memento      = ask_for_memento
                kit.host.keep_new_record      = lambda *facts: None
            await kit.host.begin_respin( row, "operator", now=not answered )
            await kit.finish()
            records = read_persona_records( kit, persona_id, "memento.rehydrated" )
            await kit.stop_all()
            return records
    assert [ item[ "match" ] for item in run( go() ) ] == [ expected ]
