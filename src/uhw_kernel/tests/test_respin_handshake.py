"""
The re-spin handshake (AN1 to AN7): the ask, the wait, the queue, the cut, what follows.
"""
import asyncio
import contextlib
import hashlib
import os
import signal
import time
import types

import pytest

from uhw_kernel import memento_files, persona_host
from uhw_kernel.events import InboundMessage
from uhw_kernel.kernel_service import ServiceContext, serve_kernel
from uhw_kernel.memento_files import write_mirror_record
from uhw_kernel.session import Session
from uhw_kernel.tests.test_inbox import make_voice
from uhw_kernel.tests.test_kernel_service import build_fields, build_socket_directory, build_state
from uhw_kernel.tests.test_persona_host import Kit, build_message, read_persona_records, run
from uhw_kernel.tests.test_quota_connected import read_envelopes
from uhw_kernel.tests.test_session import wait_until

CARD = " was re-spun without a memento; it will start from the task store."


def write_memento( row, persona_id=None, offset=5.0, body="Carry this.\n" ):
    """Ensures: writes a root-slot record, `offset` seconds from now; returns ( path, bytes )."""
    persona_id = persona_id or row.persona_id
    path = os.path.join( row.workspace, f".claude-memento-x-{persona_id}.md" )
    data = ( f"<!-- memento-record: persona=x persona_id={persona_id} written_at=2027-01-01T12:00:00-05:00 slot=root -->\n{body}" ).encode()
    with open( path, "wb" ) as stream: stream.write( data )
    os.utime( path, ( time.time() + offset, time.time() + offset ) )
    return path, data


def answer_requests( monkeypatch, answer ):
    """Ensures: `answer( session, count )` runs after each request is written; returns them."""
    asked, real = [], Session.write_request

    async def write_request( session, block ):
        """Ensures: the built write, then the stand-in persona's answer."""
        written = await real( session, block )
        asked.append( block )
        answer( session, len( asked ) )
        return written
    monkeypatch.setattr( Session, "write_request", write_request )
    return asked


def hang( monkeypatch ):
    """Ensures: the fake engine's turn for a request never ends."""
    monkeypatch.setattr( persona_host, "RESPIN_REQUEST", "busy-text " + persona_host.RESPIN_REQUEST )


def respin( tmp_path, monkeypatch, during=None, answer=None, timeout=5, **respin_facts ):
    """
    Spawn a persona, re-spin it, and return what happened.

    Ensures:
        - `answer( kit, persona_id, session, count )` is the persona's answer to each request
        - `during( kit, persona_id, session )` is awaited once the first request is written
        - returns ( kit, persona_id, asked, envelopes written after the spawn )
    """
    kit = Kit( tmp_path, first_turn=True )
    kit.host.state.values[ persona_host.RESPIN_TIMEOUT_SETTING ] = timeout
    found = {}

    async def go():
        """Ensures: one spawn and one re-spin."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            session = kit.host.sessions[ persona_id ]
            asked   = answer_requests( monkeypatch, lambda s, count: answer and answer( kit, persona_id, s, count ) )
            before  = len( read_envelopes( kit, persona_id ) )
            task    = asyncio.ensure_future( kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator", **respin_facts ) )
            if during:
                await wait_until( lambda: asked )
                await during( kit, persona_id, session, client )
            await asyncio.wait_for( task, 20 )
            await kit.finish()
            found.update( persona_id=persona_id, asked=asked, written=read_envelopes( kit, persona_id )[ before: ], row=kit.registry.get_row( persona_id ), state=kit.registry.get_row( persona_id ).state )
            await kit.stop_all()
    run( go() )
    return kit, found


def get_records( kit, found, kind ):
    """Ensures: the data of the persona's records of one kind."""
    return [ record.get( "data", record ) for record in read_persona_records( kit, found[ "persona_id" ], kind ) ]


def get_cards( kit ):
    """Ensures: the messages of the cards posted."""
    return [ card[ "message" ] for card in kit.cards ]


def test_a_found_record_ends_the_wait_and_starts_the_next_conversation( tmp_path, monkeypatch ):
    """Ensures: one ask, the record named and hashed, copied byte for byte, and inlined."""
    made = {}
    def answer( kit, persona_id, session, count ):
        """Ensures: the persona writes its memento."""
        made[ "path" ], made[ "data" ] = write_memento( kit.registry.get_row( persona_id ), body="Carry this.\r\n" )
    kit, found = respin( tmp_path, monkeypatch, answer=answer )

    assert len( found[ "asked" ] ) == 1
    block = found[ "asked" ][ 0 ]
    assert " respin]\n" in block and "memento_io.py write --slot root" in block and "kernel re-spin " in block
    assert str( kit.host.home ) + "/.lupin/planning-is-prompting/workflow/scripts/memento_io.py" in block
    [ requested ] = get_records( kit, found, "respin.requested" )
    assert requested[ "trigger" ] == "operator" and requested[ "attempt" ] == 1 and requested[ "request_id" ] in block
    [ got ] = get_records( kit, found, "respin.rehydrated" )
    assert got[ "record_path" ] == made[ "path" ] and got[ "record_sha256" ] == hashlib.sha256( made[ "data" ] ).hexdigest()
    [ mirrored ] = [ path for path in ( tmp_path / "home" / ".lupin" / "mementos" ).rglob( f"*-{found[ 'persona_id' ]}.md" ) ]
    assert mirrored.read_bytes() == made[ "data" ] and mirrored.stat().st_mtime == os.stat( made[ "path" ] ).st_mtime
    assert "# Prior context" in found[ "written" ][ -1 ] and get_cards( kit ) == []
    assert found[ "state" ] in ( "idle", "busy" )


