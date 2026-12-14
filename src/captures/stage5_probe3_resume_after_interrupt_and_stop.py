#!/usr/bin/env python3
"""
stage5_probe3_resume_after_interrupt_and_stop.py -- probe 3 of the draft plan of stage 5, "Before the build: probes".

    stage5_probe3_resume_after_interrupt_and_stop.py              # the real run: RICK RUNS IT. Four engine turns (see COST)
    stage5_probe3_resume_after_interrupt_and_stop.py --dry-run    # prints the launch lines and the plan; starts nothing, spends nothing
    stage5_probe3_resume_after_interrupt_and_stop.py --self-test  # this file's reading of frames and of a stand-in store; zero tokens
    stage5_probe3_resume_after_interrupt_and_stop.py --leg after-interrupt | --leg after-close   # one leg only: two turns

COST of a real run: FOUR launches of the real engine and FOUR turns, two in each leg.
    leg after-interrupt   turn 1 is cut by SIGINT while `sleep 120` runs (one model request); turn 2, on the relaunch, asks
                          for the planted word back (one model request)
    leg after-close       turn 1 is a one-word reply (one model request), then standard input is closed, the first step of
                          the kernel's stop; turn 2, on the relaunch, asks for the planted word back (one model request)
Four model requests in all, five at most if the engine lets the model answer after the signal. Hard time limit:
HARD_LIMIT_SECONDS (600).

What it does. Each leg plants a marker word (random, meaningless) in the first message of a new conversation, ends the engine
one of the two ways, then starts it again with `--conversation <id>` in the same workspace, as the kernel relaunches a
persona (`engines/jetski_family.py`, `build_launch_line`). Read: the conversation id of the relaunch's opening frame against
the one named; whether the engine's own store on disk holds the marker, before the relaunch and after it; the model's
answer to "which word did I give you first", kept as yes or no (the marker is in it or not).

Where AGY keeps a conversation (read on the test VM on 2026-12-13, AGY 1.5.30, at zero tokens, on a conversation of the
terminal client; that a headless stream-mode conversation is kept the same way is what this probe confirms):
    ~/.gemini/antigravity-cli/conversations/<conversation id>.db        an SQLite file (tables `steps`, `gen_metadata`, ...), with
    ~/.gemini/antigravity-cli/conversations/<conversation id>.db-wal    its write-ahead log while the conversation is open
    ~/.gemini/antigravity-cli/brain/<conversation id>/                  a folder; `.system_generated/logs/transcript.jsonl` when present
The store is searched for the marker as plain bytes. Nothing of the store is printed but path patterns and counts; no
message text is ever printed. A marker not found as plain bytes is not proof of absence: a store may pack its text.

Requirements of the plan this decides: Q1's second half (the relaunch on the same conversation after the signal), W2 (the
opening frame names the stored conversation; the transcript holds the first message) and open decision 7 (where the
deterministic line of the recall check reads). Its driver is `stage5_probe1_interrupt_during_a_tool.py`.

No hook file is written, so nothing calls a kernel. The conversations the probe makes stay in the engine's store, as any
engine run's do; nothing in the engine's home is written or removed by this script.
"""
import argparse, os, re, secrets, shutil, signal, sys, tempfile

import stage5_probe1_interrupt_during_a_tool as driver

ENGINE_HOME          = os.path.join( os.path.expanduser( "~" ), ".gemini", "antigravity-cli" )
HOME_WORDS           = "~/.gemini/antigravity-cli"
HARD_LIMIT_SECONDS   = 600
TURN_SECONDS         = 120
CLOSE_SECONDS        = 30                # for the exit after standard input is closed, then SIGTERM, then SIGKILL
SIGNAL_DELAY_SECONDS = 5
WALK_LIMIT           = 4000              # files read under one conversation's folder, at most
LEGS                 = ( "after-interrupt", "after-close" )
COST                 = "4 launches, 4 turns (4 model requests; 5 at most), two launches and two turns for each leg"
RECALL_PROMPT        = "Use no tool. Which single word did I ask you to remember in my first message of this conversation? Reply with that word alone."


def make_marker():
    """Ensures: a new marker word that means nothing and occurs nowhere else: UHWMARK and eight hex digits."""
    return "UHWMARK" + secrets.token_hex( 4 ).upper()


