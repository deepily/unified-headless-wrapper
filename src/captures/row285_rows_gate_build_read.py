#!/usr/bin/env python3
"""
The facts behind row 285 of "Outstanding actions": the builder's build of the seven rulings of its rows gate
(2026-12-07), read against the seven amendments of that date and the reference module inlined in the console spec's.
Zero tokens; it reads this checkout's build and history, the specs, and one kept log in the builder's clone, and runs
the unit tests that carry the clauses, on the fakes. It starts no kernel, no engine and asks no server.

    python3 src/captures/row285_rows_gate_build_read.py
"""
import dataclasses, datetime, importlib.util, inspect, os, re, socket, subprocess, sys, tempfile, zoneinfo

HERE     = os.path.dirname( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )
BUILDER  = "/mnt/lupin-data/unified-headless-wrapper-builder"
PYTHON   = os.path.join( BUILDER, ".venv/bin/python" )            # the builder's interpreter; the build imports fastapi
PACKAGE  = os.path.join( HERE, "src/uhw_kernel" )
SPEC     = os.path.join( HERE, "src/rnd/v0.0.1/specs/2026.11.09-t20-console-spec.md" )
ZONE     = zoneinfo.ZoneInfo( "America/New_York" )
COMMITS  = ( "463b6b7", "6a8d5f0", "badc8cc", "0c18028", "bba35c6", "adbe81a", "cf35bdd" )        # the builder's entry of 2026-12-07 21:40
KEPT_LOG = os.path.join( BUILDER, ".claude/worktrees/k7-g1/io/tmp/maria-testvm-regression-badc8cc.log" )
PATH_LINE = "Environment=PATH=%h/.local/bin:/usr/local/bin:/usr/bin:/bin"
WARNING   = ( "warning: no engine (agy, jetski, claude) is on the unit's search path (~/.local/bin, /usr/local/bin, /usr/bin, /bin); "
              "the kernel will read the sign-in as lapsed until one is." )
ALERTS    = ( "session.crashed", "session.crash_looping", "session.oom_killed", "inbox.undelivered", "gate.grant_refused" )
CLAUSES   = (                                                      # each clause the amendments name, and the unit test that carries it
    ( "Console-1, the seven kinds read from their data", "tests/test_log_mapper.py::test_console_1_the_seven_kinds_read_from_their_data_give_each_of_their_levels" ),
    ( "Console-1, the five failures in the conversation view", "tests/test_log_mapper.py::test_console_1_the_five_failures_are_shown_in_the_conversation_view" ),
    ( "the completeness test", "tests/test_log_mapper.py::test_every_kind_of_the_writer_stands_in_exactly_one_place" ),
    ( "the completeness test fails on each of its three faults", "tests/test_log_mapper.py::test_the_completeness_check_fails_on_each_of_its_three_faults" ),
    ( "Capacity-3, a file reading 2, then 3", "tests/test_persona_host.py::test_capacity_3_an_adopted_engine_whose_file_reads_two_tells_nothing_and_a_rise_to_three_tells_one_kill" ),
    ( "Capacity-3, an unreadable file", "tests/test_persona_host.py::test_capacity_3_an_adopted_engine_whose_file_is_unreadable_at_adoption_counts_from_zero" ),
    ( "Voice-4, an interrupted result", "tests/test_notifications.py::test_voice_4_an_interrupted_result_writes_neither_record_and_posts_nothing" ),
)
FILES     = ( "tests/test_log_mapper.py", "tests/test_install_lupin_kernel.py", "tests/test_interrupt_exit.py", "tests/test_engine_account.py",
              "tests/test_memory_kill_watch.py", "tests/test_notifications.py", "tests/test_restart_harness.py" )
VALUES    = { "code": ( "internal_error", "operator_only", "claim_refused", "not_your_persona", "caller_unidentified", "persona_unknown" ),
              "state": ( "lapsed", "ok" ), "reason": ( "engine_quota", "host_memory" ), "level": ( "alert", "notice" ),
              "forced": ( True, False ), "ok": ( True, False ) }
lines     = []
faults    = []


def say( text="" ):
    """Ensures: the line is printed and kept for the output file."""
    print( text ); lines.append( text )


