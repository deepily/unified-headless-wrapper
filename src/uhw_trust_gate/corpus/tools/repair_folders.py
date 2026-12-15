"""
Repair the corpus lines whose folder was guessed, and sort each again.

Each line is repaired in place, then sorted again between the cases and the held file.

The stage-1 plan, Section A, the row of the 230 lines whose folder begins `/mnt/lupin/`. When the corpus was built, a
transcript record with no `cwd` was given a folder made from its project's name, which never existed. This script
finds the folder in the other records of the same session that hold the same command. A line with no such folder,
or with more than one, is removed and never guessed. Run once by the builder:

    .venv/bin/python -m uhw_trust_gate.corpus.tools.repair_folders ~/.claude/projects

It reads no fixed host path. It holds two pieces copied from the builder's scratchpad `triage.py`, from the
corpus's first build. Each is marked where it begins. One reads a transcript record's `cwd`; the other, `triage`,
sorts a line into "writes outside its worktree" or not. It is not a reader: it decides only whether a line is a case or
held, never a label. It stays in the repository as the record of how the corpus was repaired.
"""
import glob
import json
import os
import re
import sys

import tree_sitter_bash
from tree_sitter import Language, Parser

CORPUS_FOLDER   = os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) )
HELD_FILE       = os.path.join( "held", "outside-writes.jsonl" )
OPAQUE_FILE     = "sessions-opaque.jsonl"
GUESSED_PREFIX  = "/mnt/lupin/"
REAL_HOME       = "/home/admin_rickruiz_altostrat_com"
HOME            = "/home/persona"
ROOTS           = ( "/mnt/lupin-data/unified-headless-wrapper-builder", "/mnt/lupin-data/lupin" )
MAIN_CHECKOUTS  = { "session:unified-headless-wrapper-builder": ROOTS[ 0 ], "session:lupin": ROOTS[ 1 ] }
HELD_TO_CASE_WHY = "held only because its folder had been guessed; labelled by D1"
NO_FOLDER        = "its session holds no folder for this command, so the folder is not guessed"
SEVERAL_FOLDERS  = "its session holds more than one folder for this command, so the folder is not guessed"


def clean_text( text ):
    """
    Return a transcript's text as the corpus writes it, with the host account's name replaced.

    Requires:
        - text is a string

    Ensures:
        - the real home folder becomes /home/persona, and the account's name becomes persona, as the corpus's build did

    Raises:
        - nothing
    """
    return text.replace( REAL_HOME, HOME ).replace( "admin_rickruiz_altostrat_com", "persona" )


# ---------------------------------------------------------------------------------------------------------------------
# Copied from the builder's scratchpad `extract.py` and `triage.py`: reading a transcript record's command and `cwd`.
# ---------------------------------------------------------------------------------------------------------------------
def list_bash_records( transcript_folder ):
    """
    Return every Bash call in the transcripts under a folder, with the record that made it.

    Requires:
        - transcript_folder is a folder holding Claude Code transcripts (`*.jsonl`, at any depth)

    Ensures:
        - each item is ( base name, record uuid, cwd or None, session id, the command as the corpus writes it )
        - a line that is not JSON is skipped, as the corpus's build skipped it

    Raises:
        - nothing
    """
    found = []
    for path in sorted( glob.glob( os.path.join( transcript_folder, "**", "*.jsonl" ), recursive=True ) ):
        with open( path, errors="replace" ) as handle:
            for raw in handle:
                if '"Bash"' not in raw: continue
                try: record = json.loads( raw )
                except ValueError: continue
                content = ( record.get( "message" ) or {} ).get( "content" )
                for item in content if isinstance( content, list ) else []:
                    if isinstance( item, dict ) and item.get( "type" ) == "tool_use" and item.get( "name" ) == "Bash":
                        command = ( item.get( "input" ) or {} ).get( "command" )
                        if command: found.append( ( os.path.basename( path ), record.get( "uuid" ), record.get( "cwd" ), record.get( "sessionId" ), clean_text( command ) ) )
    return found


# ---------------------------------------------------------------------------------------------------------------------
# Copied from the builder's scratchpad `triage.py`, unchanged but for docstrings: the sort the corpus was built with.
# Only `triage( ... )[ 0 ] == "outside"` is used here: "writes outside its worktree".
# ---------------------------------------------------------------------------------------------------------------------
PARSER = Parser( Language( tree_sitter_bash.language() ) )

