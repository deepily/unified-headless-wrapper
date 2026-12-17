"""
Time the settlement and the call record of one gate decision, on the test VM's disk.

The plan of the trust gate's call site, on the kernel's side: the two seconds left for them are an allowance until measured. It
prints both times for the build log and fails on no number. It needs no engine and no server.
"""
import asyncio
import statistics
import tempfile
import time
import types
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from uhw_kernel import gate_rules
from uhw_kernel.api import write_call_record
from uhw_kernel.gate import build_record, decide, mint_call_id
from uhw_kernel.gate_settlement import UNKNOWN_TOOL_RECORD, build_settle_gate
from uhw_kernel.vetting import find_vetted_engines_path
from uhw_kernel.session_log import LogSettings, SessionLog

pytestmark = pytest.mark.testvm

DECISIONS         = 20
ALLOWANCE_SECONDS = 2.0      # what the call's budget of 3 seconds leaves of the shim's 5 (D19)
PERSONA           = "a1b2c3d4"
ROW               = types.SimpleNamespace( persona_id=PERSONA, role="implementer", engine="agy", client_api=1, workspace="/tmp" )


async def measure_decisions( folder, count=DECISIONS ):
    """
    Time `count` decisions that do the most a settlement and a record do.

    Each is a tool never seen before. The vetted-versions file is rewritten, a kernel record and a card are queued, and the
    persona's refusal is synced to the disk.

    Requires:
        - folder is an empty folder on the disk the kernel's logs live on

    Ensures:
        - returns ( settlement seconds, record seconds ) for each decision, and the two logs' folders are written under folder
        - the card is counted and not sent
    """
    persona_log = SessionLog( Path( folder ) / "persona", PERSONA, LogSettings( 64, 1024 ), zone=ZoneInfo( "America/New_York" ) )
    kernel_log  = SessionLog( Path( folder ) / "kernel", None, LogSettings( 64, 1024 ), zone=ZoneInfo( "America/New_York" ) )
    await persona_log.start()
    await kernel_log.start()
    cards    = []
    settle   = build_settle_gate( find_vetted_engines_path( str( folder ) ), kernel_log.append, lambda card, **context: cards.append( card ), None )
    services = types.SimpleNamespace( write_persona_record=lambda persona_id, kind, fields: persona_log.append( kind, fields, durable=True ) )
    rules    = gate_rules.build_rules( str( folder ), str( Path( folder ) / "key" ), "http://localhost:8000", str( Path( folder ) / "k.sock" ), 1, None )
    times    = []
    for number in range( count ):
        call     = gate_rules.build_gate_call( "agy", f"timing_probe_tool_{number}", {}, ROW.workspace )
        decision = decide( rules, call, ROW )
        began    = time.perf_counter()
        await settle( ROW, call, decision, "1.0.0-timing" )
        settled  = time.perf_counter()
        kind, fields, durable = build_record( decision, mint_call_id(), ROW.role, call.tool, call.engine_tool, call.arguments, "witnessed" )
        await write_call_record( services, PERSONA, kind, fields, durable )
        times.append( ( settled - began, time.perf_counter() - settled ) )
    await persona_log.close()
    await kernel_log.close()
    assert len( cards ) == count and durable
    return times


def build_report( times ):
    """Ensures: returns the build log's lines: both times, their sum, and the verdict."""
    rows  = { "settlement": [ one for one, _ in times ], "call record": [ two for _, two in times ], "both": [ one + two for one, two in times ] }
    lines = [ f"D34, {len( times )} decisions, milliseconds: {name}: median {statistics.median( values ) * 1000:.1f}, worst {max( values ) * 1000:.1f}" for name, values in rows.items() ]
    fits  = max( rows[ "both" ] ) <= ALLOWANCE_SECONDS
    lines.append( f"D34: the worst {'fits' if fits else 'does not fit'} the {ALLOWANCE_SECONDS:.0f} seconds"
                  + ( "" if fits else "; write it under Owed to planning" ) )
    return "\n".join( lines )


def test_d34_the_settlement_and_the_call_record_of_one_decision_are_timed( capsys ):
    """Ensures: both times are printed; no number fails the test."""
    with tempfile.TemporaryDirectory( prefix=".uhw-d34-", dir=Path.home() ) as folder:      # the home's disk, not /tmp
        times = asyncio.run( measure_decisions( folder ) )
        log   = "".join( path.read_text() for path in ( Path( folder ) / "kernel" ).rglob( "*" ) if path.is_file() )
    assert log.count( f'"{UNKNOWN_TOOL_RECORD}"' ) == len( times ) == DECISIONS
    with capsys.disabled(): print( "\n" + build_report( times ) )
