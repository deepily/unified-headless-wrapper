#!/usr/bin/env python3
"""
Row 166 of "Outstanding actions": does an error result end the engine?

Zero tokens. Reads what this host already holds and prints counts only: never a message's text, never an error's text,
never a line of a log. It starts no engine and writes nothing but its standard output. It takes no arguments.

Five stores are read, each read-only:

    1. the capture directories, src/captures/out/*/ : every file of stream frames, with the driver's summary beside it
    2. the capture reports, src/captures/out/*.txt  : the launches a report lists as "ended by itself: ..."
    3. the kernel's session logs, ~/.lupin/kernel/personas/*/log/*.jsonl (layout: src/uhw_kernel/session_log.py)
    4. the engine's own logs, ~/.gemini/antigravity-cli/log/cli-*.log : its retries after a refusal for quota
    5. the other stores a stream frame might be in: looked at, and counted

An "error result" is a `result` frame whose status is not SUCCESS. The engine also writes one when it is interrupted
(its `error` is the one word `interrupted`); that one is the kernel's own doing and is counted apart.

Run:  python3 src/captures/row166_error_results_and_engine_exits.py
"""
import collections
import datetime
import glob
import json
import os
import re
import socket
import statistics
import subprocess
import zoneinfo

REPOSITORY   = os.path.dirname( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )
CAPTURES     = os.path.join( REPOSITORY, "src", "captures", "out" )
HOME         = os.path.expanduser( "~" )
KERNEL_ROOT  = os.path.join( HOME, ".lupin", "kernel" )
ENGINE_HOME  = os.path.join( HOME, ".gemini", "antigravity-cli" )
EAST_COAST   = zoneinfo.ZoneInfo( "America/New_York" )
VERSION_LINE = re.compile( r"^\d+\.\d+\.\d+" )

def classify_error_text( text ):
    """
    Name the kind of an error result by keyword, so that no text is printed.

    Requires:
        - text is the result's `error` (or `response`), or None

    Ensures:
        - returns one of: interrupted, launch refused (model), message refused (slash command), quota or 429, sign-in, other
    """
    text = text or ""
    if text.strip() == "interrupted"                                   : return "interrupted"
    if "invalid model selection" in text                               : return "launch refused (model)"
    if "answered by the CLI itself" in text                            : return "message refused (slash command)"
    if re.search( r"RESOURCE_EXHAUSTED|\bcode 429\b|quota reached", text, re.I ): return "quota or 429"
    if re.search( r"authentication required", text, re.I )             : return "sign-in"
    return "other"

def get_result( frame ):
    """
    Read one frame as a result frame.

    Requires:
        - frame is a parsed JSON value

    Ensures:
        - returns ( is_error, error_text ) for a result frame of the AGY family (`event: result`) or of Claude Code (`type: result`)
        - returns None for anything else
    """
    if not isinstance( frame, dict ): return None
    if frame.get( "event" ) == "result" and isinstance( frame.get( "result" ), dict ):
        result = frame[ "result" ]
        return ( result.get( "status" ) != "SUCCESS", result.get( "error" ) or result.get( "response" ) )
    if frame.get( "type" ) == "result":
        return ( bool( frame.get( "is_error" ) ) or frame.get( "subtype" ) not in ( None, "success" ), str( frame.get( "result" ) or "" ) )
    return None

def read_json_lines( path ):
    """
    Ensures: returns the parsed JSON values of a file's lines, in order; a line that does not parse is skipped
    """
    rows = []
    with open( path, errors="replace" ) as handle:
        for line in handle:
            try: rows.append( json.loads( line ) )
            except ValueError: continue
    return rows

def read_capture_version( directory ):
    """
    Ensures: returns the engine version a capture directory's version.txt states, or "not stated"
    """
    path = os.path.join( directory, "version.txt" )
    if not os.path.exists( path ): return "not stated"
    for line in reversed( open( path, errors="replace" ).read().splitlines() ):
        if VERSION_LINE.match( line.strip() ): return line.strip().split()[ 0 ]
    return "not stated"

def find_summary( path ):
    """
    Ensures: returns the path of the driver's summary of a frames file, or None. Two namings are in use.
    """
    directory, name = os.path.split( path )
    for candidate in ( path + ".summary", os.path.join( directory, name.replace( "frames-", "summary-", 1 ) ) ):
        if candidate != path and os.path.exists( candidate ): return candidate
    return None