def check( name, held, detail="" ):
    """Ensures: one line saying whether the fact holds; a fact that does not is counted."""
    say( f"   {'ok   ' if held else 'FAILS'} {name}{( ' · ' + str( detail ) ) if detail != '' else ''}" )
    if not held: faults.append( name )


def run( *argv, folder=HERE ):
    """Ensures: returns the command's standard output and standard error as one text, stripped."""
    environment = { key: value for key, value in os.environ.items() if key != "PYTHONPATH" }
    done = subprocess.run( argv, cwd=folder, env=environment, capture_output=True, text=True )
    return ( done.stdout + done.stderr ).strip()


def read_text( path ):
    """Ensures: returns the file's text."""
    with open( path, encoding="utf-8" ) as handle: return handle.read()


def load_reference( folder ):
    """Ensures: the reference module is cut out of the console spec's amendment into folder, imported and returned."""
    rows   = read_text( SPEC ).splitlines()
    named  = next( index for index, row in enumerate( rows ) if row.strip() == "`rows_gate_reference.py`:" )
    opened = next( index for index in range( named, len( rows ) ) if rows[ index ].startswith( "```python" ) )
    closed = next( index for index in range( opened + 1, len( rows ) ) if rows[ index ].startswith( "```" ) )
    path   = os.path.join( folder, "rows_gate_reference.py" )
    with open( path, "w", encoding="utf-8" ) as handle: handle.write( "\n".join( rows[ opened + 1 : closed ] ) + "\n" )
    loader = importlib.util.spec_from_file_location( "rows_gate_reference", path )
    module = importlib.util.module_from_spec( loader ); loader.loader.exec_module( module )
    return module


def plant_records():
    """Ensures: yields the planted records the kinds read from their data are asked about, the empty record among them."""
    yield {}
    for key, values in VALUES.items():
        for value in values: yield { key: value }
    for status in ( None, "refused", "created" ):
        for setup in ( None, [ { "exit_code": 0 } ], [ { "exit_code": 0 }, { "exit_code": 2 } ] ):
            yield { key: value for key, value in ( ( "status", status ), ( "setup", setup ) ) if value is not None }


def ask( function, data ):
    """Ensures: returns the function's answer on data, or the name of what it raises."""
    try: return function( data )
    except Exception as fault: return f"raises {type( fault ).__name__}"


