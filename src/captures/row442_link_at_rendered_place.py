#!/usr/bin/env python3
"""
Row 442: what the kernel's render does when a persona has left a link where the kernel writes.

Zero tokens: no engine is run and nothing outside a temporary folder is touched. It calls the kernel's own
`launch.write_launch_files` on four made-up worktrees and prints, for each, whether the gate's hook file ended as a
link and where the kernel's text landed.

Run from the repository's root:

    python3 src/captures/row442_link_at_rendered_place.py
"""
import os
import sys
import tempfile

sys.path.insert( 0, os.path.join( os.path.dirname( os.path.abspath( __file__ ) ), ".." ) )
from uhw_kernel.launch import write_launch_files     # noqa: E402

KERNEL_TEXT = "KERNEL\n"


def make_link_at_file( worktree, own ):
    """Leave a link at `.agents/hooks.json` itself."""
    os.makedirs( os.path.join( worktree, ".agents" ) )
    os.symlink( os.path.join( own, "mine.json" ), os.path.join( worktree, ".agents", "hooks.json" ) )


def make_link_at_temporary_name( worktree, own ):
    """Leave a link at the render's temporary name, to a file that exists."""
    os.makedirs( os.path.join( worktree, ".agents" ) )
    os.symlink( os.path.join( own, "mine.json" ), os.path.join( worktree, ".agents", "hooks.json.tmp" ) )


def make_dangling_link_at_temporary_name( worktree, own ):
    """Leave a link at the render's temporary name, to a file that does not exist."""
    os.makedirs( os.path.join( worktree, ".agents" ) )
    os.symlink( os.path.join( own, "absent.json" ), os.path.join( worktree, ".agents", "hooks.json.tmp" ) )


def make_link_at_folder( worktree, own ):
    """Leave a link at `.agents`."""
    os.symlink( own, os.path.join( worktree, ".agents" ) )


CASES = ( ( "a link at the hook file", make_link_at_file ),
          ( "a link at the temporary name", make_link_at_temporary_name ),
          ( "a dangling link at the temporary name", make_dangling_link_at_temporary_name ),
          ( "a link at the folder", make_link_at_folder ) )


def run_case( base, number, name, prepare ):
    """Run one case and return its line."""
    worktree = os.path.join( base, f"worktree-{number}" )
    own      = os.path.join( worktree, "own" )
    os.makedirs( own )
    with open( os.path.join( own, "mine.json" ), "w", encoding="utf-8" ) as handle: handle.write( "{}" )
    prepare( worktree, own )
    hook = os.path.join( worktree, ".agents", "hooks.json" )
    try: write_launch_files( { hook: KERNEL_TEXT } )
    except Exception as problem: return f"{name}: the render raised {type( problem ).__name__}: {problem}"
    landed = [ entry for entry in sorted( os.listdir( own ) )
               if open( os.path.join( own, entry ), encoding="utf-8" ).read() == KERNEL_TEXT ]
    safe = not os.path.islink( hook ) and not os.path.islink( os.path.join( worktree, ".agents" ) ) and not landed
    return ( f"{name}: hook file is a link: {os.path.islink( hook )}; folder is a link: "
             f"{os.path.islink( os.path.join( worktree, '.agents' ) )}; the kernel's text landed in the persona's own folder as: "
             f"{landed or 'nothing'}; safe: {'yes' if safe else 'NO'}" )


def main():
    """Print one line for each case, and the count of unsafe ones."""
    with tempfile.TemporaryDirectory( prefix="row442-" ) as base:
        lines = [ run_case( base, number, name, prepare ) for number, ( name, prepare ) in enumerate( CASES, 1 ) ]
    for line in lines: print( line )
    print( f"{sum( line.endswith( 'NO' ) for line in lines )} of {len( lines )} cases are not safe" )


if __name__ == "__main__":
    main()
