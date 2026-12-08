"""
Test the memento verify's action, as the kernel lifecycle spec's Section 9 states it.

The tests cover the mirror's reader, the `memento due` block, the run's plan, and the job's action on a persona host.
The host's delivery is a stand-in. A due persona is sent its block through `write_block( persona_id, block, wakes=True )`.
One still due a cadence later is told once to its manager (`alert overdue`) and to Rick by one card.
"""
import asyncio
import os
from datetime import datetime, time as time_of_day_type, timedelta

from zoneinfo import ZoneInfo

from uhw_kernel.jobs import Daily, build_default_jobs
from uhw_kernel.lifecycle import build_memento_due_block, plan_memento_verify, read_newest_memento_times
from uhw_kernel.registry import PersonaRow
from uhw_kernel.tests.test_persona_host import Kit

ZONE    = ZoneInfo( "America/New_York" )
CADENCE = Daily( time_of_day_type( 3, 30 ), ZONE )
WORKER  = "a1b2c3d4"
CHIEF   = "0f0e0d0c"


def at( text ):
    """Ensures: the aware time of `YYYY-MM-DD HH:MM:SS` in New York."""
    return datetime.strptime( text, "%Y-%m-%d %H:%M:%S" ).replace( tzinfo=ZONE )


def build_row( persona_id, role="implementer", **changes ):
    """Ensures: a registry row of an idle persona, with `changes` applied."""
    values = dict( state="idle", voice_persona=None ) | changes
    return PersonaRow( persona_id, role, "agy", "fable-5.2-high", "uhw", f"agy@uhw.deepily.ai#{persona_id}", "/w", **values )


def plant_record( root, repository, persona_id, modified, key="persona_id" ):
    """
    Plant a memento record under `<root>/<repository>/`.

    Ensures:
        - the record's first line is stamped `<key>=<persona_id>` and its modification time is `modified` (aware)
    """
    folder = os.path.join( root, repository )
    os.makedirs( folder, exist_ok=True )
    path = os.path.join( folder, f"{persona_id}-{modified.timestamp():.0f}-{key}.md" )
    with open( path, "w", encoding="utf-8" ) as handle:
        handle.write( f"<!-- memento-record: persona=Ada {key}={persona_id} written_at=x slot=io -->\nbody\n" )
    os.utime( path, ( modified.timestamp(), modified.timestamp() ) )
    return path


# ---------------------------------------------------------------------------------------------------- the reader (detail 11)

def test_a_missing_memento_root_is_not_no_record( tmp_path ):
    """
    Verify the reader tells a missing root from an empty one.

    Ensures:
        - a missing root reads None, so the job can say it cannot see; an empty root reads {}
    """
    assert read_newest_memento_times( str( tmp_path / "mementos" ), ZONE ) is None
    ( tmp_path / "mementos" ).mkdir()
    assert read_newest_memento_times( str( tmp_path / "mementos" ), ZONE ) == {}


def test_the_reader_takes_each_personas_newest_stamped_file_across_repositories( tmp_path ):
    """
    Verify the reader takes each persona's newest stamped file across repositories.

    Ensures:
        - the newest modification time of a persona's records wins, whichever repository's folder holds it
        - the older `session_id=` stamp is read as well; a file with no stamp on its first line is not a record
        - the times are aware, in the application's zone
    """
    root = str( tmp_path / "mementos" )
    plant_record( root, "lupin", WORKER, at( "2026-12-01 10:00:00" ) )
    plant_record( root, "planning", WORKER, at( "2026-12-02 10:00:00" ) )
    plant_record( root, "lupin", CHIEF, at( "2026-12-03 09:00:00" ), key="session_id" )
    stray = os.path.join( root, "lupin", "notes.md" )
    with open( stray, "w", encoding="utf-8" ) as handle: handle.write( "no stamp here\npersona_id=deadbeef\n" )
    newest = read_newest_memento_times( root, ZONE )
    assert newest == { WORKER: at( "2026-12-02 10:00:00" ), CHIEF: at( "2026-12-03 09:00:00" ) }
    assert newest[ WORKER ].tzinfo is ZONE


# ---------------------------------------------------------------------------------------------------- the block

