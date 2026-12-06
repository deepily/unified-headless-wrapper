"""
A persona's socket on fakes (the plan of stage 2, Section E, E1 and E4; Phase 1 spec, rows 217, 210 and 212): the copied listener's four
differences, the sign-in and its gate, the reconnect and its records, the catch-up, the hand-off of every frame, and one socket for
each spawned and each adopted persona. Every connection, request and wait is a stand-in: no network, no engine, no test VM.
"""
import asyncio
import inspect
import json
import re
import time
import types
from zoneinfo import ZoneInfo

import pytest

from uhw_kernel import lupin_listener, lupin_listener_figures
from uhw_kernel.config.kernel_settings import SIGN_IN_SECTION
from uhw_kernel.inbox import Inbox, Ledger
from uhw_kernel.lupin_compat import LISTENER_PREFIX
from uhw_kernel.persona_socket import PersonaSocket, PersonaSockets, SocketCollaborators
from uhw_kernel.socket_sign_in import SignInGate
from uhw_kernel.tests.test_session import wait_until

ZONE      = ZoneInfo( "America/New_York" )
PERSONA   = "aaaa0001"
PASSWORD  = "made-up-word"
ADDRESS   = "service@example.org"
KEY       = "k" * 72
TOKEN     = "jwt-value"
LOGIN     = "http://lupin.test/auth/login"


def run( coroutine ): return asyncio.run( coroutine )


class FakeConnection:
    """One accepted socket: answers the first message with `auth_success`, yields its frames, then ends as told (`closed`, `error` or `hold`)."""

    def __init__( self, frames=(), end="closed", auth="auth_success" ):
        self.frames, self.end, self.auth = list( frames ), end, auth
        self.sent, self.released = [], asyncio.Event()

    async def __aenter__( self ): return self
    async def __aexit__( self, *error ): return False
    async def send( self, text ): self.sent.append( json.loads( text ) )
    async def recv( self ): return json.dumps( { "type": self.auth, "user_id": "u-1" } )
    async def close( self ): self.released.set()

    def __aiter__( self ): return self.iterate()

    async def iterate( self ):
        for frame in self.frames: yield frame if isinstance( frame, str ) else json.dumps( frame )
        if self.end == "hold": await self.released.wait()
        if self.end == "error": raise ConnectionError( "the connection was cut" )


class FakeLupin:
    """The sender, the connect and the sleep of a socket, each recording its calls; `routes` maps a path to a list of ( status, reply ) taken in turn."""

    def __init__( self, connections=(), routes=None ):
        self.connections = list( connections )
        self.routes      = { path: list( answers ) for path, answers in ( routes or {} ).items() }
        self.requests    = []                 # ( method, address, body )
        self.addresses   = []                 # the sockets' addresses
        self.delays      = []
        self.opened      = []

    async def send( self, address, headers, method, timeout_seconds, open_url=None, body=None ):
        self.requests.append( ( method, address, body, dict( headers ), timeout_seconds ) )
        path = address.split( "lupin.test", 1 )[ 1 ].split( "?" )[ 0 ]
        answers = self.routes.get( path, [] )
        if not answers: return None, None
        return answers.pop( 0 ) if len( answers ) > 1 else answers[ 0 ]

    def connect( self, address ):
        self.addresses.append( address )
        if not self.connections: raise OSError( "refused" )
        connection = self.connections.pop( 0 )
        self.opened.append( connection )
        return connection

    async def sleep( self, seconds ):
        self.delays.append( seconds )
        await asyncio.sleep( 0.001 )

    def asked( self, path ): return [ request for request in self.requests if path in request[ 1 ] ]


def signed_in(): return { "/auth/login": [ ( 200, { "tokens": { "access_token": TOKEN } } ) ] }


class Harness:
    """One persona's socket over the fakes, a real Inbox on a temporary ledger, and the records, cards and frames it produced."""

    def __init__( self, tmp_path, lupin, voice_name="mr radio", gate=None, deliver=None, ledger_dm_cursor=None, credentials="ok", clock=None, deliver_pulled=None ):
        self.lupin, self.records, self.cards, self.frames, self.pulled = lupin, [], [], [], []
        self.gate   = gate or SignInGate()
        self.ledger = Ledger( str( tmp_path / "inbox.json" ), ZONE, time )
        self.ledger.read_file()
        if ledger_dm_cursor: self.ledger.dm_cursor = ledger_dm_cursor
        self.inbox  = Inbox( PERSONA, self.ledger, lambda kind, data, turn_id=None: self.records.append( ( kind, data ) ), ZONE, time )
        if credentials == "ok": read_credentials = lambda: ( ( ADDRESS, PASSWORD ), None )
        else:                   read_credentials = lambda: ( None, "Section [lupin] of ~/.lupin/config must hold both an email and a password." )

        async def default_deliver( persona_id, event_type, event_data ): self.frames.append( ( persona_id, event_type, event_data ) )

        async def default_deliver_pulled( persona_id, message ):                     # the host's delivery reduced to its first step: the inbox receives it
            self.pulled.append( message )
            self.inbox.receive( message, "pull" )

        self.collaborators = SocketCollaborators(
            url="http://lupin.test", key=KEY, timeout_seconds=7, section="lupin", read_credentials=read_credentials, gate=self.gate,
            write_record=lambda persona_id, kind, data: self.records.append( ( kind, data ) ),
            post_card=lambda card, **context: self.cards.append( ( card, context ) ), get_inbox=lambda persona_id: self.inbox,
            deliver=deliver or default_deliver, deliver_pulled=deliver_pulled or default_deliver_pulled, send=lupin.send, sleep=lupin.sleep, connect=lupin.connect, **( { "clock": clock } if clock else {} ) )
        self.socket = PersonaSocket( PERSONA, voice_name, self.collaborators )

    def kinds( self ): return [ kind for kind, data in self.records ]
    def of( self, kind ): return [ data for name, data in self.records if name == kind ]

    async def start( self ): self.task = asyncio.ensure_future( self.socket.run() )

    async def finish( self ):
        await self.socket.stop()
        self.task.cancel()
        try: await self.task
        except asyncio.CancelledError: pass


