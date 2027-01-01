"""
The trust gate's six rules, and `match_acts` and `match_file_call`, which run them.

Copied from planning's reference at commit `f5dea54`. It is in the seam's spec, the amendment headed "the file rule; the
contract at revision 5", Section 7.

Dropped from the copy, and imported under the same names, as the plan of the second stage allows (its row on the module):
- `Act`, `PersonaBounds` and `RuleMatch`, from `contract.py`;
- the nine reasons, `REWRITES` and `PLAIN_REFUSAL`, from `plain_reader_tables.py`.

Added for a path of two slashes, which Linux reads as one, and not in the reference:
- every path is normalised by the contract's `normalize_path`;
- `name_protected_folder` normalises the path and the three folders of the bounds before it compares them;
- `find_pattern_of_path` normalises a folder pattern after the home folder is put into it.

One departure from the reference's text (the plan's row on the refusal rule): `match_opaque` calls `build_plain_refusal`
for the nine reasons. It formats the same sentence itself only for a reason outside them. The package so keeps one
builder of the sentence.

The reference's own head follows.
The trust gate's five rules that read acts, and the one function the kernel reaches them by: planning's reference.

Standard library only; it reads acts and never a command line. The protected-folder, history and environment-print functions
are the rule half of the repaired full reference (the act parser's spec, its amendment "the reference reader repaired",
Section 7), changed in three places by the rulings of 2026-12-15 (night): the protected-folder rule also reads
`git worktree remove`; the history rule gives the folder its key names; the key-file rule and the refusal of an unreadable
line are new here. The nine reasons, their rewrites and the sentence are the plain reader's.

The file rule is the sixth. The persona does not change the places the kernel rendered into its worktree, which the
bounds name. `match_acts` reads the rule for a redirection that writes into one. `match_file_call`, the contract's
second matching function, reads it for a file tool's write or edit. What stops every other way of changing such a
place is the box, which holds it read-only. The rule gives the refusal its words.
"""
import fnmatch
import os
import re

from uhw_trust_gate.contract import Act, PersonaBounds, RuleMatch, normalize_path
from uhw_trust_gate.plain_reader_tables import (
    CD_UNFOLLOWED, FIND_RUNS, FUNCTION, PLAIN_REFUSAL, PREFIX_OPTION, PROGRAM_UNWRITTEN, REWRITES, SHELL_TEXT, SPLIT_WORD, UNREADABLE,
    build_plain_refusal,
)

ENFORCE, ASK, OBSERVE = "enforce", "ask", "observe"
OPAQUE, PROTECTED_FOLDER, CREDENTIAL_READ, HISTORY, CREDENTIAL_PRINT = "opaque", "protected_folder", "credential_read", "history", "credential_print"
KERNEL_OWNED_FILE    = "kernel_owned_file"
FILE_CALLS           = frozenset( { "write", "edit" } )            # the common shapes of a file tool's call that change a file
WRITING_REDIRECTS    = frozenset( { "write", "append" } )
KERNEL_OWNED_REFUSAL = "a persona may not change {path}, which the kernel writes before each launch; a convention changes in planning-is-prompting (PiP), never in a worktree; ask your manager"

REMOVERS          = frozenset( { "rm", "rmdir", "truncate", "shred", "unlink" } )
PROTECTED_REFUSAL = "a persona may not remove {path}, which is {kind}; remove only what is inside your own worktree or /tmp, or ask your manager"
KEY_FILE_PATTERNS = ( "src/conf/keys/", "~/.lupin/config", "~/.ssh/", "~/.claude/.credentials.json",
                      "~/.gemini/*/*oauth*", "~/.gemini/*/credentials*", "~/.config/gcloud/", "*.pem", "*.key" )
CREDENTIAL_READ_REASON  = "a persona may not read key files or credentials; use the tools on your list, or ask your manager"
CREDENTIAL_PRINT_REASON = "this command prints the environment or a variable that holds a key"
PRINT_PROGRAMS    = frozenset( { "env", "printenv" } )
SECRET_VARIABLE   = re.compile( r"\$\{?[A-Z_]*(KEY|TOKEN|SECRET|PASSWORD)" )
GIT_VALUED        = frozenset( "-C -c --git-dir --work-tree --namespace --super-prefix --config-env --exec-path".split() )
GIT_FLAGS         = frozenset( ( "--no-pager -p --paginate -P --bare --no-replace-objects --literal-pathspecs --glob-pathspecs --noglob-pathspecs "
                                 "--icase-pathspecs --no-optional-locks --no-lazy-fetch" ).split() )
