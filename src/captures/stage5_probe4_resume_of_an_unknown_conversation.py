#!/usr/bin/env python3
"""
stage5_probe4_resume_of_an_unknown_conversation.py -- probe 4 of the draft plan of stage 5, "Before the build: probes".

    stage5_probe4_resume_of_an_unknown_conversation.py                 # the real run: RICK RUNS IT. At most two short turns (see COST)
    stage5_probe4_resume_of_an_unknown_conversation.py --opening-only  # the launches alone, nothing written to the engine: no model request
    stage5_probe4_resume_of_an_unknown_conversation.py --dry-run       # prints the launch lines and the plan; starts nothing, spends nothing
    stage5_probe4_resume_of_an_unknown_conversation.py --self-test     # this file's reading of an opening on canned streams; zero tokens

COST of a real run: TWO launches of the real engine and AT MOST TWO turns, each a one-word reply (one model request each).
A leg whose launch fails, or writes no opening frame, sends no turn. With `--opening-only` nothing is written to the engine's
standard input, so no model is called: the opening frame comes before any input (measured on AGY 1.5.20 on 2026-11-30,
`src/captures/out/t11-mode-fallback-agy-lupin-host-test-20261130.txt`, part 1). Hard time limit: HARD_LIMIT_SECONDS (300).

What it does. Two legs, each one launch as the kernel launches a persona that has a stored conversation
(`engines/jetski_family.py`, `build_launch_line`: `--conversation <id>`), in a throwaway workspace with NO hooks file:
    leg unknown     a well-formed id (a fresh random UUID, checked absent from the engine's store) the engine does not have
    leg malformed   an id that is not an id: `not-a-conversation-id`
Read for each: whether the launch ends and with what exit code; its standard error; whether an opening frame is written and
which conversation it names (the one asked for, or another); then, unless `--opening-only`, one short turn, and the
conversation its result frame names; and whether the engine's store holds a file for the id afterwards.

Requirement of the plan this decides: W3's last sentence, how the test corrupts the stored id (which of the two forms gives
the kernel a mismatch to see in the opening frame, and which a launch that fails). The kernel's own handling
(`session.resume_mismatch`, the alert, the row closed) is not exercised: no kernel runs here.

Its driver is `stage5_probe1_interrupt_during_a_tool.py`. A leg may leave one new conversation in the engine's store, as any
engine run does; nothing in the engine's home is written or removed by this script.
"""
import argparse, os, shutil, signal, sys, uuid

import stage5_probe1_interrupt_during_a_tool as driver
import stage5_probe3_resume_after_interrupt_and_stop as store_reader

HARD_LIMIT_SECONDS = 300
OPENING_SECONDS    = 30                  # for the opening frame or the exit
TURN_SECONDS       = 90
MALFORMED_ID       = "not-a-conversation-id"
TURN_PROMPT        = "Use no tool. Reply with the one word READY and nothing else."
COST               = "2 launches, at most 2 one-word turns (2 model requests at most; none with --opening-only)"


def make_unknown_id( home=store_reader.ENGINE_HOME ):
    """Ensures: a fresh random UUID for which the engine's store holds no file; raises RuntimeError after ten tries, which cannot happen by chance."""
    for _ in range( 10 ):
        identity = str( uuid.uuid4() )
        if not is_in_store( identity, home ): return identity
    raise RuntimeError( "ten random ids were all found in the engine's store" )


def is_in_store( identity, home=store_reader.ENGINE_HOME ):
    """Ensures: True when the engine's store holds a conversation file or folder for the id."""
    folder = os.path.join( home, "conversations" )
    named  = os.path.isdir( folder ) and any( name.startswith( identity ) for name in os.listdir( folder ) )
    return named or os.path.exists( os.path.join( home, "brain", identity ) )


def classify_opening( named, records, exit_code ):
    """
    Say what a launch that named a conversation did, from its frames and its exit.

    Requires:
        - named is the id on the launch line; records are the frames read within the wait; exit_code is None while it runs
    Ensures:
        - returns ( word, detail ): `honoured` (the opening names the id asked for), `replaced` (it names another), `no-id` (an opening
          with no conversation id), `failed` (the launch ended with no opening frame) or `silent` (still running, no opening frame)
    """
    opening = next( ( record for record in records if driver.is_opening( record ) ), None )
    if opening is None:
        if exit_code is not None: return "failed", f"the launch ended with exit code {driver.describe_exit( exit_code )} and no opening frame"
        return "silent", "still running, no opening frame within the wait"
    opened = opening[ "frame" ].get( "conversation_id" )
    if not opened:       return "no-id", "an opening frame with no conversation id"
    if opened == named:  return "honoured", "the opening frame names the id asked for"
    return "replaced", f"the opening frame names another conversation: {opened}"