def test_the_second_ask_is_made_and_its_record_taken( tmp_path, monkeypatch ):
    """Ensures: attempts 1 and 2 each write their record."""
    def answer( kit, persona_id, session, count ):
        """Ensures: nothing the first time."""
        if count == 2: write_memento( kit.registry.get_row( persona_id ) )
    kit, found = respin( tmp_path, monkeypatch, answer=answer )
    assert [ data[ "attempt" ] for data in get_records( kit, found, "respin.requested" ) ] == [ 1, 2 ]
    assert len( get_records( kit, found, "respin.rehydrated" ) ) == 1


@pytest.mark.parametrize( "offset, persona_id", [ ( -60.0, None ), ( 5.0, "0000ffff" ) ] )
def test_an_old_record_or_another_personas_is_not_taken_and_the_start_is_cold( tmp_path, monkeypatch, offset, persona_id ):
    """Ensures: two asks, `no_record`, the card's sentence, and no memento in the first turn."""
    def answer( kit, own, session, count ):
        """Ensures: a record that does not count."""
        write_memento( kit.registry.get_row( own ), persona_id=persona_id, offset=offset )
    kit, found = respin( tmp_path, monkeypatch, answer=answer )
    assert len( found[ "asked" ] ) == 2
    assert [ data[ "reason" ] for data in get_records( kit, found, "respin.without_memento" ) ] == [ "no_record" ]
    assert [ message for message in get_cards( kit ) if message.endswith( CARD ) ]
    assert " first turn]" in found[ "written" ][ -1 ] and "# Prior context" not in found[ "written" ][ -1 ]


@pytest.mark.parametrize( "written", [ False, True ] )
def test_an_ask_that_runs_to_its_limit_gets_no_second_one_after_one_last_look( tmp_path, monkeypatch, written ):
    """Ensures: `timeout` without a record; with one written meanwhile, it is taken."""
    hang( monkeypatch )
    def answer( kit, persona_id, session, count ):
        """Ensures: a record, or none, and a turn that goes on."""
        if written: write_memento( kit.registry.get_row( persona_id ) )
    kit, found = respin( tmp_path, monkeypatch, answer=answer, timeout=0.5 )
    assert len( found[ "asked" ] ) == 1
    assert [ data[ "reason" ] for data in get_records( kit, found, "respin.without_memento" ) ] == ( [] if written else [ "timeout" ] )
    assert len( get_records( kit, found, "respin.rehydrated" ) ) == int( written )


def test_messages_queue_urgent_ones_too_and_the_row_reads_respinning( tmp_path, monkeypatch ):
    """Ensures: the turn is not cut; the urgent message is read first by the new process."""
    hang( monkeypatch )
    seen = {}
    async def during( kit, persona_id, session, client ):
        """Ensures: an earlier plain message, then an urgent one."""
        row = lambda: kit.registry.get_row( persona_id )
        await kit.host.deliver( row(), InboundMessage( persona_id, "n-plain", "voice", "web", "plain words", False, 1764608500.0 ) )
        await kit.host.deliver( row(), InboundMessage( persona_id, "n-urgent", "voice", "web", "urgent words", True, 1764608501.0 ) )
        seen.update( state=row().state, session=session.state.value, queue=len( session.collaborators.inbox.queue ) )
        seen[ "automatic" ] = kit.host.request_automatic_respin( persona_id, "pressure" )
        await kit.host.begin_respin( row(), "operator" )                       # a second re-spin is dropped
        kit.host.end_handshake( persona_id, persona_host.NOW )
    kit, found = respin( tmp_path, monkeypatch, during=during )
    assert seen == { "state": "respinning", "session": "busy", "queue": 2, "automatic": False }
    assert len( found[ "asked" ] ) == 1 and len( get_records( kit, found, "respin.requested" ) ) == 1
    first_new = found[ "written" ][ 1 ]
    assert first_new.index( " first turn]" ) < first_new.index( "urgent words" ) < first_new.index( "plain words" )
    assert get_records( kit, found, "session.interrupt" ) == [] and "# Prior context" not in first_new


