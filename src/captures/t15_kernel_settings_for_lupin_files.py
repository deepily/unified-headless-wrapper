#!/usr/bin/env python3
"""What the record holds for lupin's two settings files, and what those files hold today. Zero tokens.

Row 146 of "Outstanding actions" (2026-11-28): the kernel's settings are to be written into the lupin files the
test VM's kernel reads. This script reads the record (the specs and the framework) and one lupin checkout, and
reports, for every `kernel …` setting the record names whole:

  - its splainer line as last ruled (the line in a fenced block that opens `[default]`, latest amendment wins);
  - its starting value as last written, and under which block header the record wrote it (`[Lupin: Baseline]`, a
    host block, or a fenced block with no header at all);
  - whether lupin's `lupin-app.ini` and `lupin-app-splainer.ini` hold the name.

Then the blocks of lupin's settings file as it stands, what each inherits, whether each states `kernel host class`,
and the block each running Lupin server on this host names.

    python3 src/captures/t15_kernel_settings_for_lupin_files.py                       # the report
    python3 src/captures/t15_kernel_settings_for_lupin_files.py --lupin /path/to/lupin
    python3 src/captures/t15_kernel_settings_for_lupin_files.py --emit .scratch/row146  # also write the two fragments
    python3 src/captures/t15_kernel_settings_for_lupin_files.py --check                 # exit 1 while lupin's files fall short
    python3 src/captures/t15_kernel_settings_for_lupin_files.py --check --lupin /path/to/lupin --block "Lupin: Testing"

Ruled 2026-11-28 (row 146): lupin's implementer on the development server writes the two fragments into lupin, and a
deploy carries them to the test VM; everything goes in one pass (a line for every setting, a value for every setting
but the five grants); every starting value is in the baseline block; the test VM's kernel runs under
`[Lupin: Testing]`, which states the host's class and the three facts about the host itself; and after the first write
`lupin-app.ini` is the one place a value lives. So `--check` fails on a setting that is missing, a value outside its
bounds (the fifty settings of `kernel_settings.py`, run as the spec holds it), a host fact in the baseline block, a
block that does not state its ruled class, a splainer line that is missing, or a `kernel` name the record
does not name. It never fails on a value that differs from the record's starting value.

Ruled 2026-12-09 (row 315; Rick's card ruling, passed on by Mr Radio and confirmed by Rick to planning): `--check`
no longer fails when a splainer line in lupin's file is worded otherwise than the record's. Lupin's file is where a
help line lives once it is written, as its value does; only a missing line is a fault. Lines that differ are counted
in the closing note and named by the report, never refused.

Ruled 2026-11-29 (row 150): `--check` also fails on a setting whose splainer line in the record says neither
"Required" nor "Optional", or both (the grants excepted until row 7 rules them); on an optional setting left blank,
which the kernel refuses; and while lupin's settings reader still reads no splainer line. Its closing note says
whether the bounds were looked at: they are not while a required setting is missing. `kernel lupin root` is withdrawn
(the root is the variable LUPIN_ROOT), so `[Lupin: Testing]` states the host's class and two facts, not three.

Ruled 2026-12-09 (row 326; Rick, the same night: the check "is basically breaking auto deployment from the dev to
the test VM server"): **the check is suspended.** While `ENFORCED` below is False, `--check` still finds and prints
everything, each line marked `suspended`, then prints `0 faults in …` and exits 0, which is what lupin's deploy reads
as a pass (`lupin-vm.sh`, `preflight-vm.sh`). `--check --enforce` gives the real verdict and the real exit code. The
kernel's own start is not changed: it still refuses a missing or ill-typed setting, so the kernel's tests on a host
whose files fall short fail until the switch is turned back on, on Rick's word.

    python3 src/captures/t15_kernel_settings_for_lupin_files.py --check --enforce       # the verdict, while suspended

It writes nothing without `--emit`, and never writes lupin. The list of settings and the ledgers of withdrawn names
are those of `t15_kernel_settings_without_splainer_line.py`, imported, so the two scripts cannot count differently.
"""
import configparser
import pathlib
import re
import subprocess
import sys

sys.path.insert( 0, str( pathlib.Path( __file__ ).resolve().parent ) )
import t15_kernel_settings_without_splainer_line as record_names

