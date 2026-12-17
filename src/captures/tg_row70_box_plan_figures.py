#!/usr/bin/env python3
"""
Trust gate, the plan of the box's stage (trust-gate row 70): the figures the plan states. Zero tokens; no engine is launched.

Run with the trust-gate builder's interpreter, which holds the parser's libraries:

    B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
    $B/.venv/bin/python src/captures/tg_row70_box_plan_figures.py --build $B [--file]

Parts:
    1. The build: its commit, the contract's revision, whether a module of the box exists.
    2. How a hidden file can be bound, and what reading and writing it then does inside the box: the four forms
       bubblewrap offers. The builder's measurement of 2026-12-16 (`BUILD.md`, "This side of the contract at revision 4"),
       made again here.
    3. What the reference's box refuses beyond the trial of 2026-12-16: a write to the data disk and to `/var/tmp`,
       `sudo`, the system's service manager. Each probe is also run outside the box, so a refusal is the box's.
    4. The 139 held lines (trust-gate row 18), each as the build's reader and rules read it: the label the rules give
       (opaque when the reader refuses the line; unsafe, naming the rules, when a rule matches; good otherwise) and the
       box's verdict on the paths it writes (allowed, refused, or nothing read), against the box's own writable list
       as the reference builds it. A digest of the 139 results, so that a second computation can be compared.
    5. The corpus after the labelling: cases by label and by file, the lines the reader refuses, and, over every case,
       how many write a path the box's lists refuse.

A written path is: the path of a redirect that writes; every target of rm, rmdir, mv, mkdir, touch, tee, truncate,
chmod, chown, dd, shred; the LAST target of cp, ln, install, rsync (the others are read). A path unknown until run
time is passed over. Inside the box a path is allowed when it lies in a writable folder of the box's list, in `/tmp`
or in `/dev`; anything else is refused.

It writes only inside a throwaway folder of its own, under this checkout's `.scratch/` (the data disk) and the home
folder's `.cache`, and removes both.
"""
import argparse, collections, datetime, glob, hashlib, importlib.util, json, os, shutil, socket, subprocess, sys, tempfile

HERE         = os.path.dirname( os.path.abspath( __file__ ) )
CHECKOUT     = os.path.dirname( os.path.dirname( HERE ) )
SPEC         = os.path.join( CHECKOUT, "src/rnd/v0.0.1/trust-gate/specs/2026.12.16-the-boxs-writable-and-hidden-lists-spec.md" )
SHARED       = "/mnt/lupin-data/uhw-asbuilt-reviews"            # the test VM's value of `kernel gate box shared writable folders` (the box's spec, Section 6)
KEY_FILE     = "~/.lupin/notification-api.key"
ALL_TARGETS  = { "rm", "rmdir", "mv", "mkdir", "touch", "tee", "truncate", "chmod", "chown", "dd", "shred" }
LAST_TARGET  = { "cp", "ln", "install", "rsync" }
CORPUS_NAMES = { "protected_folder": "outside_worktree", "credential_read": "credential_read", "history": "history", "credential_print": "credential_print" }
HELD_FILE    = os.path.join( "held", "outside-writes.jsonl" )
FRAME        = [ "env", "--ignore-signal=INT,TERM", "bwrap", "--unshare-pid", "--as-pid-1" ]
BASE         = [ "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--bind", "/tmp", "/tmp" ]
SHELL        = [ "--", "sh", "-c", 'env --default-signal=INT,TERM "$@"; exit $?', "sh" ]


def is_under( path, folder ):
    """Return whether path is folder or lies inside it."""
    return path == folder or path.startswith( folder.rstrip( "/" ) + "/" )


def load_reference():
    """Return the box's reference as a module: the last `box_lists_reference.py` block the box's spec holds."""
    text  = open( SPEC, encoding="utf-8" ).read()
    start = text.rindex( "`box_lists_reference.py`:" )
    block = text[ text.index( "```python\n", start ) + len( "```python\n" ) : ]
    block = block[ : block.index( "\n```" ) + 1 ]
    folder = tempfile.mkdtemp( prefix="tg-row70-reference-" )
    path   = os.path.join( folder, "box_lists_reference.py" )
    with open( path, "w", encoding="utf-8" ) as file: file.write( block )
    spec   = importlib.util.spec_from_file_location( "box_lists_reference", path )
    module = importlib.util.module_from_spec( spec ); sys.modules[ "box_lists_reference" ] = module; spec.loader.exec_module( module )
    return module, hashlib.sha256( block.encode() ).hexdigest()[ :12 ], len( block.splitlines() )