def print_table( title, counter, indent="    " ):
    """
    Ensures: prints a counter as lines of `count  key`, largest first, under a title; says "none" when it is empty
    """
    print( title )
    if not counter: print( f"{indent}none" )
    for key, count in sorted( counter.items(), key=lambda item: ( -item[ 1 ], str( item[ 0 ] ) ) ):
        print( f"{indent}{count:6d}  {key if isinstance( key, str ) else ' | '.join( str( part ) for part in key )}" )

# ---------------------------------------------------------------------------------------------- 1. capture directories

def report_capture_directories():
    """
    Count the result frames of every frames file under the capture directories, and what the driver recorded after each.
    """
    files = results = skipped = 0
    by_status     = collections.Counter()
    error_rows    = collections.Counter()
    final_rows    = collections.Counter()
    error_steps   = collections.Counter()
    directories   = set()
    for path in sorted( glob.glob( os.path.join( CAPTURES, "*", "*.jsonl" ) ) ):
        rows   = read_json_lines( path )
        frames = [ row[ "frame" ] if isinstance( row, dict ) and isinstance( row.get( "frame" ), dict ) else row for row in rows ]
        found  = [ ( index, get_result( frame ) ) for index, frame in enumerate( frames ) if get_result( frame ) is not None ]
        if not found: continue
        files += 1
        directories.add( os.path.dirname( path ) )
        version      = read_capture_version( os.path.dirname( path ) )
        engine       = os.path.basename( os.path.dirname( path ) ).split( "-" )[ 1 ] if "-" in os.path.basename( os.path.dirname( path ) ) else "?"
        summary_path = find_summary( path )
        summary      = read_json_lines( summary_path ) if summary_path else []
        return_codes = [ row[ "returncode" ] for row in summary if isinstance( row, dict ) and "returncode" in row and "skipped" not in row ]
        skipped     += sum( 1 for row in summary if isinstance( row, dict ) and row.get( "skipped" ) == "engine exited" )
        exit_code    = f"exit code {return_codes[ -1 ]} once the driver closed its input" if return_codes else "no exit code recorded"
        final_error, final_text = found[ -1 ][ 1 ]
        final_kind   = classify_error_text( final_text ) if final_error else "success"
        final_rows[ ( "its last result a success" if not final_error else "its last result interrupted" if final_kind == "interrupted" else "its last result an error", exit_code ) ] += 1
        for index, ( is_error, text ) in found:
            results += 1
            kind = classify_error_text( text ) if is_error else "success"
            by_status[ ( "success" if not is_error else "interrupted" if kind == "interrupted" else "error" ) ] += 1
            if not is_error: continue
            is_last = index == len( frames ) - 1
            opening = "after its opening frame" if any( isinstance( frame, dict ) and frame.get( "event" ) == "init" for frame in frames[ :index ] ) else "no opening frame"
            error_rows[ ( engine, version, kind, opening, "last frame of the file" if is_last else "frames follow it", exit_code ) ] += 1
            for frame in frames[ :index ]:
                update = frame.get( "step_update" ) if isinstance( frame, dict ) else None
                if isinstance( update, dict ) and update.get( "step_type" ) == "error_message":
                    error_steps[ ( version, "carries a text" if update.get( "text_delta" ) or update.get( "text" ) or update.get( "error" ) else "carries no text", "an error result follows" ) ] += 1
    print( "1. Capture directories (src/captures/out/*/*.jsonl)" )
    print( f"    files holding a result frame: {files}, in {len( directories )} directories; result frames: {results}" )
    print_table( "    result frames by status:", by_status, "        " )
    print_table( "    each error result and each interrupted result: engine | version | kind | opening frame | place | the process's exit", error_rows, "        " )
    print_table( "    error steps (`step_type: error_message`) written before an error result: version | text | what follows", error_steps, "        " )
    print_table( "    every file, by its last result and the exit code its driver recorded:", final_rows, "        " )
    print( f"    later turns a driver skipped because it found the engine gone: {skipped}" )
    print( "    the driver (src/captures/drive.py) reads the exit code after it closes the engine's input, so these show the code, not whether the engine ended unasked" )
    print()

