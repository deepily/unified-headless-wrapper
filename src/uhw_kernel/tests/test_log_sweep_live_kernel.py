"""
Log-3: the log sweep, dry and applied, by the command line on a live kernel.

This is the Kernel-7 plan's Section I, its sixth row.
The kernel runs as a plain process on a temporary home, with a fake Lupin and a copy of Lupin's settings.
It never runs under the unit and never in the account's home.
Its fixture tree holds registry rows, persona log folders and the kernel's own log directory, each file aged before the start.
`jobs.json` says every job ran a moment ago, so the start's catch-up runs none of them.
The engine meter and the slice bind are stand-ins in the launch.
So the kernel runs no engine program and leaves the account's systemd slice alone.
Nothing here talks to port 8000 or 7999.
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from uhw_kernel import cli
from uhw_kernel.jobs import write_last_run
from uhw_kernel.registry import PersonaRow, Registry
from uhw_kernel.tests.fakes.fake_lupin import FakeLupin
from uhw_kernel.tests.start_support import build_start_root
from uhw_kernel.tests.project_paths import get_source_root

SOURCE_ROOT          = str( get_source_root() )
RETAIN               = 60                         # `kernel log retain minutes` on the copy
CAP_MEGABYTES        = 2                          # `kernel log persona max megabytes` on the copy
MEGABYTE             = 1024 * 1024
ZONE                 = ZoneInfo( "America/New_York" )      # any zone: `jobs.json` holds aware times with their offset
KERNEL_START_SECONDS = 60
KERNEL_STOP_SECONDS  = 30
JOB_NAMES            = ( "memento.verify", "archive.sweep", "log.sweep", "tree.sweep", "usage.rollup" )
LIVE, CAPPED, CLOSED, NO_LOG, STRAY = "0a1b2c3d", "0c0c0c0c", "11112222", "22223333", "ffffffff"
KERNEL_LAUNCH        = """
import sys
from uhw_kernel import __main__ as start, kernel_service
home = sys.argv[ 1 ]
prepare, serve = kernel_service.build_entry_points( home )
sys.exit( start.main( home=home, prepare=prepare, serve=serve, bind=lambda budget: False,
                      account_run=lambda command, seconds, environment=None: ( None, "" ) ) )
