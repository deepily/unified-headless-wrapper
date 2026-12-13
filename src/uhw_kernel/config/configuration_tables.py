"""
Read the kernel's two configuration tables and scalar settings from flat keys.

Each number uses one key with the row first and the quantity last. Model names are normalized, and incomplete or unreadable rows are refused. Nine single-valued keys beside the tables are required and bounded. Three sit under `kernel memory` and six under `kernel context pressure`. Context window rows use `window tokens` and `ceiling tokens`. Memory rows use `reserve bytes`, `cap bytes`, and optional `heap mebibytes`. This module is dependency-free. `pairs` maps every active key to its string value. On ConfigurationManager, pass `{ key: manager.get( key ) for key in manager.get_keys() }`.
"""
import re
from dataclasses import dataclass

CONTEXT_PREFIX     = "kernel context windows"
MEMORY_PREFIX      = "kernel memory"
CONTEXT_QUANTITIES = ( "window tokens", "ceiling tokens" )
MEMORY_REQUIRED    = ( "reserve bytes", "cap bytes" )
MEMORY_OPTIONAL    = ( "heap mebibytes", )
MEMORY_SINGLE_KEYS = ( "notice ratio", "respin ratio", "respin window hours" )     # single-valued keys under the same prefix
PRESSURE_PREFIX    = "kernel context pressure"
PRESSURE_CLASSES   = ( "1m", "200k" )

class ConfigurationError( Exception ):
    """
    A key under one of the two prefixes cannot be read.

    The kernel refuses its start, or the admission on a re-read.
    """
    def __init__( self, key, reason ):
        """
        Initialize the instance with a key, a reason, and a formatted parent message.

        Ensures:
            - self.key and self.reason store the given arguments.
            - The parent initializer receives "{key}: {reason}".

        Raises:
            - nothing
        """
        super().__init__( f"{key}: {reason}" )
        self.key    = key
        self.reason = reason

@dataclass( frozen=True )
class ContextWindow:
    """
    Immutable token limits for a model context window.
    """
    window_tokens  : int
    ceiling_tokens : int

@dataclass( frozen=True )
class EngineMemory:
    """
    Immutable memory limits for an engine.

    Stores the reserved bytes, maximum byte cap, and an optional heap size in mebibytes.
    """
    reserve_bytes  : int
    cap_bytes      : int
    heap_mebibytes : int | None = None

@dataclass( frozen=True )
class MemorySettings:
    """
    Immutable memory threshold and respin window settings.
    """
    notice_ratio        : float
    respin_ratio        : float
    respin_window_hours : int

@dataclass( frozen=True )
class ContextPressure:
    """
    Immutable configuration thresholds for context window pressure.

    The notice_ratio and respin_ratio dictionaries map context size classes such as "1m" and "200k" to ratio thresholds.
    """
    notice_ratio             : dict          # class ("1m", "200k") to ratio
    respin_ratio             : dict
    class_boundary_tokens    : int
    compaction_drop_fraction : float

def normalize_model_name( name ):
    """
    Normalize a model name for use inside a configuration key.

    The persona's own model name stays untouched everywhere else.

    Requires:
        - name is a string

    Ensures:
        - returns name stripped, lowercased, and with each run of whitespace, colons, and equals signs replaced by one hyphen

    Raises:
        - nothing
    """
    return re.sub( r"[:=\s]+", "-", name.strip().lower() )

def build_context_key( engine, model, quantity ):
    """
    Requires:
        - engine and model are strings, quantity one of CONTEXT_QUANTITIES

    Ensures:
        - returns the flat key of one number of one row, the model's name normalized
    """
    return f"{CONTEXT_PREFIX} {engine} {normalize_model_name( model )} {quantity}"

def build_memory_key( engine, quantity ):
    """
    Requires:
        - engine is a string, quantity one of the memory quantities

    Ensures:
        - returns the flat key of one number of one engine's row
    """
    return f"{MEMORY_PREFIX} {engine} {quantity}"