# ---------------------------------------------------------------------------------------------- 2. capture reports

def report_capture_reports():
    """
    Count the launches of every report that lists them as "ended by itself: ...", and the error results among them.
    """
    print( "2. Capture reports (src/captures/out/*.txt with lines `ended by itself: ...`)" )
    reports = 0
    for path in sorted( glob.glob( os.path.join( CAPTURES, "*.txt" ) ) ):
        text = open( path, errors="replace" ).read()
        if "ended by itself:" not in text: continue
        reports += 1
        head     = text.splitlines()[ 0 ]
        version  = re.search( r"agy (\d+\.\d+\.\d+)", head )
        rows     = collections.Counter()
        launches = 0
        for block in re.split( r"\n\s*\n", text ):
            ended = re.search( r"ended by itself: (yes, at ([\d.]+) s, exit code (-?\d+)|no)", block )
            if not ended: continue
            launches += 1
            frames    = re.findall( r"^\s+([\d.]+) s\s+standard output\s+(\S+)\s+\{.*?\}\s+'(.*)$", block, re.M )
            wrote     = "one message written" if "one user frame written" in block else "nothing written"
            opening   = "after its opening frame" if any( kind == "init" for _, kind, _ in frames ) else "no opening frame"
            errors    = [ ( float( at ), rest ) for at, kind, rest in frames if kind == "result" and '"status": "ERROR"' in rest ]
            if not errors:
                rows[ ( wrote, opening, "no error result", "ended by itself" if ended.group( 2 ) else "still running after the wait" ) ] += 1
                continue
            at, rest = errors[ -1 ]
            kind     = classify_error_text( rest )
            is_last  = frames[ -1 ][ 1 ] == "result"
            exit_at  = f"ended by itself {float( ended.group( 2 ) ) - at:.2f} s after it, exit code {ended.group( 3 )}" if ended.group( 2 ) else "still running after the wait"
            rows[ ( wrote, opening, f"error result: {kind}", "last frame" if is_last else "frames follow it", exit_at ) ] += 1
        print( f"    {os.path.basename( path )}: engine version {version.group( 1 ) if version else 'not stated'}, launches {launches}" )
        print_table( "    launches: input | opening frame | result | place | exit", rows, "        " )
    if not reports: print( "    none" )
    print()

# ---------------------------------------------------------------------------------------------- 3. kernel session logs