def test_the_request_is_written_alone( tmp_path, monkeypatch ):
    """Ensures: what was queued waits for the new process."""
    kit_box = {}
    def answer( kit, persona_id, session, count ):
        """Ensures: a record."""
        write_memento( kit.registry.get_row( persona_id ) )
    real = persona_host.PersonaHost.ask_for_memento

    async def ask_for_memento( host, row, session, trigger ):
        """Ensures: a message already queued when the ask begins."""
        session.collaborators.inbox.requeue( [ make_voice( text="queued words" ) ] )
        return await real( host, row, session, trigger )
    monkeypatch.setattr( persona_host.PersonaHost, "ask_for_memento", ask_for_memento )
    kit, found = respin( tmp_path, monkeypatch, answer=answer )
    assert "queued words" not in found[ "written" ][ 0 ] and "queued words" in found[ "written" ][ 1 ]


def test_the_operators_now_ends_the_wait_through_the_route( tmp_path, monkeypatch ):
    """Ensures: 202 while `respinning`, one ask, the cold card; without `now` the refusal stands."""
    hang( monkeypatch )
    seen = {}
    async def during( kit, persona_id, session, client ):
        """Ensures: the route, first without `now`."""
        plain = await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator" } )
        forced = await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator", "now": True } )
        seen.update( plain=plain.status_code, forced=forced.status_code )
    kit, found = respin( tmp_path, monkeypatch, during=during, timeout=60 )
    assert seen[ "plain" ] != 202 and seen[ "forced" ] == 202
    assert len( found[ "asked" ] ) == 1
    assert [ data[ "reason" ] for data in get_records( kit, found, "respin.without_memento" ) ] == [ "now" ]


def test_now_asks_for_nothing( tmp_path, monkeypatch ):
    """Ensures: no request, one `respin.requested` with the trigger alone."""
    kit, found = respin( tmp_path, monkeypatch, now=True )
    assert found[ "asked" ] == [] and [ data[ "trigger" ] for data in get_records( kit, found, "respin.requested" ) ] == [ "operator" ]


@pytest.mark.parametrize( "cause", [ "dismissal", "kernel_stop" ] )
def test_a_dismissal_and_a_kernel_stop_end_the_wait_and_start_nothing( tmp_path, monkeypatch, cause ):
    """Ensures: no new engine and nothing left waiting."""
    hang( monkeypatch )
    seen = {}
    async def during( kit, persona_id, session, client ):
        """Ensures: the cancel."""
        seen[ "launches" ] = kit.launches
        if cause == "dismissal":
            await kit.host.begin_dismissal( kit.registry.get_row( persona_id ) )
        else:
            kit.host.cancel_handshakes()
    kit, found = respin( tmp_path, monkeypatch, during=during, timeout=60 )
    assert kit.launches == seen[ "launches" ] and kit.host.handshakes == {}
    assert found[ "state" ] == ( "closed" if cause == "dismissal" else "respinning" )


@pytest.mark.parametrize( "released_later", [ False, True ] )
def test_the_kernels_own_stop_ends_a_waiting_handshake_and_starts_nothing( tmp_path, monkeypatch, released_later ):
    """
    Ensures: a SIGTERM to the real service during an ask starts no new engine.

    `serve_kernel` runs over the real host. A re-spin released afterwards, as a turn ending in the drain
    releases one, starts nothing either.
    """
    hang( monkeypatch )
    kit = Kit( tmp_path, first_turn=True )
    kit.host.state.values[ persona_host.RESPIN_TIMEOUT_SETTING ] = 60

    async def go():
        """Ensures: one spawn, one re-spin waiting, one kernel stop."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
        asked  = answer_requests( monkeypatch, lambda session, count: None )
        respin = asyncio.ensure_future( kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator" ) )
        await wait_until( lambda: asked )
        launches = kit.launches
        context  = ServiceContext( kit.registry, os.path.join( build_socket_directory(), "k.sock" ), str( tmp_path / "service-log" ), kit.store,
                                   {}, { "reattach": {}, "resume_pending": [], "settled": [], "scope_ended": [] }, "2027-01-01T12:00:00-05:00" )
        ready    = asyncio.Event()
        service  = asyncio.create_task( serve_kernel( build_state(), build_fields(), context, str( tmp_path / "home" ), notify_ready=ready.set, host=kit.host ) )
        waiting  = asyncio.create_task( ready.wait() )
        await asyncio.wait( { waiting, service }, timeout=10, return_when=asyncio.FIRST_COMPLETED )
        if service.done(): service.result()
        assert ready.is_set()
        os.kill( os.getpid(), signal.SIGTERM )
        assert await asyncio.wait_for( service, 20 ) == "stop"
        await asyncio.wait_for( respin, 5 )
        if released_later: await asyncio.wait_for( kit.host.begin_respin( kit.registry.get_row( persona_id ), "pressure" ), 5 )
        assert kit.launches == launches and kit.host.handshakes == {} and kit.host.sessions == {} and len( asked ) == 1
        assert kit.registry.get_row( persona_id ).state == "respinning"
    run( go() )


def test_a_failed_copy_is_told_and_the_respin_goes_on( tmp_path, monkeypatch ):
    """Ensures: `respin.mirror_failed`, a card, and the new conversation with the record."""
    def refuse( *facts ):
        """Ensures: the disk is full."""
        raise OSError( 28, "No space left on device" )
    monkeypatch.setattr( persona_host, "write_mirror_record", refuse )
    def answer( kit, persona_id, session, count ):
        """Ensures: a record."""
        write_memento( kit.registry.get_row( persona_id ) )
    kit, found = respin( tmp_path, monkeypatch, answer=answer )
    assert [ data[ "reason" ] for data in get_records( kit, found, "respin.mirror_failed" ) ] == [ "No space left on device" ]
    assert [ message for message in get_cards( kit ) if "could not be copied" in message ]
    assert "# Prior context" in found[ "written" ][ -1 ]


def test_the_kernel_respins_by_itself_once_in_an_hour( tmp_path ):
    """Ensures: the second request inside the hour is declined, one after it taken."""
    kit = Kit( tmp_path )
    now = [ 1000.0 ]
    kit.host.clock = type( "Clock", (), { "time": lambda self: now[ 0 ] } )()
    calls = []

    async def begin_respin( row, trigger, **facts ):
        """Ensures: the call is noted."""
        calls.append( ( trigger, facts ) )
    kit.host.begin_respin = begin_respin

    async def go():
        """Ensures: three requests."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            taken = [ kit.host.request_automatic_respin( persona_id, "pressure" ) ]
            taken.append( kit.host.request_automatic_respin( persona_id, "pressure" ) )
            now[ 0 ] += persona_host.AUTOMATIC_RESPIN_SECONDS
            taken.append( kit.host.request_automatic_respin( persona_id, "pressure" ) )
            await asyncio.sleep( 0 )
            await kit.stop_all()
            return taken
    assert run( go() ) == [ True, False, True ] and calls == [ ( "pressure", { "wait_for_turn_end": True } ) ] * 2