def _select_under( pairs, prefix ):
    """
    Requires:
        - pairs is a dict of every key in force

    Ensures:
        - returns ( key, value ) for each key starting with the prefix and a space, sorted
    """
    return sorted( ( key, value ) for key, value in pairs.items() if key.startswith( prefix + " " ) )

def parse_whole_number( key, value ):
    """
    Requires:
        - value is a string

    Ensures:
        - returns the positive whole number the text spells

    Raises:
        - ConfigurationError naming the key when the text is not one
    """
    if not re.fullmatch( r"[0-9]+", value.strip() ) or int( value ) == 0:
        raise ConfigurationError( key, f"not a positive whole number: {value!r}" )
    return int( value )

def _split_row( key, words, engines, quantities ):
    """
    Split a key's trailing words into row words and a trailing quantity.

    Requires:
        - words holds the key's tokens after its prefix.

    Ensures:
        - returns a tuple of the row words and the two-word quantity.

    Raises:
        - ConfigurationError when words has fewer than three tokens, the quantity is unknown, or the engine is unknown.
    """
    quantity = " ".join( words[ -2: ] )
    if len( words ) < 3 or quantity not in quantities:
        raise ConfigurationError( key, f"not one of the following values [{', '.join( quantities )}]: {quantity!r}" )
    if words[ 0 ] not in engines:
        raise ConfigurationError( key, f"unknown engine {words[ 0 ]!r}" )
    return words[ :-2 ], quantity

def load_context_windows( pairs, engines ):
    """
    Load the context window table from configuration pairs.

    Requires:
        - engines is the kernel's own list of engine names.

    Ensures:
        - Returns a mapping from (engine, model) to ContextWindow for every row under the prefix.

    Raises:
        - ConfigurationError, naming the key, when a quantity or engine is unknown.
        - ConfigurationError, naming the key, when a model name is not one normalized word.
        - ConfigurationError, naming the key, when a value is not a positive whole number.
        - ConfigurationError, naming the key, when a row lacks a quantity or its ceiling exceeds its window.
    """
    cells = {}
    for key, value in _select_under( pairs, CONTEXT_PREFIX ):
        row, quantity = _split_row( key, key[ len( CONTEXT_PREFIX ): ].split(), engines, CONTEXT_QUANTITIES )
        if len( row ) != 2 or row[ 1 ] != normalize_model_name( row[ 1 ] ):
            raise ConfigurationError( key, "the row is one engine and one normalized model name" )
        cells.setdefault( tuple( row ), {} )[ quantity ] = parse_whole_number( key, value )
    table = {}
    for ( engine, model ), found in cells.items():
        for quantity in CONTEXT_QUANTITIES:
            if quantity not in found:
                raise ConfigurationError( build_context_key( engine, model, quantity ), "missing: the row is incomplete" )
        if found[ "ceiling tokens" ] > found[ "window tokens" ]:
            raise ConfigurationError( build_context_key( engine, model, "ceiling tokens" ), "the ceiling is above the window" )
        table[ ( engine, model ) ] = ContextWindow( found[ "window tokens" ], found[ "ceiling tokens" ] )
    return table

def get_context_window( table, engine, model ):
    """
    Look up the context window row for an engine and model.

    Normalizes `model` with `normalize_model_name` before querying `table`.

    Requires:
        - model is the model name from the engine's first report after launch, or `None` before it

    Ensures:
        - returns the matching row, or `None` if unlisted (`pressure.window_unknown`) or if `model` is `None`

    Raises:
        - nothing
    """
    if model is None: return None
    return table.get( ( engine, normalize_model_name( model ) ) )

