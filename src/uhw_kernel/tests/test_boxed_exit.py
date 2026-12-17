"""
A boxed engine's exit records: bubblewrap exits 128 plus the signal's number.

The plan of the trust gate's call site, on the kernel's side, requirement AJ1. No engine is started: each case sets the exit status and whether the launch was boxed on a session, then asks for the records.
"""
import pytest

from uhw_kernel.events import SessionState
from uhw_kernel.session import find_exit_signal

from tests.test_session import Harness, run

BOXED_CASES = [ ( 130, 2 ), ( 137, 9 ), ( 143, 15 ),     # (1) 128 plus a known signal
                ( -9, 9 ),                               # (3) the kernel's own kill, read through the negative path
                ( 0, None ), ( 1, None ), ( 128, None ), ( 200, None ) ]     # (4) no known signal


async def crash( tmp_path, exit_code, boxed ):
    """Ensures: a session in a turn has handled an unasked exit; returns its harness."""
    harness = Harness( tmp_path )
    session = harness.session
    session.boxed, session.exit_code, session.state, session.launched_at = boxed, exit_code, SessionState.busy, 0.0
    await session.handle_exit()
    return harness


def read_exit_pair( harness ):
    """Ensures: returns the data of the one `session.exited` and the one `session.crashed`."""
    ( exited, ), ( crashed, ) = harness.log.of( "session.exited" ), harness.log.of( "session.crashed" )
    return exited, crashed


@pytest.mark.parametrize( "exit_code, signal_number", BOXED_CASES )
def test_a_boxed_exit_fills_the_signal_and_keeps_the_code( tmp_path, exit_code, signal_number ):
    """Ensures: a boxed row's records fill `signal` and keep the code."""
    async def go():
        """Ensures: the case named by the test."""
        harness = await crash( tmp_path, exit_code, boxed=True )
        exited, crashed = read_exit_pair( harness )
        assert exited == { "code": exit_code if exit_code >= 0 else None, "signal": signal_number, "expected": False }
        assert ( crashed[ "exit_code" ], crashed[ "signal" ] ) == ( exit_code, signal_number )
    run( go() )


@pytest.mark.parametrize( "exit_code", [ 130, 143 ] )
def test_a_bare_exit_is_recorded_as_before( tmp_path, exit_code ):
    """Ensures: a bare row's records are unchanged."""
    async def go():
        """Ensures: the case named by the test."""
        exited, crashed = read_exit_pair( await crash( tmp_path, exit_code, boxed=False ) )
        assert exited == { "code": exit_code, "signal": None, "expected": False }
        assert ( crashed[ "exit_code" ], crashed[ "signal" ] ) == ( exit_code, None )
    run( go() )


@pytest.mark.parametrize( "boxed, reason", [ ( True, "signal 15" ), ( False, "exit 143" ) ] )
def test_the_crash_reason_reads_the_same_signal( tmp_path, boxed, reason ):
    """Ensures: the crash block's reason reads the signal the records read."""
    async def go():
        """Ensures: the case named by the test."""
        harness = await crash( tmp_path, 143, boxed )
        stored  = [ fields[ "interrupted_block" ] for fields in harness.rows if "interrupted_block" in fields ]
        assert [ block[ "reason" ] for block in stored ] == [ reason ]
    run( go() )


def test_an_expected_boxed_exit_fills_the_signal( tmp_path ):
    """Ensures: an asked-for boxed exit fills `signal`."""
    async def go():
        """Ensures: the case named by the test."""
        harness = Harness( tmp_path )
        harness.session.boxed, harness.session.exit_code = True, 137
        await harness.session.record_exit( True )
        assert harness.log.of( "session.exited" ) == [ { "code": 137, "signal": 9, "expected": True } ]
    run( go() )


def test_a_launch_reset_between_the_two_records_does_not_change_the_second( tmp_path ):
    """Ensures: `session.crashed` reads the exited launch."""
    async def go():
        """Ensures: the case named by the test."""
        harness = Harness( tmp_path )
        session = harness.session
        session.boxed, session.exit_code, session.state, session.launched_at = True, 143, SessionState.busy, 0.0
        record_exit = session.record_exit

        async def record_then_reset( expected ):
            """Ensures: the record is written, then the launch state is cleared."""
            await record_exit( expected )
            session.reset_launch_state()

        session.record_exit = record_then_reset
        await session.handle_exit()
        exited, crashed = read_exit_pair( harness )
        assert ( crashed[ "exit_code" ], crashed[ "signal" ] ) == ( 143, 15 )
    run( go() )


def test_only_a_boxed_launch_reads_128_plus_a_number_as_a_signal():
    """Ensures: no status and a bare status give no signal."""
    assert find_exit_signal( None, True ) is None
    assert find_exit_signal( 128 + 15, True ) == 15 and find_exit_signal( 128 + 15, False ) is None
