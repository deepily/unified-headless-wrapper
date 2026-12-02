"""The digest of the kernel's settings in force, and the names that differ between two reads of them.

Dependency-free. `pairs` is every setting in force with its value, as text: on lupin's ConfigurationManager,
`{ key: manager.get( key ) for key in manager.get_keys() }`, the mapping `read_kernel_settings` is handed. The digest
is taken over the settings whose name begins `kernel `, before the kernel parses them, at every read that passed
its checks: once at the start (`kernel.started`'s `settings_sha256`) and again at each admission that read the file
again (`kernel.settings_changed`, written only when the digest differs from the previous good read's).
"""
import hashlib
import json

PREFIX = "kernel "

def select_kernel_settings( pairs ):
    """
    Requires: pairs maps every setting in force to its text
    Ensures : a new mapping holding the settings whose name begins `kernel `, and no other
    Raises  : TypeError for a kernel setting whose value is not text
    """
    settings = { name: value for name, value in pairs.items() if name.startswith( PREFIX ) }
    for name, value in settings.items():
        if not isinstance( value, str ): raise TypeError( f"{name}: its value is not text: {value!r}" )
    return settings

def build_settings_text( pairs ):
    """
    Ensures: the one text the digest is taken over: the kernel's settings as a JSON object, names sorted, no space
             between tokens, characters outside ASCII written as themselves
    """
    return json.dumps( select_kernel_settings( pairs ), sort_keys=True, separators=( ",", ":" ), ensure_ascii=False )

def compute_settings_digest( pairs ):
    """
    Ensures: the SHA-256 of that text's UTF-8 bytes, as 64 lowercase hexadecimal characters
    """
    return hashlib.sha256( build_settings_text( pairs ).encode( "utf-8" ) ).hexdigest()

def find_changed_names( previous_pairs, pairs ):
    """
    Ensures: the names, sorted, of the kernel's settings whose text differs between the two reads; a setting one
             read holds and the other does not is among them
    """
    before, after = select_kernel_settings( previous_pairs ), select_kernel_settings( pairs )
    return tuple( sorted( name for name in before.keys() | after.keys() if before.get( name ) != after.get( name ) ) )

def build_settings_changed_record( previous_pairs, pairs ):
    """
    Requires: previous_pairs is the previous read that passed its checks, pairs the one that has just passed them
    Ensures : the fields of `kernel.settings_changed`, or None when the two digests are equal and nothing is written
    """
    previous, present = compute_settings_digest( previous_pairs ), compute_settings_digest( pairs )
    if previous == present: return None
    return { "settings_sha256": present, "previous_sha256": previous, "names": list( find_changed_names( previous_pairs, pairs ) ) }

def has_changed_since_start( start_pairs, pairs ):
    """
    Ensures: True while the last good read's digest differs from the start's (`settings_changed_since_start` of
             `GET /status`); False again when the settings are put back as they were
    """
    return compute_settings_digest( start_pairs ) != compute_settings_digest( pairs )