def run_leg( out, leg, named, opening_only ):
    """Ensures: one launch naming `named`, read and said; the engine is ended and the workspace removed."""
    workspace = driver.make_workspace( f"uhw-stage5-probe4-{leg}-" )
    engine    = driver.Engine( out, leg, workspace, named )
    try:
        driver.say( f"LEG {leg} · --conversation {named}" )
        driver.say( f"    launch line                    {' '.join( engine.command )}" )
        driver.say( f"    in the store before            {'YES (the leg is void)' if is_in_store( named ) else 'no'}" )
        engine.wait_for( driver.is_opening, OPENING_SECONDS )
        word, detail = classify_opening( named, list( engine.records ), engine.process.poll() )
        driver.say( f"    the launch                     {word.upper()}: {detail}" )
        other = [ record for record in engine.records if not driver.is_opening( record ) ]
        driver.say( f"    other frames before any input  {len( other )}{': ' + str( [ ( record.get( 'frame' ) or {} ).get( 'event', 'not JSON' ) for record in other ][ :6 ] ) if other else ''}" )
        for record in [ record for record in other if driver.is_result( record ) ][ :2 ]:
            result = record[ "frame" ].get( "result", {} )
            driver.say( f"        a result frame: status {result.get( 'status' )!r}, error {str( result.get( 'error' ) )[ :200 ]!r}, conversation {result.get( 'conversation_id' )!r}" )
        if word in ( "honoured", "replaced", "no-id" ) and not opening_only:
            turn = driver.run_plain_turn( engine, TURN_PROMPT, TURN_SECONDS )
            if turn[ "result" ] is None: driver.say( f"    one short turn                 NO RESULT within {TURN_SECONDS} s{' (the engine exited: ' + driver.describe_exit( engine.process.poll() ) + ')' if turn[ 'exited' ] else ''}" )
            else:
                result = turn[ "result" ]
                driver.say( f"    one short turn                 the kernel's word {turn[ 'kernel_word' ]}; status {result.get( 'status' )!r}; error {str( result.get( 'error' ) )[ :200 ]!r}; "
                            f"the result's conversation {result.get( 'conversation_id' )!r} ({'the id asked for' if result.get( 'conversation_id' ) == named else 'NOT the id asked for'})" )
        elif opening_only: driver.say( "    one short turn                 not sent (--opening-only)" )
        else:              driver.say( "    one short turn                 not sent: there is no engine to send it to" )
        if engine.process.poll() is None:
            ended = store_reader.end_by_closing_input( engine )
            driver.say( f"    ended                          {ended[ 'how' ]}, {ended[ 'seconds' ]} s, exit code {driver.describe_exit( ended[ 'exit_code' ] )}" )
        safe, withheld = engine.read_error_lines()
        driver.say( f"    standard error                 {len( safe )} line(s), {withheld} withheld from print (whole in the folder)" )
        for line in safe[ :8 ]: driver.say( f"        {line[ :240 ]}" )
        driver.say( f"    in the store afterwards        {'YES: the engine made a conversation under the id asked for' if is_in_store( named ) else 'no'}" )
        return word
    finally:
        engine.end()
        shutil.rmtree( workspace, ignore_errors=True )
        driver.say()