def answer_item( number, asker=PERSONA, answered="2026-12-04T20:00:%02d" ):
    return { "id": f"n-{number:04d}", "question": "Which one?", "response_value": "the first", "responded_at": answered % ( number % 60 ), "session_hash8": asker }


def dm_item( number, to=PERSONA, created="2026-12-04T21:00:%02d" ):
    return { "message_id": f"m-{number:04d}", "body": f"hello {number}", "created_at": created % ( number % 60 ), "recipient_session_hash8": to,
             "sender_id": "agent@x#bbbb0002", "sender_persona": "maria", "thread_id": "t-1" }


# ---- the copy's four differences (row 217, rulings 1 to 3; row 210, part 4) ---------------------------------------------------------

def test_the_copy_has_no_limit_of_attempts_and_prints_neither_the_token_nor_the_address():
    source = inspect.getsource( lupin_listener )
    assert "MAX_ATTEMPTS" not in source and "Giving up" not in source and not hasattr( lupin_listener_figures, "RECONNECT_MAX_ATTEMPTS" )
    assert "self.email" not in source and "self.password" not in source and "import requests" not in source
    for line in source.splitlines():
        if "print(" in line or "_log(" in line:
            assert "self._token" not in line and "address" not in line.replace( "build_socket_address", "" ).replace( "Connecting to {address}", "" ), line
    assert "from uhw_kernel.lupin_sender" not in source                      # the sender is handed in, so the copy stays a listener


def test_the_copys_wait_is_the_lupin_schedule_and_never_passes_ten_seconds_at_any_attempt( ):
    listener = PersonaSocket( PERSONA, None, types.SimpleNamespace( url="http://lupin.test", read_credentials=None, gate=None, sleep=None, connect=None ) )
    delays = []
    for attempt in ( 1, 2, 3, 4, 5, 6, 50, 1023, 1024, 5000, 10 ** 6 ):
        listener._attempt = attempt
        delays.append( listener._get_next_delay() )
    assert all( 0 < delay <= 10.0 for delay in delays )
    assert all( delay >= 5.0 for delay in delays[ 4: ] )                      # at the cap the wait is between 5 and 10 seconds
    assert [ 1.0 <= delay <= 2.0 for delay in delays[ :1 ] ] == [ True ]


def test_the_loop_keeps_trying_past_the_originals_ten_attempts( tmp_path ):
    async def go():
        lupin   = FakeLupin( routes={ "/auth/login": [ ( 503, None ) ] } )
        harness = Harness( tmp_path, lupin )
        await harness.start()
        await wait_until( lambda: len( lupin.asked( "/auth/login" ) ) >= 30 )
        await harness.finish()
        assert harness.gate.may_try() and harness.records == []
        assert all( 0 < delay <= 10.0 for delay in lupin.delays )
    run( go() )


# ---- the sign-in through the sender, and its gate (row 210) -------------------------------------------------------------------------

def test_the_sign_in_is_one_post_through_the_sender_with_the_key_and_the_time_limit_and_the_first_message_has_four_fields( tmp_path ):
    async def go():
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], signed_in() )
        harness = Harness( tmp_path, lupin )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.connected" ) )
        method, address, body, headers, timeout = lupin.asked( "/auth/login" )[ 0 ]
        assert ( method, address, body, timeout ) == ( "POST", LOGIN, { "email": ADDRESS, "password": PASSWORD }, 7 )
        assert headers[ "X-API-Key" ] == KEY and headers[ "Content-Type" ] == "application/json"
        assert lupin.addresses == [ f"ws://lupin.test/ws/queue/{LISTENER_PREFIX}{PERSONA}" ]
        first = lupin.opened[ 0 ].sent[ 0 ]
        assert sorted( first ) == [ "session_id", "subscribed_events", "token", "type" ]
        assert first[ "type" ] == "auth_request" and first[ "token" ] == f"Bearer {TOKEN}" and first[ "session_id" ] == f"{LISTENER_PREFIX}{PERSONA}"
        await harness.finish()
        assert PASSWORD not in repr( harness.records ) and PASSWORD not in repr( harness.cards )
    run( go() )


@pytest.mark.parametrize( "status", [ 401, 403, 429 ] )
def test_a_refusal_closes_the_gate_tells_the_human_once_and_no_socket_signs_in_again( tmp_path, status ):
    async def go():
        lupin   = FakeLupin( routes={ "/auth/login": [ ( status, { "detail": "no" } ) ] } )
        gate    = SignInGate()
        harness = Harness( tmp_path, lupin, gate=gate )
        second  = Harness( tmp_path / "second", lupin, gate=gate ) if ( tmp_path / "second" ).mkdir() is None else None
        await harness.start(); await second.start()
        await wait_until( lambda: harness.of( "socket.sign_in_refused" ) )
        await asyncio.sleep( 0.05 )
        sent = len( lupin.asked( "/auth/login" ) )
        await asyncio.sleep( 0.05 )
        assert len( lupin.asked( "/auth/login" ) ) == sent == 1                                  # nobody asks again: the second socket never asked at all
        assert harness.of( "socket.sign_in_refused" ) == [ { "http_status": status } ] and second.of( "socket.sign_in_refused" ) == []
        assert len( harness.cards ) == 1 and second.cards == [] and not gate.may_try()
        card, context = harness.cards[ 0 ]
        assert card[ "priority" ] == "high" and card[ "type" ] == "alert" and "[lupin]" in card[ "message" ] and f"HTTP {status}" in card[ "message" ]
        assert ADDRESS not in card[ "message" ] and PASSWORD not in repr( harness.records ) + repr( harness.cards )
        assert context == { "persona_id": PERSONA, "level": "alert", "word": "sign_in_refused" }
        await harness.finish(); await second.finish()
    run( go() )