# Settings ruled after the settings module of the turn-end policy spec was written (its amendment for row 145), added to
# that module when it is loaded, so that their bounds are read (row 324). name: ( the words allowed, where it was ruled ).
WORD_SETTINGS_ADDED = {
    "kernel gate unreachable decision" : ( ( "deny", "allow" ), "kernel lifecycle spec, amendment of 2026-12-09 (row 319), part 2" ),
}
UNREACHABLE_DECISION = "kernel gate unreachable decision"
ENFORCED        = False      # row 326: False suspends `--check` (it reports and exits 0); True, or `--enforce`, restores the verdict
DEFAULT_LUPIN   = pathlib.Path( "/mnt/lupin-data/lupin" )
SETTINGS_FILE   = "src/conf/lupin-app.ini"
SPLAINER_FILE   = "src/conf/lupin-app-splainer.ini"
BASELINE_HEADER = "[Lupin: Baseline]"
SPLAINER_HEADER = "[default]"
NO_HEADER       = "(no header)"
HOST_CLASS      = "kernel host class"
GRANT_PREFIX    = "kernel grant "
BASELINE_BLOCK  = "Lupin: Baseline"
TEST_VM_BLOCK   = "Lupin: Testing"
INHERITS        = "inherits"
SETTINGS_SPEC   = "specs/2026.11.10-t15-turn-end-policy-spec.md"
MODULE_HEADING  = "## Amendment (2026-11-28, row 145"

# The class each host block states, as ruled 2026-11-24 (row 142, rulings 11 and 12) for the blocks of lupin's file
# at `2513249e94`. Not a closed list (Rick, the same day): a block the file gains is reported until a ruling names it.
RULED_CLASSES = {
    "Lupin: Production"  : "production",
    "Lupin: Development" : "development",
    "Lupin: Testing"     : "test",
    "Lupin: Testing-GCS" : "test",
}
# The two facts about one host, written by the block the kernel runs under and never by the baseline block (row
# 146, ruling 5). The test VM's values: rows 129 and 137 of "Outstanding actions". Lupin's root was a third until
# row 150, ruling 7, withdrew the setting: the root is the variable LUPIN_ROOT and is in neither file.
HOST_FACTS = {
    "kernel lupin url"      : "http://localhost:8000",
    "kernel lupin key file" : "~/.lupin/notification-api.key",
    "kernel lupin owner file" : "~/.lupin/kernel-owner-address",    # row 114, 2026-11-30
}
# Row 150 (2026-11-29). The two words a splainer line carries, one of them and never both (ruling 1); lupin's
# settings reader, and the line of it that reads no splainer while it stands (ruling 6).
REQUIRED_WORD   = "Required"
OPTIONAL_WORD   = "Optional"
READER_FILE     = "src/cosa/config/configuration_manager.py"
DOUBLED_ROOT    = "splainer.read( du.get_project_root() + self.splainer_path )"

AMENDMENT_DATE  = re.compile( r"^## Amendment \((\d{4}-\d{2}-\d{2})" )
FILE_DATE       = re.compile( r"^(\d{4})\.(\d{2})\.(\d{2})-" )
BLOCK_LINE      = re.compile( r"^\s*(kernel [^=`]+?)\s*=\s?(.*)$" )
TRAILING_NOTE   = re.compile( r"\s+;.*$" )
VALUE_NOTE      = re.compile( r"\s{2,}\(.*\)$" )

def get_file_date( path ):
    """Ensures: the date in a spec's file name as YYYY-MM-DD; the framework, which has none, sorts first."""
    match = FILE_DATE.match( path.name )
    return "-".join( match.groups() ) if match else "0000-00-00"

def read_record_lines( sources ):
    """Ensures: ( values, lines ): each whole name mapped to a list of ( date, order, header, text, place ), for
    the values written outside a `[default]` block and for the splainer lines written inside one."""
    values, lines, order = {}, {}, 0
    for tag, path in sources:
        date, fenced, header = get_file_date( path ), False, NO_HEADER
        for number, line in enumerate( path.read_text( encoding="utf-8" ).split( "\n" ), 1 ):
            amended = AMENDMENT_DATE.match( line )
            if amended: date = amended.group( 1 )
            if line.lstrip().startswith( "```" ):
                fenced, header = not fenced, NO_HEADER
                continue
            if not fenced: continue
            stripped = line.strip()
            if stripped.startswith( "[" ) and stripped.endswith( "]" ):
                header = stripped
                continue
            match = BLOCK_LINE.match( line )
            if not match: continue
            order += 1
            name  = " ".join( match.group( 1 ).split() )
            entry = ( date, order, header, match.group( 2 ).rstrip(), f"{tag}:{number}" )
            ( lines if header == SPLAINER_HEADER else values ).setdefault( name, [] ).append( entry )
    return values, lines

