"""
Test VM checks for launching real AGY through `launch.build_launch` and `Session`.

Tests are marked `testvm`, deselected by default (`-m "not testvm"`), and require `agy` signed in.
Each test uses a scratch workspace and does not write under the lupin checkout.
No GPU is touched because the engine runs through its own service.
Tool-calling turns are omitted because the hook entry requires the gate shim.
"""
import asyncio
import os
import shutil
import tempfile
import time
from pathlib import Path

import pytest
from zoneinfo import ZoneInfo

from uhw_kernel import launch
from uhw_kernel.config.configuration_tables import EngineMemory
from uhw_kernel.context_window_lookup import build_table
from uhw_kernel.inbox import Inbox, Ledger
from uhw_kernel.manifest import fill_template, parse_manifest
from uhw_kernel.session import PressureSettings, Session, SessionCollaborators, SessionIdentity, SessionSettings
from uhw_kernel.session_log import CATALOGUE

pytestmark = pytest.mark.testvm

PERSONA       = "ab12cd34"
SENDER        = "agy.cli@lupin.deepily.ai#ab12cd34"
LISTED_MODEL  = os.environ.get( "UHW_TEST_MODEL", "fable-5.2-high" )        # `agy models` on the test VM lists it
LAUNCH_CLOCK  = 30                                                          # `kernel launch opening seconds`, the baseline's value
TEMPLATE      = """\
role: implementer
engine: agy
model: {model}
mode: auto
workspace: {workspace}
instructions: |
  Wait for a message.
"""


class RecordingLog:
    """
    In-memory test double that records appended log entries.

    Stores `(kind, data)` tuples in `self.records` and validates each kind against `CATALOGUE`. Returns an already resolved future from `append`, ignoring `turn_id` and `durable` arguments.
    """
    def __init__( self ):
        """
        Initialize the instance with an empty records list.

        Ensures:
            - self.records is an empty list.

        Raises:
            - nothing
        """
        self.records = []
    def append( self, kind, data, turn_id=None, durable=False ):
        """
        Record a `(kind, data)` entry and return an already-resolved future.

        Ignores `turn_id` and `durable`.

        Requires:
            - `kind` is a known entry in the catalogue.
            - An asyncio event loop is currently running.

        Ensures:
            - `(kind, data)` is appended to `self.records`.
            - Returns a future whose result is already set to `None`.

        Raises:
            - AssertionError when `kind` is not in the catalogue.
            - RuntimeError when no asyncio event loop is running.
        """
        assert kind in CATALOGUE, kind
        self.records.append( ( kind, data ) )
        future = asyncio.get_running_loop().create_future()
        future.set_result( None )
        return future
    def of( self, kind ):
        """
        Return recorded data entries whose name matches kind.

        Ensures:
            - Returns a list of data items from self.records where name equals kind, in recorded order.

        Raises:
            - nothing
        """
        return [ data for name, data in self.records if name == kind ]
    def kinds( self ):
        """
        Return the first element of each pair in self.records.

        Ensures:
            - returns a list of names in the order stored in self.records.

        Raises:
            - nothing
        """
        return [ name for name, _ in self.records ]


class Row:
    """
    Minimal test row holding persona, sender, workspace, and conversation fields.

    Stores workspace as a string, sets persona_id and sender_id from test constants, and leaves conversation_id as None.
    """
    def __init__( self, workspace ):
        """
        Initialize the test instance with a workspace path and default identifiers.

        Ensures:
            - `self.workspace` is stored as a string representation of `workspace`.
            - `self.persona_id` and `self.sender_id` are set to the module defaults.
            - `self.conversation_id` is initialized to `None`.

        Raises:
            - nothing
        """
        self.persona_id, self.sender_id, self.workspace, self.conversation_id = PERSONA, SENDER, str( workspace ), None