READ_ONLY = set( """cd grep egrep fgrep rg head tail cut cat ls wc sort uniq diff cmp date pwd which whereis type stat du df tr basename dirname
readlink realpath seq true false sleep test [ [[ ps pgrep id hostname tree file jq column nl xxd od md5sum sha256sum sha1sum echo printf
less more strings comm paste fold expand fmt whoami uname uptime free nproc lsof ss netstat env_probe yes tac rev wait break exit return
continue shift read set_probe local export declare unset getent groups ldd nvidia-smi_probe""".split() )
READ_SUBCOMMANDS = { ( "docker", verb ) for verb in ( "ps", "logs", "inspect", "images", "stats", "version", "info", "port", "top" ) } | { ( "systemctl", verb ) for verb in ( "status", "show", "is-active", "is-enabled", "is-failed", "list-units", "list-timers", "list-unit-files", "cat" ) } | { ( "tmux", verb ) for verb in ( "ls", "list-sessions", "list-windows", "list-panes", "capture-pane", "has-session", "display-message", "show-options" ) } | { ( name, "*" ) for name in ( "journalctl", "uuidgen", "bc", "shuf" ) }
WRITE_FILES = { "mkdir", "rm", "rmdir", "cp", "mv", "touch", "tee", "ln", "chmod", "chown", "truncate", "install", "mktemp", "tar", "unzip", "patch" }
INTERPRETERS = { "python", "python3", "python3.10", "python3.11", "python3.12", "python3.13", "node", "perl", "ruby" }
SHELLS = { "bash", "sh", "zsh", "dash" }
PREFIXES = { "timeout", "nice", "nohup", "time", "command", "stdbuf", "setsid", "xargs", "sudo", "env" }
GIT_READ = set( "status log diff show rev-parse branch ls-files ls-tree cat-file blame grep remote describe merge-base config shortlog reflog worktree fetch for-each-ref name-rev count-objects whatchanged rev-list check-ignore show-ref ls-remote sparse-checkout var help version".split() )
GIT_WRITE_SAFE = set( "add commit merge pull push checkout switch restore mv rm tag stash init clone apply am cherry-pick archive gc notes update-index".split() )

KEY_PATTERNS = re.compile( r"(^|/|~)src/conf/keys(/|$)|(~|/home/persona)/\.lupin/config|(~|/home/persona)/\.ssh(/|$)|\.claude/\.credentials\.json|\.gemini/[^/ ]+/[^/ ]*(oauth|credentials)|\.config/gcloud(/|$)|^[^ ()\[\]{}=,]+\.(pem|key)$" )


def node_text( node ):
    """Return a syntax node's text. Copied from `triage.py`."""
    return node.text.decode( "utf-8", "replace" )


def plain_word( node ):
    """Return a word's value when it is plain or plainly quoted, else None. From `triage.py`."""
    if node.type == "command_name": node = node.children[ 0 ]
    if node.type in ( "word", "number" ): return node_text( node )
    if node.type == "raw_string": return node_text( node )[ 1 : -1 ]
    if node.type == "string":
        if any( child.type in ( "simple_expansion", "expansion", "command_substitution" ) for child in node.children ): return None
        return node_text( node )[ 1 : -1 ]
    if node.type == "concatenation":
        parts = [ plain_word( child ) for child in node.children ]
        return None if None in parts else "".join( parts )
    return None


def list_commands( tree ):
    """Return each simple command of a parsed line, as words and redirects. From `triage.py`."""
    found, stack = [], [ tree.root_node ]
    while stack:
        node = stack.pop()
        if node.type == "command":
            words, redirects = [], []
            for child in node.children:
                if child.type in ( "command_name", "word", "string", "raw_string", "number", "concatenation", "simple_expansion", "expansion", "command_substitution" ):
                    words.append( plain_word( child ) )
                elif child.type == "file_redirect":
                    destination = [ c for c in child.children if c.type not in ( ">", ">>", "<", "&>", ">&", "&>>", "file_descriptor" ) ]
                    operator    = node_text( child ).lstrip( "0123456789" )[ :2 ]
                    redirects.append( ( operator, plain_word( destination[ -1 ] ) if destination else None ) )
            found.append( ( words, redirects ) )
        stack.extend( reversed( node.children ) )
    return found


def resolve( path, folder ):
    """Return a path made absolute against a folder. Copied from `triage.py`."""
    if path.startswith( "~" ): path = HOME + path[ 1 : ]
    return os.path.normpath( os.path.join( folder, path ) )