def run_self_test():
    """Ensures: the reading of an opening is checked on canned streams, and the store check on a stand-in store; returns the count of checks passed."""
    import tempfile
    checks, named = 0, "11111111-2222-4333-8444-555555555555"
    opening = lambda identity: { "t": 0.9, "frame": { "event": "init", "conversation_id": identity, "init": {} } }
    assert classify_opening( named, [ opening( named ) ], None )[ 0 ] == "honoured"; checks += 1
    word, detail = classify_opening( named, [ opening( "99999999-2222-4333-8444-555555555555" ) ], None )
    assert word == "replaced" and "99999999" in detail; checks += 1
    assert classify_opening( named, [ opening( "" ) ], None )[ 0 ] == "no-id"; checks += 1
    assert classify_opening( named, [], 1 ) == ( "failed", "the launch ended with exit code 1 and no opening frame" ); checks += 1
    assert classify_opening( named, [ { "t": 0.2, "not_json": "error: conversation not found" } ], None )[ 0 ] == "silent"; checks += 1
    early = [ { "t": 0.3, "frame": { "event": "result", "result": { "status": "ERROR", "error": "conversation not found", "conversation_id": "" } } } ]
    assert classify_opening( named, early, 2 )[ 0 ] == "failed" and driver.map_result_status( early[ 0 ][ "frame" ][ "result" ] ) == "error"; checks += 1
    home = tempfile.mkdtemp( prefix="uhw-stage5-probe4-selftest-" )
    try:
        os.makedirs( os.path.join( home, "conversations" ) ); os.makedirs( os.path.join( home, "brain", "22222222-2222-4333-8444-555555555555" ) )
        open( os.path.join( home, "conversations", f"{named}.db" ), "w" ).close()
        assert is_in_store( named, home ) and is_in_store( "22222222-2222-4333-8444-555555555555", home ) and not is_in_store( MALFORMED_ID, home ); checks += 1
        fresh = make_unknown_id( home )
        assert str( uuid.UUID( fresh ) ) == fresh and uuid.UUID( fresh ).version == 4 and not is_in_store( fresh, home ); checks += 1
    finally:
        shutil.rmtree( home, ignore_errors=True )
    assert driver.build_launch_line( MALFORMED_ID )[ -2: ] == [ "--conversation", MALFORMED_ID ]; checks += 1
    return checks


def main():
    parser = argparse.ArgumentParser( description="Probe 4 of stage 5: a launch that names a conversation the engine does not have." )
    parser.add_argument( "--dry-run", action="store_true" ); parser.add_argument( "--self-test", action="store_true" )
    parser.add_argument( "--opening-only", action="store_true", help="write nothing to the engine: the launches alone, no model request" )
    options = parser.parse_args()
    title   = "Stage 5, probe 4 · a launch that names a conversation the engine does not have"
    if options.self_test:
        print( f"self-test: {run_self_test()} checks passed; zero tokens, nothing launched" ); return 0
    if options.dry_run:
        driver.say_dry_run( title, COST, HARD_LIMIT_SECONDS,
                            [ ( "leg unknown", driver.build_launch_line( "<a fresh random UUID, absent from the engine's store>" ) ), ( "leg malformed", driver.build_launch_line( MALFORMED_ID ) ) ],
                            [ f"each leg: launch; wait at most {OPENING_SECONDS} s for the opening frame or the exit; nothing is written to standard input meanwhile",
                              "each leg: say whether the launch was honoured (the opening names the id asked for), replaced (another id), failed (ended, no opening) or silent; its exit code; its standard error",
                              f"each leg whose engine runs, unless --opening-only: send {TURN_PROMPT!r}, wait at most {TURN_SECONDS} s, and read the conversation its result frame names",
                              "each leg: close standard input and wait for the exit; say whether the engine's store now holds a file for the id asked for",
                              "end everything; remove the workspaces" ] )
        return 0
    driver.arm_hard_limit( HARD_LIMIT_SECONDS )
    out = driver.make_out_folder( "stage5-probe4-resume-of-an-unknown-conversation" )
    try:
        driver.say_head( title, "2 launches, no turn, no model request (--opening-only)" if options.opening_only else COST )
        words = { "unknown": run_leg( out, "unknown", make_unknown_id(), options.opening_only ), "malformed": run_leg( out, "malformed", MALFORMED_ID, options.opening_only ) }
        driver.say( f"in one line: a well-formed unknown id is {words[ 'unknown' ].upper()}; a malformed id is {words[ 'malformed' ].upper()}." )
        driver.say( "decides: W3's last sentence (how the test corrupts the stored id). `replaced` gives the kernel a mismatch to see in the opening frame; `failed` gives it a launch that fails, another path of the kernel." )
    except driver.TimeLimit:
        driver.say( f"STOPPED at the hard time limit of {HARD_LIMIT_SECONDS} s; what was started has been ended." )
    finally:
        signal.alarm( 0 ); driver.end_everything()
        driver.write_report( out )
    return 0


if __name__ == "__main__":
    sys.exit( main() )