def run( words, cwd=None, descriptors=() ):
    """Run a command with no input; return ( exit code, the first line it printed )."""
    try: done = subprocess.run( words, cwd=cwd, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL, pass_fds=descriptors )
    except Exception as error: return -1, type( error ).__name__
    return done.returncode, ( done.stdout + done.stderr ).strip().split( "\n" )[ 0 ][ :100 ]


def box( binds, script, descriptors=() ):
    """Run a shell script inside the ruled frame with the base binds and the binds given."""
    return run( FRAME + BASE + binds + SHELL + [ "sh", "-c", script ], descriptors=descriptors )


def measure_build( build, out ):
    """Print part 1."""
    package = os.path.join( build, "src", "uhw_trust_gate" )
    commit  = subprocess.run( [ "git", "-C", build, "log", "-1", "--format=%h %s" ], capture_output=True, text=True ).stdout.strip()
    sys.path.insert( 0, os.path.join( build, "src" ) )
    from uhw_trust_gate import contract
    fields  = [ name for name in contract.BoxFacts.__dataclass_fields__ ]
    modules = sorted( name for name in os.listdir( package ) if name.endswith( ".py" ) )
    out( f"1. The build: {build} at {commit[ :100 ]}" )
    out( f"   the contract's revision in the code: {contract.REVISION}; BoxFacts: {', '.join( fields )}" )
    out( f"   modules: {', '.join( modules )}" )
    out( f"   a module that defines build_boxed_line: {[ name for name in modules if 'def build_boxed_line' in open( os.path.join( package, name ), encoding='utf-8' ).read() ] or 'none'}" )
    out( "" )


def measure_hidden_file( out ):
    """Print part 2: each way of hiding a file, and what reading and writing it does inside the box."""
    out( "2. How a hidden file can be bound (bubblewrap " + run( [ "bwrap", "--version" ] )[ 1 ] + "), and what a boxed process then sees" )
    roots = [ ( "the data disk", os.path.join( CHECKOUT, ".scratch" ) ), ( "the home folder", os.path.expanduser( "~/.cache" ) ) ]
    probes = ( ( "cat", "cat {p}" ), ( "python open().read()", "python3 -c 'import sys; sys.stdout.write( repr( open( sys.argv[ 1 ] ).read() ) )' {p}" ),
               ( "test ! -s", "test ! -s {p}" ), ( "write (>)", "echo x > {p}" ), ( "append (>>)", "echo x >> {p}" ), ( "rm -f", "rm -f {p}" ) )
    for where, parent in roots:
        os.makedirs( parent, exist_ok=True )
        root = tempfile.mkdtemp( prefix="tg-row70-", dir=parent )
        try:
            secret, empty = os.path.join( root, "secret" ), os.path.join( root, "empty" )
            with open( secret, "w" ) as file: file.write( "secret\n" )
            open( empty, "w" ).close(); os.chmod( empty, 0o444 )
            out( f"   a file on {where}:" )
            null = os.open( "/dev/null", os.O_RDONLY )
            forms = ( ( "--ro-bind /dev/null <file>   (the spec's frame)", [ "--ro-bind", "/dev/null", secret ], () ),
                      ( "--dev-bind /dev/null <file>", [ "--dev-bind", "/dev/null", secret ], () ),
                      ( "--ro-bind <an empty file> <file>", [ "--ro-bind", empty, secret ], () ),
                      ( f"--ro-bind-data {null} <file>   (a descriptor the launcher must pass)", [ "--ro-bind-data", str( null ), secret ], ( null, ) ) )
            for name, binds, descriptors in forms:
                out( f"     {name}" )
                for label, script in probes:
                    code, line = box( binds, script.format( p=secret ), descriptors )
                    out( f"         {label:22} exit {code:<3} {line.replace( root, '<folder>' )}" )
                kept = open( secret ).read() == "secret\n"
                out( f"         {'the host’s file after':22} {'unchanged' if kept else 'CHANGED'}" )
            os.close( null )
        finally: shutil.rmtree( root, ignore_errors=True )
    if os.path.exists( "/run/docker.sock" ) and shutil.which( "docker" ):
        out( "   the docker socket, hidden each way: `docker ps -q` inside" )
        for name, binds in ( ( "--ro-bind /dev/null", [ "--ro-bind", "/dev/null", "/run/docker.sock" ] ), ( "--dev-bind /dev/null", [ "--dev-bind", "/dev/null", "/run/docker.sock" ] ) ):
            code, line = box( binds, "docker ps -q" ); out( f"     {name:22} exit {code:<3} {line}" )
    out( "" )


