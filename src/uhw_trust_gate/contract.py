"""
The trust gate's side of the reader contract, `trust-gate.contract-1`, revision 1 (TG-Decision-7).

Taken from the reference module in the contract's spec, Section 10
(`src/rnd/v0.0.1/trust-gate/specs/2026.12.13-the-reader-contract-spec.md`). It holds the three records, the
refusal, the default approval key and the check against the contract file. The reference module's kernel-side
behaviour (guarding a reader, choosing readers, logging a disagreement, composing the launch line) is the
kernel builder's and is not repeated here.
"""
from dataclasses import dataclass, fields

CONTRACT         = "trust-gate.contract-1"
REVISION         = 1
READER_SETTING   = "kernel gate reader"
READER_VALUES    = ( "strings", "observe", "acts" )
READER_MODES     = { "strings": ( "strings", None ), "observe": ( "strings", "acts" ), "acts": ( "acts", "strings" ) }
BOX_SETTING      = "kernel gate box enabled"
BOX_VALUES       = [ "false", "true" ]
FUNCTION_NAMES   = [ "build_boxed_line", "build_general_key", "read_acts" ]
READ_ACTS_INPUTS = [ "line", "folder", "home" ]


@dataclass( frozen=True )
class Act:
    """One thing a command line does, as either reader gives it."""
    text      : str             # the command as a rule reads it today: one judged part
    words     : tuple           # its words, quotes removed; None for a word unknown until run time
    programs  : tuple           # the programs it may run, by last path part; exactly one, or none when opaque
    targets   : tuple = ()      # the paths it names, absolute, against the folder it runs in
    redirects : tuple = ()      # the files it reads or writes by redirection
    opaque    : str   = ""      # why the reader cannot see what runs; empty when it can


@dataclass( frozen=True )
class PersonaBounds:
    """What a persona may touch, as the kernel hands it over for one call."""
    persona_id         : str
    role               : str
    worktree           : str
    main_checkout      : str
    home               : str
    list_own_processes : object     # () returns process numbers, or None where the host makes no memory scope
    find_branch        : object     # () returns the branch, or None while the worktree is detached


@dataclass( frozen=True )
class BoxFacts:
    """What the kernel knows at launch that the box is built from."""
    worktree      : str
    main_checkout : str
    engine_state  : str
    home          : str
    key_file      : str


class BoxRefused( Exception ):
    """The box cannot be built; the text says why."""


RECORDS = { "Act": Act, "PersonaBounds": PersonaBounds, "BoxFacts": BoxFacts }


def build_opaque_act( line, reason ):
    """
    Return the one act that stands for a whole line the reader could not read.

    Requires:
        - line is the whole command line; reason is a reason in words, or empty

    Ensures:
        - the act's text is the line; it has no words, programs, targets or redirects
        - its reason is never empty

    Raises:
        - nothing
    """
    return Act( line, (), (), opaque=reason or "the reader failed" )


def build_general_key( act ):
    """
    Return the default approval key of an act, for a rule that defines no key of its own.

    Requires:
        - act is an `Act`

    Ensures:
        - ( "act", program, options sorted, targets or else plain words ): `-rf`, `-fr` and `-r -f` are one key
        - an opaque act is keyed on its text: ( "opaque", text ) (ruled 2026-12-13, trust-gate row 7)
        - it knows no program's synonyms: `-f` and `--force` are two keys

    Raises:
        - nothing
    """
    if act.opaque or not act.programs: return ( "opaque", act.text )
    rest    = [ word for word in act.words[ 1 : ] if word is not None ]
    options = { word for word in rest if word.startswith( "--" ) } | { "-" + letter for word in rest if word.startswith( "-" ) and not word.startswith( "--" ) for letter in word[ 1 : ] }
    plain   = tuple( word for word in rest if not word.startswith( "-" ) )
    return ( "act", act.programs[ 0 ], tuple( sorted( options ) ), tuple( act.targets ) or plain )


def list_contract_differences( document ):
    """
    Return every way this module differs from the contract file's document; empty when it agrees.

    Requires:
        - document is the parsed contract file, a dict

    Ensures:
        - each difference is named in words: the revision, a record's fields, a setting, the functions

    Raises:
        - nothing
    """
    found = []
    if ( document.get( "contract" ), document.get( "revision" ) ) != ( CONTRACT, REVISION ): found.append( "contract or revision" )
    for name, record in RECORDS.items():
        written = [ item[ "name" ] for item in document.get( "records", {} ).get( name, {} ).get( "fields", [] ) ]
        if written != [ item.name for item in fields( record ) ]: found.append( f"fields of {name}" )
    reader = document.get( "settings", {} ).get( READER_SETTING, {} )
    if tuple( reader.get( "values", () ) ) != READER_VALUES or reader.get( "default" ) != "strings": found.append( READER_SETTING )
    modes = { value: ( mode.get( "decides" ), mode.get( "witness" ) ) for value, mode in reader.get( "modes", {} ).items() }
    if modes != READER_MODES: found.append( "reader modes" )
    box = document.get( "settings", {} ).get( BOX_SETTING, {} )
    if box.get( "values" ) != BOX_VALUES or box.get( "default" ) != "false": found.append( BOX_SETTING )
    if sorted( document.get( "functions", {} ) ) != FUNCTION_NAMES: found.append( "functions" )
    if document.get( "functions", {} ).get( "read_acts", {} ).get( "inputs" ) != READ_ACTS_INPUTS: found.append( "inputs of read_acts" )
    return found
