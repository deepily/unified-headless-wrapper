#!/usr/bin/env python3
"""
stage5_probe2_interrupt_in_a_text_turn.py -- probe 2 of the draft plan of stage 5, "Before the build: probes".

    stage5_probe2_interrupt_in_a_text_turn.py              # the real run: RICK RUNS IT. One engine turn (see COST)
    stage5_probe2_interrupt_in_a_text_turn.py --dry-run    # prints the launch line and the plan; starts nothing, spends nothing
    stage5_probe2_interrupt_in_a_text_turn.py --self-test  # this file's reading of frames on a canned stream; zero tokens

COST of a real run: ONE launch of the real engine and ONE turn of text, cut a few seconds after its first frame of text:
one model request, part of whose output is written before the signal. Hard time limit: HARD_LIMIT_SECONDS (240).

What it does. As probe 1 (`stage5_probe1_interrupt_during_a_tool.py`, whose driver this file imports), with no tool open:
the model is asked to count slowly to 300 in plain text, the stimulus of Kernel-5's own line. SIGINT goes to the engine's
process group SIGNAL_DELAY_SECONDS after the first frame of text. Read afterwards: whether a result frame is written and
what it says, whether any text is written after the signal, the seconds from the signal to the exit, the exit code. The
workspace is a throwaway folder with NO hooks file, so nothing calls a kernel; whatever was started is killed.

Requirements of the plan this decides: Q1's first half (how a turn of text ends under the signal) and open decision 6
(whether the text-only leg has a signal a test can read: the first frame of text, and how long the model keeps writing).
"""
import argparse, shutil, signal, sys

import stage5_probe1_interrupt_during_a_tool as driver

SIGNAL_DELAY_SECONDS = 3
HARD_LIMIT_SECONDS   = 240
PROMPT               = ( "Use no tool at all. Count slowly from 1 to 300 in plain text, one number per line, each followed by the number written out "
                         "in words. Write nothing before the count and nothing after it." )
COST                 = "1 launch, 1 turn (1 model request, cut while it writes)"


def count_text_after( records, signal_at ):
    """Ensures: ( frames of text before the signal, frames of text at or after it, characters of text at or after it )."""
    before = sum( 1 for record in records if driver.is_text( record ) and record[ "t" ] < signal_at )
    after  = [ driver.get_update( record )[ "text_delta" ] for record in records if driver.is_text( record ) and record[ "t" ] >= signal_at ]
    return before, len( after ), sum( len( text ) for text in after )


def build_canned_stream():
    """Ensures: a canned turn of text: opening, three frames of text, a signal due at 5 s, one more frame of text, an interrupted result."""
    identity = "11111111-2222-4333-8444-555555555555"
    text     = lambda at, words: { "t": at, "frame": { "event": "step_update", "step_update": { "conversation_id": identity, "step_index": 1, "state": "ACTIVE", "step_type": "agent_response", "text_delta": words } } }
    return [ { "t": 0.8, "frame": { "event": "init", "conversation_id": identity, "init": {} } },
             text( 2.0, "1 one\n" ), text( 2.4, "2 two\n" ), text( 4.9, "3 three\n" ), text( 5.1, "4 four\n" ),
             { "t": 5.3, "frame": { "event": "result", "result": { "conversation_id": identity, "status": "ERROR", "error": "interrupted", "response": "1 one\n2 two\n" } } } ]


def run_self_test():
    """Ensures: the reading of a text turn is checked on a canned stream; returns the count of checks passed."""
    records, checks = build_canned_stream(), 0
    facts = driver.summarize_frames( records, 5.0 )
    assert facts[ "first_text_at" ] == 2.0 and facts[ "tool" ] is None and facts[ "tool_closed" ] is None; checks += 1
    assert facts[ "results" ][ 0 ][ "kernel_word" ] == "interrupted" and facts[ "results" ][ 0 ][ "after_signal" ] is True; checks += 1
    assert facts[ "after_signal" ] == [ "step_update:agent_response:ACTIVE", "result" ]; checks += 1
    assert count_text_after( records, 5.0 ) == ( 3, 1, 7 ); checks += 1
    assert driver.is_text( records[ 1 ] ) and not driver.is_text( records[ 0 ] ) and not driver.is_open_tool( records[ 1 ] ); checks += 1
    return checks


def main():
    parser = argparse.ArgumentParser( description="Probe 2 of stage 5: SIGINT to the engine's process group in a turn that only writes text." )
    parser.add_argument( "--dry-run", action="store_true" ); parser.add_argument( "--self-test", action="store_true" ); parser.add_argument( "--keep", action="store_true", help="keep the workspace" )
    options = parser.parse_args()
    title   = "Stage 5, probe 2 · an interrupt in a turn of text only"
    if options.self_test:
        print( f"self-test: {run_self_test()} checks passed; zero tokens, nothing launched" ); return 0
    if options.dry_run:
        driver.say_dry_run( title, COST, HARD_LIMIT_SECONDS, [ ( "the one launch", driver.build_launch_line() ) ],
                            [ f"wait at most {driver.OPENING_SECONDS} s for the opening frame", f"send one turn: {PROMPT!r}",
                              f"wait at most {driver.TRIGGER_SECONDS} s for the first frame of text; then {SIGNAL_DELAY_SECONDS} s more",
                              "send SIGINT to the engine's process group (os.killpg), standard input left open, as Session.interrupt does",
                              f"read frames until the exit, at most {driver.EXIT_SECONDS} s, then SIGKILL (the kernel forces at {driver.KERNEL_EXIT_SECONDS} s)",
                              "report: a result frame after the signal and its words; text written after the signal; seconds to the exit; the exit code",
                              "end everything below the engine; remove the workspace" ] )
        return 0
    driver.arm_hard_limit( HARD_LIMIT_SECONDS )
    out, workspace = driver.make_out_folder( "stage5-probe2-interrupt-in-a-text-turn" ), driver.make_workspace( "uhw-stage5-probe2-" )
    try:
        driver.say_head( title, COST )
        facts = driver.run_interrupt_leg( out, "text-only", workspace, PROMPT, driver.is_text, "frame of text", SIGNAL_DELAY_SECONDS )
        driver.report_interrupt_leg( facts )
        if facts[ "signalled" ]:
            records = driver.jsonl_records( facts[ "frames_path" ] )
            before, after, characters = count_text_after( records, facts[ "signal_at" ] )
            driver.say( f"    frames of text                 {before} before the signal, {after} at or after it ({characters} characters)" )
            if facts[ "frames" ][ "tool" ]: driver.say( "    NOTE                           the model opened a tool step though asked for none; read the leg as probe 1's kind" )
        driver.say(); driver.say( "decides: Q1's first half (a text turn under the signal) and open decision 6 (the text-only leg has a frame a test can wait for)." )
    except driver.TimeLimit:
        driver.say( f"STOPPED at the hard time limit of {HARD_LIMIT_SECONDS} s; what was started has been ended." )
    finally:
        signal.alarm( 0 ); driver.end_everything()
        if options.keep: driver.say( f"kept: {workspace}" )
        else:            shutil.rmtree( workspace, ignore_errors=True )
        driver.write_report( out )
    return 0


if __name__ == "__main__":
    sys.exit( main() )