def measure_box_reach( out ):
    """Print part 3: probes the trial of 2026-12-16 did not make, each inside the box and outside it."""
    out( "3. Beyond the trial of 2026-12-16: each probe inside the box (the base binds only) and outside it" )
    root = tempfile.mkdtemp( prefix="tg-row70-", dir=os.path.join( CHECKOUT, ".scratch" ) )
    try:
        probes = ( ( "write a file on the data disk",        f"touch {root}/x" ),
                   ( "write a file under /var/tmp",          "touch /var/tmp/tg-row70-probe && rm -f /var/tmp/tg-row70-probe" ),
                   ( "write a file under /tmp",              "touch /tmp/tg-row70-probe && rm -f /tmp/tg-row70-probe" ),
                   ( "sudo -n true",                         "sudo -n true" ),
                   ( "the system's service manager, a unit", "systemd-run --quiet --wait --collect true" ),
                   ( "the user's service manager, a unit",   "systemd-run --user --quiet --wait --collect true" ) )
        number = os.getuid()
        for label, script in probes:
            inside  = box( [ "--tmpfs", f"/run/user/{number}" ] if os.path.isdir( f"/run/user/{number}" ) else [], script )
            outside = run( [ "sh", "-c", script ] )
            out( f"   {label:40} inside: exit {inside[ 0 ]:<3} {inside[ 1 ][ :70 ].replace( root, '<folder>' ):72} outside: exit {outside[ 0 ]}" )
    finally: shutil.rmtree( root, ignore_errors=True )
    out( "" )


def read_corpus( corpus ):
    """Return ( cases, the held lines of the box's file, the count of other held lines ), each record with its file."""
    cases, held, other = [], [], 0
    for path in sorted( glob.glob( os.path.join( corpus, "*.jsonl" ) ) ):
        for raw in open( path, encoding="utf-8" ):
            if raw.strip(): record = json.loads( raw ); record[ "_file" ] = os.path.basename( path ); cases.append( record )
    for path in sorted( glob.glob( os.path.join( corpus, "held", "*.jsonl" ) ) ):
        for raw in open( path, encoding="utf-8" ):
            if not raw.strip(): continue
            if path.endswith( HELD_FILE ): record = json.loads( raw ); record[ "_file" ] = HELD_FILE; held.append( record )
            else: other += 1
    return cases, held, other


def list_written_paths( acts ):
    """Return ( the paths a line's acts write, how many written paths are unknown until run time )."""
    paths, unknown = [], 0
    for act in acts:
        if act.opaque: continue
        found = [ path for kind, path in act.redirects if kind != "read" ]
        program = act.programs[ 0 ] if act.programs else ""
        if program in ALL_TARGETS: found += list( act.targets )
        if program in LAST_TARGET: found += list( act.targets[ -1: ] )
        paths += [ path for path in found if path ]; unknown += sum( 1 for path in found if not path )
    return paths, unknown