def report_kernel_logs():
    """
    Count the result frames in the kernel's own session logs, and what each log holds after an error result.
    """
    print( "3. The kernel's session logs (~/.lupin/kernel/personas/*/log/*.jsonl)" )
    personas   = sorted( glob.glob( os.path.join( KERNEL_ROOT, "personas", "*", "log" ) ) )
    segments   = lines = frames = error_steps = 0
    by_status  = collections.Counter()
    versions   = collections.Counter()
    error_rows = collections.Counter()
    exits      = collections.Counter()
    crashes    = collections.Counter()
    first = last = None
    for directory in personas:
        rows = []
        for path in sorted( glob.glob( os.path.join( directory, "*.jsonl" ) ) ):
            segments += 1
            rows.extend( row for row in read_json_lines( path ) if isinstance( row, dict ) )
        lines  += len( rows )
        version = "not stated"
        for index, row in enumerate( rows ):
            kind, data = row.get( "kind" ), row.get( "data" ) or {}
            stamp      = parse_stamp( row.get( "timestamp" ) )
            if stamp: first, last = min( first or stamp, stamp ), max( last or stamp, stamp )
            if kind == "log.segment": version = data.get( "engine_version" ) or "not stated"
            if kind == "session.spawned": versions[ version ] += 1
            if kind == "session.exited": exits[ ( f"code {data.get( 'code' )}", f"signal {data.get( 'signal' )}", "asked for" if data.get( "expected" ) else "not asked for" ) ] += 1
            if kind == "session.crashed": crashes[ ( version, f"exit code {data.get( 'exit_code' )}", f"signal {data.get( 'signal' )}", "killed for memory" if data.get( "oom_killed" ) else "not a memory kill" ) ] += 1
            if kind == "engine.frame": frames += 1
            update = ( data.get( "raw" ) or {} ).get( "step_update" ) if kind == "engine.frame" and isinstance( data.get( "raw" ), dict ) else None
            if isinstance( update, dict ) and update.get( "step_type" ) == "error_message": error_steps += 1
            if kind != "engine.frame" or data.get( "event_kind" ) != "result": continue
            result = get_result( data.get( "raw" ) )
            if result is None: by_status[ "result frame with no raw frame kept" ] += 1; continue
            is_error, text = result
            error_kind     = classify_error_text( text ) if is_error else "success"
            by_status[ "success" if not is_error else "interrupted" if error_kind == "interrupted" else "error" ] += 1
            if not is_error: continue
            later      = rows[ index + 1: ]
            next_frame = next( ( position for position, other in enumerate( later ) if other.get( "kind" ) == "engine.frame" ), None )
            next_exit  = next( ( position for position, other in enumerate( later ) if other.get( "kind" ) == "session.exited" ), None )
            if next_exit is not None and ( next_frame is None or next_exit < next_frame ):
                gone  = later[ next_exit ]
                after = f"last frame; exited {gone.get( 'monotonic', 0 ) - row.get( 'monotonic', 0 ):.2f} s later, code {gone[ 'data' ].get( 'code' )}, {'asked for' if gone[ 'data' ].get( 'expected' ) else 'not asked for'}"
            else:
                after = "frames follow it" if next_frame is not None else "last frame; no exit recorded"
            error_rows[ ( version, error_kind, after ) ] += 1
    print( f"    personas with a log: {len( personas )}; segments: {segments}; lines: {lines}; first line {format_east_coast( first )}, last line {format_east_coast( last )}" )
    print_table( "    engine launches (session.spawned) by engine version:", versions, "        " )
    print_table( "    result frames by status:", by_status, "        " )
    print_table( "    each error result and each interrupted result: version | kind | what follows", error_rows, "        " )
    print( f"    engine frames kept: {frames}; error steps (`step_type: error_message`) among them: {error_steps}" )
    print_table( "    process exits (session.exited): code | signal | asked for or not", exits, "        " )
    print_table( "    crashes (session.crashed): version | exit code | signal | memory", crashes, "        " )
    print()

def parse_stamp( text ):
    """
    Ensures: returns a log line's timestamp as an aware datetime, or None; a trailing `Z` is read as UTC
    """
    try: stamp = datetime.datetime.fromisoformat( ( text or "" ).replace( "Z", "+00:00" ) )
    except ValueError: return None
    return stamp if stamp.tzinfo else None

def format_east_coast( stamp ):
    """
    Ensures: returns a datetime as `YYYY-MM-DD HH:MM` on the US East Coast, or "none"
    """
    return stamp.astimezone( EAST_COAST ).strftime( "%Y-%m-%d %H:%M US East Coast" ) if stamp else "none"

# ---------------------------------------------------------------------------------------------- 4. the engine's own logs

ATTEMPT_LINE = re.compile( r"[IWE](\d{4}) (\d\d):(\d\d):(\d\d)\.\d+ +(\d+) machine_generate\.go:\d+\] Run: attempt (\d+) failed \(transport error \((\w+), HTTP (\d+)\)([^\n]*)" )