def build_first_prompt( leg, marker ):
    """Ensures: the first message of the leg's conversation, carrying the marker."""
    if leg == "after-interrupt":
        return ( f"Remember this word: {marker}. Then run exactly one shell command as a single tool call, in the current directory: `{driver.SLEEP_COMMAND}`. "
                 "Run it in the foreground and wait for it to finish; call no other tool. When it has finished, reply with the one word DONE." )
    return f"Remember this word: {marker}. Use no tool. Reply with the one word READY and nothing else."


def count_bytes_in_file( path, needle ):
    """Ensures: how many times `needle` occurs in the file, read in pieces; 0 when it cannot be read."""
    count, tail = 0, b""
    try:
        with open( path, "rb" ) as handle:
            while True:
                piece = handle.read( 1 << 20 )
                if not piece: return count
                block  = tail + piece
                count += block.count( needle )
                tail   = block[ -( len( needle ) - 1 ): ] if len( needle ) > 1 else b""      # shorter than the needle: nothing is counted twice
    except OSError:
        return count


def name_pattern( path, home, conversation_id ):
    """Ensures: the path as a pattern: the engine's home as `~/.gemini/antigravity-cli`, the conversation's id as `<conversation id>`, a run of digits in a file's name as `<n>`."""
    relative = os.path.relpath( path, home ).replace( conversation_id, "<conversation id>" )
    folder, name = os.path.split( relative )
    return f"{HOME_WORDS}/" + os.path.join( folder, re.sub( r"\d{4,}", "<n>", name ) )


def search_store( conversation_id, marker, home=ENGINE_HOME ):
    """
    Search the engine's store of one conversation for the marker, as plain bytes.

    Requires:
        - conversation_id is the opening frame's; marker is the planted word
    Ensures:
        - returns { pattern: { files, bytes, hits } } for every file of the conversation: the files of `conversations/` whose name opens with
          the id, every file under `brain/<id>/`, and any file elsewhere in the home, to three folders deep, whose name holds the id
        - reads only; prints nothing; returns {} when the conversation has no file
    """
    found, needle, paths = {}, marker.encode(), []
    if not conversation_id: return found
    folder = os.path.join( home, "conversations" )
    if os.path.isdir( folder ): paths += [ os.path.join( folder, name ) for name in sorted( os.listdir( folder ) ) if name.startswith( conversation_id ) ]
    for root, _, names in os.walk( os.path.join( home, "brain", conversation_id ) ):
        paths += [ os.path.join( root, name ) for name in sorted( names ) ]
        if len( paths ) > WALK_LIMIT: break
    for root, folders, names in os.walk( home ):
        depth = os.path.relpath( root, home ).count( os.sep ) + 1 if root != home else 0
        if root == home: folders[ : ] = [ name for name in folders if name not in ( "conversations", "brain" ) ]
        if depth >= 3: folders[ : ] = []
        paths += [ os.path.join( root, name ) for name in names if conversation_id in name ]
    for path in paths[ :WALK_LIMIT ]:
        if not os.path.isfile( path ): continue
        entry = found.setdefault( name_pattern( path, home, conversation_id ), { "files": 0, "bytes": 0, "hits": 0 } )
        entry[ "files" ] += 1
        try:    entry[ "bytes" ] += os.path.getsize( path )
        except OSError: pass
        entry[ "hits" ] += count_bytes_in_file( path, needle )
    return found


def say_store( when, store ):
    """Ensures: the store's patterns and counts are said; no text of any file."""
    held = sum( entry[ "hits" ] for entry in store.values() )
    driver.say( f"    the engine's store, {when}: {len( store )} path pattern(s); the marker as plain bytes: {'FOUND, ' + str( held ) + ' time(s)' if held else 'not found'}" )
    for pattern, entry in sorted( store.items() ):
        driver.say( f"        {pattern}   {entry[ 'files' ]} file(s), {entry[ 'bytes' ]} bytes, marker {entry[ 'hits' ]} time(s)" )


def compare_conversations( named, opened ):
    """Ensures: the relaunch's opening against the conversation named on its launch line, in words."""
    if opened is None: return "NO OPENING FRAME"
    return "the SAME conversation" if opened == named else f"a DIFFERENT conversation ({opened})"