def load_memory( pairs, engines ):
    """
    Load per-engine memory limits from configuration pairs.

    Ensures:
        - Returns a mapping from each configured engine to its EngineMemory record.
        - Single-valued memory keys under the prefix are skipped.

    Raises:
        - ConfigurationError naming the key when a quantity or engine is unknown.
        - ConfigurationError naming the key when a row does not specify one engine.
        - ConfigurationError naming the key when a value is not a positive whole number.
        - ConfigurationError naming the key when a row lacks its reserve or cap.
        - ConfigurationError naming the key when a reserve exceeds its cap.
    """
    cells = {}
    for key, value in _select_under( pairs, MEMORY_PREFIX ):
        rest = key[ len( MEMORY_PREFIX ): ].strip()
        if rest in MEMORY_SINGLE_KEYS: continue
        row, quantity = _split_row( key, rest.split(), engines, MEMORY_REQUIRED + MEMORY_OPTIONAL )
        if len( row ) != 1:
            raise ConfigurationError( key, "the row is one engine" )
        cells.setdefault( row[ 0 ], {} )[ quantity ] = parse_whole_number( key, value )
    table = {}
    for engine, found in cells.items():
        for quantity in MEMORY_REQUIRED:
            if quantity not in found:
                raise ConfigurationError( build_memory_key( engine, quantity ), "missing: the row is incomplete" )
        if found[ "reserve bytes" ] > found[ "cap bytes" ]:
            raise ConfigurationError( build_memory_key( engine, "reserve bytes" ), "the reserve is above the cap" )
        table[ engine ] = EngineMemory( found[ "reserve bytes" ], found[ "cap bytes" ], found.get( "heap mebibytes" ) )
    return table

def get_engine_memory( table, engine ):
    """
    Return the memory entry for an engine.

    An engine without a row cannot have memory reserved and is not admitted.

    Ensures:
        - returns the table entry for engine

    Raises:
        - ConfigurationError when engine has no row in table
    """
    if engine not in table:
        raise ConfigurationError( build_memory_key( engine, "reserve bytes" ), "missing: the engine has no row" )
    return table[ engine ]

def get_required_value( pairs, key ):
    """
    Raises:
        - ConfigurationError when the key is absent
    """
    if key not in pairs:
        raise ConfigurationError( key, "missing: the key is required" )
    return pairs[ key ]

def check_fraction( name, value, closed ):
    """
    Check that a setting's text is a number in (0, 1] when closed, or (0, 1) when not.

    Ensures:
        - returns the number

    Raises:
        - ConfigurationError naming `name` when the text is not a number or lies outside the range
    """
    try:
        number = float( value )
    except ValueError:
        raise ConfigurationError( name, f"not a number: {value!r}" ) from None
    if not ( 0 < number <= 1 if closed else 0 < number < 1 ):
        raise ConfigurationError( name, f"outside the range above 0 and {'at most' if closed else 'below'} 1: {value!r}" )
    return number

def check_word( name, value, words, shown=None ):
    """
    Check that a setting's text, stripped and lowercased, is one of the allowed words.

    Ensures:
        - returns the stripped, lowercased word

    Raises:
        - ConfigurationError naming `name` when the word is not allowed; the error shows `shown` when given, else `value`
    """
    word = value.strip().lower()
    if word not in words:
        raise ConfigurationError( name, f"not one of the following values [{', '.join( words )}]: {( value if shown is None else shown )!r}" )
    return word

def parse_fraction( pairs, key, closed ):
    """
    Parse a required key's value as a fraction.

    Requires:
        - pairs maps every key in force to its value

    Ensures:
        - returns a number above 0 and at most 1 (closed) or below 1 (not closed)

    Raises:
        - ConfigurationError naming the key when it is missing, not a number, or outside that range
    """
    return check_fraction( key, get_required_value( pairs, key ), closed )

