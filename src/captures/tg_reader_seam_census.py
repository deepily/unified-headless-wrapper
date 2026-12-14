#!/usr/bin/env python3
"""
tg_reader_seam_census.py: count what the reader contract (TG-Item-1) has to meet, as the kernel stands.

Zero tokens, read only. Run from anywhere:

    python3 src/captures/tg_reader_seam_census.py

It prints, for the checkout this file is in:
  1. every place outside tests where the kernel's code calls a function of `command_parts.py`, by module and function
  2. the registry row's fields a persona's bounds could be drawn from
  3. what the launch wraps the engine's line in today
  4. the gate settings the kernel already describes
  5. the host's facts for the box: bubblewrap, and whether unprivileged user namespaces are allowed
"""
import ast
import os
import re
import shutil
import subprocess

ROOT    = os.path.dirname( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )
KERNEL  = os.path.join( ROOT, "src", "uhw_kernel" )
READERS = sorted( node.name for node in ast.parse( open( os.path.join( KERNEL, "command_parts.py" ) ).read() ).body if isinstance( node, ast.FunctionDef ) )


def list_kernel_modules():
    """Return the kernel's own modules, tests and the reader itself left out."""
    found = []
    for folder, folders, files in os.walk( KERNEL ):
        folders[ : ] = [ name for name in folders if name not in ( "tests", "__pycache__" ) ]
        found += [ os.path.join( folder, name ) for name in files if name.endswith( ".py" ) and name != "command_parts.py" ]
    return sorted( found )


def count_reader_calls():
    """Return { module: { function: calls } } for calls of the reader's functions imported from `command_parts`."""
    counts = {}
    for path in list_kernel_modules():
        tree     = ast.parse( open( path ).read() )
        imported = { alias.asname or alias.name for node in ast.walk( tree ) if isinstance( node, ast.ImportFrom ) and node.module and node.module.endswith( "command_parts" ) for alias in node.names }
        if not imported: continue
        calls = {}
        for node in ast.walk( tree ):
            if isinstance( node, ast.Call ) and isinstance( node.func, ast.Name ) and node.func.id in imported: calls[ node.func.id ] = calls.get( node.func.id, 0 ) + 1
        counts[ os.path.relpath( path, KERNEL ) ] = calls
    return counts


def run_quietly( *words ):
    """Return a command's first line of output, or the reason it gave none."""
    try: return ( subprocess.run( words, capture_output=True, text=True, timeout=10 ).stdout.strip().splitlines() or [ "(no output)" ] )[ 0 ]
    except ( OSError, subprocess.TimeoutExpired ) as error: return f"({type( error ).__name__})"


def main():
    head = run_quietly( "git", "-C", ROOT, "log", "--oneline", "-1", "--", "src/uhw_kernel" )
    print( f"kernel code last changed at: {head}" )
    print( f"\n1. command_parts.py defines {len( READERS )} functions: {', '.join( READERS )}" )
    counts, total = count_reader_calls(), 0
    for module, calls in counts.items():
        for name, count in sorted( calls.items() ):
            print( f"   {module:24} {name:22} {count}" ); total += count
    print( f"   total: {total} calls in {len( counts )} modules, of {len( { name for calls in counts.values() for name in calls } )} of its functions" )

    registry = open( os.path.join( KERNEL, "registry.py" ) ).read()
    print( "\n2. registry row fields:" )
    for name in ( "workspace", "process_id", "cgroup_path", "branch", "project", "role" ):
        held = re.search( r"^    " + name + r"\s+:", registry, re.M ) is not None
        print( f"   {name:14} {'present' if held else 'ABSENT'}" )
    worktree = open( os.path.join( KERNEL, "worktree.py" ) ).read()
    print( f"   a persona's worktree is made detached: {'yes' if '--detach' in worktree else 'no'}" )

    launch = open( os.path.join( KERNEL, "launch.py" ) ).read()
    print( "\n3. launch.py wraps the engine's line:" )
    for line in launch.splitlines():
        if re.match( r"\s+command\s+=", line ): print( f"   {line.strip()}" )

    settings = open( os.path.join( KERNEL, "config", "kernel_settings.py" ) ).read() + open( os.path.join( KERNEL, "caller_word.py" ) ).read()
    print( "\n4. gate settings the kernel names: " + ", ".join( sorted( set( re.findall( r'"(kernel gate [a-z ]+)"', settings ) ) ) ) )

    print( "\n5. host, for the box:" )
    print( f"   bwrap: {shutil.which( 'bwrap' ) or 'absent'}" )
    for key in ( "kernel.unprivileged_userns_clone", "kernel.apparmor_restrict_unprivileged_userns", "user.max_user_namespaces" ):
        print( f"   {run_quietly( 'sysctl', key )}" )


if __name__ == "__main__":
    main()