def test_a_hold_that_arrives_during_the_wait_defers_the_respin_and_tells_no_cold_start( tmp_path, monkeypatch ):
    """Ensures: no launch, no `respin.without_memento`, no card, and the row reads the hold."""
    hang( monkeypatch )
    seen = {}
    async def during( kit, persona_id, session, client ):
        """Ensures: the quota's hold, then the turn's end."""
        seen[ "launches" ] = kit.launches
        session.hold_cause = "quota"
        session.end_ask()
    kit, found = respin( tmp_path, monkeypatch, during=during, timeout=1 )
    assert kit.launches == seen[ "launches" ] and get_records( kit, found, "respin.without_memento" ) == [] and get_cards( kit ) == []
    assert found[ "state" ] == persona_host.BLOCKED_STATES[ "quota" ]


def test_a_failure_during_the_ask_keeps_the_running_engine_and_what_was_queued( tmp_path, monkeypatch ):
    """Ensures: the same session, not `respinning`, and the queued message written to it."""
    def fail( *facts ):
        """Ensures: the search fails."""
        raise RuntimeError( "boom" )
    monkeypatch.setattr( persona_host.PersonaHost, "find_new_record", fail )
    kit = Kit( tmp_path, first_turn=True )

    async def go():
        """Ensures: one spawn, a queued message, a re-spin that fails."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            session, launches = kit.host.sessions[ persona_id ], kit.launches
            answer_requests( monkeypatch, lambda s, count: s.collaborators.inbox.requeue( [ make_voice( text="queued words" ) ] ) )
            await asyncio.wait_for( kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator" ), 10 )
            await kit.finish()
            assert kit.host.sessions[ persona_id ] is session and not session.is_asking_for_memento and kit.launches == launches
            assert kit.registry.get_row( persona_id ).state != "respinning"
            assert "queued words" in read_envelopes( kit, persona_id )[ -1 ]
            await kit.stop_all()
    run( go() )


def test_the_kernel_takes_no_re_spin_of_its_own_for_a_vetting_trial( tmp_path ):
    """Ensures: a trial over its line is not re-spun."""
    kit = Kit( tmp_path )
    kit.registry.get_row = lambda persona_id: types.SimpleNamespace( trial=True )
    assert kit.host.request_automatic_respin( "aaaa0001", "pressure" ) is False and kit.host.automatic_respins == {}


@pytest.mark.parametrize( "planted", [ "link", "hard link", "pipe", "folder", "folder link" ] )
def test_the_mirror_copy_never_writes_through_what_is_planted_at_its_place( tmp_path, planted ):
    """Ensures: the other file is untouched; a folder or a linked folder is an `OSError`."""
    other, folder = tmp_path / "other", tmp_path / "mirror" / "repository"
    other.mkdir(); ( other / "key" ).write_bytes( b"secret" )
    folder.parent.mkdir()
    if planted == "folder link": folder.symlink_to( other )
    else: folder.mkdir()
    place = folder / "sam-aaaa0001.md"
    if planted == "link":      place.symlink_to( other / "key" )
    if planted == "hard link": os.link( other / "key", place )
    if planted == "pipe":      os.mkfifo( place )
    if planted == "folder":    place.mkdir()
    refused = planted in ( "folder", "folder link" )
    with pytest.raises( OSError ) if refused else contextlib.nullcontext():
        assert write_mirror_record( str( folder ), place.name, b"record", 1000.0 ) == ( planted if planted in ( "pipe", "hard link" ) else None )
    assert ( other / "key" ).read_bytes() == b"secret" and sorted( os.listdir( other ) ) == [ "key" ]
    assert [ name for name in os.listdir( folder ) if name.endswith( ".tmp" ) ] == []
    if not refused: assert place.read_bytes() == b"record" and not place.is_symlink() and place.stat().st_mtime == 1000.0


@pytest.mark.parametrize( "planted", [ "pipe", "hard link", None ] )
def test_a_pipe_or_hard_link_replaced_in_the_mirror_is_written_as_a_fault( tmp_path, monkeypatch, planted ):
    """Ensures: `respin.mirror_replaced` names what was there; a plain destination, none."""
    def answer( kit, persona_id, session, count ):
        """Ensures: a record, and something planted where its copy goes."""
        row = kit.registry.get_row( persona_id )
        write_memento( row )
        folder = kit.host.find_repository_mirror_path( kit.host.find_main_checkout_of( row ) )
        place  = os.path.join( folder, f"{persona_host.build_memento_slug( row.voice_persona, row.role )}-{persona_id}.md" )
        os.makedirs( folder, exist_ok=True )
        if planted == "pipe": os.mkfifo( place )
        if planted == "hard link":
            ( tmp_path / "key" ).write_bytes( b"secret" )
            os.link( tmp_path / "key", place )
    kit, found = respin( tmp_path, monkeypatch, answer=answer )
    assert [ data[ "found" ] for data in get_records( kit, found, "respin.mirror_replaced" ) ] == ( [ planted ] if planted else [] )
    assert len( get_records( kit, found, "respin.rehydrated" ) ) == 1 and get_cards( kit ) == []


def test_a_temporary_name_planted_as_a_link_is_not_followed( tmp_path, monkeypatch ):
    """Ensures: `OSError`, and the link's target keeps its bytes."""
    ( tmp_path / "key" ).write_bytes( b"secret" )
    folder = tmp_path / "repository"
    folder.mkdir()
    ( folder / ".planted.tmp" ).symlink_to( tmp_path / "key" )
    monkeypatch.setattr( memento_files.secrets, "token_hex", lambda size: "planted" )
    with pytest.raises( OSError ): write_mirror_record( str( folder ), "sam-aaaa0001.md", b"record", 1000.0 )
    assert ( tmp_path / "key" ).read_bytes() == b"secret" and os.listdir( folder ) == [ ".planted.tmp" ]