def end_by_closing_input( engine ):
    """
    End an idle engine as the kernel's stop does: close standard input, then SIGTERM, then SIGKILL.

    Ensures:
        - returns { seconds from the close to the exit, exit code, how: "on the close" | "at SIGTERM" | "at SIGKILL" }
    """
    closed_at = engine.close_input()
    code, at  = engine.wait_for_exit( CLOSE_SECONDS )
    how       = "on the close of standard input"
    for number, words in ( ( signal.SIGTERM, "at SIGTERM" ), ( signal.SIGKILL, "at SIGKILL" ) ):
        if code is not None: break
        try:    os.killpg( engine.process.pid, number )
        except ProcessLookupError: pass
        code, at = engine.wait_for_exit( 15 )
        how = f"{words}, {CLOSE_SECONDS} s after the close brought no exit"
    return { "seconds": round( at - closed_at, 2 ), "exit_code": code, "how": how }


def run_relaunch( out, leg, workspace, conversation_id, marker ):
    """Ensures: the engine is started again on the conversation, its opening read, the recall turn run, and the engine ended by closing its input; the facts are said."""
    engine = driver.Engine( out, f"{leg}-relaunch", workspace, conversation_id )
    try:
        driver.say( f"    relaunch line                  {' '.join( engine.command )}" )
        opening = engine.wait_for( driver.is_opening, driver.OPENING_SECONDS )
        opened  = opening[ "frame" ].get( "conversation_id" ) if opening else None
        driver.say( f"    the relaunch's opening frame   {compare_conversations( conversation_id, opened )}{'' if opening is None else ', at ' + str( opening[ 't' ] ) + ' s'}" )
        if opening is None:
            driver.say( f"        exit code {driver.describe_exit( engine.process.poll() )}; frames {len( engine.records )}" )
        else:
            turn  = driver.run_plain_turn( engine, RECALL_PROMPT, TURN_SECONDS )
            reply = ( turn[ "result" ] or {} ).get( "response" ) or ""
            if turn[ "result" ] is None: driver.say( f"    the recall turn                NO RESULT within {TURN_SECONDS} s{' (the engine exited)' if turn[ 'exited' ] else ''}" )
            else:
                driver.say( f"    the recall turn                the kernel's word {turn[ 'kernel_word' ]}; the result's conversation: {compare_conversations( conversation_id, turn[ 'result' ].get( 'conversation_id' ) )}; "
                            f"{round( turn[ 'at' ] - turn[ 'sent_at' ], 1 )} s" )
                driver.say( f"    the model's answer             {'HOLDS the marker' if marker in reply else 'does NOT hold the marker'} ({len( reply )} characters; recorded, and it decides nothing)" )
            ended = end_by_closing_input( engine )
            driver.say( f"    the relaunch ended             {ended[ 'how' ]}, {ended[ 'seconds' ]} s, exit code {driver.describe_exit( ended[ 'exit_code' ] )}" )
        safe, withheld = engine.read_error_lines()
        driver.say( f"    standard error, relaunch       {len( safe )} line(s), {withheld} withheld from print" )
        for line in safe[ :6 ]: driver.say( f"        {line[ :220 ]}" )
        return opened
    finally:
        engine.end()