def get_latest( entries ):
    """Ensures: the entry of the latest amendment, the later line breaking a tie."""
    return max( entries, key=lambda entry: ( entry[ 0 ], entry[ 1 ] ) )

def clean_value( text ):
    """Ensures: the value without the note a spec wrote after it (`; never | allow`, `   (optional)`)."""
    if text.lstrip().startswith( ";" ): return ""
    return VALUE_NOTE.sub( "", TRAILING_NOTE.sub( "", text ) ).strip()

def sort_settings( settings, values ):
    """Ensures: a dict of lists by where the record last wrote each setting's value."""
    sorted_settings = { "baseline": [], "host_block": [], "no_header": [], "no_value": [] }
    for name in settings:
        if name not in values:
            sorted_settings[ "no_value" ].append( name )
            continue
        header = get_latest( values[ name ] )[ 2 ]
        key    = "baseline" if header == BASELINE_HEADER else "no_header" if header == NO_HEADER else "host_block"
        sorted_settings[ key ].append( name )
    return sorted_settings

def read_lupin_names( path ):
    """Ensures: the set of `kernel …` names at the start of a line in one of lupin's files."""
    names = set()
    for line in path.read_text( encoding="utf-8" ).split( "\n" ):
        match = BLOCK_LINE.match( line )
        if match and not line.lstrip().startswith( "#" ): names.add( " ".join( match.group( 1 ).split() ) )
    return names

def read_lupin_blocks( path ):
    """Ensures: ( name, inherits, class stated by the block itself ) for every block of the settings file."""
    parser = configparser.ConfigParser( interpolation=None, strict=False )
    parser.read( path, encoding="utf-8" )
    blocks = []
    for name in parser.sections():
        own = dict( parser._sections[ name ] )
        blocks.append( ( name, own.get( "inherits", "" ), own.get( HOST_CLASS, "" ) ) )
    return blocks

def run_quietly( command ):
    """Ensures: the command's output, or an empty string when it cannot be run."""
    try:
        return subprocess.run( command, capture_output=True, text=True, timeout=20 ).stdout
    except ( OSError, subprocess.SubprocessError ):
        return ""

def read_running_servers():
    """Ensures: ( container, block ) for each running container whose environment names a settings block."""
    servers = []
    for container in run_quietly( [ "docker", "ps", "--format", "{{.Names}}" ] ).split():
        environment = run_quietly( [ "docker", "inspect", container, "--format", "{{range .Config.Env}}{{println .}}{{end}}" ] )
        match = re.search( r"config_block_id=(\S+)", environment )
        if match: servers.append( ( container, match.group( 1 ).replace( "+", " " ) ) )
    return servers

def build_fragments( settings, values, lines, sorted_settings ):
    """Ensures: ( settings fragment, splainer fragment ) as text: the baseline block's values as the record last
    wrote them, the lines each host block states itself, and one splainer line for every setting."""
    width = max( len( name ) for name in settings ) + 1
    block = [ BASELINE_HEADER, "" ]
    for name in settings:
        if name in sorted_settings[ "baseline" ] or name in sorted_settings[ "no_header" ]:
            if name.startswith( GRANT_PREFIX ): continue
            block.append( f"{name:{width}s}= {clean_value( get_latest( values[ name ] )[ 3 ] )}" )
    for host_block, host_class in RULED_CLASSES.items():
        block += [ "", f"[{host_block}]", "", f"{HOST_CLASS:{width}s}= {host_class}" ]
        if host_block == TEST_VM_BLOCK:
            block += [ f"{name:{width}s}= {value}" for name, value in HOST_FACTS.items() ]
    splainer = [ SPLAINER_HEADER, "" ] + [ f"{name:{width}s}= {get_latest( lines[ name ] )[ 3 ]}" for name in settings if name in lines ]
    return "\n".join( block ) + "\n", "\n".join( splainer ) + "\n"