def test_a_server_that_is_away_is_retried_and_never_closes_the_gate( tmp_path ):
    async def go():
        for answers in ( [ ( None, None ) ], [ ( 500, None ) ], [ ( 200, { "tokens": {} } ) ], [ ( 404, None ) ] ):
            lupin   = FakeLupin( routes={ "/auth/login": answers } )
            harness = Harness( tmp_path, lupin )
            await harness.start()
            await wait_until( lambda: len( lupin.asked( "/auth/login" ) ) >= 4 )
            await harness.finish()
            assert harness.gate.may_try() and harness.cards == [] and harness.of( "socket.sign_in_refused" ) == []
    run( go() )


def test_a_file_that_gives_no_sign_in_sends_nothing_and_says_the_sentence_without_the_password( tmp_path, capsys ):
    async def go():
        lupin   = FakeLupin( routes=signed_in() )
        harness = Harness( tmp_path, lupin, credentials="none" )
        await harness.start()
        await asyncio.sleep( 0.05 )
        await harness.finish()
        assert lupin.requests == [] and lupin.addresses == []
    run( go() )
    assert "both an email and a password" in capsys.readouterr().out


def test_a_token_that_is_not_one_is_the_server_away( tmp_path ):
    async def go():
        lupin   = FakeLupin( routes={ "/auth/login": [ ( 200, { "tokens": { "access_token": 5 } } ) ] } )
        harness = Harness( tmp_path, lupin )
        await harness.start()
        await wait_until( lambda: len( lupin.asked( "/auth/login" ) ) >= 2 )
        await harness.finish()
        assert lupin.addresses == []
    run( go() )


# ---- the reconnect and the records (row 212, ruling 2) -----------------------------------------------------------------------------

def test_the_server_closes_the_socket_and_the_task_reconnects_inside_the_bound_and_pulls_again( tmp_path ):
    async def go():
        ticks   = iter( [ 100.0, 100.0, 130.0, 142.5, 142.5, 142.5, 142.5 ] )
        lupin   = FakeLupin( [ FakeConnection( end="closed" ), FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [] } ) ] } )
        harness = Harness( tmp_path, lupin, clock=lambda: next( ticks, 142.5 ) )
        await harness.start()
        await wait_until( lambda: len( harness.of( "socket.connected" ) ) == 2 )
        await wait_until( lambda: len( harness.of( "socket.caught_up" ) ) >= 1 )                  # the first connection ended at once: its catch-up was ended with it
        assert [ kind for kind in harness.kinds() if kind != "socket.caught_up" ][ :3 ] == [ "socket.connected", "socket.dropped", "socket.connected" ]
        first, second = harness.of( "socket.connected" )
        assert first == { "attempt": 1, "down_seconds": None } and second[ "attempt" ] == 2 and second[ "down_seconds" ] is not None
        dropped = harness.of( "socket.dropped" )
        assert len( dropped ) == 1 and dropped[ 0 ][ "reason" ] == "closed" and isinstance( dropped[ 0 ][ "held_seconds" ], float )
        assert len( lupin.asked( "/api/notifications/answers-owed" ) ) >= 1                      # the pull runs again at the connect after the drop
        assert len( lupin.delays ) >= 1 and all( 0 < delay <= 10.0 for delay in lupin.delays )   # inside the bound
        await harness.finish()
    run( go() )


def test_a_connection_cut_in_the_middle_is_a_drop_named_by_the_errors_class( tmp_path ):
    async def go():
        lupin   = FakeLupin( [ FakeConnection( end="error" ), FakeConnection( end="hold" ) ], signed_in() )
        harness = Harness( tmp_path, lupin, voice_name=None )
        await harness.start()
        await wait_until( lambda: len( harness.of( "socket.connected" ) ) == 2 )
        assert harness.of( "socket.dropped" )[ 0 ][ "reason" ] == "ConnectionError"
        await harness.finish()
    run( go() )


def test_a_stop_is_not_a_drop_and_a_rejected_first_message_is_neither_a_connect_nor_a_drop( tmp_path ):
    async def go():
        lupin   = FakeLupin( [ FakeConnection( auth="auth_error" ), FakeConnection( end="hold" ) ], signed_in() )
        harness = Harness( tmp_path, lupin, voice_name=None )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.connected" ) )
        assert harness.of( "socket.connected" )[ 0 ][ "attempt" ] == 1 and harness.of( "socket.dropped" ) == []
        await harness.finish()
        await asyncio.sleep( 0.02 )
        assert harness.of( "socket.dropped" ) == []
    run( go() )


def test_the_back_off_is_one_second_again_once_the_sign_in_is_accepted( tmp_path ):
    async def go():
        answers = [ ( 503, None ), ( 503, None ), ( 503, None ), ( 200, { "tokens": { "access_token": TOKEN } } ) ]
        lupin   = FakeLupin( [ FakeConnection( end="closed" ) ], { "/auth/login": answers } )
        harness = Harness( tmp_path, lupin, voice_name=None )
        await harness.start()
        await wait_until( lambda: len( lupin.delays ) >= 5 and harness.of( "socket.dropped" ) )
        await harness.finish()
        before, after = lupin.delays[ :3 ], lupin.delays[ 3 ]
        assert 1.0 <= before[ 0 ] <= 2.0 and 2.0 <= before[ 1 ] <= 4.0 and 4.0 <= before[ 2 ] <= 8.0       # growing while the sign-in fails
        assert 1.0 <= after <= 2.0                                                                         # the first wait again after an accepted sign-in
    run( go() )