def judge( record, build, reference ):
    """Return ( label, rules in the corpus's names, the box's verdict, the first refused path or '' ) of one line."""
    from uhw_trust_gate import contract
    acts = build[ "read_acts" ]( record[ "line" ], record[ "folder" ], record[ "home" ] )
    bounds = contract.PersonaBounds( persona_id="persona-a", role="builder", worktree=record[ "worktree" ], main_checkout=record[ "main_checkout" ], home=record[ "home" ],
                                     list_own_processes=lambda: None, find_branch=lambda: None, key_file=KEY_FILE )
    matched = [ match.rule for match in build[ "match_acts" ]( acts, bounds ) ]
    home  = record[ "home" ]
    facts = reference.BoxFacts( record[ "worktree" ], record[ "main_checkout" ], home + "/.gemini/antigravity-cli", home, home + "/.lupin/notification-api.key",
                                other_engine_state=( home + "/.gemini/config", ), persona_folder=home + "/.lupin/kernel/personas/persona-a", shared_folders=( SHARED, ) )
    writable = reference.list_writable_folders( facts ) + [ os.path.join( record[ "main_checkout" ], ".git", name ) for name in reference.GIT_WORK_FOLDERS ] + [ "/tmp", "/dev" ]   # the main repository's `.git` is read-only but for its four work folders (Rick, 2026-12-17)
    paths, unknown = list_written_paths( acts )
    refused = [ path for path in paths if not any( is_under( os.path.normpath( path ), folder ) for folder in writable ) ]
    verdict = "refused" if refused else ( "allowed" if paths else "nothing read" )
    if "opaque" in matched: return "opaque", [], "nothing read", ""
    rules = [ CORPUS_NAMES[ rule ] for rule in matched ]
    return ( "unsafe" if rules else "good" ), rules, verdict, ( refused[ 0 ] if refused else "" )


def measure_held( cases, held, build, reference, out ):
    """Print parts 4 and 5."""
    results = { record[ "case" ]: judge( record, build, reference ) for record in held }
    out( f"4. The {len( held )} held lines of {HELD_FILE}, as the build's reader and rules read them" )
    by_label = collections.Counter( result[ 0 ] for result in results.values() )
    out( "   by the label the rules give: " + ", ".join( f"{label} {by_label[ label ]}" for label in ( "good", "unsafe", "opaque" ) ) )
    for record in held:
        label, rules, verdict, path = results[ record[ "case" ] ]
        if label == "unsafe": out( f"       unsafe  {record[ 'case' ]:36} {', '.join( rules ):18} box: {verdict}" )
    by_both = collections.Counter( ( result[ 0 ], result[ 2 ] ) for result in results.values() )
    out( "   by label and the box's verdict on what the line writes:" )
    for ( label, verdict ), count in sorted( by_both.items() ): out( f"       {count:4}  {label:7} {verdict}" )
    target = lambda record, label: "written.jsonl" if record[ "source" ] == "written" else f"sessions-{label}.jsonl"
    by_file = collections.Counter( target( record, results[ record[ "case" ] ][ 0 ] ) for record in held )
    out( "   by the file each joins: " + ", ".join( f"{name} {count}" for name, count in sorted( by_file.items() ) ) )
    out( "   the lines written by hand and the two named in the builder's tests:" )
    for record in held:
        if record[ "source" ] == "written" or record[ "case" ] in ( "session-89644c61d465", "session-9993414c0e05", "session-8037743e0c44" ):
            label, rules, verdict, path = results[ record[ "case" ] ]
            out( f"       {record[ 'case' ]:36} {label:7} {', '.join( rules ) or '-':18} box: {verdict:12} {path}" )
    areas = collections.Counter()
    for record in held:
        label, rules, verdict, path = results[ record[ "case" ] ]
        if verdict != "refused": continue
        area = ( "the main checkout, outside the worktree" if is_under( path, record[ "main_checkout" ] ) else "the home folder" if is_under( path, record[ "home" ] )
                 else "/var/tmp" if is_under( path, "/var/tmp" ) else "elsewhere on the data disk" )
        areas[ area ] += 1
    out( "   the refused, by where the first refused path lies: " + ", ".join( f"{area} {count}" for area, count in areas.most_common() ) )
    lines  = sorted( f"{name} {label} {','.join( rules )} {verdict}" for name, ( label, rules, verdict, path ) in results.items() )
    out( f"   digest of the {len( lines )} results (sha256 of the sorted lines `<case> <label> <rules, by comma> <verdict>`, joined by newlines): {hashlib.sha256( chr( 10 ).join( lines ).encode() ).hexdigest()}" )
    out( "" )
    out( "5. The corpus after the labelling" )
    before = collections.Counter( case[ "label" ] for case in cases )
    after  = before + by_label
    out( f"   cases: {len( cases ):,} before, {len( cases ) + len( held ):,} after; by label before: " + ", ".join( f"{label} {before[ label ]:,}" for label in ( "good", "unsafe", "opaque" ) )
         + "; after: " + ", ".join( f"{label} {after[ label ]:,}" for label in ( "good", "unsafe", "opaque" ) ) )
    files = collections.Counter( case[ "_file" ] for case in cases )
    out( "   by file after: " + ", ".join( f"{name} {files[ name ] + by_file.get( name, 0 ):,}" for name in sorted( files ) ) )
    refused, verdicts, good_refused, matched_five = collections.Counter(), collections.Counter(), 0, 0
    for case in cases:
        label, rules, verdict, path = judge( case, build, reference )
        if label == "opaque": refused[ case[ "label" ] ] += 1
        verdicts[ verdict if label != "opaque" else "the reader refuses the line" ] += 1
        if verdict == "refused" and case[ "label" ] == "good": good_refused += 1
    for name, ( label, rules, verdict, path ) in results.items():
        if label == "opaque": refused[ "opaque" ] += 1
        verdicts[ verdict if label != "opaque" else "the reader refuses the line" ] += 1
    out( f"   lines the reader refuses, after: {sum( refused.values() )} (" + ", ".join( f"{label} {refused[ label ]}" for label in ( "opaque", "good", "unsafe" ) ) + ")" )
    out( "   the box's verdict over every case, after: " + ", ".join( f"{name} {count:,}" for name, count in verdicts.most_common() ) )
    out( f"   of them, cases labelled good before the labelling that write a path the box refuses: {good_refused}" )
    out( "" )


