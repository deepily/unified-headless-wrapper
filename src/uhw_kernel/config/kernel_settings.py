"""
Validate the kernel's required, bounded settings read once at startup.

Every setting in `SETTINGS` is required and holds no default in this module. Values live in Lupin's settings file, with `kernel host class` set per host block. Missing, blank, or out-of-bounds values raise `ConfigurationError(key, reason)`; a `folders` setting alone may be blank, for none. Settings are checked in `SETTINGS` order, reporting the first failure. Cross-setting relations are checked after every single setting passes. Callers pair each error with the setting's splainer line via `configuration_splainer.build_refusal_text`.

The `pairs` mapping holds each setting's text from Lupin's ConfigurationManager. Worktree paths expand `~` and must be absolute. Payload kind lists reject duplicates and empty entries. Tables, re-read settings, sign-in, quota, Lupin connection, and grant settings live in other modules.
"""
import os
import re
from dataclasses import dataclass
from types import MappingProxyType

from uhw_kernel.caller_word import UNREACHABLE_SETTING, find_refused_pair
from uhw_kernel.config.configuration_tables import ConfigurationError, check_fraction, check_word
from uhw_kernel.gate_reader import BOX_SETTING, CAP_SETTING, READER_SETTING, READER_VALUES, SHARED_FOLDERS_SETTING
from uhw_kernel.socket_sign_in import SECTION_FORM, SETTING as SIGN_IN_SECTION

HOST_CLASS            = "kernel host class"
HOST_CLASSES          = ( "development", "test", "production" )
SAFEGUARDED_CLASSES   = ( "production", )                     # the classes that require every safeguard
KNOWN_PAYLOAD_KINDS   = ( "dm_grade", )
PRIORITIES            = ( "low", "medium", "high", "urgent" )
MESSAGE_LIMIT_CEILING = 1048576                                # the log's bound on one record, in bytes
POST_TIMEOUT          = "kernel lupin post timeout seconds"    # the shared sender's time limit for every post (row 222)

WHOLE_NUMBER = re.compile( r"[0-9]+" )

@dataclass( frozen=True )
class Setting:
    """
    One required setting.

    Supported kinds are whole, ratio, switch, word, path, sentence, kinds, section, and folders.
    """
    name  : str
    kind  : str
    least : int   = None      # whole: the smallest value allowed
    most  : int   = None      # whole: the largest value allowed, None for no limit
    words : tuple = ()        # word: the values allowed, lowercase
    closed: bool  = True      # ratio: True for above 0 and at most 1, False for above 0 and below 1

def describe_whole( name, least, most=None ):
    """
    Requires:
        - least is a whole number, most a whole number or None

    Ensures:
        - returns a Setting of kind whole
    """
    return Setting( name, "whole", least=least, most=most )

def describe_switch( name ):
    """
    Ensures:
        - returns a Setting of kind switch: true or false
    """
    return Setting( name, "switch" )

def describe_word( name, *words ):
    """
    Requires:
        - words are lowercase

    Ensures:
        - returns a Setting of kind word
    """
    return Setting( name, "word", words=words )