def test_the_key_is_in_no_repr_of_the_collaborators( tmp_path ):
    harness = Harness( tmp_path, FakeLupin() )
    assert KEY not in repr( harness.collaborators ) and KEY not in repr( harness.socket.collab ) and "key=" not in repr( harness.collaborators )


def test_every_record_holds_numbers_booleans_null_and_one_word_only( tmp_path ):
    async def go():
        lupin   = FakeLupin( [ FakeConnection( end="closed" ), FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [ answer_item( 1 ) ] } ) ] } )
        harness = Harness( tmp_path, lupin )
        await harness.start()
        await wait_until( lambda: len( harness.of( "socket.caught_up" ) ) >= 1 and len( harness.of( "socket.connected" ) ) == 2 )
        await harness.finish()
        for kind, data in harness.records:
            if not kind.startswith( "socket." ): continue
            for name, value in data.items():
                assert value is None or isinstance( value, ( bool, int, float ) ) or ( name in ( "reason", "pull" ) and re.fullmatch( r"\S{1,40}", value ) ), ( kind, name )
        assert PASSWORD not in repr( harness.records ) and ADDRESS not in repr( harness.records ) and TOKEN not in repr( harness.records )
    run( go() )


# ---- every frame goes to one function (E1, item 5) -----------------------------------------------------------------------------------

def test_every_frame_but_the_ping_goes_to_deliver_with_its_persona_and_type_and_the_whole_frame( tmp_path ):
    async def go():
        frames  = [ { "type": "sys_ping" }, { "type": "notification_queue_update", "target": PERSONA, "n": 1 }, { "type": "notification_responded", "id": "x" }, "not json" ]
        lupin   = FakeLupin( [ FakeConnection( frames, end="hold" ) ], signed_in() )
        harness = Harness( tmp_path, lupin, voice_name=None )
        await harness.start()
        await wait_until( lambda: len( harness.frames ) == 2 )
        await asyncio.sleep( 0.02 )
        assert harness.frames == [ ( PERSONA, "notification_queue_update", frames[ 1 ] ), ( PERSONA, "notification_responded", frames[ 2 ] ) ]
        assert { "type": "sys_pong" } in lupin.opened[ 0 ].sent
        await harness.finish()
    run( go() )


def test_a_failure_in_deliver_is_logged_by_its_class_and_the_socket_reads_the_next_frame( tmp_path, capsys ):
    async def go():
        seen = []

        async def deliver( persona_id, event_type, event_data ):
            seen.append( event_data[ "n" ] )
            if event_data[ "n" ] == 1: raise RuntimeError( "the frame holds secret words" )

        lupin   = FakeLupin( [ FakeConnection( [ { "type": "x", "n": 1 }, { "type": "x", "n": 2 } ], end="hold" ) ], signed_in() )
        harness = Harness( tmp_path, lupin, voice_name=None, deliver=deliver )
        await harness.start()
        await wait_until( lambda: seen == [ 1, 2 ] )
        await harness.finish()
        assert harness.socket.is_connected is False and harness.of( "socket.dropped" ) == []
    run( go() )
    out = capsys.readouterr().out
    assert "frame handler failed: RuntimeError" in out and "secret words" not in out


# ---- the catch-up (row 212) -------------------------------------------------------------------------------------------------------

def test_with_no_session_the_connects_catch_up_is_a_failed_record_and_not_a_silence( tmp_path ):
    async def go():
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], signed_in() )
        harness = Harness( tmp_path, lupin )
        harness.collaborators.get_inbox = lambda persona_id: None
        await harness.start()
        await wait_until( lambda: harness.of( "socket.catch_up_failed" ) )
        assert harness.of( "socket.catch_up_failed" )[ 0 ][ "http_status" ] is None and harness.of( "socket.caught_up" ) == []
        await harness.finish()
    run( go() )


def test_a_catch_up_skipped_for_want_of_a_session_runs_once_the_session_is_built( tmp_path ):
    """Row 239, ruling 4: a persona with no session holds a socket; the answer owed to it is pulled once a wake builds its session, and only once."""
    async def go():
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [ answer_item( 1 ) ] } ) ] } )
        harness = Harness( tmp_path, lupin )
        session = { "inbox": None }
        harness.collaborators.get_inbox = lambda persona_id: session[ "inbox" ]
        assert harness.socket.resume_catch_up() is False                                      # nothing skipped yet, and not connected
        await harness.start()
        await wait_until( lambda: harness.of( "socket.catch_up_failed" ) )
        assert harness.socket.catch_up_owed
        session[ "inbox" ] = harness.inbox                                                    # the wake built the session
        assert harness.socket.resume_catch_up() is True
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        assert [ message.notification_id for message in harness.pulled ] == [ "n-0001" ]
        assert harness.socket.resume_catch_up() is False                                      # once: a later wake runs no second catch-up
        await harness.finish()
    run( go() )


def test_a_wake_runs_the_skipped_catch_up_through_the_set( tmp_path ):
    async def go():
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [] } ) ] } )
        harness = Harness( tmp_path, lupin )
        sockets = PersonaSockets( harness.collaborators )
        assert sockets.resume_catch_up( PERSONA ) is False                                    # no socket held
        harness.collaborators.get_inbox = lambda persona_id: None
        sockets.start( PERSONA, "mr radio" )
        socket = sockets.sockets[ PERSONA ][ 0 ]
        await wait_until( lambda: socket.catch_up_owed )
        harness.collaborators.get_inbox = lambda persona_id: harness.inbox
        assert sockets.resume_catch_up( PERSONA ) is True
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        await sockets.close()
    run( go() )