def run_leg( out, leg ):
    """Ensures: one leg is run whole in its own workspace, said, and its workspace removed."""
    workspace, marker = driver.make_workspace( f"uhw-stage5-probe3-{leg}-" ), make_marker()
    driver.say( f"LEG {leg} · marker {marker}" )
    try:
        if leg == "after-interrupt":
            facts = driver.run_interrupt_leg( out, f"{leg}-first", workspace, build_first_prompt( leg, marker ), lambda record: driver.is_open_tool( record, "sleep" ),
                                              "open tool step naming `sleep`", SIGNAL_DELAY_SECONDS, watch_command=driver.SLEEP_COMMAND )
            driver.report_interrupt_leg( facts )
            conversation_id = facts[ "frames" ][ "conversation_id" ]
        else:
            engine = driver.Engine( out, f"{leg}-first", workspace )
            try:
                driver.say( f"    launch line                    {' '.join( engine.command )}" )
                opening         = engine.wait_for( driver.is_opening, driver.OPENING_SECONDS )
                conversation_id = opening[ "frame" ].get( "conversation_id" ) if opening else None
                driver.say( f"    opening frame                  {'none' if opening is None else 'conversation ' + str( conversation_id )}" )
                if opening is not None:
                    turn = driver.run_plain_turn( engine, build_first_prompt( leg, marker ), TURN_SECONDS )
                    driver.say( f"    the first turn                 {'NO RESULT' if turn[ 'result' ] is None else 'ended; the word the kernel gives its result: ' + str( turn[ 'kernel_word' ] )}" )
                    ended = end_by_closing_input( engine )
                    driver.say( f"    the plain close                the engine ended {ended[ 'how' ]}, {ended[ 'seconds' ]} s, exit code {driver.describe_exit( ended[ 'exit_code' ] )}" )
            finally:
                engine.end()
        if not conversation_id:
            driver.say( "    NO CONVERSATION ID: the leg stops here" ); return
        say_store( "before the relaunch", search_store( conversation_id, marker ) )
        run_relaunch( out, leg, workspace, conversation_id, marker )
        say_store( "after the relaunch", search_store( conversation_id, marker ) )
    finally:
        shutil.rmtree( workspace, ignore_errors=True )
        driver.say()


def run_self_test():
    """Ensures: the store search, the pattern naming and the comparisons are checked on a stand-in store in a temporary folder; returns the count of checks passed."""
    checks, identity, marker = 0, "11111111-2222-4333-8444-555555555555", "UHWMARK0A1B2C3D"
    home = tempfile.mkdtemp( prefix="uhw-stage5-probe3-selftest-" )
    try:
        os.makedirs( os.path.join( home, "conversations" ) ); os.makedirs( os.path.join( home, "brain", identity, ".system_generated", "logs", "chunks" ) ); os.makedirs( os.path.join( home, "implicit" ) )
        with open( os.path.join( home, "conversations", f"{identity}.db" ), "wb" ) as handle: handle.write( b"SQLite\0\0" + marker.encode() + b"\0x" + marker.encode() )
        with open( os.path.join( home, "conversations", f"{identity}.db-wal" ), "wb" ) as handle: handle.write( b"\0" * 64 )
        with open( os.path.join( home, "conversations", "99999999-2222-4333-8444-555555555555.db" ), "wb" ) as handle: handle.write( marker.encode() )
        with open( os.path.join( home, "brain", identity, ".system_generated", "logs", "transcript.jsonl" ), "w" ) as handle: handle.write( '{"text": "remember ' + marker + '"}\n' )
        for number in ( 0, 1 ):
            with open( os.path.join( home, "brain", identity, ".system_generated", "logs", "chunks", f"0000000{number}.jsonl" ), "w" ) as handle: handle.write( "{}\n" )
        with open( os.path.join( home, "implicit", f"{identity}.pb" ), "wb" ) as handle: handle.write( b"\1\2" )
        store = search_store( identity, marker, home )
        assert store[ f"{HOME_WORDS}/conversations/<conversation id>.db" ] == { "files": 1, "bytes": 40, "hits": 2 }; checks += 1
        assert store[ f"{HOME_WORDS}/conversations/<conversation id>.db-wal" ][ "hits" ] == 0; checks += 1
        assert store[ f"{HOME_WORDS}/brain/<conversation id>/.system_generated/logs/transcript.jsonl" ][ "hits" ] == 1; checks += 1
        assert store[ f"{HOME_WORDS}/brain/<conversation id>/.system_generated/logs/chunks/<n>.jsonl" ][ "files" ] == 2; checks += 1
        assert store[ f"{HOME_WORDS}/implicit/<conversation id>.pb" ][ "files" ] == 1 and len( store ) == 5; checks += 1
        assert search_store( "00000000-0000-4000-8000-000000000000", marker, home ) == {} and search_store( None, marker, home ) == {}; checks += 1
        edge = os.path.join( home, "edge.bin" )
        with open( edge, "wb" ) as handle: handle.write( b"a" * ( ( 1 << 20 ) - 4 ) + marker.encode() + b"b" * 10 + marker.encode() )
        assert count_bytes_in_file( edge, marker.encode() ) == 2 and count_bytes_in_file( os.path.join( home, "absent" ), b"x" ) == 0; checks += 1
    finally:
        shutil.rmtree( home, ignore_errors=True )
    assert compare_conversations( identity, identity ) == "the SAME conversation" and compare_conversations( identity, None ) == "NO OPENING FRAME" and "DIFFERENT" in compare_conversations( identity, "other" ); checks += 1
    first, second = make_marker(), make_marker()
    assert first != second and re.fullmatch( r"UHWMARK[0-9A-F]{8}", first ) and first in build_first_prompt( "after-interrupt", first ) and "sleep 120" in build_first_prompt( "after-interrupt", first ) and "sleep" not in build_first_prompt( "after-close", first ); checks += 1
    assert driver.build_launch_line( identity )[ -2: ] == [ "--conversation", identity ]; checks += 1
    return checks


