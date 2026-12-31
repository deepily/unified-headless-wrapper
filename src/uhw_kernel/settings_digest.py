"""
Compute digests of active kernel settings and list names that changed between reads.

Dependency-free. Each `pairs` argument maps every active setting to its text value, matching
the mapping handed to `read_kernel_settings`. On lupin's `ConfigurationManager`, that is
`{key: manager.get(key) for key in manager.get_keys()}`. The digest covers settings whose name
begins `kernel `, before the kernel parses them. It runs at every valid read: once at startup
(`kernel.started`'s `settings_sha256`) and at each admission that re-reads the file.
`kernel.settings_changed` is written only when the digest differs from the previous valid read.
"""
import hashlib
import json

PREFIX = "kernel "

def select_kernel_settings( pairs ):
    """
    Return a new mapping containing only settings whose name begins with `kernel `.

    Requires:
        - `pairs` maps each setting in force to its text.

    Ensures:
        - Returns a new mapping of settings whose name starts with `kernel `, and no others.

    Raises:
        - TypeError when a selected kernel setting has a value that is not text.
    """
    settings = { name: value for name, value in pairs.items() if name.startswith( PREFIX ) }
    for name, value in settings.items():
        if not isinstance( value, str ): raise TypeError( f"{name}: its value is not text: {value!r}" )
    return settings

def compute_text_digest( text ):
    """
    Compute the SHA-256 hex digest of a text's UTF-8 bytes.

    Ensures:
        - Returns sixty-four lower-case hex digits.

    Raises:
        - nothing
    """
    return hashlib.sha256( text.encode( "utf-8" ) ).hexdigest()


def build_canonical_text( value ):
    """
    Serialize any JSON value into the kernel's one canonical text.

    Ensures:
        - Keys are sorted, tokens have no spaces between them, and non-ASCII characters are written as themselves.

    Raises:
        - TypeError when the value holds something JSON cannot write.
    """
    return json.dumps( value, sort_keys=True, separators=( ",", ":" ), ensure_ascii=False )

def compute_canonical_digest( value ):
    """
    Give the digest of a value's canonical text.

    Ensures:
        - returns the SHA-256 of the canonical text's UTF-8 bytes, as 64 lowercase hexadecimal characters

    Raises:
        - TypeError when the value holds something JSON cannot write
    """
    return hashlib.sha256( build_canonical_text( value ).encode( "utf-8" ) ).hexdigest()

def build_settings_text( pairs ):
    """
    Serialize the kernel's settings into the canonical JSON text for the digest.

    Ensures:
        - Returns a JSON object containing the kernel settings selected from pairs.
        - Keys are sorted, tokens have no spaces between them, and non-ASCII characters are written as themselves.

    Raises:
        - nothing
    """
    return build_canonical_text( select_kernel_settings( pairs ) )

def compute_settings_digest( pairs ):
    """
    Ensures: the SHA-256 of that text's UTF-8 bytes, as 64 lowercase hexadecimal characters
    """
    return compute_canonical_digest( select_kernel_settings( pairs ) )

def find_changed_names( previous_pairs, pairs ):
    """
    Return sorted kernel setting names whose text changed between two reads.

    Ensures:
        - returns a sorted tuple of kernel setting names whose text differs between the two reads
        - includes settings present in only one read

    Raises:
        - nothing
    """
    before, after = select_kernel_settings( previous_pairs ), select_kernel_settings( pairs )
    return tuple( sorted( name for name in before.keys() | after.keys() if before.get( name ) != after.get( name ) ) )

def build_settings_changed_record( previous_pairs, pairs ):
    """
    Build the fields of a `kernel.settings_changed` record when digests differ.

    Requires:
        - `previous_pairs` is the previous read that passed its checks.
        - `pairs` is the current read that has just passed its checks.

    Ensures:
        - Returns the fields of `kernel.settings_changed`.
        - Returns None when both digests are equal and nothing is written.

    Raises:
        - nothing
    """
    previous, present = compute_settings_digest( previous_pairs ), compute_settings_digest( pairs )
    if previous == present: return None
    return { "settings_sha256": present, "previous_sha256": previous, "names": list( find_changed_names( previous_pairs, pairs ) ) }

def has_changed_since_start( start_pairs, pairs ):
    """
    Return whether the current settings digest differs from the start digest.

    Backs `settings_changed_since_start` in `GET /status`.

    Ensures:
        - Returns True when the digest of `pairs` differs from `start_pairs`.
        - Returns False when settings are restored to match `start_pairs`.

    Raises:
        - nothing
    """
    return compute_settings_digest( start_pairs ) != compute_settings_digest( pairs )