"""


def plant( path, age_minutes, size=64 ):
    """
    Write one fixture file of `size` bytes, aged against the wall clock.

    `size` is at least 45, the JSON line's frame.

    Ensures:
        - the file holds one JSON line padded to `size` bytes (the kernel's log readers skip it), its parents made
        - its modification time is `age_minutes` before now (negative: in the future); returns the path
    """
    path = Path( path )
    path.parent.mkdir( parents=True, exist_ok=True )
    head, tail = '{"kind":"fixture.padding","data":{"pad":"', '"}}\n'
    path.write_text( head + "x" * ( size - len( head ) - len( tail ) ) + tail )
    stamp = time.time() - age_minutes * 60
    os.utime( path, ( stamp, stamp ) )
    return path


def segment( folder, index ):
    """
    Name a fixture segment.

    Ensures: a path whose name sorts by `index`, before any segment the kernel writes today.
    """
    return Path( folder ) / f"2026.01.{index:02d}-000000.jsonl"


def build_row( persona_id, state, log_dir ):
    """
    Build a fixture registry row.

    Ensures: a row in `state` with no process, so the start settles and reattaches nothing.
    """
    return PersonaRow( persona_id, "worker", "agy", "fable-5.1-high", "uhw", f"agy.cli@uhw.deepily.ai#{persona_id}", "/w", state=state, log_dir=log_dir )


def build_fixture_tree( kernel ):
    """
    Plant the registry, the persona folders, the kernel's log and `jobs.json`.

    Ensures:
        - returns ( expected, kept ): the `log.swept` data the sweep must write, by path, and every path it must leave
    """
    personas, kernel_log = kernel / "personas", kernel / "log"
    registry = Registry( str( kernel / "registry.json" ) )
    for persona_id, state in ( ( LIVE, "hibernated" ), ( CAPPED, "hibernated" ), ( CLOSED, "closed" ), ( NO_LOG, "hibernated" ) ):
        log_dir = None if persona_id == NO_LOG else str( personas / persona_id / "log" )
        registry.rows[ persona_id ] = build_row( persona_id, state, log_dir )
    registry.flush()
    live = personas / LIVE / "log"
    past, inside, future, newest_a, newest_b = ( plant( segment( live, 1 ), RETAIN + 1 ), plant( segment( live, 2 ), RETAIN - 1 ),
                                                 plant( segment( live, 3 ), -30 ), plant( segment( live, 4 ), RETAIN * 9 ),
                                                 plant( segment( live, 5 ), RETAIN * 9 ) )
    capped = personas / CAPPED / "log"
    big    = int( 0.9 * MEGABYTE )
    oldest, older, newer, newest = ( plant( segment( capped, index ), 1, big ) for index in range( 1, 5 ) )
    closed_files = ( plant( segment( personas / CLOSED / "log", 1 ), RETAIN + 5 ), plant( personas / CLOSED / "inbox.json", RETAIN + 5, 72 ),
                     plant( personas / CLOSED / "manifest.yaml", RETAIN + 5, 80 ) )
    stray_file = plant( personas / STRAY / "log" / segment( "", 1 ).name, RETAIN + 5, 70 )
    kernel_old, kernel_young = plant( segment( kernel_log, 1 ), RETAIN + 1, 90 ), plant( segment( kernel_log, 2 ), RETAIN - 1, 90 )
    now = datetime.now( ZONE )
    write_last_run( str( kernel / "jobs.json" ), { name: now for name in JOB_NAMES }, ZONE )
    expected = {
        str( past )               : { "persona_id": LIVE, "deleted": [ past.name ], "bytes": 64, "reason": "age" },
        str( oldest )             : { "persona_id": CAPPED, "deleted": [ oldest.name ], "bytes": big, "reason": "cap" },
        str( older )              : { "persona_id": CAPPED, "deleted": [ older.name ], "bytes": big, "reason": "cap" },
        str( personas / CLOSED )  : { "persona_id": CLOSED, "deleted": sorted( [ "log/" + closed_files[ 0 ].name, "inbox.json", "manifest.yaml" ] ),
                                      "bytes": 64 + 72 + 80, "reason": "closed" },
        str( personas / STRAY )   : { "persona_id": STRAY, "deleted": [ "log/" + stray_file.name ], "bytes": 70, "reason": "unregistered" },
        str( kernel_old )         : { "persona_id": None, "deleted": [ kernel_old.name ], "bytes": 90, "reason": "age" },
    }
    kept = ( inside, future, newest_a, newest_b, newer, newest, kernel_young, kernel / "registry.json" )
    return expected, kept


def lupin( socket_path, *arguments ):
    """Ensures: ( exit code, standard output, standard error ) of `cli.main` against the socket."""
    held = os.environ.get( "LUPIN_KERNEL_SOCKET" )
    os.environ[ "LUPIN_KERNEL_SOCKET" ] = socket_path
    out, err = io.StringIO(), io.StringIO()
    try:
        code = cli.main( list( arguments ), out=out, err=err )
    finally:
        if held is None: os.environ.pop( "LUPIN_KERNEL_SOCKET" )
        else:            os.environ[ "LUPIN_KERNEL_SOCKET" ] = held
    return code, out.getvalue(), err.getvalue()


def read_swept( kernel_log ):
    """Ensures: the data of every `log.swept` in the kernel's log, in order."""
    lines = [ json.loads( line ) for path in sorted( Path( kernel_log ).glob( "*.jsonl" ) ) for line in path.read_text().splitlines() if line.strip() ]
    return [ line[ "data" ] for line in lines if line.get( "kind" ) == "log.swept" ]


def normalise( row ):
    """
    Sort a row's files.

    Ensures: the row with `deleted` sorted, so a whole folder compares in any listing order.
    """
    return { **row, "deleted": sorted( row[ "deleted" ] ) }


@pytest.fixture
def live_kernel():
    """
    Start a kernel as a plain process on a temporary home holding the fixture tree.

    The kernel is stopped and the home removed after.

    The home is a short folder under /tmp so the socket's path stays within the Unix limit.

    Ensures:
        - yields { socket, kernel, expected, kept, process, output }
    """
    work = Path( tempfile.mkdtemp( prefix="log3-", dir="/tmp" ) )
    try:
        with FakeLupin() as fake:
            built  = build_start_root( work, fake.url, edits={ "kernel log retain minutes": str( RETAIN ), "kernel log segment max megabytes": "1",
                                                               "kernel log persona max megabytes": str( CAP_MEGABYTES ) } )
            kernel = Path( built[ "home" ] ) / ".lupin" / "kernel"
            kernel.mkdir( mode=0o700 )
            expected, kept = build_fixture_tree( kernel )
            socket_path = str( kernel / "kernel.sock" )
            environment = { key: value for key, value in os.environ.items() if not key.startswith( "LUPIN_" ) and key != "PYTHONPATH" }
            environment.update( built[ "environment" ], HOME=built[ "home" ], PYTHONPATH=SOURCE_ROOT )
            output  = work / "kernel-output.txt"
            sink    = output.open( "w" )
            process = subprocess.Popen( [ sys.executable, "-c", KERNEL_LAUNCH, built[ "home" ] ], env=environment, stdout=sink, stderr=subprocess.STDOUT )
            try:
                deadline = time.monotonic() + KERNEL_START_SECONDS
                while lupin( socket_path, "kernel", "status" )[ 0 ] != 0:
                    if process.poll() is not None: pytest.fail( f"the kernel ended with {process.returncode}: {output.read_text()[ -2000: ]}" )
                    if time.monotonic() > deadline: pytest.fail( f"the kernel did not answer within {KERNEL_START_SECONDS} s: {output.read_text()[ -2000: ]}" )
                    time.sleep( 0.5 )
                yield { "socket": socket_path, "kernel": kernel, "expected": expected, "kept": kept, "process": process, "output": output }
            finally:
                process.terminate()
                try:
                    process.wait( timeout=KERNEL_STOP_SECONDS )
                except subprocess.TimeoutExpired:
                    process.kill()
                sink.close()
    finally:
        shutil.rmtree( work, ignore_errors=True )


def test_log_3_the_sweep_dry_then_applied_by_the_command_line_on_a_live_kernel( live_kernel ):
    """
    Log-3: `lupin kernel sweep` dry, then `--apply`, on a live kernel.

    The log spec, line 249, and the Kernel-7 plan's stop table.

    Ensures:
        - the dry run lists the six rows and no other: the segment at the retention plus one minute (`age`), the two oldest of the capped folder
          beyond the two newest (`cap`), the closed persona's folder whole (`closed`), the folder no row names (`unregistered`) and
          the kernel's own expired segment with `persona_id` null; it deletes nothing and writes no `log.swept`
        - kept at both steps: the segment at the retention less one minute, a segment modified in the future, the two newest at any
          age, the capped folder's two newest, the kernel's young segment; a row with a null `log_dir` gives no row
        - `--apply` exits 0, deletes exactly what the dry run listed and writes one `log.swept` per row, in its fields
        - once the kernel is stopped, the command exits 3
    """
    socket_path, kernel, expected, kept = live_kernel[ "socket" ], live_kernel[ "kernel" ], live_kernel[ "expected" ], live_kernel[ "kept" ]
    code, out, err = lupin( socket_path, "kernel", "sweep", "--json" )
    assert code == 0 and err == "", err
    listed = json.loads( out )[ "would_delete" ]
    assert sorted( map( json.dumps, map( normalise, listed ) ) ) == sorted( map( json.dumps, map( normalise, expected.values() ) ) )
    assert all( Path( path ).exists() for path in expected ) and all( path.exists() for path in kept )
    assert read_swept( kernel / "log" ) == []
    code, out, err = lupin( socket_path, "kernel", "sweep" )
    assert code == 0 and out.splitlines()[ -1 ] == f"{len( expected )} to delete; nothing deleted (a dry run: --apply deletes)"
    assert all( Path( path ).exists() for path in expected )

    code, out, err = lupin( socket_path, "kernel", "sweep", "--apply" )
    assert code == 0 and err == "" and out.startswith( "log.sweep" ) and "last result ok" in out, ( out, err )
    assert not any( Path( path ).exists() for path in expected )
    assert all( path.exists() for path in kept )
    swept = read_swept( kernel / "log" )
    assert len( swept ) == len( expected )
    assert sorted( map( json.dumps, map( normalise, swept ) ) ) == sorted( map( json.dumps, map( normalise, listed ) ) )
    assert not ( kernel / "personas" / NO_LOG ).exists()
    assert lupin( socket_path, "kernel", "sweep" ) == ( 0, "nothing to delete\n", "" )

    live_kernel[ "process" ].terminate()
    live_kernel[ "process" ].wait( timeout=KERNEL_STOP_SECONDS )
    code, out, err = lupin( socket_path, "kernel", "sweep" )
    assert code == 3 and out == "" and "not running" in err