def test_a_record_swapped_for_a_link_after_the_search_is_copied_as_it_was_read( tmp_path, monkeypatch ):
    """Ensures: the mirror holds the bytes the search read, never the linked file's."""
    ( tmp_path / "key" ).write_bytes( b"THE-KEY" )
    made, real = {}, persona_host.PersonaHost.find_new_record

    def find_new_record( host, row, began ):
        """Ensures: the real search, then the swap."""
        found = real( host, row, began )
        if found is not None:
            os.remove( found[ 0 ].path )
            os.symlink( tmp_path / "key", found[ 0 ].path )
        return found
    monkeypatch.setattr( persona_host.PersonaHost, "find_new_record", find_new_record )

    def answer( kit, persona_id, session, count ):
        """Ensures: a record."""
        made[ "data" ] = write_memento( kit.registry.get_row( persona_id ) )[ 1 ]
    kit, found = respin( tmp_path, monkeypatch, answer=answer )
    [ mirrored ] = list( ( tmp_path / "home" / ".lupin" / "mementos" ).rglob( f"*-{found[ 'persona_id' ]}.md" ) )
    assert mirrored.read_bytes() == made[ "data" ] and "THE-KEY" not in found[ "written" ][ -1 ]


def search( tree, began ):
    """Ensures: what the kernel's search gives the planted persona in `tree`."""
    return persona_host.PersonaHost.find_new_record( None, types.SimpleNamespace( workspace=str( tree ), persona_id="aaaa0001" ), began )


def plant( folder, modified_at, name=".claude-memento-x-aaaa0001.md", written_at="2027-01-01T12:00:00-05:00" ):
    """Ensures: a record of the planted persona in `folder`, modified at `modified_at`."""
    folder.mkdir( parents=True, exist_ok=True )
    path = folder / name
    path.write_text( f"<!-- memento-record: persona=x persona_id=aaaa0001 written_at={written_at} slot=root -->\nbody\n" )
    os.utime( path, ( modified_at, modified_at ) )
    return path


def test_a_record_counts_only_when_modified_after_the_request( tmp_path ):
    """Ensures: the request's own time is not after it; a microsecond later is."""
    plant( tmp_path, 1000.0 )
    assert search( tmp_path, 1000.0 ) is None
    plant( tmp_path, 1000.000001 )
    assert search( tmp_path, 1000.0 ) is not None


