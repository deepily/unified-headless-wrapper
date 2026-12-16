"""
The kernel's call site of the contract `trust-gate.contract-1`, revision 4.

It holds the kernel's own copy of the contract's records and the check of them against the contract file. The kernel imports nothing from the trust gate for a record.
Its source is the reader contract's spec, Section 10, and the rules' seam's spec, Section 12.
"""
import dataclasses
import inspect
from dataclasses import dataclass
from typing import Callable, Optional

CONTRACT, REVISION = "trust-gate.contract-1", 4

READER_SETTING                = "kernel gate reader"
BOX_SETTING                   = "kernel gate box enabled"
SHARED_FOLDERS_SETTING        = "kernel gate box shared writable folders"
CAP_SETTING                   = "kernel gate command line maximum bytes"     # the kernel's own, not the contract's
STRINGS, OBSERVING, ACTS      = "strings", "observe", "acts"
READER_VALUES                 = ( STRINGS, OBSERVING, ACTS )
READER_MODES                  = { STRINGS: ( STRINGS, None ), OBSERVING: ( STRINGS, ACTS ), ACTS: ( ACTS, STRINGS ) }

READ_ACTS, MATCH_ACTS         = "read_acts", "match_acts"
FUNCTION_NAMES                = ( "build_boxed_line", "build_general_key", MATCH_ACTS, READ_ACTS )
CALLED_INPUTS                 = { MATCH_ACTS : ( "acts", "bounds" ), "build_boxed_line" : ( "engine_line", "facts" ) }     # as the kernel calls them


@dataclass( frozen=True )
class Act:
    """One thing a command line does, as either reader gives it; every field is required."""
    text      : str              # the command as a rule reads it today: one judged part
    words     : tuple            # its words, quotes removed; None for a word unknown until run time
    programs  : tuple            # the programs it may run, by last path part
    targets   : tuple            # the paths it names; the string reader gives none
    redirects : tuple            # the files it reads or writes by redirection; the string reader gives none
    opaque    : str              # why the reader cannot see what runs; empty when it can
    folder    : Optional[ str ]  # the folder it runs in; None when the reader cannot name it


@dataclass( frozen=True )
class RuleMatch:
    """One rule of the trust gate that matched."""
    rule : str
    mode : str
    text : str
    key  : Optional[ tuple ]


@dataclass( frozen=True )
class PersonaBounds:
    """What a persona may touch, as the kernel hands it over for one call."""
    persona_id         : str
    role               : str
    worktree           : str
    main_checkout      : str
    home               : str
    list_own_processes : Callable     # () returns process numbers, or None where the host makes no memory scope
    find_branch        : Callable     # () returns the branch, or None while the worktree is detached
    key_file           : str          # `kernel lupin key file`, as written


@dataclass( frozen=True )
class BoxFacts:
    """What the kernel knows at launch that the box is built from."""
    worktree           : str
    main_checkout      : str
    engine_state       : str
    home               : str
    key_file           : str
    other_engine_state : tuple[ str, ... ] = ()
    persona_folder     : str               = ""
    shared_folders     : tuple[ str, ... ] = ()


RECORDS = { "Act": Act, "RuleMatch": RuleMatch, "PersonaBounds": PersonaBounds, "BoxFacts": BoxFacts }

# The one mapping from a record's annotation to the words the contract file types a field with.
TYPE_WORDS = ( ( str, "str" ), ( Optional[ str ], "str or None" ), ( tuple, "tuple" ), ( Optional[ tuple ], "tuple or None" ),
               ( tuple[ str, ... ], "tuple of str" ), ( Callable, "function" ) )


def read_type_word( annotation ):
    """
    Return the contract file's word for a field's annotation, or None outside the mapping.

    Raises:
        - nothing
    """
    return next( ( word for known, word in TYPE_WORDS if annotation == known ), None )


