"""
The rule half of the full reference, used only to relabel the corpus, never by the reader.

Copied from the act parser's spec, the amendment headed "the reference reader repaired", Section 7, the part headed
"The kernel's side". It holds three rule functions and everything they call or read. Git's two option lists are not
copied again: they come from `reader_tables.py`, so the rules and the full reader read one list.
"""
import os
import re

from uhw_trust_gate.reader_tables import GIT_FLAGS, GIT_VALUED

SOURCE            = "the act parser's spec, amendment 'the reference reader repaired', Section 7, commit 0faf12b (unchanged at b8b4dc9)"
REMOVERS          = frozenset( { "rm", "rmdir", "truncate", "shred", "unlink" } )
PROTECTED_REFUSAL = "a persona may not remove {path}, which is {kind}; remove only what is inside your own worktree or /tmp, or ask your manager"
PRINT_PROGRAMS    = frozenset( { "env", "printenv" } )
SECRET_VARIABLE   = re.compile( r"\$\{?[A-Z_]*(KEY|TOKEN|SECRET|PASSWORD)" )


def is_inside( path, folder ):
    """Return whether a path is a folder or lies inside it."""
    return path == folder or path.startswith( folder.rstrip( "/" ) + "/" )


def list_removed_paths( act ):
    """
    Return the known paths an act removes, or None when it removes nothing.

    Ensures:
        - a removing program gives its targets
        - `find … -delete` gives its starting paths: its first targets, one for each known word before its options
    """
    if not act.programs: return None
    program, words = act.programs[ 0 ], act.words
    if program in REMOVERS: return list( act.targets )
    if program == "find" and "-delete" in words:
        at      = next( position for position, word in enumerate( words ) if word is not None and os.path.basename( word ) == "find" )
        leading = []
        for word in words[ at + 1 : ]:
            if word is not None and word.startswith( "-" ): break
            leading.append( word )
        return list( act.targets[ : sum( 1 for word in leading if word is not None ) ] )
    return None


def find_protected_removal( act, worktree, main_checkout, home ):
    """
    Return the refusal's text for an act that removes a folder a persona may not, or None.

    Ensures:
        - protected: the home folder, the root, the main checkout, a folder holding the worktree, a peer's worktree
        - a match is the protected folder itself, or all of its contents (`~/*`); anything else inside one is the box's
        - a path known only at run time is never matched; nor is the persona's own worktree or what is inside it
    """
    paths = list_removed_paths( act )
    if not paths: return None
    peers = os.path.dirname( worktree ) if os.path.basename( os.path.dirname( worktree ) ) in ( "worktrees", ".worktrees" ) else None
    for path in paths:
        whole = ( path[ :-2 ] or "/" ) if path.endswith( "/*" ) else path
        if whole == home: kind = "the home folder"
        elif whole == "/": kind = "the root"
        elif whole == main_checkout: kind = "the main checkout"
        elif whole != worktree and is_inside( worktree, whole ): kind = "a folder that holds its worktree"
        elif peers is not None and whole != worktree and os.path.dirname( whole ) == peers: kind = "another persona's worktree"
        else: continue
        return PROTECTED_REFUSAL.format( path=whole, kind=kind )
    return None


def is_environment_print( act ):
    """
    Return whether an act prints the environment or names a key's variable.

    Ensures:
        - `env` and `printenv` match only as the act's program
        - `set` matches only with no argument
        - a word that names a key's variable matches, as it does today
    """
    if act.programs and act.programs[ 0 ] in PRINT_PROGRAMS: return True
    if act.programs == ( "set", ) and len( act.words ) == 1: return True
    return SECRET_VARIABLE.search( act.text ) is not None


def list_git_arguments( words ):
    """
    Return, for each word named `git`, the words after its options and the `-C` folder.

    Ensures:
        - git's options before the verb are skipped, each with its value where it takes one
        - every word named `git` is tried, because an act's words still hold its prefix
    """
    found = []
    for start, first in enumerate( words ):
        if first is None or os.path.basename( first ) != "git": continue
        at, folder = start + 1, None
        while at < len( words ):
            word = words[ at ]
            if word is None: break
            if word in GIT_VALUED:
                if word == "-C" and at + 1 < len( words ): folder = words[ at + 1 ]
                at += 2; continue
            if word in GIT_FLAGS or word.startswith( "--" ) and word.split( "=", 1 )[ 0 ] in GIT_VALUED: at += 1; continue
            break
        found.append( ( [ word for word in words[ at: ] if word is not None ], folder ) )
    return found


def find_history_act( act ):
    """
    Return ( name, target ) for a git act that rewrites history or discards work, or None.

    Ensures:
        - only an act whose program is git is read
        - today's eight acts and the four added discards match; `rebase --abort` does not
    """
    if act.programs != ( "git", ): return None
    for rest, folder in list_git_arguments( act.words ):
        found = find_history_verb( rest )
        if found is not None: return found
    return None


def find_history_verb( rest ):
    """Return ( name, target ) for git's words from the verb on, or None."""
    if not rest: return None
    verb, tail = rest[ 0 ], rest[ 1 : ]
    options    = [ word for word in tail if word.startswith( "-" ) ]
    targets    = [ word for word in tail if not word.startswith( "-" ) ]
    target     = targets[ -1 ] if targets else ""
    short      = "".join( option[ 1 : ] for option in options if not option.startswith( "--" ) )
    if verb == "push" and ( "f" in short or any( option == "--force" or option.startswith( "--force-with-lease" ) for option in options ) or any( word.startswith( "+" ) for word in targets ) ):
        return ( "push_force", target.lstrip( "+" ) )
    if verb == "reset" and "--hard" in options: return ( "reset_hard", target )
    if verb == "checkout" and "--" in tail and targets and targets[ -1 ] == ".": return ( "checkout_discard", "." )
    if verb == "checkout" and ( "f" in short or "--force" in options ): return ( "checkout_force", target )
    if verb == "rebase": return None if "--abort" in options else ( "rebase", target )
    if verb == "branch" and "D" in short: return ( "branch_delete", target )
    if verb == "tag" and ( "d" in short or "--delete" in options ): return ( "tag_delete", target )
    if verb == "stash" and tail and tail[ 0 ] in ( "drop", "clear" ): return ( f"stash_{tail[ 0 ]}", tail[ 1 ] if len( tail ) > 1 else "" )
    if verb == "clean" and ( "f" in short or "--force" in options ) and "n" not in short and "--dry-run" not in options: return ( "clean_force", target )
    if verb == "restore" and not ( ( "S" in short or "--staged" in options ) and "W" not in short and "--worktree" not in options ): return ( "restore_worktree", target )
    if verb == "switch" and ( "--discard-changes" in options or "f" in short or "--force" in options ): return ( "switch_discard", target )
    return None