UNKNOWN_FOLDER    = "an unknown folder"
FIND_FLAGS        = frozenset( { "-H", "-L", "-P", "--" } )         # find's own options before its starting points; `-D` takes the next word, `-O` a joined number
FIND_EXPRESSION   = frozenset( { "(", "!" } )                       # with a word that opens with `-`, where find's expression begins


# ---------------------------------------------------------------------------------------------------------------------
# The refusal of an unreadable line
# ---------------------------------------------------------------------------------------------------------------------
def match_opaque( act, bounds ):
    """
    Return ( text, key ) for an act the reader refused, or None.

    Ensures:
        - the text is the plain reader's sentence, with the act's reason and that reason's rewrite
        - a reason that is none of the nine (an act the contract built because the reader itself failed) is given as written,
          with the rewrite of text the parser cannot read; the rule never raises
    """
    if not act.opaque: return None
    if act.opaque in REWRITES: return ( build_plain_refusal( act ), None )
    return ( PLAIN_REFUSAL.format( what=act.opaque, rewrite=REWRITES[ UNREADABLE ] ), None )


# ---------------------------------------------------------------------------------------------------------------------
# The protected-folder rule
# ---------------------------------------------------------------------------------------------------------------------
def is_inside( path, folder ):
    """Return whether a path is a folder or lies inside it."""
    return path == folder or path.startswith( folder.rstrip( "/" ) + "/" )


def name_protected_folder( path, bounds ):
    """
    Return ( folder, kind ) when a removed path is a protected folder itself or all of its contents, or None.

    Ensures:
        - protected: the home folder, the root, the main checkout, a folder holding the worktree, a peer's worktree
        - anything else inside a protected folder is the box's; the persona's own worktree and what is inside it never match
    """
    path, home, main_checkout, worktree = ( normalize_path( word ) for word in ( path, bounds.home, bounds.main_checkout, bounds.worktree ) )
    peers    = os.path.dirname( worktree ) if os.path.basename( os.path.dirname( worktree ) ) in ( "worktrees", ".worktrees" ) else None
    whole    = ( path[ :-2 ] or "/" ) if path.endswith( "/*" ) else path
    if whole == home: return ( whole, "the home folder" )
    if whole == "/": return ( whole, "the root" )
    if whole == main_checkout: return ( whole, "the main checkout" )
    if whole != worktree and is_inside( worktree, whole ): return ( whole, "a folder that holds its worktree" )
    if peers is not None and whole != worktree and os.path.dirname( whole ) == peers: return ( whole, "another persona's worktree" )
    return None