def probe():
    """The part that imports the build; run under the builder's interpreter. Ensures: its lines are printed, and the exit code counts the faults."""
    sys.path.insert( 0, os.path.join( HERE, "src" ) )
    from uhw_kernel import engine_account, interrupt_exit, memory_kill_watch, session, session_log
    from uhw_kernel.log import mapper
    with tempfile.TemporaryDirectory() as folder: reference = load_reference( folder )

    say( "3. The level table (ruling 2 to 4), against the reference module inlined in the console spec's amendment" )
    differing, by_data = [], 0
    for kind, level in sorted( reference.NEW_LEVELS.items() ):
        built = mapper.LEVELS.get( kind, "<absent>" )
        if not callable( level ):
            if built != level: differing.append( f"{kind}: ruled {level}, built {built}" )
            continue
        by_data += 1
        if not callable( built ): differing.append( f"{kind}: ruled as read from its data, built {built}" ); continue
        for data in plant_records():
            if ask( level, data ) != ask( built, data ): differing.append( f"{kind} on {data}: ruled {ask( level, data )}, built {ask( built, data )}" )
    catalogue = session_log.CATALOGUE
    check( "the amendment's rows number 61, seven of them read from their data", ( len( reference.NEW_LEVELS ), by_data ) == ( 61, 7 ), f"{len( reference.NEW_LEVELS )}, {by_data}" )
    check( f"each of the 61 has its ruled level in the build, the seven on {len( list( plant_records() ) )} planted records each", not differing, "; ".join( differing[ :8 ] ) )
    check( "the build's SILENT is the five ruled", mapper.SILENT == reference.SILENT, ", ".join( sorted( mapper.SILENT ) ) )
    check( "the build's MAPPED_BY_CONTENT is the two ruled", mapper.MAPPED_BY_CONTENT == reference.MAPPED_BY_CONTENT, ", ".join( sorted( mapper.MAPPED_BY_CONTENT ) ) )
    check( "no kind of the writer's list is without a place", not mapper.find_unplaced_kinds( catalogue ), ", ".join( sorted( mapper.find_unplaced_kinds( catalogue ) ) ) )
    check( "no kind stands in two places", not mapper.find_kinds_placed_twice(), ", ".join( sorted( mapper.find_kinds_placed_twice() ) ) )
    check( "no place names a kind the writer refuses", not mapper.find_stray_kinds( catalogue ), ", ".join( sorted( mapper.find_stray_kinds( catalogue ) ) ) )
    check( "the five failures are alerts", all( mapper.LEVELS.get( kind ) == "alert" for kind in ALERTS ) )
    check( "the 403 words and the 500 word, worked out from the control API's table, are the reference's", ( mapper.FORBIDDEN_CODES, mapper.FAULT_CODES ) == ( reference.FORBIDDEN_CODES, reference.FAULT_CODES ) )
    say( f"   as the build stands: the writer's list {len( catalogue )} kinds, the level table {len( mapper.LEVELS )}, SILENT {len( mapper.SILENT )}, MAPPED_BY_CONTENT {len( mapper.MAPPED_BY_CONTENT )} "
         f"(109, 102, 5 and 2 in the builder's entry)" )

    say(); say( "4. The four fixed numbers (ruling 5)" )
    limit = inspect.signature( interrupt_exit.decide_interrupting_step ).parameters[ "limit" ]
    field = engine_account.QuotaPolicy.__dataclass_fields__[ "sample_max_age" ]
    check( "interrupt_exit holds no INTERRUPT_EXIT_SECONDS", not hasattr( interrupt_exit, "INTERRUPT_EXIT_SECONDS" ) )
    check( "decide_interrupting_step's limit has no default", limit.default is inspect.Parameter.empty )
    check( "QuotaPolicy.sample_max_age has no default", field.default is dataclasses.MISSING and field.default_factory is dataclasses.MISSING )
    check( "session.py keeps TICK_SECONDS, STOP_TERM_SECONDS and STOP_KILL_SECONDS at 0.5, 10 and 5",
           ( session.TICK_SECONDS, session.STOP_TERM_SECONDS, session.STOP_KILL_SECONDS ) == ( 0.5, 10, 5 ) )

    say(); say( "5. The memory-kill counter of an engine taken back at the start (ruling 6)" )
    pairs = [ ( reading, reference.get_seeded_kill_count( reading ), memory_kill_watch.get_seeded_kill_count( reading ) ) for reading in ( None, 0, 2, 7 ) ]
    check( "get_seeded_kill_count answers as the reference on None, 0, 2 and 7", all( ruled == built for _, ruled, built in pairs ), pairs )
    return len( faults )


if "--probe" in sys.argv:
    count = probe()
    sys.exit( 1 if count else 0 )

say( f"Row 285: the builder's build of the seven rulings of its rows gate, read on {socket.gethostname()}, "
     f"{datetime.datetime.now( ZONE ).strftime( '%Y-%m-%d %H:%M' )} (US East Coast)" )
say()
say( "1. What is read" )
say( f"   this checkout: {run( 'git', 'log', '-1', '--format=%h %s' )[ :120 ]}" )
say( f"   uncommitted files under src/uhw_kernel: {len( [ row for row in run( 'git', 'status', '--porcelain', '--', 'src/uhw_kernel' ).splitlines() if row.strip() ] )}" )
for commit in COMMITS:
    inside = subprocess.run( [ "git", "merge-base", "--is-ancestor", commit, "HEAD" ], cwd=HERE ).returncode == 0
    check( f"{commit} is in this checkout's history", inside, run( "git", "log", "-1", "--format=%ad %s", "--date=format:%m-%d %H:%M", commit )[ :110 ] )
entry = [ row for row in read_text( os.path.join( PACKAGE, "BUILD.md" ) ).splitlines() if row.startswith( "## 2026-12-07 21:40" ) ]
check( "the builder's entry of 2026-12-07 21:40 is in BUILD.md here", len( entry ) == 1 )