SETTINGS = (
    # the session and the voice
    describe_word(   "kernel engine update policy", "trust", "vet" ),
    describe_whole(  "kernel watch held turn seconds", 1 ),
    describe_whole(  "kernel interrupt exit seconds", 5, 180 ),
    describe_whole(  "kernel launch opening seconds", 1 ),                 # added 2026-11-29 (row 156): fifty-one settings
    describe_word(   "kernel voice out documents", "write", "upload", "off", "auto" ),
    describe_whole(  "kernel voice out abstract spill characters", 1 ),
    describe_whole(  POST_TIMEOUT, 1, 60 ),                              # added 2026-12-02 (row 222): fifty-two settings
    Setting(         SIGN_IN_SECTION, "section" ),                       # added 2026-12-04 (row 210): fifty-three settings
    # the log
    describe_whole(  "kernel log segment max megabytes", 1 ),
    describe_whole(  "kernel log retain minutes", 1 ),
    describe_whole(  "kernel log persona max megabytes", 1 ),
    describe_whole(  "kernel log frame max kilobytes", 1 ),
    describe_whole(  "kernel log stderr lines per minute", 1 ),
    # the fleet
    Setting(         "kernel fleet worktree root", "path" ),
    describe_whole(  "kernel fleet gate claim seconds", 1 ),
    describe_whole(  "kernel fleet idle hibernate minutes", 0 ),
    describe_whole(  "kernel fleet idle advise hours", 1 ),
    describe_whole(  "kernel fleet kept tree sweep hours", 1 ),
    # the host
    describe_word(   HOST_CLASS, *HOST_CLASSES ),
    Setting(         "kernel host pressure ratio", "ratio", closed=True ),
    Setting(         "kernel host pressure rearm", "ratio", closed=False ),
    describe_whole(  "kernel host memory sample seconds", 1 ),
    describe_whole(  "kernel host memory log minutes", 1 ),
    describe_whole(  "kernel host idle hibernate minutes under pressure", 1 ),
    # the kernel's lifecycle
    describe_whole(  "kernel stop drain seconds", 0 ),
    describe_whole(  "kernel stop grace seconds", 1 ),
    describe_whole(  "kernel crash loop count", 1 ),
    describe_whole(  "kernel crash loop minutes", 1 ),
    describe_whole(  "kernel gate retry seconds", 0 ),
    describe_word(   UNREACHABLE_SETTING, "deny", "allow" ),             # added 2026-12-11 (L10, decision 34): fifty-four settings
    # the trust gate's call site: fifty-eight settings
    describe_word(   READER_SETTING, *READER_VALUES ),
    describe_switch( BOX_SETTING ),
    describe_whole(  CAP_SETTING, 1024 ),
    Setting(         SHARED_FOLDERS_SETTING, "folders" ),                # revision 4: blank names no folder
    describe_whole(  "kernel memento verify max age hours", 1 ),
    describe_whole(  "kernel archive retention days", 1 ),
    describe_switch( "kernel job memento verify enabled" ),
    describe_switch( "kernel job archive sweep enabled" ),
    # the end of a turn
    describe_switch( "kernel turn end pokes" ),
    describe_whole(  "kernel turn end poke cap", 1 ),
    describe_whole(  "kernel turn end recheck seconds", 1 ),
    describe_whole(  "kernel turn end stalled after pokes", 1 ),
    describe_whole(  "kernel turn end verify after seconds", 0 ),
    describe_whole(  "kernel turn end hold max seconds", 1 ),
    describe_switch( "kernel turn end idle card" ),
    describe_switch( "kernel turn end goal line" ),
    Setting(         "kernel turn end goal line manager", "sentence" ),
    Setting(         "kernel turn end goal line worker", "sentence" ),
    Setting(         "kernel turn end goal line default", "sentence" ),
    # the inbox
    describe_switch( "kernel inbox grade dms" ),
    Setting(         "kernel inbox admitted payload kinds", "kinds" ),
    describe_word(   "kernel inbox broadcast result priority", *PRIORITIES ),
    # the control API
    describe_whole(  "kernel accept seconds", 1 ),
    describe_whole(  "kernel client retry seconds", 0 ),
    describe_whole(  "kernel idempotency minutes", 1 ),
    describe_whole(  "kernel interrupt hold seconds", 0 ),
    describe_whole(  "kernel upgrade respin spacing seconds", 0 ),
    describe_whole(  "kernel respin timeout seconds", 1 ),
    describe_whole(  "kernel message limit bytes", 1, MESSAGE_LIMIT_CEILING ),
)

def get_present_value( pairs, key ):
    """
    Return the stripped text for a required setting.

    Ensures:
        - Returns the setting's text, stripped of surrounding whitespace.

    Raises:
        - ConfigurationError when the setting is absent or blank.
    """
    if key not in pairs:
        raise ConfigurationError( key, "missing: the key is required" )
    value = str( pairs[ key ] ).strip()
    if value == "":
        raise ConfigurationError( key, "blank: the key is required" )
    return value