def test_the_memento_due_block_names_the_records_age_or_its_absence():
    """
    Verify the block's head and its sentence.

    Ensures:
        - `[kernel HH:MM:SS memento due]` and the age in whole hours, singular for one
        - "there is no record" for a persona without one
    """
    now = at( "2026-12-07 03:30:12" )
    assert build_memento_due_block( now, at( "2026-12-06 02:00:00" ) ) == "[kernel 03:30:12 memento due]\nWrite a memento now; your last record is 25 hours old."
    assert build_memento_due_block( now, at( "2026-12-07 02:10:00" ) ).endswith( "your last record is 1 hour old." )
    assert build_memento_due_block( now, None ) == "[kernel 03:30:12 memento due]\nWrite a memento now; there is no record."


# ---------------------------------------------------------------------------------------------------- the plan of a run

def test_a_persona_first_found_due_gets_due_since_and_is_not_yet_overdue():
    """
    Verify the first run that finds a persona due.

    Ensures:
        - it writes `due_since` in epoch seconds and tells nobody; a persona not due is left alone
    """
    now  = at( "2026-12-07 03:30:20" )
    rows = [ build_row( WORKER, last_turn_at=at( "2026-12-06 12:00:00" ).timestamp() ),
             build_row( CHIEF, last_turn_at=at( "2026-12-06 12:00:00" ).timestamp() ) ]
    plan = plan_memento_verify( rows, { WORKER: at( "2026-12-05 10:00:00" ), CHIEF: at( "2026-12-06 11:00:00" ) }, 24, now, CADENCE )
    assert plan.due == [ WORKER ] and plan.overdue == []
    assert plan.changes == { WORKER: { "due_since": now.timestamp() } }


def test_overdue_is_the_next_days_run_whatever_its_seconds_and_across_the_spring_change():
    """
    Verify that overdue means the next day's run, at any second and across the spring change.

    Ensures:
        - "older than one cadence" is the job's next run after `due_since`: a run at 03:30:05 the next day tells, though
          fewer than 24 hours have passed since a run at 03:30:20
        - across the spring change (a 23-hour day) the next day's run tells; a forced run later the same day does not
    """
    due_since = at( "2026-12-06 03:30:20" ).timestamp()
    rows      = [ build_row( WORKER, last_turn_at=at( "2026-12-05 12:00:00" ).timestamp(), due_since=due_since ) ]
    assert plan_memento_verify( rows, {}, 24, at( "2026-12-06 15:00:00" ), CADENCE ).overdue == []
    assert plan_memento_verify( rows, {}, 24, at( "2026-12-07 03:30:05" ), CADENCE ).overdue == [ WORKER ]
    spring = [ build_row( WORKER, last_turn_at=at( "2027-03-12 12:00:00" ).timestamp(), due_since=at( "2027-03-13 03:30:10" ).timestamp() ) ]
    assert plan_memento_verify( spring, {}, 24, at( "2027-03-14 03:30:05" ), CADENCE ).overdue == [ WORKER ]


def test_the_hosts_cadence_is_the_tables( tmp_path ):
    """
    Verify the host's cadence is the table's.

    Ensures:
        - the cadence the action compares `due_since` against is the one `build_default_jobs` gives `memento.verify`
    """
    async def go():
        """Ensures: the host's cadence beside the table's."""
        table = build_default_jobs( ZONE, { name: None for name in ( "memento.verify", "archive.sweep", "log.sweep", "tree.sweep", "usage.rollup" ) }, True, True )
        assert table[ 0 ].name == "memento.verify" and table[ 0 ].cadence == Kit( tmp_path ).host.get_memento_verify_cadence()
    asyncio.run( go() )


# ---------------------------------------------------------------------------------------------------- the job's action on a host

