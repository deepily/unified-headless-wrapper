"""
What the gate's three credential rules read, and how a command line is split into words.

Pure: no clock, no file is opened, no setting is read here. The rules call these functions with what the kernel already holds. That is the file `kernel lupin key file` names, the address `kernel lupin url` names, and the path of its own socket.
The patterns of key files are fixed in this module and in no setting. The read of a key file refuses; the other two rules only observe.
"""
import fnmatch
import os
import re
import shlex
import urllib.parse

KEY_FILE_PATTERNS = ( "src/conf/keys/", "~/.lupin/config", "~/.ssh/", "~/.claude/.credentials.json",
                      "~/.gemini/*/*oauth*", "~/.gemini/*/credentials*", "~/.config/gcloud/", "*.pem", "*.key" )

READ_RULE, PRINT_RULE, CALL_RULE = "credential_read", "credential_print", "direct_call"
ENFORCE, OBSERVE = "enforce", "observe"
MODES = { READ_RULE: ENFORCE, PRINT_RULE: OBSERVE, CALL_RULE: OBSERVE }

LUPIN, KERNEL, UNKNOWN = "lupin", "kernel", "unknown"
LOOPBACK_HOSTS = ( "localhost", "127.0.0.1", "[::1]" )
TOKEN_SHAPES = re.compile( r"ck_live_[A-Za-z0-9_-]{64,}|X-API-Key|Authorization: *Bearer" )
PRINT_COMMANDS    = frozenset( { "env", "printenv", "set" } )
SECRET_VARIABLE   = re.compile( r"\$\{?[A-Z_]*(KEY|TOKEN|SECRET|PASSWORD)" )
SOCKET_FLAG = "--unix-socket"


def list_key_file_patterns( key_file ):
    """
    Return every pattern the read rule matches: the fixed nine, then the named key file.

    Requires:
        - key_file is the value of `kernel lupin key file`, as written in the setting.

    Ensures:
        - The nine are always present and in the spec's order; no setting can shorten them.
        - The key file is last, whatever its name; it is not added twice when a caller passes it twice.
    """
    if not key_file: raise ValueError( "the kernel's key file is not named" )
    return KEY_FILE_PATTERNS + ( key_file, )


def expand_home( text, home ):
    """
    Return text with a leading `~`, `$HOME` or `${HOME}` replaced by the home folder.

    Ensures:
        - Only a whole leading word is replaced: `~/x` and `$HOME` are, `~x` is not.

    Raises:
        - nothing
    """
    for prefix in ( "~", "${HOME}", "$HOME" ):
        if text == prefix or text.startswith( prefix + "/" ): return home + text[ len( prefix ) : ]
    return text


def normalize_path( path ):
    """
    Return the path as `os.path.normpath` gives it, with one leading slash where it left two.

    Ensures:
        - `normpath` keeps exactly two leading slashes and reduces three or more to one; on this host all name the same file.
        - Two paths that differ only in their number of leading slashes give the same text.

    Raises:
        - nothing
    """
    full = os.path.normpath( path )
    return full[ 1 : ] if full.startswith( "//" ) else full


def find_pattern_of_path( path, patterns, home ):
    """
    Return the first pattern the path matches, or None.

    Ensures:
        - A pattern that ends in `/` matches every path inside that folder: from the home folder when it opens with `~`,
          and wherever those folders appear in the path when it does not (`src/conf/keys/` in any checkout).
        - A pattern that opens with `*.` matches on the file's name alone.
        - Any other pattern matches the whole path, `*` never crossing a `/`.
        - The path and the pattern are normalised first, so `~/.lupin/../.lupin/config` and `//` before an absolute path are still matched.
    """
    full = normalize_path( expand_home( path, home ) )
    for pattern in patterns:
        expanded = expand_home( pattern, home )
        if pattern.startswith( "*." ):
            if fnmatch.fnmatchcase( os.path.basename( full ), pattern ): return pattern
        elif pattern.endswith( "/" ):
            folder = normalize_path( expanded )
            if pattern.startswith( "~" ) or pattern.startswith( "/" ):
                if full == folder or full.startswith( folder + "/" ): return pattern
            elif ( "/" + full + "/" ).find( "/" + folder + "/" ) != -1: return pattern
        else:
            want, have = normalize_path( expanded ).split( "/" ), full.split( "/" )
            if len( want ) == len( have ) and all( fnmatch.fnmatchcase( h, w ) for h, w in zip( have, want ) ): return pattern
    return None