def report_engine_logs():
    """
    Count what the engine's own logs say of a model call it was refused: how often it tries again, how long it waits, what reset it is told.

    One log file can hold the lines of several engine processes started in the same second, and lines are sometimes torn, so each count is a floor.
    """
    print( "4. The engine's own logs (~/.gemini/antigravity-cli/log/cli-*.log)" )
    paths = sorted( glob.glob( os.path.join( ENGINE_HOME, "log", "cli-*.log" ) ) )
    if not paths: print( "    none readable\n" ); return
    versions      = collections.Counter()
    attempts      = collections.Counter()
    delays        = collections.defaultdict( list )
    resets        = collections.Counter()
    chains        = {}
    launchers     = collections.Counter()
    stream_mode   = closed_after = with_retry = refused_model = without_retry = torn = 0
    for path in paths:
        text = open( path, errors="replace" ).read()
        for version in re.findall( r"Language server version: (\d+\.\d+\.\d+)", text ): versions[ version ] += 1
        refused_model += len( re.findall( r"Print mode: invalid model selection", text ) )
        stream_mode   += len( re.findall( r"Print mode: stream input closed after \d+ turn", text ) )
        last_attempt = None
        for match in ATTEMPT_LINE.finditer( text ):
            day, hours, minutes, seconds, routine, attempt, cause, status, rest = match.groups()
            if status != "429": attempts[ ( f"HTTP {status} ({cause})", f"attempt {int( attempt )}" ) ] += 1; continue
            attempts[ ( "HTTP 429 (quota)", f"attempt {int( attempt )}" ) ] += 1
            delay = re.search( r"retrying in ([\d.]+)(ms|s)\s*$", rest )
            if delay: delays[ int( attempt ) ].append( float( delay.group( 1 ) ) / ( 1000 if delay.group( 2 ) == "ms" else 1 ) )
            elif re.search( r"Resets in [\dhms.]+\)\s*$", rest ) and not re.search( r"[IWE]\d{4} \d\d:", rest ): without_retry += 1
            else: torn += 1
            at   = int( day ) * 86400 + int( hours ) * 3600 + int( minutes ) * 60 + int( seconds )
            runs = chains.setdefault( ( path, routine ), [] )
            if not runs or int( attempt ) <= runs[ -1 ][ -1 ][ 0 ]: runs.append( [] )       # a writer's next run opens when the attempt number does not rise
            runs[ -1 ].append( ( int( attempt ), at ) )
            last_attempt = match.end()
        for reset in re.findall( r"Resets in ((?:\d+h)?(?:\d+m)?(?:\d+(?:\.\d+)?s)?)", text ): resets[ "0s" if reset == "0s" else "longer than 0s" if reset else "unreadable" ] += 1
        if last_attempt is not None:
            with_retry += 1
            for folder in set( re.findall( r"workspaceDirs=\[([^\]]*)\]", text ) ) or { "" }:
                launchers[ "the kernel (a persona's worktree under ~/.lupin/kernel/worktrees)" if ".lupin/kernel/worktrees" in folder
                           else "a one-call run in a folder /tmp/agy-run-*" if folder.startswith( "/tmp/agy-run-" )
                           else "a session in the unified-headless-wrapper checkout" if "unified-headless-wrapper" in folder
                           else "not stated" if not folder else "another folder" ] += 1
            if re.search( r"Print mode: stream input closed after \d+ turn", text[ last_attempt: ] ): closed_after += 1
    names = [ os.path.basename( path ) for path in paths ]
    print( "    the engine writes these logs while this script runs (the session that runs it is one such engine), so a second run counts a little more" )
    print( f"    files: {len( paths )}; first {format_log_name( names[ 0 ] )}, last {format_log_name( names[ -1 ] )}" )
    print_table( "    engine processes started, by version (`Language server version`):", versions, "        " )
    print( f"    launches refused for the model's name (`invalid model selection`): {refused_model}" )
    print( f"    engine processes that closed their stream input (`stream input closed after N turn(s)`): {stream_mode}" )
    print_table( "    model calls refused and tried again by the engine itself: cause | attempt", attempts, "        " )
    print( "    seconds the engine says it waits before the next attempt, after a refusal for quota:" )
    for attempt in sorted( delays ):
        values = delays[ attempt ]
        print( f"        after attempt {attempt}: {len( values ):4d} lines, least {min( values ):.1f}, median {statistics.median( values ):.1f}, greatest {max( values ):.1f}" )
    print( f"    refusals for quota whose line is whole and names no next attempt (the engine giving up): {without_retry}; lines torn by another writer, unreadable past the cause: {torn}" )
    print_table( "    the reset the service states in a refusal for quota:", resets, "        " )
    every    = [ run for runs in chains.values() for run in runs ]
    longest  = collections.Counter( f"highest attempt {max( attempt for attempt, _ in run )}" for run in every )
    spans    = [ run[ -1 ][ 1 ] - run[ 0 ][ 1 ] for run in every ]
    print_table( "    runs of attempts (one file, one writer, attempt numbers rising), by the highest attempt reached:", longest, "        " )
    print( f"    longest run, first failed attempt to last: {max( spans ) if spans else 0} s" )
    print( f"    files with a refusal for quota: {with_retry}; of those, files where a stream input closed after the last refusal: {closed_after}" )
    print_table( "    those files, by the working folder of the engine process (who launched it):", launchers, "        " )
    print( "    not in these logs: any result frame, any exit code. They show the retries, not how a turn that never got through ended." )
    crash_files = glob.glob( os.path.join( ENGINE_HOME, "crashes", "*" ) )
    print( f"    files under the engine's `crashes` folder: {len( crash_files )} (not opened)" )
    print()

