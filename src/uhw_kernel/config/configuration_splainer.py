"""
configuration_splainer.py: what a refusal of a kernel setting says about the setting, from lupin's splainer file.

Ruling of 2026-11-24 (rows 133 and 136 of "Outstanding actions", decision 16, raised by Rick; recorded under D62,
turn-end policy, part 10): every refusal of a kernel setting carries the setting's line from `lupin-app-splainer.ini`
after the kernel's own sentence, whether the setting is missing, blank or holds a bad value; and every amendment that
adds a setting writes its line.

The kernel's modules are handed every setting at once and raise `ConfigurationError( key, reason )`; none of them
changes. The line is joined where a refusal is reported: the kernel's start prints `build_refusal_text`, and the
`detail` of a refused admission carries `get_splainer_line` as its `splainer` field.

A setting is looked up by its exact name, as lupin's own splainer holds one line for each setting (995 of the 999
settings in `lupin-app.ini` at `89d6a56115`, the 65 `cc session voice persona …` settings among them, and no name
with a placeholder). Whoever writes a setting writes its line; a setting with none is said to have none, and
`find_unexplained_settings` is what a test of the two files asserts is empty.

Dependency-free. `lines` maps each name in the splainer's `[default]` section to its line, as lupin's reader holds it
(`dict( manager.splainer.items( "default" ) )`).
"""
SPLAINER_FILE = "lupin-app-splainer.ini"

def get_splainer_line( lines, key ):
    """Ensures: the setting's own line, or None when the splainer has none or a blank one: the `splainer` field of a
    refused admission's `detail`."""
    return lines.get( key, "" ).strip() or None

def build_refusal_text( error, lines ):
    """
    Requires: error is a ConfigurationError (its `key` and `reason`)
    Ensures : what the operator reads when the kernel refuses a setting: the kernel's own sentence, then the
              splainer's line in Lupin's own form, or the statement that the splainer has none
    """
    line = get_splainer_line( lines, error.key )
    if line is None:
        return f"{error.key}: {error.reason}\n'Splainer says: no line for [{error.key}] in {SPLAINER_FILE}"
    return f"{error.key}: {error.reason}\n'Splainer says: [{error.key}] = {line}"

def find_unexplained_settings( lines, keys ):
    """Ensures: the settings among `keys` that have no line, in order: what a test of the two files asserts is empty."""
    return [ key for key in keys if get_splainer_line( lines, key ) is None ]