say(); say( "2. The unit's search path (ruling 1)" )
unit      = read_text( os.path.join( PACKAGE, "lupin-kernel.service" ) ).splitlines()
installer = read_text( os.path.join( PACKAGE, "install-lupin-kernel.sh" ) )
test      = read_text( os.path.join( PACKAGE, "tests/test_restart_testvm.py" ) )
place     = unit.index( PATH_LINE ) if PATH_LINE in unit else -1
check( "the template holds the ruled line once", unit.count( PATH_LINE ) == 1, f"line {place + 1}" )
check( "it stands directly after the two Environment= lines that stood", place >= 2 and unit[ place - 2 ].startswith( "Environment=LUPIN_ROOT=" ) and unit[ place - 1 ].startswith( 'Environment="LUPIN_CONFIG_MGR_CLI_ARGS=' ) )
check( "the installer holds the ruled warning, letter for letter, once", installer.count( f'echo "{WARNING}"' ) == 1 )
check( "the installer looks for agy, jetski and claude, in that order", "UNIT_ENGINES=( agy jetski claude )" in installer )
check( "the installer prints the warning to standard error after it writes the unit, and returns on no failure of it",
       re.search( r'printf .*> "\$\{UNIT\}"\n\s+local warning\n\s+warning="\$\( build_install_warning "\$\( find_engines_on_unit_path "\$\{HOME\}" \)" \)"\n\s+\[ -z "\$\{warning\}" \] \|\| echo "\$\{warning\}" >&2\n', installer ) is not None )
check( "Lifecycle-2's test file writes no Environment=PATH= line of its own", "Environment=PATH" not in test )
check( "Lifecycle-2's test file holds no expected-failure mark", re.search( r"xfail|expectedFailure", test ) is None )
if os.path.exists( KEPT_LOG ):
    kept = read_text( KEPT_LOG ).splitlines()
    say( f"   the builder's kept log of Lifecycle-2 under the unit as rendered ({os.path.relpath( KEPT_LOG, BUILDER )}):" )
    say( f"      first line: {kept[ 0 ]}" )
    for row in kept:
        if "::" in row or re.search( r"\d+ (passed|failed)", row ): say( f"      {row.strip()[ :200 ]}" )
    check( "that log shows one test passed, none failed and none an expected failure", any( re.search( r"=+ 1 passed, \d+ deselected", row ) for row in kept ) and not any( re.search( r"failed|xfail|XFAIL|error", row ) for row in kept ) )
else:
    check( "the builder's kept log of Lifecycle-2 is on disk", False, KEPT_LOG )

say()
answer = subprocess.run( [ PYTHON, "-B", os.path.abspath( __file__ ), "--probe" ], cwd=HERE, capture_output=True, text=True,
                         env={ key: value for key, value in os.environ.items() if key != "PYTHONPATH" } )
for row in answer.stdout.splitlines(): lines.append( row ); print( row )
if answer.returncode != 0: faults.append( "the part that imports the build" ); say( answer.stderr.strip()[ -600: ] )
host = read_text( os.path.join( PACKAGE, "persona_host.py" ) )
check( "persona_host.py calls begin_adopted_kill_watch once, where an engine is taken back", len( re.findall( r"self\.begin_adopted_kill_watch\( row, process \)", host ) ) == 1 )
check( "it sets the launch's count to KillCount( get_seeded_kill_count( count ) ) and begins the watch on the row's scope",
       "launch.kill_count = KillCount( get_seeded_kill_count( count ) )" in host and "if not launch.watched: self.begin_kill_watch( row.persona_id, launch, row.cgroup_path )" in host )

say(); say( "6. The clauses' tests, each run by its name on the fakes (rulings 2, 6 and 7)" )
for clause, name in CLAUSES:
    result = run( PYTHON, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", name, folder=PACKAGE ).splitlines()[ -1 ]
    check( clause, re.match( r"1 passed", result ) is not None, f"{name.split( '::' )[ 1 ]}: {result}" )

say(); say( "7. The unit tests of the seven files the wave touched for these rulings, whole" )
result = run( PYTHON, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", *FILES, folder=PACKAGE ).splitlines()[ -1 ]
check( "all pass", re.match( r"\d+ passed in", result ) is not None, result )

say(); say( f"{len( faults )} failing" )
name = os.path.join( HERE, "src/captures/out", f"row285-rows-gate-build-read-{socket.gethostname()}-{datetime.datetime.now( ZONE ).strftime( '%Y%m%d' )}.txt" )
with open( name, "w", encoding="utf-8" ) as handle: handle.write( "\n".join( lines ) + "\n" )
print(); print( f"written: {os.path.relpath( name, HERE )}" )
sys.exit( 1 if faults else 0 )