def split_command( command ):
    """
    Return the words of one part, split again at `=`, `<` and `>`.

    Requires:
        - command is one part of a command line, as an act's text holds it.

    Ensures:
        - Quotes are removed, and quoted text is not split at `;`, `&` or `|`; empty parts are dropped.
        - A command the shell's rules cannot split is split on spaces.

    Raises:
        - nothing
    """
    try: words = shlex.split( command )
    except ValueError: words = command.split()
    return [ part for word in words for part in re.split( r"[=<>]", word ) if part ]


def find_key_file_read( call, key_file, home, acts ):
    """
    Return the pattern a call matches, or None: the read rule's one question.

    Requires:
        - call is the form the gate's rules read: `{ shape, tool, arguments }`, the arguments under neutral keys.
        - acts are the acts of the shape's command line; empty for a shape with none.

    Ensures:
        - A `read` is judged on its path.
        - A `shell` is judged word by word: each word of each act's text, and each side of `=`, `<` and `>`,
          is tried as a path. So `cat ~/.lupin/config` and `cp x --from=$HOME/.ssh/id` are matched, and a command that
          only mentions the word "config" is not.
        - Every other shape is never matched.
    """
    patterns, arguments = list_key_file_patterns( key_file ), call.get( "arguments" ) or {}
    if call.get( "shape" ) == "read": return find_pattern_of_path( arguments.get( "path" ) or "", patterns, home )
    if call.get( "shape" ) != "shell": return None
    for act in acts:
        for word in split_command( act.text ):
            pattern = find_pattern_of_path( word, patterns, home )
            if pattern is not None: return pattern
    return None


def is_environment_print( call, acts ):
    """
    Return whether a shell command prints the environment or names a key's variable.

    Requires:
        - acts are the string reader's acts of the shape's command line.

    Ensures:
        - Only a `shell` shape can match; every other shape returns False.
        - Each act is read word by word, each word split at `<` and `>`, so `env>out.txt` is a dump and quoted text that holds spaces is not.

    Raises:
        - nothing
    """
    if call.get( "shape" ) != "shell": return False
    for act in acts:
        words = [ piece for word in act.words for piece in re.split( r"[<>]", word ) if piece ]
        if any( word in PRINT_COMMANDS or SECRET_VARIABLE.search( word ) is not None for word in words ): return True
    return False


def list_server_spellings( lupin_url ):
    """
    Return every `host:port` spelling of the server `kernel lupin url` names.

    Ensures:
        - A server on this host is the same server under `localhost`, `127.0.0.1` and `[::1]`.
        - A URL with no port gives the scheme's own: 443 for https, 80 otherwise.
    """
    parts = urllib.parse.urlsplit( lupin_url )
    if not parts.hostname: raise ValueError( f"the kernel's Lupin address: {lupin_url!r}" )
    port = parts.port or ( 443 if parts.scheme == "https" else 80 )
    host = "[::1]" if parts.hostname == "::1" else parts.hostname
    hosts = LOOPBACK_HOSTS if host in LOOPBACK_HOSTS else ( host, )
    return tuple( f"{name}:{port}" for name in hosts )


def find_word_of_text( text, lupin_url, socket_path ):
    """
    Return `kernel`, `lupin`, `unknown` or None for one text: a judged part or a url.

    Ensures:
        - The same tests, in the same order, as `find_direct_call` gives to the whole call.

    Raises:
        - nothing
    """
    if socket_path in text or SOCKET_FLAG in text: return KERNEL
    if any( spelling in text for spelling in list_server_spellings( lupin_url ) ): return LUPIN
    if TOKEN_SHAPES.search( text ): return UNKNOWN
    return None


def find_direct_call( call, lupin_url, socket_path, acts ):
    """
    Return `lupin`, `kernel`, `unknown` or None, the word a direct-call record carries.

    Requires:
        - acts are the acts of the shape's command line; empty for a shape with none.

    Ensures:
        - Read on the text of each act and on any call's `url`.
        - `kernel` when the text names the kernel's socket or passes `--unix-socket`; it wins over the other two.
        - `lupin` when the text names the server the kernel itself talks to, under any spelling of this host.
        - `unknown` when it names neither and carries a key's shape.
        - None otherwise: a call to a server the kernel is not told about, with no key in it, is not noted.
    """
    arguments = call.get( "arguments" ) or {}
    texts = [ str( arguments[ "url" ] ) ] if arguments.get( "url" ) else []
    texts = [ act.text for act in acts ] + texts
    found = [ find_word_of_text( text, lupin_url, socket_path ) for text in texts ]
    for word in ( KERNEL, LUPIN, UNKNOWN ):
        if word in found: return word
    return None