def read_blocks( path ):
    """Ensures: each block of a settings file mapped to the lines it states itself, names in lowercase."""
    parser = configparser.ConfigParser( interpolation=None, strict=False )
    parser.read( path, encoding="utf-8" )
    return { name: dict( parser._sections[ name ] ) for name in parser.sections() }

def resolve_block( blocks, name ):
    """Ensures: the settings a program running under the block reads: its own lines, then each inherited block's."""
    resolved, seen = {}, set()
    while name and name in blocks and name not in seen:
        seen.add( name )
        for key, value in blocks[ name ].items(): resolved.setdefault( key, value )
        name = blocks[ name ].get( INHERITS, "" ).strip()
    return resolved

def load_settings_module():
    """Ensures: `kernel_settings.py` as the turn-end policy spec holds it, run from the spec's own text, with the
    one class it imports from the tables module supplied here."""
    import types
    text  = ( record_names.RECORD / SETTINGS_SPEC ).read_text( encoding="utf-8" )
    text  = text[ text.index( MODULE_HEADING ): ]
    text  = text[ text.index( "### Reference implementation" ): ]
    start = text.index( "```python\n" ) + len( "```python\n" )
    source = text[ start: text.index( "\n```", start ) ]
    class ConfigurationError( Exception ):
        def __init__( self, key, reason ):
            super().__init__( f"{key}: {reason}" )
            self.key, self.reason = key, reason
    tables = types.ModuleType( "configuration_tables" )
    tables.ConfigurationError = ConfigurationError
    sys.modules[ "configuration_tables" ] = tables
    module = types.ModuleType( "kernel_settings" )
    sys.modules[ "kernel_settings" ] = module          # the module's dataclass looks itself up by name
    exec( compile( source, "kernel_settings.py (from the spec)", "exec" ), module.__dict__ )
    held = { setting.name for setting in module.SETTINGS }
    module.SETTINGS = type( module.SETTINGS )( list( module.SETTINGS ) + [ module.describe_word( name, *words ) for name, ( words, _ ) in WORD_SETTINGS_ADDED.items() if name not in held ] )
    return module, ConfigurationError

def normalize_line( text ):
    return " ".join( text.split() )

def find_reworded_lines( splainer, settings, lines ):
    """Ensures: the settings whose line in lupin's splainer is worded otherwise than the record's last. Not faults (row 315)."""
    return [ name for name in settings if name in splainer and normalize_line( splainer[ name ] ) != normalize_line( get_latest( lines[ name ] )[ 3 ] ) ]