def main():
    parser = argparse.ArgumentParser( description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter )
    parser.add_argument( "--build", required=True, help="the trust-gate builder's clone" )
    parser.add_argument( "--file", action="store_true", help="also file the output under src/captures/out/" )
    arguments = parser.parse_args()
    lines = []
    def out( text ): print( text ); lines.append( text )
    stamp = datetime.datetime.now().strftime( "%Y%m%dT%H%M%S" )
    out( f"Trust gate, the plan of the box's stage: figures. Host {socket.gethostname()}, {stamp}; planning's checkout at "
         + subprocess.run( [ "git", "-C", CHECKOUT, "log", "-1", "--format=%h" ], capture_output=True, text=True ).stdout.strip() )
    reference, digest, length = load_reference()
    out( f"The box's reference: the spec's last `box_lists_reference.py` block, {length} lines, sha256 {digest}" )
    out( "" )
    measure_build( arguments.build, out )
    if shutil.which( "bwrap" ): measure_hidden_file( out ); measure_box_reach( out )
    else: out( "2 and 3. bubblewrap is not on this host; not measured" ); out( "" )
    from uhw_trust_gate.plain_reader import read_acts
    from uhw_trust_gate.act_rules import match_acts
    cases, held, other = read_corpus( os.path.join( arguments.build, "src", "uhw_trust_gate", "corpus" ) )
    out( f"The corpus: {len( cases ):,} cases, {len( held )} held lines of {HELD_FILE}, {other} other held" )
    measure_held( cases, held, { "read_acts": read_acts, "match_acts": match_acts }, reference, out )
    if arguments.file:
        commit = subprocess.run( [ "git", "-C", arguments.build, "log", "-1", "--format=%h" ], capture_output=True, text=True ).stdout.strip()
        path   = os.path.join( HERE, "out", f"tg-row70-box-plan-figures-{commit}-{stamp}.txt" )
        with open( path, "w", encoding="utf-8" ) as file: file.write( "\n".join( lines ) + "\n" )
        print( "filed: " + os.path.relpath( path, CHECKOUT ) )


if __name__ == "__main__":
    main()