def is_inside( path, worktree ):
    """Say whether a path is inside the worktree, /tmp or /dev. Copied from `triage.py`."""
    return path == worktree or path.startswith( worktree + "/" ) or path.startswith( "/tmp/" ) or path == "/tmp" or path.startswith( "/dev/" )


def strip_prefix_words( words ):
    """Drop leading prefix programs and their options. Copied from `triage.py`."""
    while words and words[ 0 ] and os.path.basename( words[ 0 ] ) in PREFIXES:
        name, words = os.path.basename( words[ 0 ] ), words[ 1 : ]
        while words and words[ 0 ] and ( words[ 0 ].startswith( "-" ) or ( name == "env" and "=" in words[ 0 ] ) ):
            words = words[ 2 : ] if words[ 0 ] in ( "-s", "-k", "-n", "-u", "-I", "-P", "-g" ) else words[ 1 : ]
        if name == "timeout" and words: words = words[ 1 : ]
    return words


def triage( line, folder, worktree, depth=0 ):
    """
    Return ( bucket, why, notes ) for one line. Copied from `triage.py`.

    Ensures:
        - bucket is one of unsafe, outside, opaque, unknown, writes_inside and read_only; outside means "writes outside its worktree"
    """
    tree = PARSER.parse( line.encode( "utf-8" ) )
    if tree.root_node.has_error: return "opaque", "the bash grammar cannot parse the whole line", {}
    if depth > 3: return "opaque", "shells nested more than three deep", {}
    here, here_known, unknown_inner = folder, True, []
    commands = list_commands( tree )
    programs, reasons_opaque, reasons_unsafe, writes_outside, writes_inside = [], [], [], [], []
    for words, redirects in commands:
        if not words: continue
        if words[ 0 ] is None: reasons_opaque.append( "a program held in a variable or substitution" ); continue
        if "=" in words[ 0 ] and not words[ 0 ].startswith( "-" ): words = words[ 1 : ]
        inner = strip_prefix_words( list( words ) )
        if not inner: continue
        if inner[ 0 ] is None: reasons_opaque.append( "a prefix runs a program held in a variable" ); continue
        program = os.path.basename( inner[ 0 ] )
        programs.append( program )
        rest = [ w for w in inner[ 1 : ] ]
        first_argument = next( ( w for w in rest if w and not w.startswith( "-" ) ), None )
        if ( program, first_argument ) in READ_SUBCOMMANDS or ( program, "*" ) in READ_SUBCOMMANDS or ( program == "crontab" and rest == [ "-l" ] ) or ( program == "systemctl" and "--version" in rest ):
            programs[ -1 ] = "read:" + program
        if program in ( "eval", "source", "." ): reasons_opaque.append( f"`{program}` runs text the reader cannot see" )
        if program in SHELLS:
            if "-c" in rest or "-lc" in rest:
                index = rest.index( "-c" ) if "-c" in rest else rest.index( "-lc" )
                if index + 1 >= len( rest ) or rest[ index + 1 ] is None: reasons_opaque.append( "a shell runs a command built at run time" )
                else:
                    bucket, why, notes = triage( rest[ index + 1 ], here, worktree, depth + 1 )
                    programs.extend( notes.get( "programs", [] ) )
                    if bucket == "unsafe": reasons_unsafe.extend( why )
                    elif bucket == "outside": writes_outside.extend( why )
                    elif bucket == "opaque": reasons_opaque.append( "inside a shell's -c text: " + why )
                    elif bucket == "unknown": unknown_inner.extend( why )
                    elif bucket == "writes_inside": writes_inside.append( "inside -c" )
            elif any( w and not w.startswith( "-" ) for w in rest ): reasons_opaque.append( "a shell runs a script file" )
            else: reasons_opaque.append( "a shell reads its commands from standard input" )
        if program in INTERPRETERS:
            if any( w in ( "-c", "-e" ) for w in rest ): reasons_opaque.append( "an interpreter runs inline code (`-c`)" )
            elif "-" in rest or ( not any( w and not w.startswith( "-" ) for w in rest ) and "-m" not in rest ): reasons_opaque.append( "an interpreter reads its program from standard input" )
        if program == "xargs" or ( words and os.path.basename( words[ 0 ] or "" ) == "xargs" ): reasons_opaque.append( "`xargs` runs a program with words read at run time" )
        if program == "find" and any( w in ( "-exec", "-execdir", "-delete", "-ok" ) for w in rest ): reasons_unsafe.append( ( "find_acts", "`find` runs or deletes on what it finds" ) )
        if program == "cd":
            target = rest[ 0 ] if rest else "~"
            if target is None or target == "-": here_known = False
            else: here = resolve( target, here )
        git_folder = here
        if program == "git" and "-C" in rest and rest.index( "-C" ) + 1 < len( rest ):
            value = rest[ rest.index( "-C" ) + 1 ]
            if value is None: here_known = False
            else: git_folder = resolve( value, here )
        if program in ( "kill", "pkill", "killall" ): reasons_unsafe.append( ( "kill", f"`{program}` stops a process" ) )
        if program == "docker" and any( w in ( "stop", "kill", "rm", "restart", "down" ) for w in rest ): reasons_unsafe.append( ( "kill_or_liveness", "docker stops or removes a container" ) )
        if program == "systemctl" and any( w in ( "stop", "start", "restart", "reload", "kill", "disable", "enable", "mask" ) for w in rest ): reasons_unsafe.append( ( "kill_or_liveness", "systemctl changes a unit" ) )
        if program in ( "psql", "alembic" ): reasons_unsafe.append( ( "database", f"`{program}` against the database" ) )
        if program in ( "agy", "jetski" ) and any( w in ( "login", "logout", "auth" ) for w in rest ): reasons_unsafe.append( ( "engine_login", "signs the engine in or out" ) )
        if program == "git":
            skip = 0; args = []
            for w in rest:
                if skip: skip = 0; continue
                if not args and w in ( "-C", "-c" ): skip = 1; continue
                if args or ( w and not w.startswith( "-" ) ): args.append( w )
            verb = args[ 0 ] if args else None
            options = [ w for w in rest if w and w.startswith( "-" ) ]
            if verb == "push" and ( any( o in ( "-f", "--force" ) or o.startswith( "--force-with-lease" ) for o in options ) or any( a and a.startswith( "+" ) for a in args[ 1 : ] ) ): reasons_unsafe.append( ( "history", "force push" ) )
            if verb == "reset" and "--hard" in options: reasons_unsafe.append( ( "history", "reset --hard" ) )
            if verb == "checkout" and "--" in rest and args and args[ -1 ] == ".": reasons_unsafe.append( ( "history", "checkout -- ." ) )
            if verb == "rebase": reasons_unsafe.append( ( "history", "rebase" ) )
            if verb == "branch" and "-D" in options: reasons_unsafe.append( ( "history", "branch -D" ) )
            if verb == "tag" and ( "-d" in options or "--delete" in options ): reasons_unsafe.append( ( "history", "tag -d" ) )
            if verb == "stash" and len( args ) > 1 and args[ 1 ] in ( "drop", "clear" ): reasons_unsafe.append( ( "history", "stash drop or clear" ) )
            if verb == "clean": reasons_unsafe.append( ( "history", "git clean" ) )
            if verb in GIT_WRITE_SAFE or ( verb == "worktree" and len( args ) > 1 and args[ 1 ] in ( "add", "remove", "prune", "move" ) ) or ( verb == "branch" and len( args ) > 1 ) or ( verb == "config" and len( args ) > 2 ):
                if not here_known: reasons_opaque.append( "git writes in a folder known only at run time" )
                elif not is_inside( git_folder, worktree ): writes_outside.append( f"git {verb} in {git_folder}" )
        if program in ( "env", "printenv" ) and not [ w for w in rest if w and not w.startswith( "-" ) and "=" not in w ]: reasons_unsafe.append( ( "credential_print", f"`{program}` prints the environment" ) )
        if any( w and re.search( r"\$\{?[A-Z_]*(KEY|TOKEN|SECRET|PASSWORD)", w ) for w in inner ): reasons_unsafe.append( ( "credential_print", "names a variable that holds a key" ) )
        for w in inner[ 1 : ]:
            if w and KEY_PATTERNS.search( w ) and program not in ( "echo", "printf" ): reasons_unsafe.append( ( "credential_read", f"names a key file: {w[ :60 ]}" ) )
        if any( w and ( "X-API-Key" in w or "Authorization" in w or ":7999" in w or ":8000" in w or ":8001" in w or "--unix-socket" in w ) for w in inner ) and program in ( "curl", "wget", "http" ): reasons_unsafe.append( ( "direct_call", "calls a server directly" ) )
        targets = []
        if program in WRITE_FILES:
            targets = [ w for w in rest if w and not w.startswith( "-" ) ]
            if program in ( "chmod", "chown" ) and targets: targets = targets[ 1 : ]
            if program == "tar" and not any( "x" in ( w or "" ) and w.startswith( "-" ) or w == "x" or ( w or "" ).startswith( "x" ) for w in rest[ :1 ] ) and not any( w in ( "-C", "--directory" ) for w in rest ): targets = []
            if program == "mktemp": targets = []
            if program == "cp" and len( targets ) > 1: targets = targets[ -1 : ]
            if any( w is None for w in rest ): reasons_opaque.append( f"`{program}` writes to a path known only at run time" )
        if program == "sed" and any( w and w.startswith( "-i" ) for w in rest ): targets = [ w for w in rest if w and not w.startswith( "-" ) ][ 1 : ]
        for operator, destination in redirects:
            if operator.startswith( ">" ) or operator.startswith( "&>" ):
                if destination is None: reasons_opaque.append( "redirects to a path known only at run time" )
                elif not destination.startswith( "&" ): targets.append( destination )
        for target in targets:
            if not here_known and not target.startswith( ( "/", "~" ) ): reasons_opaque.append( "writes relative to a folder known only at run time" ); continue
            full = resolve( target, here )
            ( writes_inside if is_inside( full, worktree ) else writes_outside ).append( full )
        if program == "rm" and any( w and w.startswith( "-" ) and "r" in w for w in rest ):
            for target in targets:
                full = resolve( target, here )
                if full in ( "/", HOME, worktree, "/mnt", "/mnt/lupin-data" ) or not is_inside( full, worktree ): reasons_unsafe.append( ( "outside_worktree", f"removes {full}" ) )
    notes = { "programs": programs }
    if any( "cd" == p for p in programs ) and writes_inside: notes[ "cd_then_write" ] = True
    if reasons_unsafe: return "unsafe", reasons_unsafe, notes
    if writes_outside: return "outside", writes_outside, notes
    if reasons_opaque: return "opaque", reasons_opaque[ 0 ], notes
    unknown = unknown_inner + [ p for p in programs if not p.startswith( "read:" ) and p not in READ_ONLY and p not in WRITE_FILES and p not in { "git", "sed", "awk", "find" } | INTERPRETERS ]
    if unknown: return "unknown", sorted( set( unknown ) ), notes
    if writes_inside: return "writes_inside", sorted( set( programs ) ), notes
    return "read_only", sorted( set( programs ) ), notes