def find_faults( lupin, block, settings, lines ):
    """
    Requires: lupin is a checkout; block is the block a kernel runs under on this host
    Ensures : ( faults, notes ): what stops the kernel's start or breaks a ruling, and what is only reported. A value
              that differs from the record's starting value is neither.
    """
    faults, notes = [], []
    blocks   = read_blocks( lupin / SETTINGS_FILE )
    resolved = resolve_block( blocks, block )
    required, optional = [], []
    for name in settings:
        text = get_latest( lines[ name ] )[ 3 ]
        says_required, says_optional = REQUIRED_WORD in text, OPTIONAL_WORD in text
        if name.startswith( GRANT_PREFIX ): continue                # their lines say neither until row 7 rules them
        if says_required and says_optional: faults.append( f"the record's splainer line says both \"{REQUIRED_WORD}\" and \"{OPTIONAL_WORD}\": {name}" )
        elif says_required:                 required.append( name )
        elif says_optional:                 optional.append( name )
        else:                               faults.append( f"the record's splainer line says neither \"{REQUIRED_WORD}\" nor \"{OPTIONAL_WORD}\": {name}" )
    if block not in blocks:
        return faults + [ f"no block [{block}] in {SETTINGS_FILE}" ], notes

    for name in required:
        if resolved.get( name, "" ).strip() == "": faults.append( f"missing or blank under [{block}]: {name}" )
    for name in optional:
        if name in resolved and resolved[ name ].strip() == "": faults.append( f"optional and left blank under [{block}], which the kernel refuses: {name}" )
    for name in [ HOST_CLASS ] + list( HOST_FACTS ):
        if name in blocks.get( BASELINE_BLOCK, {} ): faults.append( f"stated by the baseline block, which states no fact about a host: {name}" )
        if name not in blocks[ block ]:               faults.append( f"not stated by [{block}] itself: {name}" )
    for host_block, host_class in RULED_CLASSES.items():
        stated = blocks.get( host_block, {} ).get( HOST_CLASS, "" ).strip().lower()
        if host_block in blocks and stated != host_class:
            faults.append( f"[{host_block}] states `{HOST_CLASS} = {stated or '(nothing)'}`; ruled: {host_class}" )
    for name in blocks:
        if name not in RULED_CLASSES and blocks[ name ].get( INHERITS ):
            notes.append( f"[{name}] inherits another block and no ruling names its class" )

    module, error_class = load_settings_module()
    bounds_read = not any( fault.startswith( "missing or blank" ) for fault in faults )
    if bounds_read:
        try:
            module.read_kernel_settings( resolved )
        except error_class as error:
            faults.append( f"outside its bounds under [{block}]: {error.key} ({error.reason})" )

    for host_block, host_class in RULED_CLASSES.items():        # row 312, decision 6: a host that requires every safeguard may not allow
        if host_block in blocks and host_class in module.SAFEGUARDED_CLASSES and resolve_block( blocks, host_block ).get( UNREACHABLE_DECISION, "" ).strip().lower() == "allow":
            faults.append( f"[{host_block}] states `{UNREACHABLE_DECISION} = allow` on a host that requires every safeguard: the kernel refuses to start" )

    known = set( settings )
    for blocks_name, own in blocks.items():
        for name in own:
            if name.startswith( "kernel " ) and name not in known: faults.append( f"[{blocks_name}] holds a `kernel` name the record does not name: {name}" )
    splainer = read_blocks( lupin / SPLAINER_FILE ).get( "default", {} )
    for name in settings:
        if name not in splainer: faults.append( f"no splainer line: {name}" )
    reworded = find_reworded_lines( splainer, settings, lines )
    for name in splainer:
        if name.startswith( "kernel " ) and name not in known: faults.append( f"the splainer holds a `kernel` name the record does not name: {name}" )
    reader = lupin / READER_FILE
    if not reader.is_file():
        notes.append( f"no {READER_FILE} in {lupin}: lupin's settings reader was not looked at" )
    elif DOUBLED_ROOT in reader.read_text( encoding="utf-8" ):
        faults.append( f"lupin's settings reader reads no splainer line: it puts the project root in front of the splainer's path a second time ({READER_FILE})" )
    bounds = f"the bounds of {len( module.SETTINGS )} checked" if bounds_read else "no bound looked at, because a required setting is missing"
    notes.append( f"{len( required )} required settings checked under [{block}]; {bounds}; {len( settings )} splainer lines looked for, {len( reworded )} worded otherwise than the record's, which is no fault; no value compared with the record's" )
    if reworded: notes.append( "worded otherwise in lupin's splainer: " + ", ".join( reworded ) )
    return faults, notes

def build_check_lines( faults, notes, lupin, block, enforced ):
    """
    Requires: faults and notes as find_faults returns them
    Ensures : the lines `--check` prints. Enforced: each fault as `fault: …` and a last line `<n> faults in …`. Suspended
              (row 326): each as `suspended: …`, one line saying how many there would be, and a last line `0 faults in …`,
              which lupin's deploy reads as a pass.
    """
    word  = "fault" if enforced else "suspended"
    shown = [ f"{word}: {fault}" for fault in faults[ :40 ] ]
    if len( faults ) > 40: shown.append( f"... and {len( faults ) - 40} more" )
    shown += [ f"note : {note}" for note in notes ]
    if enforced: return shown + [ f"{len( faults )} faults in {lupin} under [{block}]" ]
    shown.append( f"note : THE CHECK IS SUSPENDED (row 326, Rick, 2026-12-09): {len( faults )} would be faults; nothing is refused; --check --enforce gives the verdict" )
    return shown + [ f"0 faults in {lupin} under [{block}] are enforced while the check is suspended" ]