class VerifyKit:
    """A persona host on fixture rows, with a recording delivery and a memento root."""

    def __init__( self, tmp_path ):
        """
        Build the kit's host, its delivery recorder and its memento root.

        Ensures:
            - `self.delivered` records ( persona_id, text ) of each block, and `self.root` is the host's memento root
        """
        self.kit       = Kit( tmp_path )
        self.host      = self.kit.host
        self.registry  = self.kit.registry
        self.delivered = []
        self.root      = os.path.join( self.host.home, ".lupin", "mementos" )
        self.host.state.values[ "kernel memento verify max age hours" ] = 24

        async def deliver( row, message, via="live" ):
            """Ensures: the block recorded, as the wake would carry it."""
            self.delivered.append( ( row.persona_id, message.text ) )
        self.host.deliver = deliver

    def add_row( self, row ):
        """Ensures: `row` stored in the registry and flushed."""
        self.registry.rows[ row.persona_id ] = row
        self.registry.flush()

    async def run_job( self, now ):
        """
        Run the action once off the loop, as the job table runs it.

        Ensures:
            - every block the run queued is delivered before this returns; returns the job's detail
        """
        detail = await asyncio.to_thread( self.host.run_memento_verify, now )
        if self.host.tasks: await asyncio.gather( *list( self.host.tasks ) )
        return detail

    def count_lines_to( self, persona_id, word ):
        """
        Count the blocks delivered to a persona whose head carries `word`.

        Ensures:
            - returns that count
        """
        return sum( 1 for recipient, text in self.delivered if recipient == persona_id and word in text.splitlines()[ 0 ] )


def test_a_missing_memento_root_ends_the_job_not_ok_and_wakes_nobody( tmp_path ):
    """
    Verify a missing memento root ends the job not ok and wakes nobody.

    Ensures:
        - `{ ok: False, detail: "no memento folder at <root>" }`, no block, no row written
    """
    async def go():
        """Ensures: the run on a host with no memento root."""
        kit = VerifyKit( tmp_path )
        kit.add_row( build_row( WORKER, last_turn_at=at( "2026-12-06 12:00:00" ).timestamp() ) )
        detail = await kit.run_job( at( "2026-12-07 03:30:00" ) )
        assert detail == { "ok": False, "detail": f"no memento folder at {kit.root}" }
        assert kit.delivered == [] and kit.registry.get_row( WORKER ).due_since is None
    asyncio.run( go() )


def test_a_due_persona_is_sent_its_block_waking_and_one_not_due_is_left_alone( tmp_path ):
    """
    Verify a due persona is sent its block, waking, and one not due is left alone.

    This is Lifecycle-6's shape on the fakes.

    Ensures:
        - the persona whose turn is 25 hours newer than its record is sent one `memento due` block through `write_block`
          with `wakes=True`, though it has no session, and its row gets `due_since`
        - the persona with no turn since its record gets nothing
        - `{ ok: False, due: [ id ], requested: [ id ], notified: {} }`; the next run with the record written is `ok: True`
          and clears `due_since`
    """
    async def go():
        """Ensures: two runs on two fixture rows."""
        kit  = VerifyKit( tmp_path )
        seen = []
        write_block = kit.host.write_block
        kit.host.write_block = lambda persona_id, block, wakes: ( seen.append( ( persona_id, wakes ) ), write_block( persona_id, block, wakes ) )
        now  = at( "2026-12-07 03:30:00" )
        kit.add_row( build_row( WORKER, last_turn_at=( now - timedelta( hours=1 ) ).timestamp() ) )
        kit.add_row( build_row( CHIEF, last_turn_at=at( "2026-12-05 10:00:00" ).timestamp() ) )
        plant_record( kit.root, "lupin", WORKER, now - timedelta( hours=26 ) )
        plant_record( kit.root, "lupin", CHIEF, at( "2026-12-05 11:00:00" ) )
        detail = await kit.run_job( now )
        assert detail == { "ok": False, "due": [ WORKER ], "requested": [ WORKER ], "notified": {} }
        assert seen == [ ( WORKER, True ) ]
        assert kit.delivered == [ ( WORKER, "[kernel 03:30:00 memento due]\nWrite a memento now; your last record is 26 hours old." ) ]
        assert kit.registry.get_row( WORKER ).due_since == now.timestamp() and kit.registry.get_row( CHIEF ).due_since is None
        plant_record( kit.root, "planning", WORKER, now + timedelta( minutes=5 ) )
        again = await kit.run_job( now + timedelta( hours=1 ) )
        assert again == { "ok": True, "due": [], "requested": [], "notified": {} }
        assert kit.registry.get_row( WORKER ).due_since is None
    asyncio.run( go() )