def test_the_hosts_delivery_asks_for_the_skipped_catch_up_only_when_it_woke_the_persona( tmp_path ):
    from uhw_kernel.registry import PersonaRow

    async def go():
        kit   = build_kit( tmp_path, FakeLupin( [], signed_in() ) )
        asked = []
        kit.host.sockets = types.SimpleNamespace( resume_catch_up=lambda persona_id: asked.append( persona_id ) )
        built = types.SimpleNamespace( deliver=lambda message, via: asyncio.sleep( 0 ), collab=types.SimpleNamespace( inbox=types.SimpleNamespace( queue=[] ) ) )

        async def wake_session( row ):
            kit.host.sessions[ row.persona_id ] = built
            return built

        async def record_process( persona_id, session ): pass
        kit.host.wake_session, kit.host.record_process = wake_session, record_process
        row = PersonaRow( "aaaa0001", "chief_of_staff", "agy", "fable-5.2-high", "default", "agy@default.deepily.ai#aaaa0001", str( tmp_path ), state="hibernated" )
        kit.registry.rows[ row.persona_id ] = row
        await kit.host.deliver( row, object() )
        await kit.host.deliver( row, object() )                                                 # the session is held now: no wake, no second ask
        assert asked == [ "aaaa0001" ]
    run( go() )


def test_a_message_that_waits_on_a_dismissal_finds_the_persona_closed_and_wakes_nothing( tmp_path ):
    """Bug row 199a1ca0: a dismissal holds the persona's wake lock, so a message that arrives during its stop finds the row closed, not a new engine."""
    from uhw_kernel.control_api import KernelError
    from uhw_kernel.registry import PersonaRow

    async def go():
        kit  = build_kit( tmp_path, FakeLupin( [], signed_in() ) )
        row  = PersonaRow( "aaaa0002", "chief_of_staff", "agy", "fable-5.2-high", "default", "agy@default.deepily.ai#aaaa0002", str( tmp_path ), state="idle" )
        kit.registry.rows[ row.persona_id ] = row
        stopping, woken = asyncio.Event(), []

        async def stop_session( row, by, drain_seconds=0 ):
            stopping.set()
            await asyncio.sleep( 0.05 )                                                         # the stop takes a while; a message arrives meanwhile

        async def wake_session( row ):
            woken.append( row.persona_id )
            raise AssertionError( "a dismissed persona was woken" )

        kit.host.stop_session, kit.host.wake_session = stop_session, wake_session
        dismissal = asyncio.ensure_future( kit.host.begin_dismissal( row ) )
        await stopping.wait()
        with pytest.raises( KernelError ):
            await kit.host.deliver( row, object() )
        await dismissal
        assert woken == [] and kit.registry.get_row( row.persona_id ).state == "closed"
    run( go() )


def test_a_respin_queued_behind_a_dismissal_launches_nothing_for_the_closed_row( tmp_path ):
    """Sam's review of b96d1c8: a respin that waited on the wake lock re-reads the row and leaves a dismissed persona closed."""
    from uhw_kernel.registry import PersonaRow

    async def go():
        kit  = build_kit( tmp_path, FakeLupin( [], signed_in() ) )
        row  = PersonaRow( "aaaa0003", "chief_of_staff", "agy", "fable-5.2-high", "default", "agy@default.deepily.ai#aaaa0003", str( tmp_path ), state="idle" )
        kit.registry.rows[ row.persona_id ] = row
        stopping, woken = asyncio.Event(), []

        async def stop_session( row, by, drain_seconds=0 ):
            stopping.set()
            await asyncio.sleep( 0.05 )

        async def wake_session( row ):
            woken.append( row.persona_id )
            raise AssertionError( "a dismissed persona was respun" )

        kit.host.stop_session, kit.host.wake_session = stop_session, wake_session
        dismissal = asyncio.ensure_future( kit.host.begin_dismissal( row ) )
        await stopping.wait()
        await kit.host.begin_respin( row, "memory" )
        await dismissal
        assert woken == [] and kit.registry.get_row( row.persona_id ).state == "closed"
    run( go() )


def test_a_caught_up_message_goes_through_the_hosts_delivery_and_a_duplicate_does_not( tmp_path ):
    async def go():
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [ answer_item( 1 ), answer_item( 2 ) ] } ) ] } )
        harness = Harness( tmp_path, lupin )
        harness.ledger.has_seen = lambda notification_id: notification_id == "n-0002"
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        assert [ message.notification_id for message in harness.pulled ] == [ "n-0001" ]
        assert harness.of( "socket.caught_up" )[ 0 ][ "queued" ] == 1 and harness.of( "inbox.duplicate" ) == [ { "notification_id": "n-0002", "via": "pull" } ]
        await harness.finish()
    run( go() )


def test_a_message_that_fails_to_deliver_is_logged_and_the_rest_still_go_the_answers_first_then_the_direct_messages( tmp_path, capsys ):
    async def go():
        seen = []

        async def deliver_pulled( persona_id, message ):
            seen.append( message.notification_id )
            if message.notification_id == "n-0001": raise RuntimeError( "the persona is closed" )

        routes  = { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [ answer_item( 1 ), answer_item( 2 ) ] } ) ],
                    "/api/dm/list": [ ( 200, { "messages": [ dm_item( 1 ) ] } ) ] }
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], routes )
        harness = Harness( tmp_path, lupin, ledger_dm_cursor="2026-12-04T20:30:00-05:00", deliver_pulled=deliver_pulled )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        assert seen == [ "n-0001", "n-0002", "m-0001" ]                                          # the answers first, and the failure stopped nobody
        assert harness.of( "socket.caught_up" )[ 0 ][ "queued" ] == 3
        await harness.finish()
    run( go() )
    out = capsys.readouterr().out
    assert "was not delivered: RuntimeError" in out and "persona is closed" not in out