def parse_folders( setting, value ):
    """
    Read a list of folders, separated by commas; a blank value names none.

    Ensures:
        - returns a tuple of full paths, `~` expanded, in the order written

    Raises:
        - ConfigurationError naming the setting for an empty item or a folder that is not a full path
    """
    if value == "": return ()
    folders = []
    for item in ( part.strip() for part in value.split( "," ) ):
        if item == "":
            raise ConfigurationError( setting.name, f"an empty folder in the list: {value!r}" )
        folders.append( parse_path( setting, item ) )
    return tuple( folders )

def read_shared_folders( pairs ):
    """
    Return the folders `kernel gate box shared writable folders` names.

    Requires:
        - pairs maps every key in force to its value

    Ensures:
        - returns a tuple of full paths, `~` expanded, in the order written; a blank value gives the empty tuple

    Raises:
        - ConfigurationError naming the setting when it is absent, or holds an empty item or a folder that is not a full path
    """
    setting = next( item for item in SETTINGS if item.name == SHARED_FOLDERS_SETTING )
    blank   = setting.name in pairs and str( pairs[ setting.name ] ).strip() == ""
    return parse_folders( setting, "" if blank else get_present_value( pairs, setting.name ) )

def parse_whole( setting, value ):
    """
    Requires:
        - value is the setting's text, stripped

    Ensures:
        - returns the whole number within the setting's bounds

    Raises:
        - ConfigurationError naming the setting
    """
    if not WHOLE_NUMBER.fullmatch( value ):
        raise ConfigurationError( setting.name, f"not a whole number: {value!r}" )
    number = int( value )
    if number < setting.least:
        raise ConfigurationError( setting.name, f"below {setting.least}: {value!r}" )
    if setting.most is not None and number > setting.most:
        raise ConfigurationError( setting.name, f"above {setting.most}: {value!r}" )
    return number

def parse_ratio( setting, value ):
    """
    Ensures:
        - returns a number above 0 and at most 1 (closed) or below 1 (not closed)

    Raises:
        - ConfigurationError naming the setting
    """
    return check_fraction( setting.name, value, setting.closed )

def parse_switch( setting, value ):
    """
    Parse a boolean switch setting, rejecting values other than true or false.

    Lupin's own reader treats any word other than `true` as false without raising an error. The kernel rejects all other values.

    Requires:
        - `value` is a string, already trimmed of surrounding white space when it arrives (its one caller passes it so).
        - `setting` has a `name` attribute.

    Ensures:
        - Returns `True` when `value.lower()` is `"true"`, and `False` when it is `"false"`.

    Raises:
        - `ConfigurationError` when `value.lower()` is neither `"true"` nor `"false"`.
    """
    return check_word( setting.name, value, ( "true", "false" ) ) == "true"

def parse_word( setting, value ):
    """
    Ensures:
        - returns the lowercase word when it is one of the setting's words

    Raises:
        - ConfigurationError naming the setting
    """
    return check_word( setting.name, value, setting.words )

def parse_path( setting, value ):
    """
    Expand `~` in `value` and verify that the resulting path is absolute.

    Ensures:
        - Returns the path with `~` expanded to the account's home folder.

    Raises:
        - ConfigurationError when the expanded path is not a full path.
    """
    path = os.path.expanduser( value )
    if not os.path.isabs( path ):
        raise ConfigurationError( setting.name, f"not a full path once `~` is expanded: {path!r}" )
    return path

def parse_sentence( setting, value ):
    """
    Ensures:
        - returns the text when it is one line

    Raises:
        - ConfigurationError naming the setting
    """
    if "\n" in value or "\r" in value:
        raise ConfigurationError( setting.name, "more than one line" )
    return value

def parse_kinds( setting, value ):
    """
    Ensures:
        - returns a tuple of known kinds, each written once, separated by commas

    Raises:
        - ConfigurationError naming the setting for an empty, unknown or repeated kind
    """
    kinds = []
    for kind in ( item.strip().lower() for item in value.split( "," ) ):
        if kind == "":
            raise ConfigurationError( setting.name, f"an empty kind in the list: {value!r}" )
        check_word( setting.name, kind, KNOWN_PAYLOAD_KINDS )
        if kind in kinds:
            raise ConfigurationError( setting.name, f"a kind written twice: {kind!r}" )
        kinds.append( kind )
    return tuple( kinds )