def build_session( tmp_path, model ):
    """
    Build a test session and recording log backed by the real agy launch.

    Requires:
        - `agy` is available on the test VM's path.

    Ensures:
        - Launch files are built via `launch.build_launch` and written under `tmp_path`.
        - Returns `(session, log)` configured for the persona and `model`.

    Raises:
        - AssertionError when `agy` is not on the test VM's path.
    """
    assert shutil.which( "agy" ) is not None, "agy is not on the path of the test VM"
    workspace = tmp_path / "work" / PERSONA
    workspace.mkdir( parents=True )
    manifest  = fill_template( parse_manifest( TEMPLATE.format( model=model, workspace=workspace ) ), PERSONA, "lupin", SENDER )
    # nothing listens here; a socket under tmp_path could pass the 108 bytes a socket path may have
    context   = launch.LaunchContext( persona_directory=str( tmp_path / "personas" / PERSONA ), kernel_socket=os.path.join( tempfile.gettempdir(), f"uhw-no-kernel-{os.getpid()}.sock" ),
                                      api_url="http://localhost:8000", python=shutil.which( "python3" ), memory=EngineMemory( 2 * 1024 ** 3, 8 * 1024 ** 3 ), use_scope=False,
                                      gate_retry_seconds=30, gate_unreachable_decision="deny", client_build="0.0.1", client_api=1, application_timezone="America/New_York" )
    launched  = launch.build_launch( manifest, Row( workspace ), context )
    launch.write_launch_files( launched.files )
    log       = RecordingLog()
    pressure  = PressureSettings( context_windows=build_table(), class_boundary_tokens=500000, notice_ratio={ "1m": 0.40, "200k": 0.60 },
                                  respin_ratio={ "1m": 0.50, "200k": 0.75 }, compaction_drop_fraction=0.50, action="advise",
                                  respin_ratio_override=None, compaction_action="none" )
    settings  = SessionSettings( held_turn_seconds=600, held_turn_action="advise", interrupt_exit_seconds=30, launch_opening_seconds=LAUNCH_CLOCK,
                                 stderr_lines_per_minute=600, pressure=pressure )
    identity  = SessionIdentity( persona_id=PERSONA, role="Implementer", manager_id=None, engine="agy", model_requested=model, workspace=str( workspace ),
                                 is_new=True, environment=launched.environment )
    zone      = ZoneInfo( "America/New_York" )
    ledger    = Ledger( str( tmp_path / "personas" / PERSONA / "inbox.json" ), zone )
    inbox     = Inbox( PERSONA, ledger, lambda kind, data, turn_id=None: log.append( kind, data, turn_id ), zone )
    collaborators = SessionCollaborators( log=log, clock=time, inbox=inbox, build_launch=lambda conversation_id: launched, zone=zone,
                                          write_block=lambda manager_id, block, wakes: None, post_card=lambda card, **context: None,
                                          write_record=lambda name, fields: log.records.append( ( name, fields ) ),
                                          write_row=lambda fields: None, post_alert=lambda text: None )
    return Session( identity, settings, collaborators, tick_seconds=0.25, stop_term_seconds=5, stop_kill_seconds=5 ), log


def test_launch_2_agy_given_a_model_it_does_not_list_is_refused_inside_the_launch_clock( tmp_path ):
    """
    Verify that launching with an unlisted model is refused within the launch clock.

    Starts a session with an unknown model identifier and checks the refusal outcome and logged events.

    Requires:
        - `tmp_path` is a writable temporary directory for the test session.

    Ensures:
        - `session.start()` returns `"refused"` before the launch clock expires.
        - One `session.launch_refused` event records the requested model, with no silent or crash events.

    Raises:
        - AssertionError when the outcome, timing, or logged events fail to match.
    """
    async def go():
        """
        Verify that launching an unknown model is refused promptly and logged.

        Ensures:
            - The session starts and stops cleanly with a refused outcome within the launch clock limit.
            - Exactly one launch refusal event is logged with the requested model name.
            - No silent launch or crash events are logged.

        Raises:
            - AssertionError when the outcome, timing, or logged events fail validation.
        """
        session, log = build_session( tmp_path, "uhw-no-such-model-7731" )
        began   = time.monotonic()
        outcome = await session.start()
        elapsed = time.monotonic() - began
        await session.stop()
        assert outcome == "refused" and elapsed < LAUNCH_CLOCK
        assert len( log.of( "session.launch_refused" ) ) == 1 and log.of( "session.launch_silent" ) == [] and log.of( "session.crashed" ) == []
        assert log.of( "session.launch_refused" )[ 0 ][ "model_requested" ] == "uhw-no-such-model-7731"
    asyncio.run( go() )


def test_mode_2_agys_recorded_launch_line_carries_accept_edits_with_no_mode_warning_and_an_unattended_opening_frame( tmp_path ):
    """
    Verify the launched session uses accept-edits without warnings and opens unattended.

    Starts a session with the configured listed model, waits one second, and stops it.

    Requires:
        - `tmp_path` is a writable temporary directory for the test session.

    Ensures:
        - The session starts and records `--mode accept-edits` once in `session.spawned` argv.
        - No `engine.stderr` line begins with `warning: --mode`.
        - The first `init` frame reports `permission_mode` as `always-proceed`.

    Raises:
        - AssertionError when startup, launch arguments, stderr output, or opening frame checks fail.
    """
    async def go():
        """
        Start and stop a session to verify permission mode arguments and init frame.

        Requires:
            - Enclosing scope provides `tmp_path` and `build_session`.

        Ensures:
            - Session starts with outcome `"started"` and stops cleanly after one second.
            - Spawned command includes `--mode accept-edits` once without mode warnings on stderr.
            - Opening init frame reports `permission_mode` as `"always-proceed"`.

        Raises:
            - AssertionError when startup, CLI arguments, stderr warnings, or init frame checks fail.
        """
        session, log = build_session( tmp_path, LISTED_MODEL )
        outcome = await session.start()
        await asyncio.sleep( 1.0 )
        await session.stop()
        assert outcome == "started"
        argv = log.of( "session.spawned" )[ 0 ][ "argv" ]
        assert argv.count( "--mode" ) == 1 and argv[ argv.index( "--mode" ) + 1 ] == "accept-edits"
        assert not [ data for data in log.of( "engine.stderr" ) if data[ "line" ].startswith( "warning: --mode" ) ]
        opening = [ data[ "raw" ] for data in log.of( "engine.frame" ) if data[ "event_kind" ] == "init" ][ 0 ]
        assert opening[ "init" ][ "permission_mode" ] == "always-proceed"
    asyncio.run( go() )
