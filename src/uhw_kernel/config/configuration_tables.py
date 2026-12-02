"""
configuration_tables.py: the kernel's two configuration tables, read from flat keys.

Ruled 2026-11-16 (rows 57 and 59 of "Outstanding actions", under D62 part 10): one key per number, the row first and
the quantity last, the model's name normalized, and a refusal for any row that is incomplete or unreadable. The nine
single-valued keys beside the tables (three `kernel memory ...`, six `kernel context pressure ...`) are required and bounded.

    kernel context windows <engine> <model> window tokens   = 1000000
    kernel context windows <engine> <model> ceiling tokens  = 256000
    kernel memory <engine> reserve bytes                    = 2147483648
    kernel memory <engine> cap bytes                        = 8589934592
    kernel memory <engine> heap mebibytes                   = 6144          (optional)

Dependency-free. `pairs` is every key in force with its value, as strings: on lupin's ConfigurationManager,
`{ key: manager.get( key ) for key in manager.get_keys() }`.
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
    """A key under one of the two prefixes cannot be read. The kernel refuses its start, or the admission on a re-read."""
    def __init__( self, key, reason ):
        super().__init__( f"{key}: {reason}" )
        self.key    = key
        self.reason = reason

@dataclass( frozen=True )
class ContextWindow:
    window_tokens  : int
    ceiling_tokens : int

@dataclass( frozen=True )
class EngineMemory:
    reserve_bytes  : int
    cap_bytes      : int
    heap_mebibytes : int | None = None

@dataclass( frozen=True )
class MemorySettings:
    notice_ratio        : float
    respin_ratio        : float
    respin_window_hours : int

@dataclass( frozen=True )
class ContextPressure:
    notice_ratio             : dict          # class ("1m", "200k") to ratio
    respin_ratio             : dict
    class_boundary_tokens    : int
    compaction_drop_fraction : float

def normalize_model_name( name ):
    """
    Ensures: the form of a model's name inside a key: lowercase, a hyphen for each colon, each equals sign and
    each run of spaces. The persona's own model name is untouched everywhere else.
    """
    name = name.strip().lower()
    name = re.sub( r"\s+", "-", name )
    return name.replace( ":", "-" ).replace( "=", "-" )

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
    """Requires: words is the key after its prefix and before nothing. Ensures: ( row words, quantity ), or a refusal."""
    quantity = " ".join( words[ -2: ] )
    if len( words ) < 3 or quantity not in quantities:
        raise ConfigurationError( key, f"not one of the following values [{', '.join( quantities )}]: {quantity!r}" )
    if words[ 0 ] not in engines:
        raise ConfigurationError( key, f"unknown engine {words[ 0 ]!r}" )
    return words[ :-2 ], quantity

def load_context_windows( pairs, engines ):
    """
    Requires: engines is the kernel's own list of engine names.
    Ensures: { ( engine, model ): ContextWindow } for every row under the prefix.
    Raises: ConfigurationError, naming the key, for an unknown quantity or engine, a model's name that is not
            one normalized word, a value that is not a positive whole number, a row lacking either quantity,
            or a ceiling above its window.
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
    """Ensures: the row, or None for a model the table does not list (`pressure.window_unknown`, Pressure-4)."""
    return table.get( ( engine, normalize_model_name( model ) ) )

def load_memory( pairs, engines ):
    """
    Ensures: { engine: EngineMemory } for every engine with keys under the prefix; the single-valued keys are passed over.
    Raises: ConfigurationError, naming the key, for an unknown quantity or engine, a value that is not a positive
            whole number, a row lacking its reserve or its cap, or a reserve above its cap.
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
    """Raises: ConfigurationError for an engine with no row: nothing can be reserved for it, so it is not admitted."""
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

def _parse_fraction( pairs, key, closed ):
    """Ensures: a number above 0 and at most 1 (closed) or below 1 (not closed)."""
    value = get_required_value( pairs, key )
    try:
        number = float( value )
    except ValueError:
        raise ConfigurationError( key, f"not a number: {value!r}" ) from None
    if not ( 0 < number <= 1 if closed else 0 < number < 1 ):
        raise ConfigurationError( key, f"outside the range above 0 and {'at most' if closed else 'below'} 1: {value!r}" )
    return number

def _check_notice_below_respin( pairs, notice_key, respin_key ):
    """
    Ensures:
        - returns ( notice, respin ) as numbers in ( 0, 1 ] with the notice below the respin

    Raises:
        - ConfigurationError naming the key at fault
    """
    notice, respin = _parse_fraction( pairs, notice_key, True ), _parse_fraction( pairs, respin_key, True )
    if not notice < respin:
        raise ConfigurationError( notice_key, "the notice ratio is not below the respin ratio" )
    return notice, respin

def load_memory_settings( pairs ):
    """
    Ensures: the three single-valued `kernel memory ...` keys, each present and in range.
    Raises: ConfigurationError, naming the key, for a missing key, a ratio outside ( 0, 1 ], a notice ratio not below
            the respin ratio, or a window that is not a positive whole number of hours.
    """
    notice, respin = _check_notice_below_respin( pairs, f"{MEMORY_PREFIX} notice ratio", f"{MEMORY_PREFIX} respin ratio" )
    key = f"{MEMORY_PREFIX} respin window hours"
    return MemorySettings( notice, respin, parse_whole_number( key, get_required_value( pairs, key ) ) )

def load_context_pressure( pairs ):
    """
    Ensures: the six `kernel context pressure ...` keys, each present and in range.
    Raises: ConfigurationError, naming the key, for a missing key, a ratio outside ( 0, 1 ], a class whose notice ratio
            is not below its respin ratio, a boundary that is not a positive whole number, or a drop fraction outside ( 0, 1 ).
    """
    notice, respin = {}, {}
    for name in PRESSURE_CLASSES:
        notice[ name ], respin[ name ] = _check_notice_below_respin( pairs, f"{PRESSURE_PREFIX} notice ratio {name} class", f"{PRESSURE_PREFIX} respin ratio {name} class" )
    boundary = f"{PRESSURE_PREFIX} class boundary tokens"
    return ContextPressure( notice, respin, parse_whole_number( boundary, get_required_value( pairs, boundary ) ),
                            _parse_fraction( pairs, f"{PRESSURE_PREFIX} compaction drop fraction", False ) )

def build_context_lines( rows ):
    """Requires: rows of ( engine, model, window, ceiling ). Ensures: the file's lines, two per row, aligned."""
    keys = [ ( build_context_key( engine, model, quantity ), value ) for engine, model, window, ceiling in rows for quantity, value in zip( CONTEXT_QUANTITIES, ( window, ceiling ) ) ]
    return _align_lines( keys )

def build_memory_lines( rows ):
    """Requires: rows of ( engine, reserve, cap, heap or None ). Ensures: the file's lines; no line for an absent heap."""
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