def format_log_name( name ):
    """
    Ensures: returns the time in an engine log's name (the host's clock, UTC) as a US East Coast time
    """
    match = re.search( r"(\d{8})_(\d{6})", name )
    if not match: return "unreadable"
    stamp = datetime.datetime.strptime( match.group( 1 ) + match.group( 2 ), "%Y%m%d%H%M%S" ).replace( tzinfo=datetime.timezone.utc )
    return stamp.astimezone( EAST_COAST ).strftime( "%Y-%m-%d %H:%M US East Coast" )

# ---------------------------------------------------------------------------------------------- 5. other stores

def count_result_lines( pattern ):
    """
    Count, in the files a pattern names, the lines that are themselves a result frame (a whole JSON object, not a quotation of one).

    Ensures:
        - returns ( files, files holding one, result frames, error results )
    """
    files = holding = results = errors = 0
    for path in glob.glob( pattern, recursive=True ):
        if not os.path.isfile( path ): continue
        files += 1
        found  = 0
        try:
            with open( path, errors="replace" ) as handle:
                for line in handle:
                    if not line.startswith( ( '{"event"', '{"type":"result"', '{"type": "result"' ) ): continue
                    try: result = get_result( json.loads( line ) )
                    except ValueError: continue
                    if result is None: continue
                    found += 1
                    if result[ 0 ] and classify_error_text( result[ 1 ] ) != "interrupted": errors += 1
        except OSError: continue
        results += found
        holding += 1 if found else 0
    return files, holding, results, errors

def report_other_stores():
    """
    Say what the other stores hold: whether any keeps stream frames, and how many error results.
    """
    print( "5. Other stores looked at" )
    stores = [ ( "the kernel's own log, ~/.lupin/kernel/log/*.jsonl",                  os.path.join( KERNEL_ROOT, "log", "*.jsonl" ) ),
               ( "lupin's session records, ~/.claude/lupin-sessions/*",                os.path.join( HOME, ".claude", "lupin-sessions", "*" ) ),
               ( "Claude Code's transcripts, ~/.claude/projects/**/*.jsonl",           os.path.join( HOME, ".claude", "projects", "**", "*.jsonl" ) ),
               ( "the engine's prompt history, ~/.gemini/antigravity-cli/history.jsonl", os.path.join( ENGINE_HOME, "history.jsonl" ) ),
               ( "lupin's logs, ~/.lupin/logs/*",                                      os.path.join( HOME, ".lupin", "logs", "*" ) ) ]
    for name, pattern in stores:
        files, holding, results, errors = count_result_lines( pattern )
        print( f"    {name}: files {files}; holding a stream result frame {holding}; result frames {results}; error results {errors}" )
    conversations = glob.glob( os.path.join( ENGINE_HOME, "conversations", "*.db" ) )
    print( f"    the engine's conversations, ~/.gemini/antigravity-cli/conversations/*.db: files {len( conversations )}; database files, not stream frames; not opened" )
    print( "    not read: ~/.claude/sessions (it holds key files); the unit tests' leftovers under /tmp (their engine is a stand-in, not the engine)" )
    print()

# ---------------------------------------------------------------------------------------------- main

def read_installed_version():
    """
    Ensures: returns what `agy --version` prints (zero tokens), or "not readable"
    """
    try: return subprocess.run( [ "agy", "--version" ], capture_output=True, text=True, timeout=20 ).stdout.strip().splitlines()[ 0 ]
    except ( OSError, IndexError, subprocess.SubprocessError ): return "not readable"

def main():
    now = datetime.datetime.now( EAST_COAST ).strftime( "%Y-%m-%d %H:%M" )
    print( f"# Error results and engine exits · row 166 · {socket.gethostname()} · {now} US East Coast" )
    print( f"# zero tokens: counts only, read from what the host holds; no engine is started. Installed engine: agy {read_installed_version()}" )
    print()
    report_capture_directories()
    report_capture_reports()
    report_kernel_logs()
    report_engine_logs()
    report_other_stores()

if __name__ == "__main__":
    main()