def test_a_message_already_waiting_in_the_queue_is_a_duplicate_as_one_the_ledger_has_seen_is( tmp_path ):
    async def go():
        from uhw_kernel.events import InboundMessage
        from uhw_kernel.socket_catch_up import build_answer_message
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [ answer_item( 1 ) ] } ) ] } )
        harness = Harness( tmp_path, lupin )
        harness.inbox.queue.append( InboundMessage( **build_answer_message( answer_item( 1 ), PERSONA, ZONE ) ) )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        assert harness.pulled == [] and harness.of( "socket.caught_up" )[ 0 ][ "queued" ] == 0
        assert harness.of( "inbox.duplicate" ) == [ { "notification_id": "n-0001", "via": "pull" } ]
        await harness.finish()
    run( go() )


def test_the_answers_are_asked_for_by_voice_name_and_identifier_and_only_the_personas_own_are_taken( tmp_path ):
    async def go():
        items   = [ answer_item( 1 ), answer_item( 2, asker="bbbb0002" ), answer_item( 3 ), { **answer_item( 4 ), "response_value": None } ]
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": items } ) ] } )
        harness = Harness( tmp_path, lupin )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        address = lupin.asked( "/api/notifications/answers-owed" )[ 0 ][ 1 ]
        assert "persona=mr+radio" in address and f"session_hash8={PERSONA}" in address and "limit=100" in address and "since" not in address
        assert harness.of( "socket.caught_up" ) == [ { "answers": 2, "direct_messages": 0, "queued": 2, "cut": False } ]
        assert [ message.notification_id for message in harness.inbox.queue ] == [ "n-0001", "n-0003" ]
        assert lupin.asked( "/api/notifications/answers-owed" )[ 0 ][ 3 ][ "X-API-Key" ] == KEY
        await harness.finish()
    run( go() )


def test_a_full_page_is_followed_by_a_request_from_its_last_time_so_answers_for_others_cannot_hide_the_personas_own( tmp_path ):
    async def go():
        page_one = [ answer_item( number, asker="bbbb0002" ) for number in range( 1, 101 ) ]
        page_two = [ answer_item( 101, asker=PERSONA ) ]
        lupin    = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": page_one } ), ( 200, { "answers": page_two } ) ] } )
        harness  = Harness( tmp_path, lupin )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        asked = lupin.asked( "/api/notifications/answers-owed" )
        assert len( asked ) == 2 and "since=" not in asked[ 0 ][ 1 ] and "since=" + page_one[ -1 ][ "responded_at" ].replace( ":", "%3A" ) in asked[ 1 ][ 1 ]
        assert harness.of( "socket.caught_up" )[ 0 ][ "answers" ] == 1
        await harness.finish()
    run( go() )


def test_a_persona_with_no_voice_name_makes_no_request_for_answers( tmp_path ):
    async def go():
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], signed_in() )
        harness = Harness( tmp_path, lupin, voice_name=None )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        assert lupin.asked( "/api/notifications/answers-owed" ) == [] and harness.of( "socket.caught_up" )[ 0 ][ "answers" ] == 0
        await harness.finish()
    run( go() )


def test_with_no_cursor_the_direct_messages_are_not_asked_for_and_the_cursor_is_seeded( tmp_path ):
    async def go():
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [] } ) ] } )
        harness = Harness( tmp_path, lupin )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        assert lupin.asked( "/api/dm/list" ) == [] and harness.ledger.dm_cursor is not None
        await harness.finish()
    run( go() )


def test_with_a_cursor_the_direct_messages_are_asked_for_once_oldest_first_and_only_the_personas_own_are_queued( tmp_path ):
    async def go():
        items   = [ dm_item( 3 ), dm_item( 1 ), dm_item( 2, to="bbbb0002" ) ]
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [] } ) ], "/api/dm/list": [ ( 200, { "messages": items } ) ] } )
        harness = Harness( tmp_path, lupin, ledger_dm_cursor="2026-12-04T20:30:00-05:00" )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        asked = lupin.asked( "/api/dm/list" )
        assert len( asked ) == 1 and f"session_id={PERSONA}" in asked[ 0 ][ 1 ] and "scope=session" in asked[ 0 ][ 1 ] and "limit=200" in asked[ 0 ][ 1 ] and "since=" in asked[ 0 ][ 1 ]
        assert [ message.notification_id for message in harness.inbox.queue ] == [ "m-0001", "m-0003" ]
        assert harness.of( "socket.caught_up" ) == [ { "answers": 0, "direct_messages": 2, "queued": 2, "cut": False } ]
        await harness.finish()
    run( go() )


def test_two_hundred_direct_messages_are_a_cut_list_and_a_notice( tmp_path ):
    async def go():
        items   = [ dm_item( number ) for number in range( 200 ) ]
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [] } ) ], "/api/dm/list": [ ( 200, { "messages": items } ) ] } )
        harness = Harness( tmp_path, lupin, ledger_dm_cursor="2026-12-04T20:30:00-05:00" )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        assert harness.of( "socket.caught_up" )[ 0 ][ "cut" ] is True and len( lupin.asked( "/api/dm/list" ) ) == 1
        await harness.finish()
    run( go() )


def test_a_request_that_fails_is_asked_again_each_failure_a_record_and_the_other_pull_is_not_held( tmp_path ):
    async def go():
        routes  = { **signed_in(), "/api/notifications/answers-owed": [ ( None, None ), ( 500, None ), ( 200, { "answers": [ answer_item( 1 ) ] } ) ],
                    "/api/dm/list": [ ( 200, { "messages": [] } ) ] }
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], routes )
        harness = Harness( tmp_path, lupin, ledger_dm_cursor="2026-12-04T20:30:00-05:00" )
        await harness.start()
        await wait_until( lambda: harness.of( "socket.caught_up" ) )
        assert harness.of( "socket.catch_up_failed" ) == [ { "pull": "answers", "http_status": None, "attempt": 1 }, { "pull": "answers", "http_status": 500, "attempt": 2 } ]
        retry_waits = [ delay for delay in lupin.delays if delay <= 2.0 ]
        assert len( lupin.asked( "/api/dm/list" ) ) == 1 and 0.5 <= retry_waits[ 0 ] <= 1.0 and 1.0 <= retry_waits[ 1 ] <= 2.0
        assert harness.of( "socket.caught_up" )[ 0 ][ "answers" ] == 1
        await harness.finish()
    run( go() )


