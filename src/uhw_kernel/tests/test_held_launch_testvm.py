"""
AO2 on the real engine: a refused persona stays held until its launch would differ.

The test is marked `testvm`, deselected by default (`-m "not testvm"`). It needs `agy` signed in, port 8000 serving and no
other kernel running. The refusal is real: while a flag file stands, the test kernel names a model AGY does not list.
Removing the file changes the command line the kernel would build, as an engine or settings change does. The kernel's own
fifteen minutes between compares are shortened to `KEPT_SECONDS`.
"""
import time

import pytest

from uhw_kernel.tests import bootstrap_support as support
from uhw_kernel.tests.test_bootstrap_testvm import read_data, spawn_persona, start_kernel, wait_for_turns
from uhw_kernel.tests.test_kernel_testvm import TURN_SECONDS, read_envelopes, run_command, stop_persona

pytestmark = pytest.mark.testvm

UNLISTED_MODEL = "uhw-no-such-model-7731"
KEPT_SECONDS   = 20
SETTLE_SECONDS = 8       # a compare and a refused launch are both well inside this

# Run in the test kernel's process.
HELD_PATCH = """
import os
from uhw_kernel import session
from uhw_kernel.engines import jetski_family
session.COMPARE_KEPT_SECONDS = {kept}
build = jetski_family.build_launch_line
def build_launch_line( engine, model, *rest, **named ):
    return build( engine, {unlisted!r} if os.path.exists( {flag!r} ) else model, *rest, **named )
jetski_family.build_launch_line = build_launch_line
"""


def send( persona_id, text ):
    """
    Send one message to the persona.

    Ensures:
        - returns the disposition the command prints
    """
    code, out, err = run_command( "persona", "send", persona_id, text )
    assert code == 0, err
    return out.split()[ 0 ]


def test_a_refused_persona_is_not_launched_again_until_its_launch_changes( start_kernel, tmp_path ):
    """
    A held launch, by the stage's stop table: AO2 on the VM.

    Ensures:
        - a re-spin the engine refuses, or leaves silent, holds the persona
        - with nothing changed, two messages queue and no engine starts; the second is answered `deferred_launch`
        - once the command line would differ, the next message starts one engine, and the three messages reach it in order

    Would miss: a new engine version, since only the command line changes here; the fifteen minutes themselves; a kernel
    restart, which forgets the hold.
    """
    flag = tmp_path / "refuse-the-launch"
    start_kernel( support.build_project_text( groups=[ "session" ] ), HELD_PATCH.format( kept=KEPT_SECONDS, unlisted=UNLISTED_MODEL, flag=str( flag ) ) )
    code, row = spawn_persona( tmp_path )
    assert code == 0 and row[ "spawn" ] == { "status": "spawned" }, row
    persona_id, log = row[ "persona_id" ], row[ "log_dir" ]
    try:
        wait_for_turns( log, 1 )
        flag.write_text( "", encoding="utf-8" )
        respun, _, err = run_command( "persona", "respin", persona_id, "--now" )
        assert respun == 0, err
        deadline = time.monotonic() + TURN_SECONDS
        while not read_data( row, "session.launch_refused" ) + read_data( row, "session.launch_silent" ):      # either one holds the persona
            assert time.monotonic() < deadline, "the launch on an unlisted model was neither refused nor silent"
            time.sleep( 1 )
        time.sleep( SETTLE_SECONDS )
        launches = len( read_data( row, "session.spawned" ) )

        send( persona_id, "held one" )
        time.sleep( SETTLE_SECONDS )
        assert send( persona_id, "held two" ) == "deferred_launch"
        time.sleep( SETTLE_SECONDS )
        assert len( read_data( row, "session.spawned" ) ) == launches, "an unchanged launch was tried again"
        assert [ data for data in read_data( row, "session.resume_deferred" ) if data[ "reason" ] == "compare_failed" ] == []

        flag.unlink()
        time.sleep( KEPT_SECONDS )
        before = len( read_envelopes( log ) )
        send( persona_id, "held three" )
        deadline = time.monotonic() + TURN_SECONDS
        while not support.count_result_frames( read_envelopes( log )[ before: ] ):
            assert time.monotonic() < deadline, "the hold was not lifted: no turn ended"
            time.sleep( 1 )
        assert len( read_data( row, "session.spawned" ) ) == launches + 1
        text = support.list_input_texts( read_envelopes( log )[ before: ] )[ 0 ]
        assert 0 <= text.find( "held one" ) < text.find( "held two" ) < text.find( "held three" ), text
    finally:
        stop_persona( persona_id )
