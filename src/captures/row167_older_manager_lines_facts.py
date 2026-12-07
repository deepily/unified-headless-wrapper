#!/usr/bin/env python3
"""
The facts behind row 167 of "Outstanding actions": the crash-loop notice and the kernel's older lines to a manager.
Zero tokens; it reads this checkout's specs and build and lupin's settings file, starts no kernel and asks no server.

    python3 src/captures/row167_older_manager_lines_facts.py
"""
import glob, os, re, socket, subprocess, time

HERE     = os.path.dirname( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )
PACKAGE  = os.path.join( HERE, "src/uhw_kernel" )
RECORD   = os.path.join( HERE, "src/rnd/v0.0.1" )
LUPIN    = "/mnt/lupin-data/lupin"
LIFE     = "specs/2026.11.10-t08-kernel-lifecycle-spec.md"
CONTROL  = "specs/2026.11.11-t09-control-api-contract-spec.md"
lines    = []


def say( text="" ):
    """Ensures: the line is printed and kept for the output file."""
    print( text ); lines.append( text )


def read( path ):
    """Ensures: returns the file's text."""
    with open( path, encoding="utf-8" ) as handle: return handle.read()


def list_build_modules():
    """Ensures: returns the build's modules that are not tests, as ( name, text ) pairs."""
    paths = glob.glob( os.path.join( PACKAGE, "**", "*.py" ), recursive=True )
    return [ ( os.path.relpath( path, PACKAGE ), read( path ) ) for path in sorted( paths ) if "test" not in os.path.relpath( path, PACKAGE ) ]


def list_record_files():
    """Ensures: returns the framework and every spec, as ( name, text ) pairs."""
    paths = [ os.path.join( RECORD, "01-framework.md" ) ] + sorted( glob.glob( os.path.join( RECORD, "specs", "*.md" ) ) )
    return [ ( os.path.relpath( path, RECORD ), read( path ) ) for path in paths ]


def find_hits( files, pattern, limit=6 ):
    """Ensures: says up to `limit` matching lines with file and number; returns the count of all matches."""
    count = 0
    for name, text in files:
        for number, line in enumerate( text.splitlines(), 1 ):
            if re.search( pattern, line ):
                count += 1
                if count <= limit: say( f"     {name}:{number}: {line.strip()[ :150 ]}" )
    return count


def tell( label, files, pattern, limit=6 ):
    """Ensures: says the matching lines, then the label with their count."""
    count = find_hits( files, pattern, limit )
    say( f"   -> {label}: {count}" )


build, record = list_build_modules(), list_record_files()
head  = subprocess.run( [ "git", "-C", HERE, "log", "-1", "--format=%h", "--", "src/uhw_kernel" ], capture_output=True, text=True ).stdout.strip()
lupin = subprocess.run( [ "git", "-C", LUPIN, "log", "-1", "--format=%h" ], capture_output=True, text=True ).stdout.strip()
say( f"Row 167, the older lines to a manager · {socket.gethostname()} · the build as last changed at {head} · lupin at {lupin} · {len( build )} modules, {len( record )} files of record" )

say( "\n1. The four older lines of the control API spec's Section 11, in the spec and in the build" )
for phrase in ( r"is ready\.", r"failed to start", r"is retired\.", r"was not dismissed" ):
    in_spec  = len( re.findall( phrase, read( os.path.join( RECORD, CONTROL ) ) ) )
    in_build = sum( len( re.findall( phrase, text ) ) for name, text in build )
    say( f"   {phrase!r:22} control API spec: {in_spec}   build: {in_build}" )

say( "\n2. The crash-loop notice and the memento line of the second day, as the kernel lifecycle spec words them" )
find_hits( [ ( LIFE, read( os.path.join( RECORD, LIFE ) ) ) ], r"one notice to the manager|one `dm` block to its manager" )

say( "\n3. The crash guard in the build: who makes it, who calls it, who writes its record" )
tell( "lines that make or call the guard", build, r'build_crash_guard|CrashGuard\(|crash_guard\.record|guard\.record\(' )
tell( "lines that write `session.crash_looping`", build, r'record\( *.session\.crash_looping' )
tell( "lines that set `crash_looping` on a row", build, r'.crash_looping.\s*:\s*True' )

say( "\n4. What a crash in a turn sends today" )
tell( "the build", build, r'ended during a turn' )
tell( "the framework and the specs", record, r'ended during a turn' )
tell( "lines that call the alert's poster", build, r'post_alert\(' )
tell( "lines that start an engine for what is queued", build, r'await self\.start_for_queue\(' )

say( "\n5. The two settings of the guard in lupin's settings file" )
find_hits( [ ( "lupin-app.ini", read( os.path.join( LUPIN, "src/conf/lupin-app.ini" ) ) ) ], r"^kernel crash loop" )

say( "\n6. The reasons a start fails, and where the build sets each" )
find_hits( build, r"^SPAWN_REASONS" )
for reason in ( "voice_persona_unavailable", "worktree_refused", "engine_vetting_failed" ):
    say( f"   {reason}: set on {find_hits( build, 'fail_provision.*' + reason, limit=2 )} lines of the build" )

say( "\n7. The head of a manager's block and the words in use" )
find_hits( build, r'return f"\[kernel \{hhmmss\}' )
words = re.findall( r'^([A-Z]+)\s*= "([a-z]+)"', dict( build )[ "manager_advice.py" ], re.M )
say( f"   {len( words )} constants: " + ", ".join( f"{name}={word}" for name, word in words ) )

say( "\n8. Lines of the record that send the human's card only when there is no manager, or nothing for an operator's spawn" )
say( f"   {find_hits( record, r'card when there is no manager|produces the fleet record only' )} lines" )

say( "\n9. The dismissal and the memento job in the build" )
tell( "lines naming `withheld_no_memento`, `retired` as a status, or the memento-due block", build, r'withheld_no_memento|status.: .retired|memento due' )
tell( "lines that call `build_unmerged_advice`", build, r'= build_unmerged_advice\(|manager_advice\.build_unmerged_advice\(' )

out = os.path.join( HERE, "src/captures/out", f"row167-older-manager-lines-facts-{socket.gethostname()}-{time.strftime( '%Y%m%d' )}.txt" )
os.makedirs( os.path.dirname( out ), exist_ok=True )
with open( out, "w", encoding="utf-8" ) as handle: handle.write( "\n".join( lines ) + "\n" )
print( f"\nwritten: {os.path.relpath( out, HERE )}" )