def list_git_arguments( words ):
    """
    Return, for each word named `git`, the words after its options and the `-C` folder.

    Ensures:
        - git's options before the verb are skipped, each with its value where it takes one
        - several `-C` options are joined in order, as git joins them: an absolute one starts again, a relative one is joined to what stands
        - the folder is None with no `-C`, and False once a `-C` is not written out and no absolute one follows it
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
                if word == "-C" and at + 1 < len( words ):
                    value = words[ at + 1 ]
                    if value is None: folder = False
                    elif folder is None or os.path.isabs( value ): folder = value
                    elif folder is not False: folder = os.path.join( folder, value )
                at += 2; continue
            if word in GIT_FLAGS or word.startswith( "--" ) and word.split( "=", 1 )[ 0 ] in GIT_VALUED: at += 1; continue
            break
        found.append( ( [ word for word in words[ at: ] if word is not None ], folder ) )
    return found


def find_git_folder( act, git_folder ):
    """Return the folder a git act is judged in: `-C` made absolute against the act's folder, else the act's folder; None when not known."""
    if git_folder is None: return act.folder
    if git_folder is False: return None
    if os.path.isabs( git_folder ): return normalize_path( git_folder )
    return None if act.folder is None else normalize_path( os.path.join( act.folder, git_folder ) )


def list_removed_paths( act, bounds ):
    """
    Return the known paths an act removes; empty when it removes nothing.

    Ensures:
        - a removing program gives its targets
        - `find … -delete` gives its starting paths: the known words between find's own options (`-H`, `-L`, `-P`, `-O<n>`, `-D <word>`, `--`)
          and its expression, made absolute as the reader makes a target; with no starting point, the folder find runs in, when known
        - `git worktree remove` gives the worktrees it names, made absolute against the folder git is judged in (ruled 2026-12-15);
          a worktree named relatively where that folder is not known is left out, as every path known only at run time is
    """
    if not act.programs: return []
    program, words = act.programs[ 0 ], act.words
    if program in REMOVERS: return list( act.targets )
    if program == "find" and "-delete" in words:
        rest, at, paths, given = words[ 1 + next( position for position, word in enumerate( words ) if word is not None and os.path.basename( word ) == "find" ) : ], 0, [], False
        while at < len( rest ) and rest[ at ] is not None and ( rest[ at ] in FIND_FLAGS or rest[ at ] == "-D" or re.match( r"^-O\d*$", rest[ at ] ) ): at += 2 if rest[ at ] == "-D" else 1
        for word in rest[ at : ]:
            if word is not None and ( word.startswith( "-" ) or word in FIND_EXPRESSION ): break
            given = True
            if word is None or word == "": continue
            if word == "~" or word.startswith( "~/" ): word = bounds.home + word[ 1 : ]
            if os.path.isabs( word ): paths.append( normalize_path( word ) )
            elif act.folder is not None: paths.append( normalize_path( os.path.join( act.folder, word ) ) )
        if not given and act.folder is not None: paths.append( act.folder )
        return paths
    if program == "git":
        paths = []
        for rest, git_folder in list_git_arguments( words ):
            if rest[ : 2 ] != [ "worktree", "remove" ]: continue
            folder = find_git_folder( act, git_folder )
            for word in rest[ 2 : ]:
                if word.startswith( "-" ): continue
                if word == "~" or word.startswith( "~/" ): word = bounds.home + word[ 1 : ]
                if os.path.isabs( word ): paths.append( normalize_path( word ) )
                elif folder is not None: paths.append( normalize_path( os.path.join( folder, word ) ) )
        return paths
    return []


def match_protected_folder( act, bounds ):
    """Return ( text, key ) for an act that removes a folder a persona may not, or None."""
    for path in list_removed_paths( act, bounds ):
        found = name_protected_folder( path, bounds )
        if found is not None: return ( PROTECTED_REFUSAL.format( path=found[ 0 ], kind=found[ 1 ] ), None )
    return None


# ---------------------------------------------------------------------------------------------------------------------
# The key-file rule
# ---------------------------------------------------------------------------------------------------------------------
def find_pattern_of_path( path, patterns, home ):
    """
    Return the first pattern an absolute path matches, or None: the kernel's own test, on a path the reader made absolute.

    Ensures:
        - a pattern ending in `/` matches every path inside that folder: from the home folder when it opens with `~`, from the
          root when it opens with `/`, and wherever those folders appear in the path otherwise
        - a pattern opening with `*.` matches on the file's name alone
        - any other pattern matches the whole path, `*` never crossing a `/`; when it opens with neither `~` nor `/` it matches
          the path's last parts
    """
    full = normalize_path( path )
    for pattern in patterns:
        expanded = home + pattern[ 1 : ] if pattern == "~" or pattern.startswith( "~/" ) else pattern
        if pattern.startswith( "*." ):
            if fnmatch.fnmatchcase( os.path.basename( full ), pattern ): return pattern
        elif pattern.endswith( "/" ):
            folder = normalize_path( expanded ).rstrip( "/" )
            if pattern.startswith( "~" ) or pattern.startswith( "/" ):
                if full == folder or full.startswith( folder + "/" ): return pattern
            elif ( "/" + full + "/" ).find( "/" + folder + "/" ) != -1: return pattern
        else:
            want, have = normalize_path( expanded ).split( "/" ), full.split( "/" )
            if not os.path.isabs( expanded ): have = have[ -len( want ) : ]
            if len( want ) == len( have ) and all( fnmatch.fnmatchcase( h, w ) for h, w in zip( have, want ) ): return pattern
    return None


def match_credential_read( act, bounds ):
    """
    Return ( text, key ) for an act that names a key file, or None.

    Ensures:
        - the paths tried are the act's targets and the paths of its redirects, and nothing else
        - the patterns are the kernel's nine, then the file the bounds name (revision 3), so ten as today
        - the text is today's, with the pattern matched
    """
    patterns = KEY_FILE_PATTERNS + ( ( bounds.key_file, ) if bounds.key_file else () )
    for path in list( act.targets ) + [ redirect[ 1 ] for redirect in act.redirects ]:
        if path is None: continue
        pattern = find_pattern_of_path( path, patterns, bounds.home )
        if pattern is not None: return ( f"{CREDENTIAL_READ_REASON} ({pattern})", None )
    return None


# ---------------------------------------------------------------------------------------------------------------------
# The file rule
# ---------------------------------------------------------------------------------------------------------------------
def find_rendered_place( path, bounds ):
    """
    Return the place the kernel rendered that a path is or lies inside, or None.

    Ensures:
        - a path that is not absolute is read against the persona's worktree; `.` and `..` are resolved as text
        - nothing is opened: a link that leads into a place is not followed, and is the box's to stop
    """
    if not isinstance( path, str ) or not path: return None
    path = normalize_path( path if os.path.isabs( path ) else os.path.join( bounds.worktree, path ) )
    for place in bounds.rendered_places:
        if is_inside( path, normalize_path( place ) ): return normalize_path( place )
    return None


def match_kernel_owned_file( act, bounds ):
    """
    Return ( text, key ) for an act that redirects into a rendered place, or None.

    Ensures:
        - only a redirection that writes or appends is tried; a redirection that reads, and every target, is left: nearly
          every act that names such a place reads it
        - the text names the path as the reader gave it
    """
    for redirect in act.redirects:
        if redirect[ 0 ] in WRITING_REDIRECTS and find_rendered_place( redirect[ 1 ], bounds ) is not None:
            return ( KERNEL_OWNED_REFUSAL.format( path=redirect[ 1 ] ), None )
    return None


def match_file_call( name, path, bounds ):
    """
    Return every rule that matched a file tool's call (the contract, revision 5).

    Requires:
        - name is the common shape's name of the call as the kernel builds it; path is its `path`; bounds is the persona's

    Ensures:
        - one `RuleMatch` of the file rule, mode `enforce`, for a `write` or an `edit` whose path is a place the kernel
          rendered or lies inside one; an empty list for every other call, a `read` among them
        - the text names the path as the call gave it
        - nothing is decided, opened or logged here
    """
    if name not in FILE_CALLS or find_rendered_place( path, bounds ) is None: return []
    return [ RuleMatch( KERNEL_OWNED_FILE, ENFORCE, KERNEL_OWNED_REFUSAL.format( path=path ), None ) ]


# ---------------------------------------------------------------------------------------------------------------------
# The history rule
# ---------------------------------------------------------------------------------------------------------------------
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


def match_history( act, bounds ):
    """
    Return ( text, key ) for a git act that rewrites history or discards work, or None.

    Ensures:
        - only an act whose program is git is read
        - the text is today's: `history rewrite: <act> <target>`
        - the key is ( "history", folder, act, target ); the folder is git's `-C` made absolute against the act's folder, else
          the act's folder, else the words `an unknown folder`
    """
    if act.programs != ( "git", ): return None
    for rest, git_folder in list_git_arguments( act.words ):
        found = find_history_verb( rest )
        if found is None: continue
        folder = find_git_folder( act, git_folder ) or UNKNOWN_FOLDER
        return ( f"history rewrite: {found[ 0 ]} {found[ 1 ]}".rstrip(), ( HISTORY, folder, found[ 0 ], found[ 1 ] ) )
    return None


# ---------------------------------------------------------------------------------------------------------------------
# The environment-print rule
# ---------------------------------------------------------------------------------------------------------------------
def match_credential_print( act, bounds ):
    """
    Return ( text, key ) for an act that prints the environment or names a key's variable, or None.

    Ensures:
        - `env` and `printenv` match only as the act's program; `set` only with no word after it
        - an act whose text names a key's variable matches, as today, quoted or not (ruled 2026-12-15)
    """
    if act.programs and act.programs[ 0 ] in PRINT_PROGRAMS: return ( CREDENTIAL_PRINT_REASON, None )
    if act.programs == ( "set", ) and len( act.words ) == 1: return ( CREDENTIAL_PRINT_REASON, None )
    return ( CREDENTIAL_PRINT_REASON, None ) if SECRET_VARIABLE.search( act.text ) else None


# ---------------------------------------------------------------------------------------------------------------------
# The one function
# ---------------------------------------------------------------------------------------------------------------------
RULES = ( ( OPAQUE, ENFORCE, match_opaque ), ( PROTECTED_FOLDER, ENFORCE, match_protected_folder ), ( CREDENTIAL_READ, ENFORCE, match_credential_read ),
          ( KERNEL_OWNED_FILE, ENFORCE, match_kernel_owned_file ), ( HISTORY, ASK, match_history ), ( CREDENTIAL_PRINT, OBSERVE, match_credential_print ) )


def match_acts( acts, bounds ):
    """
    Return every rule that matched the acts of one command line.

    Requires:
        - acts is the list `read_acts` returned for one line; bounds is the persona's bounds

    Ensures:
        - one `RuleMatch` for each rule that matched, on its first matching act, in the written order; an empty list for none
        - an act the reader refused is read by the refusal rule and by no other
        - only the history rule's match carries a key
        - nothing is decided, opened or logged here
    """
    matches = []
    for name, mode, find in RULES:
        for act in acts:
            if act.opaque and name != OPAQUE: continue
            found = find( act, bounds )
            if found is not None:
                matches.append( RuleMatch( name, mode, found[ 0 ], found[ 1 ] if mode == ASK else None ) )
                break
    return matches