def list_record_differences( document, records ):
    """
    Return the differences between the kernel's records and the contract file's.

    Requires:
        - document is the parsed contract file; records maps a record's name to its dataclass.

    Ensures:
        - Names `fields of <record>` for other names or another order, and `type of <record>.<field>` for another type, or an annotation outside the mapping.

    Raises:
        - nothing
    """
    found = []
    for name, record in records.items():
        written = document.get( "records", {} ).get( name, {} ).get( "fields", [] )
        kept    = dataclasses.fields( record )
        if [ item[ "name" ] for item in written ] != [ item.name for item in kept ]:
            found.append( f"fields of {name}" )
            continue
        for item, field in zip( written, kept ):
            if read_type_word( field.type ) != item[ "type" ]: found.append( f"type of {name}.{field.name}" )
    return found


def list_contract_differences( document, records=RECORDS, settings=(), defaults=None, read_acts=None ):
    """
    Return every way the kernel differs from the contract file; empty when it agrees.

    Requires:
        - document is the parsed contract file.
        - settings holds the kernel's `Setting` entries; defaults maps a setting's name to its baseline text; both are empty or None where the settings are not checked.
        - read_acts is the kernel's `read_acts`, or None where its signature is not checked.

    Ensures:
        - Each difference is named in words: the revision, a record's fields or types, a setting, the functions, the inputs.

    Raises:
        - nothing
    """
    found = []
    if ( document.get( "contract" ), document.get( "revision" ) ) != ( CONTRACT, REVISION ): found.append( "contract or revision" )
    found.extend( list_record_differences( document, records ) )
    functions = document.get( "functions", {} )
    if sorted( functions ) != sorted( FUNCTION_NAMES ): found.append( "functions" )
    if read_acts is not None and functions.get( READ_ACTS, {} ).get( "inputs" ) != list( inspect.signature( read_acts ).parameters ): found.append( f"inputs of {READ_ACTS}" )
    for name, inputs in CALLED_INPUTS.items():
        if functions.get( name, {} ).get( "inputs" ) != list( inputs ): found.append( f"inputs of {name}" )
    if settings: found.extend( list_setting_differences( document, settings, defaults or {} ) )
    return found


def list_setting_differences( document, settings, defaults ):
    """
    Return the differences between the kernel's settings and the contract file's.

    Requires:
        - settings holds the kernel's `Setting` entries; defaults maps a setting's name to its baseline text.

    Ensures:
        - `values of <setting>` where a closed list of values differs from the entry's words (a switch is `false`, `true`), or a
          free value's entry is not a list of folders; `default of <setting>` where the baseline differs from the file.
        - The reader's modes are checked against `READER_MODES`.

    Raises:
        - nothing
    """
    entries, written, found = { entry.name : entry for entry in settings }, document.get( "settings", {} ), []
    for name in ( READER_SETTING, BOX_SETTING, SHARED_FOLDERS_SETTING ):
        item, entry = written.get( name, {} ), entries.get( name )
        values      = item.get( "values" )
        if entry is None: agrees = False
        elif entry.kind == "switch": agrees = values == [ "false", "true" ]
        elif entry.kind == "word": agrees = values == list( entry.words )
        else: agrees = entry.kind == "folders" and values == "absolute folders, separated by commas"
        if not agrees: found.append( f"values of {name}" )
        if name not in defaults or defaults[ name ] != item.get( "default" ): found.append( f"default of {name}" )
    modes = { value : ( mode.get( "decides" ), mode.get( "witness" ) ) for value, mode in written.get( READER_SETTING, {} ).get( "modes", {} ).items() }
    if modes != READER_MODES: found.append( "reader modes" )
    return found


def build_opaque_act( line, reason, folder ):
    """
    Return the one act that stands for a whole line the reader could not read.

    Ensures:
        - The act's text is the line; it has no words, programs, targets or redirects; its reason is never empty.
        - Its folder is the folder the reader was given.

    Raises:
        - nothing
    """
    return Act( line, (), (), (), (), reason or "the reader failed", folder )