def parse_section( setting, value ):
    """
    Validate and return a `~/.lupin/config` section name.

    Ensures:
        - returns `value` when it contains only lowercase letters, digits, and single hyphens

    Raises:
        - ConfigurationError naming the setting when `value` is not a valid section name
    """
    if not SECTION_FORM.fullmatch( value ):
        raise ConfigurationError( setting.name, f"not a section's name (lowercase letters, digits and single hyphens): {value!r}" )
    return value

PARSERS = MappingProxyType( {
    "whole": parse_whole, "ratio": parse_ratio, "switch": parse_switch, "word": parse_word,
    "path": parse_path, "sentence": parse_sentence, "kinds": parse_kinds, "section": parse_section, "folders": parse_folders,
} )

def check_relations( values ):
    """
    Verify the four relations between kernel settings.

    Requires:
        - `values` contains the eight keys checked by the cross-setting relations, each already valid alone.

    Ensures:
        - All four cross-setting relations hold when the call returns.
        - The fourth: a host class that requires every safeguard does not hold `kernel gate unreachable decision = allow`.

    Raises:
        - ConfigurationError when any of the four fails, naming the related setting; the fourth names both settings in its reason.
    """
    if values[ "kernel log persona max megabytes" ] < 2 * values[ "kernel log segment max megabytes" ]:
        raise ConfigurationError( "kernel log persona max megabytes", "below twice `kernel log segment max megabytes`: the two newest segments are always kept" )
    if not values[ "kernel host pressure rearm" ] < values[ "kernel host pressure ratio" ]:
        raise ConfigurationError( "kernel host pressure rearm", "not below `kernel host pressure ratio`" )
    if values[ "kernel interrupt hold seconds" ] > values[ "kernel turn end hold max seconds" ]:
        raise ConfigurationError( "kernel interrupt hold seconds", "above `kernel turn end hold max seconds`" )
    refused = find_refused_pair( requires_every_safeguard( values[ HOST_CLASS ] ), values[ UNREACHABLE_SETTING ] )
    if refused is not None: raise ConfigurationError( *refused )

def read_kernel_settings( pairs ):
    """
    Parse and validate kernel settings from text pairs into a read-only mapping.

    Requires:
        - pairs maps each declared setting's name to its text value.

    Ensures:
        - Returns a read-only mapping from each setting name to its parsed value.
        - Values are ints, floats, bools, lowercase words, full paths with `~` expanded, sentences, or tuples of kinds or folders.

    Raises:
        - ConfigurationError for the first setting that is absent, blank (a `folders` setting apart), or outside its bound.
        - ConfigurationError for the first relation between two settings that does not hold, checked after all settings parse.
    """
    values = {}
    for setting in SETTINGS:
        blank = setting.kind == "folders" and setting.name in pairs and str( pairs[ setting.name ] ).strip() == ""
        values[ setting.name ] = PARSERS[ setting.kind ]( setting, "" if blank else get_present_value( pairs, setting.name ) )
    check_relations( values )
    return MappingProxyType( values )

def requires_every_safeguard( host_class ):
    """
    Return whether a host class requires every safeguard.

    When True, missing safeguards refuse tool calls, persona starts, or uncapped personas.
    Those safeguards are a reachable gate, non-privileged accounts, unreadable memory, and memory caps.
    When False, those cases allow the call, record the finding, or start uncapped.

    Ensures:
        - Returns True for a production host and False for a development or test host.

    Raises:
        - ConfigurationError when host_class is not a recognized host class.
    """
    if host_class not in HOST_CLASSES:
        raise ConfigurationError( HOST_CLASS, f"not one of the following values [{', '.join( HOST_CLASSES )}]: {host_class!r}" )
    return host_class in SAFEGUARDED_CLASSES