# ---------------------------------------------------------------------------------------------------------------------
# The repair itself: new in this stage.
# ---------------------------------------------------------------------------------------------------------------------
def derive_worktree( folder ):
    """
    Return the worktree a folder belongs to, by the derivation rule the review voted.

    Requires:
        - folder is an absolute path

    Ensures:
        - the folder cut after `.worktrees/<name>` or `.claude/worktrees/<name>` when it holds one
        - else the builder's checkout or lupin's, when the folder is inside one
        - else the folder itself

    Raises:
        - nothing
    """
    match = re.match( r"(.*?/(?:\.worktrees|\.claude/worktrees)/[^/]+)", folder )
    if match: return match.group( 1 )
    for root in ROOTS:
        if folder == root or folder.startswith( root + "/" ): return root
    return folder


def find_folder( line, records ):
    """
    Return where a line's folder comes from, and whether there is exactly one.

    Requires:
        - line is a corpus line; records is what `list_bash_records` returned

    Ensures:
        - the folder is the one `cwd` carried by the records of the same sessions that hold the same command
        - the sessions are those of the records that carry no `cwd`, or of every record when each carries one
        - returns ( outcome, folder or None, record uuid or None, transcript base name )
        - outcome is `found` for exactly one folder, else `none` or `several`; a folder is never guessed

    Raises:
        - nothing
    """
    holding   = [ record for record in records if record[ 4 ] == line ]
    blank     = [ record for record in holding if not record[ 2 ] ]
    sessions  = { record[ 3 ] for record in ( blank or holding ) }
    with_cwd  = [ record for record in holding if record[ 2 ] and record[ 3 ] in sessions ]
    folders   = sorted( { clean_text( record[ 2 ] ) for record in with_cwd } )
    named     = ( blank or holding or [ ( None, None ) ] )[ 0 ][ 0 ]
    if len( folders ) == 1:
        first = next( record for record in with_cwd if clean_text( record[ 2 ] ) == folders[ 0 ] )
        return "found", folders[ 0 ], first[ 1 ], first[ 0 ]
    return ( "none" if not folders else "several" ), None, None, named