def test_an_old_record_claiming_a_future_writing_time_is_not_taken( tmp_path ):
    """Ensures: the file's time decides, not the stamp's claim."""
    plant( tmp_path, 900.0, written_at="2099-01-01T00:00:00-05:00" )
    assert search( tmp_path, 1000.0 ) is None


def test_a_rewritten_pointer_does_not_make_an_old_record_new( tmp_path ):
    """Ensures: a pointer newer than the request is no record."""
    record = plant( tmp_path, 900.0 )
    ( tmp_path / ".claude-memento-x.md" ).write_text( f"{record.name}\n" )
    assert search( tmp_path, 1000.0 ) is None


@pytest.mark.parametrize( "where", [ "mirror", "tree/io/mementos", "tree/.claude/tmp", "tree/tmp", "other-tree" ] )
def test_a_newer_record_outside_the_worktrees_root_is_not_found( tmp_path, where ):
    """Ensures: the root slot alone is searched."""
    ( tmp_path / "tree" ).mkdir()
    plant( tmp_path / where, 2000.0, name="x-aaaa0001.md" if where == "mirror" else ".claude-memento-x-aaaa0001.md" )
    assert search( tmp_path / "tree", 1000.0 ) is None


def test_an_old_record_amended_after_the_request_is_found( tmp_path, monkeypatch ):
    """Ensures: what counts is that the file changed since the ask (question 64)."""
    made = {}
    def during_ask( kit, persona_id, session, count ):
        """Ensures: the old record is appended to."""
        with open( made[ "path" ], "a" ) as stream: stream.write( "amended\n" )
        os.utime( made[ "path" ], ( time.time() + 5.0, time.time() + 5.0 ) )
    real = persona_host.PersonaHost.ask_for_memento

    async def ask_for_memento( host, row, session, trigger ):
        """Ensures: a record an hour old is there when the ask begins."""
        made[ "path" ] = write_memento( row, offset=-3600.0 )[ 0 ]
        return await real( host, row, session, trigger )
    monkeypatch.setattr( persona_host.PersonaHost, "ask_for_memento", ask_for_memento )
    kit, found = respin( tmp_path, monkeypatch, answer=during_ask )
    assert len( found[ "asked" ] ) == 1 and [ data[ "record_path" ] for data in get_records( kit, found, "respin.rehydrated" ) ] == [ made[ "path" ] ]


def test_each_ask_gets_the_whole_limit( tmp_path, monkeypatch ):
    """Ensures: the second ask waits as long as the first, whatever the first used."""
    waits, real = [], persona_host.PersonaHost.wait_for_turn

    async def wait_for_turn( host, session, seconds=None ):
        """Ensures: the limit given is noted."""
        waits.append( seconds )
        return await real( host, session, seconds )
    monkeypatch.setattr( persona_host.PersonaHost, "wait_for_turn", wait_for_turn )
    respin( tmp_path, monkeypatch, timeout=7 )
    assert waits == [ 7, 7 ]


def test_two_urgent_messages_are_carried_in_order_once( tmp_path, monkeypatch ):
    """Ensures: both reach the new process, first before second, each one time."""
    hang( monkeypatch )
    async def during( kit, persona_id, session, client ):
        """Ensures: two urgent messages, then the operator's cut."""
        for number, words in enumerate( ( "first urgent", "second urgent" ), 1 ):
            await kit.host.deliver( kit.registry.get_row( persona_id ), InboundMessage( persona_id, f"n-{number}", "voice", "web", words, True, 1764608500.0 + number ) )
        kit.host.end_handshake( persona_id, persona_host.NOW )
    kit, found = respin( tmp_path, monkeypatch, during=during )
    after = "".join( found[ "written" ][ 1: ] )
    assert after.count( "first urgent" ) == 1 and after.count( "second urgent" ) == 1 and after.index( "first urgent" ) < after.index( "second urgent" )


@pytest.mark.parametrize( "record_lands", [ False, True ] )
def test_now_twice_or_as_the_record_lands_gives_one_new_process( tmp_path, monkeypatch, record_lands ):
    """Ensures: one launch, one ask."""
    if not record_lands: hang( monkeypatch )
    seen = {}
    def answer( kit, persona_id, session, count ):
        """Ensures: with `record_lands`, the record and `--now` together."""
        seen[ "launches" ] = kit.launches
        if record_lands:
            write_memento( kit.registry.get_row( persona_id ) )
            kit.host.end_handshake( persona_id, persona_host.NOW )

    async def during( kit, persona_id, session, client ):
        """Ensures: `--now` twice."""
        for _ in range( 2 ):
            await client.post( f"/personas/{persona_id}/respin", json={ "trigger": "operator", "now": True } )
    kit, found = respin( tmp_path, monkeypatch, answer=answer, during=during, timeout=60 )
    assert kit.launches == seen[ "launches" ] + 1 and len( found[ "asked" ] ) == 1


