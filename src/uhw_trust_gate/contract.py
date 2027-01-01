"""
The trust gate's side of the reader contract, `trust-gate.contract-1`, revision 2.

Revision 1 is TG-Decision-7; revision 2 is TG-Decision-9, the rules' seam, worded as its spec's amendment says.
Taken from the reference module in the contract's spec, Section 10
(`src/rnd/v0.0.1/trust-gate/specs/2026.12.13-the-reader-contract-spec.md`). It holds the records, the
refusal, the default approval key and the check against the contract file. Revision 2 adds `Act.folder`, the record
`RuleMatch` and the function `match_acts`. Its source is the rules' seam's spec, Section 11:
`src/rnd/v0.0.1/trust-gate/specs/2026.12.14-the-rules-seam-spec.md`.

Revision 5 adds `rendered_places` to both records, and the function `match_file_call`. Its sources are the amendments
"the file rule" of the rules' seam's spec and "the places the kernel rendered" of the box's lists' spec.

`match_acts` itself is the second stage's. The reference module's kernel side is the
kernel builder's and is not repeated here. That side guards a reader, chooses readers, logs a disagreement
and composes the launch line.
"""
import os
from dataclasses import dataclass, fields

CONTRACT         = "trust-gate.contract-1"
REVISION         = 5
READER_SETTING   = "kernel gate reader"
READER_VALUES    = ( "strings", "observe", "acts" )
READER_MODES     = { "strings": ( "strings", None ), "observe": ( "strings", "acts" ), "acts": ( "acts", "strings" ) }
BOX_SETTING      = "kernel gate box enabled"
BOX_VALUES       = [ "false", "true" ]
SHARED_SETTING   = "kernel gate box shared writable folders"     # revision 4: absolute folders, separated by commas
FUNCTION_NAMES   = [ "build_boxed_line", "build_general_key", "match_acts", "match_file_call", "read_acts" ]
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
    folder    : object = None   # str or None: the folder it runs in, absolute, after any cd the reader followed; None when the reader cannot name it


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
    key_file           : str        # the value of `kernel lupin key file`, as written in the setting: the key-file rule's tenth pattern (revision 3)
    rendered_places    : tuple = ()     # what the kernel rendered into the worktree before this launch, absolute; the kernel's own list (revision 5)


@dataclass( frozen=True )
class BoxFacts:
    """What the kernel knows at launch that the box is built from."""
    worktree           : str
    main_checkout      : str
    engine_state       : str
    home               : str
    key_file           : str
    other_engine_state : tuple = ()     # the engine's other state folders, absolute; empty for none (revision 4)
    persona_folder     : str   = ""     # the persona's own state folder under the kernel's; empty for none (revision 4)
    shared_folders     : tuple = ()     # the folders the shared-writable setting names on this host; empty for none (revision 4)
    rendered_places    : tuple = ()     # the same list as in `PersonaBounds`: each a file or a folder directly inside the worktree (revision 5)


@dataclass( frozen=True )
class RuleMatch:
    """One rule of the trust gate that matched; `match_acts` returns a list of these."""
    rule : str              # the name of the rule that matched
    mode : str              # enforce, ask or observe, as the rule's own ruling set it
    text : str              # the reason, as the rule words it
    key  : object = None    # tuple or None: an ask rule's approval key, whose first item is the rule's name; None for the other modes


class BoxRefused( Exception ):
    """The box cannot be built; the text says why."""


RECORDS = { "Act": Act, "RuleMatch": RuleMatch, "PersonaBounds": PersonaBounds, "BoxFacts": BoxFacts }

# Each field's type as the contract file words it; the amendment of 2026-12-14 (night) asks each side's test to check it.
FIELD_TYPES = {
    "Act"           : [ "str", "tuple", "tuple", "tuple", "tuple", "str", "str or None" ],
    "RuleMatch"     : [ "str", "str", "str", "tuple or None" ],
    "PersonaBounds" : [ "str", "str", "str", "str", "str", "function", "function", "str", "tuple of str" ],
    "BoxFacts"      : [ "str", "str", "str", "str", "str", "tuple of str", "str", "tuple of str", "tuple of str" ],
}


def normalize_path( path ):
    """
    Return a path normalised as the host reads it.

    Requires:
        - path is a word

    Ensures:
        - what `os.path.normpath` returns, with exactly two leading slashes made one: Linux reads `//a` as `/a`

    Raises:
        - nothing
    """
    path = os.path.normpath( path )
    return path[ 1: ] if path.startswith( "//" ) else path


def build_opaque_act( line, reason, folder=None ):
    """
    Return the one act that stands for a whole line the reader could not read.

    Requires:
        - line is the whole command line; reason is a reason in words, or empty
        - folder is the folder the reader was given; it defaults to None so that two-argument calls still build (the stage-1 plan, the row that brings the contract to revision 2)

    Ensures:
        - the act's text is the line; it has no words, programs, targets or redirects
        - its reason is never empty
        - its folder is the folder the reader was given (the rules' seam's spec, its amendment)

    Raises:
        - nothing
    """
    return Act( line, (), (), opaque=reason or "the reader failed", folder=folder )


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
        - each difference is named in words: the revision, a record's fields or their types, a setting, the functions

    Raises:
        - nothing
    """
    found = []
    if ( document.get( "contract" ), document.get( "revision" ) ) != ( CONTRACT, REVISION ): found.append( "contract or revision" )
    for name, record in RECORDS.items():
        written = [ item[ "name" ] for item in document.get( "records", {} ).get( name, {} ).get( "fields", [] ) ]
        if written != [ item.name for item in fields( record ) ]: found.append( f"fields of {name}" )
        typed = [ item[ "type" ] for item in document.get( "records", {} ).get( name, {} ).get( "fields", [] ) ]
        if written == [ item.name for item in fields( record ) ] and typed != FIELD_TYPES[ name ]: found.append( f"types of {name}" )
    reader = document.get( "settings", {} ).get( READER_SETTING, {} )
    if tuple( reader.get( "values", () ) ) != READER_VALUES or reader.get( "default" ) != "strings": found.append( READER_SETTING )
    modes = { value: ( mode.get( "decides" ), mode.get( "witness" ) ) for value, mode in reader.get( "modes", {} ).items() }
    if modes != READER_MODES: found.append( "reader modes" )
    box = document.get( "settings", {} ).get( BOX_SETTING, {} )
    if box.get( "values" ) != BOX_VALUES or box.get( "default" ) != "false": found.append( BOX_SETTING )
    shared = document.get( "settings", {} ).get( SHARED_SETTING )
    if shared is None or shared.get( "default" ) != "": found.append( SHARED_SETTING )
    if sorted( document.get( "functions", {} ) ) != FUNCTION_NAMES: found.append( "functions" )
    if document.get( "functions", {} ).get( "read_acts", {} ).get( "inputs" ) != READ_ACTS_INPUTS: found.append( "inputs of read_acts" )
    return found