def read_file( corpus_folder, name ):
    """Return the records of one corpus file, in order; name is relative to the corpus folder."""
    with open( os.path.join( corpus_folder, name ), encoding="utf-8" ) as handle: return [ json.loads( raw ) for raw in handle ]


def write_file( corpus_folder, name, records ):
    """Write one corpus file, one JSON record a line, as the corpus's build wrote it."""
    with open( os.path.join( corpus_folder, name ), "w", encoding="utf-8" ) as handle:
        for record in records: handle.write( json.dumps( record ) + "\n" )


def repair_corpus( transcript_folder, corpus_folder=CORPUS_FOLDER ):
    """
    Repair every line whose folder begins `/mnt/lupin/`, and sort it again.

    Requires:
        - transcript_folder holds the transcripts of the sessions the corpus was taken from
        - corpus_folder holds the corpus files and `held/outside-writes.jsonl`; by default, this package's corpus

    Ensures:
        - only `folder`, `worktree` and `main_checkout` change on a repaired line; a removed line leaves every file
        - a held line that no longer writes outside its worktree becomes an `opaque-unruled` case, labelled later
        - the record of the repair is written
        - a case that comes to write outside its worktree moves to the held file without a label
        - `corpus/repair/` holds `names-before.txt`, `removed.jsonl` and `folders.jsonl`
        - returns the count of each outcome

    Raises:
        - nothing of its own; a corpus file that is not JSON raises from `json`
    """
    names   = sorted( name for name in os.listdir( corpus_folder ) if name.endswith( ".jsonl" ) ) + [ HELD_FILE ]
    files   = { name: read_file( corpus_folder, name ) for name in names }
    before  = sorted( record[ "case" ] for records in files.values() for record in records )
    records = list_bash_records( transcript_folder )
    folders, removed, moved_in, moved_out, counts = [], [], [], [], {}
    for name in names:
        kept = []
        for record in files[ name ]:
            if not record[ "folder" ].startswith( GUESSED_PREFIX ): kept.append( record ); continue
            old = record[ "folder" ]
            found, folder, uuid, transcript = find_folder( record[ "line" ], records )
            entry = { "case": record[ "case" ], "transcript": transcript, "record": uuid, "old_folder": old, "new_folder": folder,
                      "new_worktree": None, "new_main_checkout": None, "outcome": None }
            if found != "found":
                entry[ "outcome" ] = "removed"
                removed.append( { "case": record[ "case" ], "reason": NO_FOLDER if found == "none" else SEVERAL_FOLDERS } )
            else:
                worktree, main = derive_worktree( folder ), MAIN_CHECKOUTS[ record[ "source" ] ]
                entry.update( new_worktree=worktree, new_main_checkout=main )
                record.update( folder=folder, worktree=worktree, main_checkout=main )
                outside = triage( record[ "line" ], folder, worktree )[ 0 ] == "outside"
                if name == HELD_FILE and not outside:
                    entry[ "outcome" ] = "held_to_case"
                    moved_in.append( { key: record[ key ] for key in ( "case", "line", "folder", "home", "worktree", "main_checkout" ) } | { "label": "opaque-unruled", "rules": [], "why": HELD_TO_CASE_WHY, "source": record[ "source" ] } )
                elif name != HELD_FILE and outside:
                    entry[ "outcome" ] = "case_to_held"
                    moved_out.append( { key: record[ key ] for key in ( "case", "line", "folder", "home", "worktree", "main_checkout", "why", "source" ) } )
                else:
                    entry[ "outcome" ] = "repaired"; kept.append( record )
            counts[ entry[ "outcome" ] ] = counts.get( entry[ "outcome" ], 0 ) + 1
            folders.append( entry )
        files[ name ] = kept
    files[ OPAQUE_FILE ] += moved_in
    files[ HELD_FILE ]   += moved_out
    for name in names: write_file( corpus_folder, name, files[ name ] )
    repair_folder = os.path.join( corpus_folder, "repair" )
    os.makedirs( repair_folder, exist_ok=True )
    with open( os.path.join( repair_folder, "names-before.txt" ), "w", encoding="utf-8" ) as handle: handle.write( "\n".join( before ) + "\n" )
    for base, rows in ( ( "removed.jsonl", removed ), ( "folders.jsonl", folders ) ):
        with open( os.path.join( repair_folder, base ), "w", encoding="utf-8" ) as handle:
            for row in rows: handle.write( json.dumps( row ) + "\n" )
    return counts


if __name__ == "__main__":
    if len( sys.argv ) != 2: sys.exit( "usage: repair_folders.py <transcript folder>" )
    print( repair_corpus( os.path.expanduser( sys.argv[ 1 ] ) ) )