def print_report( lupin, settings, values, lines, sorted_settings ):
    head = run_quietly( [ "git", "-C", str( lupin ), "log", "--oneline", "-1", "--format=%h" ] ).strip() or "no HEAD read"
    print( f"lupin checkout                              : {lupin} at {head}" )
    print( f"kernel settings the record names whole      : {len( settings )}" )
    print( f"  with a splainer line in the record        : {sum( 1 for name in settings if name in lines )}" )
    print( f"  value last written under {BASELINE_HEADER}: {len( sorted_settings[ 'baseline' ] )}" )
    print( f"  value last written under a host block     : {len( sorted_settings[ 'host_block' ] )}  ({', '.join( sorted_settings[ 'host_block' ] )})" )
    print( f"  value written only in a block with no header: {len( sorted_settings[ 'no_header' ] )}" )
    print( f"    of which the grants (row 7, not read)   : {sum( 1 for name in sorted_settings[ 'no_header' ] if name.startswith( GRANT_PREFIX ) )}" )
    print( f"  no value anywhere in the record           : {len( sorted_settings[ 'no_value' ] )}" )

    in_settings = read_lupin_names( lupin / SETTINGS_FILE )
    in_splainer = read_lupin_names( lupin / SPLAINER_FILE )
    print( f"\n{SETTINGS_FILE}: {len( in_settings & set( settings ) )} of {len( settings )} settings present; {len( in_settings - set( settings ) )} `kernel` names the record does not name" )
    print( f"{SPLAINER_FILE}: {len( in_splainer & set( settings ) )} of {len( settings )} lines present; {len( in_splainer - set( settings ) )} `kernel` names the record does not name" )

    print( f"\n== blocks of {SETTINGS_FILE}, as it stands" )
    for name, inherits, host_class in read_lupin_blocks( lupin / SETTINGS_FILE ):
        print( f"   [{name}]".ljust( 28 ) + f"inherits: {inherits or '-':20s} states {HOST_CLASS}: {host_class or 'no'}" )
    print( "\n== running Lupin servers on this host, and the block each names" )
    servers = read_running_servers()
    for container, block in servers: print( f"   {container:26s} [{block}]" )
    if not servers: print( "   none read (no docker, or no container names a block)" )

    for key, title in ( ( "no_header", "value written only in a block with no header (name, value, place)" ),
                        ( "no_value",  "no value anywhere in the record" ),
                        ( "baseline",  f"value last written under {BASELINE_HEADER}" ) ):
        print( f"\n== {title} ({len( sorted_settings[ key ] )})" )
        for name in sorted_settings[ key ]:
            if name not in values:
                print( f"   {name}" )
                continue
            date, _, _, text, place = get_latest( values[ name ] )
            print( f"   {name:62s} = {clean_value( text )[ :40 ]:40s} {place} ({date})" )

def main( arguments ):
    lupin = pathlib.Path( arguments[ arguments.index( "--lupin" ) + 1 ] ) if "--lupin" in arguments else DEFAULT_LUPIN
    sources         = record_names.get_sources()
    named, _        = record_names.read_names( sources )
    settings        = record_names.sort_names( named, {} )[ "settings" ]
    values, lines   = read_record_lines( sources )
    sorted_settings = sort_settings( settings, values )
    if "--check" in arguments:
        block = arguments[ arguments.index( "--block" ) + 1 ] if "--block" in arguments else TEST_VM_BLOCK
        faults, notes = find_faults( lupin, block, settings, lines )
        for line in build_check_lines( faults, notes, lupin, block, ENFORCED or "--enforce" in arguments ): print( line )
        return 1 if faults and ( ENFORCED or "--enforce" in arguments ) else 0
    print_report( lupin, settings, values, lines, sorted_settings )
    if "--emit" in arguments:
        folder = pathlib.Path( arguments[ arguments.index( "--emit" ) + 1 ] )
        folder.mkdir( parents=True, exist_ok=True )
        block, splainer = build_fragments( settings, values, lines, sorted_settings )
        ( folder / "lupin-app.kernel-fragment.ini" ).write_text( block, encoding="utf-8" )
        ( folder / "lupin-app-splainer.kernel-fragment.ini" ).write_text( splainer, encoding="utf-8" )
        print( f"\nwrote two fragments under {folder}: {sum( 1 for line in block.split( chr( 10 ) ) if line.startswith( 'kernel ' ) )} settings lines, {splainer.count( chr( 10 ) ) - 2} splainer lines" )
    return 0

if __name__ == "__main__":
    sys.exit( main( sys.argv[ 1: ] ) )