def test_a_body_without_the_list_is_a_failed_request_and_the_retrying_ends_when_the_socket_drops( tmp_path ):
    async def go():
        routes  = { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "wrong": [] } ) ] }
        lupin   = FakeLupin( [ FakeConnection( end="hold" ) ], routes )
        harness = Harness( tmp_path, lupin )
        await harness.start()
        await wait_until( lambda: len( harness.of( "socket.catch_up_failed" ) ) >= 3 )
        await lupin.opened[ 0 ].close()                                                      # the server closes it
        await wait_until( lambda: harness.of( "socket.dropped" ) )
        task = harness.socket.catch_up_task
        assert task is None or task.done() or task.cancelled()
        await harness.finish()
    run( go() )


def test_the_catch_up_does_not_hold_the_receive_loop( tmp_path ):
    async def go():
        routes  = { **signed_in(), "/api/notifications/answers-owed": [ ( 500, None ) ] }          # never answers
        lupin   = FakeLupin( [ FakeConnection( [ { "type": "x", "n": 1 } ], end="hold" ) ], routes )
        harness = Harness( tmp_path, lupin )
        await harness.start()
        await wait_until( lambda: len( harness.frames ) == 1 )
        assert harness.of( "socket.caught_up" ) == []
        await harness.finish()
    run( go() )


# ---- one socket for each persona, held by the host ----------------------------------------------------------------------------------

def test_the_set_holds_one_socket_for_each_persona_and_ends_it_at_a_dismissal( tmp_path ):
    async def go():
        lupin = FakeLupin( [ FakeConnection( end="hold" ), FakeConnection( end="hold" ) ], signed_in() )
        harness = Harness( tmp_path, lupin, voice_name=None )
        sockets = PersonaSockets( harness.collaborators )
        assert sockets.start( "aaaa0001", None ) is True and sockets.start( "aaaa0001", None ) is False and sockets.start( "bbbb0002", None ) is True
        await wait_until( lambda: len( lupin.opened ) == 2 )
        assert sockets.is_held( "aaaa0001" ) and sockets.is_held( "bbbb0002" )
        assert sorted( lupin.addresses ) == [ f"ws://lupin.test/ws/queue/{LISTENER_PREFIX}aaaa0001", f"ws://lupin.test/ws/queue/{LISTENER_PREFIX}bbbb0002" ]
        assert await sockets.end( "aaaa0001" ) is True and await sockets.end( "aaaa0001" ) is False
        assert not sockets.is_held( "aaaa0001" ) and sockets.is_held( "bbbb0002" )
        await sockets.close()
        assert not sockets.sockets
        assert harness.of( "socket.dropped" ) == []                                             # ending a socket is not a drop
    run( go() )


def build_kit( tmp_path, lupin ):
    """A persona host on the persona host's own fakes, with sockets on: a time limit, a key, the section, and the socket's stand-ins."""
    from uhw_kernel.tests.test_persona_host import Kit
    kit = Kit( tmp_path )
    kit.host.sender_timeout_seconds = 3
    kit.host.state.connection.url   = "http://lupin.test"
    kit.host.state.key              = KEY
    kit.host.state.owner_address    = "owner@example.org"
    kit.host.state.values[ SIGN_IN_SECTION ] = "lupin"
    ( tmp_path / "home" / ".lupin" ).mkdir( parents=True )
    ( tmp_path / "home" / ".lupin" / "config" ).write_text( f"[lupin]\nemail = {ADDRESS}\npassword = {PASSWORD}\n" )
    kit.host.socket_stand_ins       = { "send": lupin.send, "sleep": lupin.sleep, "connect": lupin.connect }
    return kit


def test_a_spawned_row_and_an_adopted_row_each_hold_a_socket_and_a_dismissal_ends_one( tmp_path ):
    import os
    import subprocess
    import sys
    import yaml
    from uhw_kernel.manifest import fill_template, parse_manifest, write_rendered_manifest
    from uhw_kernel.registry import PersonaRow
    from uhw_kernel.tests.test_persona_host import FIXTURE
    from uhw_kernel.tests.test_session import ENGINE

    async def go():
        lupin = FakeLupin( [ FakeConnection( end="hold" ), FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [] } ) ] } )
        kit   = build_kit( tmp_path, lupin )
        async with kit.client() as client:
            spawned = await kit.spawn( client )
            await kit.finish()
            assert kit.host.sockets.is_held( spawned )                                         # a spawn, once its row is ready
            adopted   = "aaaa0001"
            directory = tmp_path / "trees" / "main" / adopted
            directory.mkdir( parents=True )
            row = PersonaRow( adopted, "chief_of_staff", "agy", "fable-5.2-high", "default", "agy.cli@default.deepily.ai", str( directory ), state="idle", conversation_id="c0ffee01" )
            kit.registry.rows[ adopted ] = row
            manifest = fill_template( parse_manifest( FIXTURE.read_text() ), adopted, "default", row.sender_id )
            write_rendered_manifest( kit.host.get_persona_directory( adopted ), manifest )
            engine = subprocess.Popen( [ sys.executable, ENGINE, "--input-format", "stream-json", "--conversation", "c0ffee01" ], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, cwd=str( directory ), start_new_session=True )
            kit.registry.update_row( adopted, { "process_id": engine.pid } )
            names = { f"persona-{adopted}-{end}": os.dup( stream.fileno() ) for end, stream in ( ( "in", engine.stdin ), ( "out", engine.stdout ), ( "err", engine.stderr ) ) }
            try:
                assert await kit.host.adopt( kit.registry.get_row( adopted ), names ) is True
                assert kit.host.sockets.is_held( adopted )                                     # an adoption at serve
                await wait_until( lambda: len( lupin.opened ) == 2 )
                reply = await client.delete( f"/personas/{spawned}" )
                assert reply.status_code == 202
                await kit.finish()
                assert not kit.host.sockets.is_held( spawned ) and kit.host.sockets.is_held( adopted )      # ended at a dismissal, and only that one
            finally:
                await kit.host.close_sockets()
                engine.kill(); engine.wait()
                await kit.host.stop_session( kit.registry.get_row( adopted ), "test" )
                await asyncio.sleep( 0.1 )
    run( go() )