def test_three_daily_runs_over_a_persona_still_due_tell_its_manager_once( tmp_path ):
    """
    Verify three daily runs over a persona still due tell its manager once.

    Ensures:
        - the worker gets three `memento due` blocks and its manager one `alert overdue` block, with one card to Rick
        - `due_told_at` is written at the second run and held
    """
    async def go():
        """Ensures: three runs a day apart."""
        kit = VerifyKit( tmp_path )
        kit.add_row( build_row( CHIEF, role="chief_of_staff" ) )
        kit.add_row( build_row( WORKER, manager_id=CHIEF, last_turn_at=at( "2026-12-06 12:00:00" ).timestamp() ) )
        os.makedirs( kit.root )
        results = [ await kit.run_job( at( f"2026-12-{day} 03:30:{seconds}" ) ) for day, seconds in ( ( "07", "20" ), ( "08", "05" ), ( "09", "11" ) ) ]
        assert [ result[ "notified" ] for result in results ] == [ {}, { WORKER: True }, {} ]
        assert kit.count_lines_to( WORKER, "memento due" ) == 3
        assert kit.count_lines_to( CHIEF, f"alert overdue {WORKER}" ) == 1
        assert len( kit.kit.cards ) == 1 and "has done work with no memento" in kit.kit.cards[ 0 ][ "message" ]
        assert kit.registry.get_row( WORKER ).due_told_at == at( "2026-12-08 03:30:05" ).timestamp()
    asyncio.run( go() )


def test_a_persona_with_no_manager_still_due_gives_rick_the_card( tmp_path ):
    """
    Verify a persona with no manager, still due, gives Rick the card.

    Ensures:
        - no manager block is written, one card to Rick, `notified` false, and `due_told_at` set so it is once
    """
    async def go():
        """Ensures: two runs a day apart, then a third."""
        kit = VerifyKit( tmp_path )
        kit.add_row( build_row( WORKER, last_turn_at=at( "2026-12-06 12:00:00" ).timestamp() ) )
        os.makedirs( kit.root )
        await kit.run_job( at( "2026-12-07 03:30:00" ) )
        second = await kit.run_job( at( "2026-12-08 03:30:00" ) )
        await kit.run_job( at( "2026-12-09 03:30:00" ) )
        assert second[ "notified" ] == { WORKER: False }
        assert [ card[ "type" ] for card in kit.kit.cards ] == [ "alert" ]
        assert all( recipient == WORKER for recipient, _ in kit.delivered )
    asyncio.run( go() )


def test_a_persona_told_then_no_longer_due_then_due_again_is_told_again( tmp_path ):
    """
    Verify a persona told, then no longer due, then due again is told again.

    Ensures:
        - writing a memento clears both fields; due again, a cadence later, the manager is told a second time
    """
    async def go():
        """Ensures: due, told, cleared, due again, told."""
        kit = VerifyKit( tmp_path )
        kit.add_row( build_row( CHIEF, role="chief_of_staff" ) )
        kit.add_row( build_row( WORKER, manager_id=CHIEF, last_turn_at=at( "2026-12-06 12:00:00" ).timestamp() ) )
        os.makedirs( kit.root )
        await kit.run_job( at( "2026-12-07 03:30:00" ) )
        await kit.run_job( at( "2026-12-08 03:30:00" ) )
        plant_record( kit.root, "lupin", WORKER, at( "2026-12-08 09:00:00" ) )
        await kit.run_job( at( "2026-12-09 03:30:00" ) )
        row = kit.registry.get_row( WORKER )
        assert row.due_since is None and row.due_told_at is None
        kit.registry.update_row( WORKER, { "last_turn_at": at( "2026-12-10 12:00:00" ).timestamp() } )
        await kit.run_job( at( "2026-12-11 03:30:00" ) )
        await kit.run_job( at( "2026-12-12 03:30:00" ) )
        assert kit.count_lines_to( CHIEF, f"alert overdue {WORKER}" ) == 2 and len( kit.kit.cards ) == 2
    asyncio.run( go() )