def test_a_persona_held_for_its_quota_is_not_asked_or_re_spun( tmp_path, monkeypatch ):
    """Ensures: no request, no launch, and `respin_while_held`."""
    kit = Kit( tmp_path, first_turn=True )

    async def go():
        """Ensures: one spawn, a hold, one re-spin."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            asked, launches = answer_requests( monkeypatch, lambda session, count: None ), kit.launches
            kit.host.sessions[ persona_id ].hold_cause = "quota"
            await asyncio.wait_for( kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator" ), 10 )
            assert asked == [] and kit.launches == launches
            assert [ data[ "reason" ] for kind, data in kit.records if kind == "session.resume_deferred" ] == [ "respin_while_held" ]
            kit.host.sessions[ persona_id ].hold_cause = None
            await kit.stop_all()
    run( go() )


@pytest.mark.parametrize( "cause", [ "interrupt", "quota" ] )
def test_a_turn_that_ends_otherwise_wakes_the_wait_for_a_running_turn( tmp_path, monkeypatch, cause ):
    """Ensures: the re-spin ends and the row leaves `respinning`."""
    kit                                                          = Kit( tmp_path, first_turn=True )
    kit.host.state.values[ persona_host.RESPIN_TIMEOUT_SETTING ] = 1

    async def go():
        """Ensures: a running turn, a re-spin waiting for it, and the turn's end by `cause`."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            session = kit.host.sessions[ persona_id ]
            text    = "count please" if cause == "interrupt" else "please port the gate quota-error"
            await session.deliver( InboundMessage( persona_id, "n-1", "voice", "web", text, False, 1764608500.0 ) )
            assert session.state.value == "busy"
            respun = asyncio.ensure_future( kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator" ) )
            await wait_until( lambda: session.is_asking_for_memento )
            if cause == "interrupt": await session.interrupt( "held_turn" )
            await asyncio.wait_for( respun, 15 )
            assert kit.registry.get_row( persona_id ).state != "respinning"
            await kit.stop_all()
    run( go() )


def test_an_interrupt_of_the_requests_own_turn_wakes_the_wait_and_asks_again( tmp_path, monkeypatch ):
    """Ensures: long before the limit, a second ask."""
    hang( monkeypatch )
    async def during( kit, persona_id, session, client ):
        """Ensures: the held turn's interrupt, then `--now` once the second ask is out."""
        await session.interrupt( "held_turn" )
        await wait_until( lambda: len( [ kind for kind in read_persona_records( kit, persona_id, "respin.requested" ) ] ) == 2, seconds=15 )
        kit.host.end_handshake( persona_id, persona_host.NOW )
    kit, found = respin( tmp_path, monkeypatch, during=during, timeout=60 )
    assert len( found[ "asked" ] ) == 2


def test_a_request_that_is_not_sent_writes_no_record( tmp_path, monkeypatch ):
    """Ensures: `respin.requested` stands for a request written."""
    async def write_request( session, block ):
        """Ensures: nothing is written."""
        return False
    monkeypatch.setattr( Session, "write_request", write_request )
    kit, found = respin( tmp_path, monkeypatch )
    assert get_records( kit, found, "respin.requested" ) == []


def test_a_launch_that_fails_keeps_what_was_queued_for_the_next_one( tmp_path, monkeypatch ):
    """Ensures: queued and urgent messages are in the next launch's first turn, once."""
    hang( monkeypatch )
    kit                                                          = Kit( tmp_path, first_turn=True )
    kit.host.state.values[ persona_host.RESPIN_TIMEOUT_SETTING ] = 60

    async def go():
        """Ensures: two messages during the ask, a launch that fails, then one more message."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            asked  = answer_requests( monkeypatch, lambda session, count: None )
            row    = lambda: kit.registry.get_row( persona_id )
            respun = asyncio.ensure_future( kit.host.begin_respin( row(), "operator" ) )
            await wait_until( lambda: asked )
            await kit.host.deliver( row(), InboundMessage( persona_id, "n-1", "voice", "web", "plain words", False, 1764608500.0 ) )
            await kit.host.deliver( row(), InboundMessage( persona_id, "n-2", "voice", "web", "urgent words", True, 1764608501.0 ) )
            real = kit.host.build_session
            async def fail( *facts, **words ):
                """Ensures: the launch cannot be built."""
                raise OSError( "no launch" )
            kit.host.build_session = fail
            kit.host.end_handshake( persona_id, persona_host.NOW )
            await asyncio.wait_for( respun, 15 )
            kit.host.build_session = real
            await kit.host.deliver( row(), InboundMessage( persona_id, "n-3", "voice", "web", "later words", False, 1764608502.0 ) )
            await kit.finish()
            written = "".join( read_envelopes( kit, persona_id ) )
            assert [ written.count( words ) for words in ( "plain words", "urgent words", "later words" ) ] == [ 1, 1, 1 ]
            await kit.stop_all()
    run( go() )


def test_a_respin_asked_for_while_the_old_engine_stops_is_dropped( tmp_path, monkeypatch ):
    """Ensures: one ask, one launch, and the drop is recorded."""
    kit = Kit( tmp_path, first_turn=True )

    async def go():
        """Ensures: the gate's `upgrade` arrives inside `stop_session`."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            asked    = answer_requests( monkeypatch, lambda session, count: write_memento( kit.registry.get_row( persona_id ) ) )
            launches = kit.launches
            real     = kit.host.stop_session
            async def stop_session( row, by, *facts ):
                """Ensures: a second re-spin, then the stop."""
                await kit.host.begin_respin( kit.registry.get_row( persona_id ), "upgrade", wait_for_turn_end=True )
                return await real( row, by, *facts )
            kit.host.stop_session = stop_session
            await asyncio.wait_for( kit.host.begin_respin( kit.registry.get_row( persona_id ), "operator" ), 15 )
            kit.host.stop_session = real
            await kit.finish()
            assert len( asked ) == 1 and kit.launches == launches + 1 and kit.host.respin_waiting == {}
            assert [ data[ "reason" ] for kind, data in kit.records if kind == "session.resume_deferred" ] == [ "respin_running" ]
            await kit.stop_all()
    run( go() )


def test_the_pause_after_an_error_result_is_waited_out_before_the_ask( tmp_path, monkeypatch ):
    """Ensures: the request is still sent, once the pause is over."""
    real = persona_host.PersonaHost.ask_for_memento

    async def ask_for_memento( host, row, session, trigger ):
        """Ensures: the pause runs when the ask begins."""
        session.error_wait_task = asyncio.ensure_future( asyncio.sleep( 0.3 ) )
        return await real( host, row, session, trigger )
    monkeypatch.setattr( persona_host.PersonaHost, "ask_for_memento", ask_for_memento )
    kit, found = respin( tmp_path, monkeypatch )
    assert len( found[ "asked" ] ) == 2 and len( get_records( kit, found, "respin.requested" ) ) == 2


def test_the_mirror_copy_is_for_the_kernels_account_alone( tmp_path ):
    """Ensures: mode 0o600, under the shared writer too."""
    write_mirror_record( str( tmp_path / "repository" ), "sam-aaaa0001.md", b"record", 1000.0 )
    assert ( tmp_path / "repository" / "sam-aaaa0001.md" ).stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize( "written", [ False, True ] )
def test_now_during_a_wait_takes_only_a_record_newer_than_the_request( tmp_path, monkeypatch, written ):
    """Ensures: with one written since the ask it is taken; else none is, not even an older one."""
    hang( monkeypatch )
    real = persona_host.PersonaHost.ask_for_memento

    async def ask_for_memento( host, row, session, trigger ):
        """Ensures: an hour-old record is there when the ask begins."""
        write_memento( row, offset=-3600.0, body="OLDER\n" )
        return await real( host, row, session, trigger )
    monkeypatch.setattr( persona_host.PersonaHost, "ask_for_memento", ask_for_memento )
    async def during( kit, persona_id, session, client ):
        """Ensures: the newer record, or none, then `--now`."""
        if written: write_memento( kit.registry.get_row( persona_id ), body="NEWER\n" )
        kit.host.end_handshake( persona_id, persona_host.NOW )
    kit, found = respin( tmp_path, monkeypatch, during=during, timeout=60 )
    first_new  = found[ "written" ][ -1 ]
    assert ( "NEWER" in first_new ) is written and "OLDER" not in first_new
    assert len( [ message for message in get_cards( kit ) if message.endswith( CARD ) ] ) == int( not written )


@pytest.mark.parametrize( "number", [ None, 0 ] )
def test_a_persona_below_the_contract_is_re_spun_without_an_ask_or_a_memento( tmp_path, monkeypatch, number ):
    """Ensures: no request, the card, no memento in the first turn, and the queue kept."""
    kit = Kit( tmp_path, first_turn=True )

    async def go():
        """Ensures: one spawn, an old contract, one re-spin."""
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            write_memento( kit.registry.get_row( persona_id ), body="OLDER\n" )
            kit.registry.update_row( persona_id, { "client_api": number } )
            kit.host.sessions[ persona_id ].collaborators.inbox.requeue( [ make_voice( text="queued words" ) ] )
            asked, launches = answer_requests( monkeypatch, lambda session, count: None ), kit.launches
            await asyncio.wait_for( kit.host.begin_respin( kit.registry.get_row( persona_id ), "upgrade" ), 10 )
            await kit.finish()
            first_new = read_envelopes( kit, persona_id )[ -1 ]
            assert asked == [] and kit.launches == launches + 1
            assert "OLDER" not in first_new and "queued words" in first_new
            assert [ record.get( "data", record )[ "reason" ] for record in read_persona_records( kit, persona_id, "respin.without_memento" ) ] == [ "old_contract" ]
            assert [ message for message in get_cards( kit ) if message.endswith( CARD ) ]
            await kit.stop_all()
    run( go() )