def test_every_row_not_closed_holds_a_socket_once_the_kernel_serves( tmp_path ):
    """Row 239, ruling 4 (detail 5 of row 242): a hibernated row and a row whose take-over failed hold one; a closed row holds none."""
    from uhw_kernel.registry import PersonaRow

    async def go():
        lupin = FakeLupin( [ FakeConnection( end="hold" ), FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [] } ) ] } )
        kit   = build_kit( tmp_path, lupin )
        rows  = { "aaaa0001": "hibernated", "aaaa0002": "idle", "aaaa0003": "closed" }
        for persona_id, state in rows.items():
            kit.registry.rows[ persona_id ] = PersonaRow( persona_id, "chief_of_staff", "agy", "fable-5.2-high", "default", f"agy@default.deepily.ai#{persona_id}",
                                                          str( tmp_path ), state=state )
        try:
            assert sorted( kit.host.start_open_sockets() ) == [ "aaaa0001", "aaaa0002" ]
            assert [ persona_id for persona_id in rows if kit.host.sockets.is_held( persona_id ) ] == [ "aaaa0001", "aaaa0002" ]
            assert kit.host.start_open_sockets() == []                                              # held once: a second call starts none
            assert kit.host.start_socket( kit.registry.get_row( "aaaa0003" ) ) is False             # a closed row is refused by name too
            await wait_until( lambda: len( lupin.opened ) == 2 )
        finally:
            await kit.host.close_sockets()
    run( go() )


def test_a_caught_up_direct_message_wakes_an_idle_persona_and_the_engine_runs_the_turn( tmp_path ):
    async def go():
        lupin = FakeLupin( [ FakeConnection( end="hold" ) ], { **signed_in(), "/api/notifications/answers-owed": [ ( 200, { "answers": [] } ) ],
                                                               "/api/dm/list": [ ( 200, { "messages": [] } ) ] } )
        kit   = build_kit( tmp_path, lupin )
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            session = kit.host.sessions[ persona_id ]
            await wait_until( lambda: session.collab.inbox.ledger.dm_cursor is not None )           # the first connect seeded the cursor
            lupin.routes[ "/api/dm/list" ] = [ ( 200, { "messages": [ dm_item( 1, to=persona_id ) ] } ) ]
            turns = session.turn_id
            await kit.host.sockets.sockets[ persona_id ][ 0 ].run_catch_up()
            await wait_until( lambda: session.turn_id == turns + 1 and session.state.value == "idle" )
            assert session.collab.inbox.ledger.has_seen( "m-0001" )                                     # written to the engine, then recorded
            inbox, seen, write = session.collab.inbox, [], session.collab.inbox.write_record
            inbox.write_record = lambda kind, data, turn_id=None: ( seen.append( ( kind, data ) ), write( kind, data, turn_id ) )[ 1 ]
            from uhw_kernel.events import InboundMessage
            again = InboundMessage( persona_id, "m-0001", "dm", None, "hello 1", False, time.time() )
            await kit.host.deliver_pulled( persona_id, again )                                       # the same message again, as the catch-up hands it over
            await kit.host.deliver( kit.registry.get_row( persona_id ), again )                      # and as a live one arrives
            assert seen == [ ( "inbox.duplicate", { "notification_id": "m-0001", "via": "pull" } ), ( "inbox.duplicate", { "notification_id": "m-0001", "via": "live" } ) ]
            await kit.host.close_sockets()
            await kit.stop_all()
    run( go() )


def test_a_host_with_no_sender_time_limit_holds_no_socket( tmp_path ):
    async def go():
        lupin = FakeLupin( [], signed_in() )
        kit   = build_kit( tmp_path, lupin )
        kit.host.sender_timeout_seconds = None
        async with kit.client() as client:
            persona_id = await kit.spawn( client )
            await kit.finish()
            await kit.stop_all()
        assert kit.host.sockets is None and lupin.requests == []
    run( go() )


def test_the_hosts_frame_method_hands_the_frame_to_the_delivery_module_and_gives_back_its_word( tmp_path, monkeypatch ):
    async def go():
        from uhw_kernel import frame_delivery
        calls = []

        async def delivered( host, persona_id, event_type, event_data ):
            calls.append( ( host, persona_id, event_type, event_data ) )
            return "taken"

        monkeypatch.setattr( frame_delivery, "deliver_frame", delivered )
        kit = build_kit( tmp_path, FakeLupin() )
        assert await kit.host.deliver_frame( PERSONA, "x", { "type": "x" } ) == "taken" and calls == [ ( kit.host, PERSONA, "x", { "type": "x" } ) ]
        monkeypatch.undo()
        assert await kit.host.deliver_frame( PERSONA, "x", { "type": "x" } ) is None             # the placeholder
    run( go() )