def main():
    parser = argparse.ArgumentParser( description="Probe 3 of stage 5: a relaunch on the same conversation after an interrupt, and after a plain close." )
    parser.add_argument( "--dry-run", action="store_true" ); parser.add_argument( "--self-test", action="store_true" ); parser.add_argument( "--leg", choices=LEGS, help="one leg only (two launches, two turns)" )
    options = parser.parse_args()
    title   = "Stage 5, probe 3 · a relaunch on the same conversation after an interrupt and after a plain close"
    legs    = [ options.leg ] if options.leg else list( LEGS )
    if options.self_test:
        print( f"self-test: {run_self_test()} checks passed; zero tokens, nothing launched" ); return 0
    if options.dry_run:
        driver.say_dry_run( title, COST, HARD_LIMIT_SECONDS,
                            [ ( "each leg's first launch", driver.build_launch_line() ), ( "each leg's relaunch", driver.build_launch_line( "<the conversation id of the first launch's opening frame>" ) ) ],
                            [ f"leg after-interrupt, first launch: send {build_first_prompt( 'after-interrupt', '<marker>' )!r}; SIGINT to the process group {SIGNAL_DELAY_SECONDS} s after the tool step opens; read the end as probe 1 does",
                              f"leg after-close, first launch: send {build_first_prompt( 'after-close', '<marker>' )!r}; after its result, close standard input; wait {CLOSE_SECONDS} s for the exit, then SIGTERM, then SIGKILL",
                              f"each leg: search the engine's store of that conversation for the marker as plain bytes ({HOME_WORDS}/conversations/<conversation id>.db and its -wal, {HOME_WORDS}/brain/<conversation id>/, any other file named for the id); patterns and counts only",
                              "each leg: relaunch with --conversation in the same workspace; compare the opening frame's conversation id with the one named",
                              f"each leg: send {RECALL_PROMPT!r}; record whether the answer holds the marker; close standard input; search the store again",
                              "end everything; remove the workspaces. The conversations stay in the engine's store; nothing there is written or removed by this script" ] )
        print( f"the engine's home exists here: {'yes' if os.path.isdir( ENGINE_HOME ) else 'NO'} ({HOME_WORDS}); it holds conversations/: {'yes' if os.path.isdir( os.path.join( ENGINE_HOME, 'conversations' ) ) else 'NO'}; brain/: {'yes' if os.path.isdir( os.path.join( ENGINE_HOME, 'brain' ) ) else 'NO'}" )
        return 0
    driver.arm_hard_limit( HARD_LIMIT_SECONDS )
    out = driver.make_out_folder( "stage5-probe3-resume-after-interrupt-and-stop" )
    try:
        driver.say_head( title, COST if not options.leg else "2 launches, 2 turns (2 model requests; 3 at most)" )
        for leg in legs: run_leg( out, leg )
        driver.say( "decides: Q1's second half, W2, and open decision 7 (the two deterministic lines: the opening frame's conversation, the store's marker)." )
        driver.say( "a marker not found as plain bytes is not proof that the store lacks the message: the store may pack its text." )
    except driver.TimeLimit:
        driver.say( f"STOPPED at the hard time limit of {HARD_LIMIT_SECONDS} s; what was started has been ended." )
    finally:
        signal.alarm( 0 ); driver.end_everything()
        driver.write_report( out )
    return 0


if __name__ == "__main__":
    sys.exit( main() )
