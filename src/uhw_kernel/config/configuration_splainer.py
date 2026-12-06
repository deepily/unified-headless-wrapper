"""
Attach lupin-app-splainer.ini explanations to kernel configuration refusals.

Kernel modules raise ConfigurationError(key, reason) unchanged, and refusal reporting joins the splainer line. Startup prints build_refusal_text, and a refused admission carries get_splainer_line in its detail splainer field. Settings are looked up by exact name, and find_unexplained_settings lists keys with no splainer line. This module is dependency-free, expecting lines to map each [default] splainer key to its text.
"""
SPLAINER_FILE = "lupin-app-splainer.ini"

def get_splainer_line( lines, key ):
    """
    Return the stripped splainer line for a key, or None if missing or blank.

    Provides the `splainer` field of a refused admission's `detail`.

    Ensures:
        - Returns the stripped line for `key`, or `None` when absent or blank.

    Raises:
        - nothing
    """
    return lines.get( key, "" ).strip() or None

def build_refusal_text( error, lines ):
    """
    Build the operator-facing refusal message for a rejected configuration setting.

    Requires:
        - `error` is a `ConfigurationError` with `key` and `reason` attributes.
        - `lines` is the splainer file lines to search for `error.key`.

    Ensures:
        - Returns a two-line string starting with the kernel's key and reason.
        - Second line gives the matching splainer line in Lupin's form, or states that none exists in `SPLAINER_FILE`.

    Raises:
        - nothing
    """
    line = get_splainer_line( lines, error.key )
    if line is None:
        return f"{error.key}: {error.reason}\n'Splainer says: no line for [{error.key}] in {SPLAINER_FILE}"
    return f"{error.key}: {error.reason}\n'Splainer says: [{error.key}] = {line}"

def find_unexplained_settings( lines, keys ):
    """
    Return the keys that have no matching splainer line, preserving input order.

    Ensures:
        - returns each key from `keys` with no splainer line in `lines`, in input order

    Raises:
        - nothing
    """
    return [ key for key in keys if get_splainer_line( lines, key ) is None ]