def _check_notice_below_respin( pairs, notice_key, respin_key ):
    """
    Parse notice and respin fractions and verify notice is below respin.

    Ensures:
        - returns ( notice, respin ) as numbers in ( 0, 1 ] with the notice below the respin

    Raises:
        - ConfigurationError naming the key at fault
    """
    notice, respin = parse_fraction( pairs, notice_key, True ), parse_fraction( pairs, respin_key, True )
    if not notice < respin:
        raise ConfigurationError( notice_key, "the notice ratio is not below the respin ratio" )
    return notice, respin

def load_memory_settings( pairs ):
    """
    Load and validate the memory settings from configuration pairs.

    Ensures:
        - Returns a `MemorySettings` populated from the three single-valued `kernel memory ...` keys.
        - All three keys are present and their values are in range.

    Raises:
        - ConfigurationError (naming the key) when a required key is missing.
        - ConfigurationError (naming the key) when a ratio is outside (0, 1] or notice is not below respin.
        - ConfigurationError (naming the key) when the respin window is not a positive whole number of hours.
    """
    notice, respin = _check_notice_below_respin( pairs, f"{MEMORY_PREFIX} notice ratio", f"{MEMORY_PREFIX} respin ratio" )
    key = f"{MEMORY_PREFIX} respin window hours"
    return MemorySettings( notice, respin, parse_whole_number( key, get_required_value( pairs, key ) ) )

def load_context_pressure( pairs ):
    """
    Load and validate the six kernel context pressure settings.

    Ensures:
        - Returns a ContextPressure built from the six `kernel context pressure ...` keys, each present and in range.

    Raises:
        - ConfigurationError, naming the key, when a required key is missing.
        - ConfigurationError, naming the key, when a ratio is outside (0, 1].
        - ConfigurationError, naming the key, when a class notice ratio is not below its respin ratio.
        - ConfigurationError, naming the key, when the class boundary is not a positive whole number.
        - ConfigurationError, naming the key, when the compaction drop fraction is outside (0, 1).
    """
    notice, respin = {}, {}
    for name in PRESSURE_CLASSES:
        notice[ name ], respin[ name ] = _check_notice_below_respin( pairs, f"{PRESSURE_PREFIX} notice ratio {name} class", f"{PRESSURE_PREFIX} respin ratio {name} class" )
    boundary = f"{PRESSURE_PREFIX} class boundary tokens"
    return ContextPressure( notice, respin, parse_whole_number( boundary, get_required_value( pairs, boundary ) ),
                            parse_fraction( pairs, f"{PRESSURE_PREFIX} compaction drop fraction", False ) )

def build_context_lines( rows ):
    """
    Build aligned context configuration lines from model window and ceiling rows.

    Requires:
        - rows is an iterable of (engine, model, window, ceiling) tuples.

    Ensures:
        - Returns aligned file lines, two per row, pairing each context quantity with its value.

    Raises:
        - nothing
    """
    keys = [ ( build_context_key( engine, model, quantity ), value ) for engine, model, window, ceiling in rows for quantity, value in zip( CONTEXT_QUANTITIES, ( window, ceiling ) ) ]
    return _align_lines( keys )

def build_memory_lines( rows ):
    """
    Build aligned memory configuration lines from engine rows.

    Requires:
        - `rows` is an iterable of `(engine, reserve, cap, heap)` tuples where `heap` may be `None`.

    Ensures:
        - Returns aligned configuration lines for the file.
        - Omits the heap line when `heap` is `None`.

    Raises:
        - nothing
    """
    keys = [ ( build_memory_key( engine, quantity ), value ) for engine, reserve, cap, heap in rows for quantity, value in zip( MEMORY_REQUIRED + MEMORY_OPTIONAL, ( reserve, cap, heap ) ) if value is not None ]
    return _align_lines( keys )

def _align_lines( keys ):
    """
    Requires:
        - keys is a non-empty list of ( key, value )

    Ensures:
        - returns "key = value" lines with the equals signs aligned
    """
    width = max( len( key ) for key, _ in keys )
    return [ f"{key.ljust( width )} = {value}" for key, value in keys ]
