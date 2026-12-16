#!/usr/bin/env python3
"""
Trust gate, the box (TG-Item-3; trust-gate rows 13 and 15): the facts one host holds about running an engine in a box.

Zero tokens. It reads; it installs nothing, changes no setting and starts no engine. It prints no file's contents and no
secret: of a key folder it says only whether it exists. Standard library only, any Python 3.8 or later.

    python3 src/captures/tg_box_host_facts.py            # print
    python3 src/captures/tg_box_host_facts.py --file     # print, and write src/captures/out/tg-box-host-facts-<host>-<time>.txt

Parts:
  1. the host: its name, system, whether this is a container, what its first process is
  2. how a system program is installed here: the package manager, and whether this account may use it without a password
  3. bubblewrap: its version, the options the ruled launch line needs, and a box that runs `true`
  4. unprivileged user namespaces: the three settings, and one made by hand
  5. coreutils: the version of `env`, and whether it takes `--ignore-signal`
  6. systemd: `systemd-run`, and whether this account has a user manager
  7. where engines run: each engine's program and version, and the containers this account can see
  8. the parser's libraries in each Python environment an engine's kernel could use
  9. the folders the box's lists will name: which exist, and on which file system
"""
import datetime
import glob
import os
import platform
import shutil
import socket
import subprocess
import sys

HERE_FOLDER = os.path.dirname( os.path.abspath( __file__ ) )
ROOT        = os.path.dirname( os.path.dirname( HERE_FOLDER ) )
LINES       = []


def say( text="" ):
    """Print one line and keep it for the file."""
    print( text ); LINES.append( text )


def run( *words, limit=20 ):
    """Return ( exit code, output ) of a command; ( None, why ) when it cannot be run."""
    try:
        done = subprocess.run( list( words ), capture_output=True, text=True, timeout=limit )
        return done.returncode, ( done.stdout + done.stderr ).strip()
    except FileNotFoundError: return None, "absent"
    except subprocess.TimeoutExpired: return None, f"no answer in {limit} s"
    except OSError as fault: return None, str( fault )


def show( label, *words, first_line=True ):
    """Run a command and say its exit code and its first line (or all of it)."""
    code, text = run( *words )
    shown = ( text.splitlines() or [ "" ] )[ 0 ] if first_line else text.replace( "\n", "\n      " )
    say( f"   {label}: exit {code}; {shown}" )
    return code, text


def read_first_line( path ):
    """Return a small file's first line, or a word saying why not."""
    try:
        with open( path, encoding="utf-8", errors="replace" ) as handle: return handle.readline().strip()
    except OSError as fault: return f"unreadable ({fault.strerror})"


def main():
    try:
        import zoneinfo
        now = datetime.datetime.now( zoneinfo.ZoneInfo( "America/New_York" ) )      # clocks in the app's time zone, US East Coast
    except Exception: now = datetime.datetime.now().astimezone()
    say( f"tg_box_host_facts.py · {socket.gethostname()} · {now:%Y-%m-%d %H:%M %Z} · this checkout at {run( 'git', '-C', ROOT, 'rev-parse', '--short', 'HEAD' )[ 1 ]}" )

    say( "\n1. The host" )
    say( f"   name: {socket.gethostname()}; account: {os.environ.get( 'USER', '?' )}; home: {os.path.expanduser( '~' )}" )
    say( f"   system: {platform.system()} {platform.release()}; {platform.machine()}; Python {platform.python_version()}" )
    release = {}
    if os.path.exists( "/etc/os-release" ):
        with open( "/etc/os-release", encoding="utf-8" ) as handle:
            release = dict( line.strip().split( "=", 1 ) for line in handle if "=" in line )
    say( f"   distribution: {release.get( 'PRETTY_NAME', 'unknown' ).strip( chr( 34 ) )}" )
    say( f"   first process: {read_first_line( '/proc/1/comm' )}" )
    say( f"   a container: /.dockerenv {'exists' if os.path.exists( '/.dockerenv' ) else 'absent'}; /run/.containerenv {'exists' if os.path.exists( '/run/.containerenv' ) else 'absent'}; "
         f"cgroup of this process: {read_first_line( '/proc/self/cgroup' )}" )

    say( "\n2. How a system program is installed here" )
    for program in ( "apt-get", "dnf", "yum", "pacman", "zypper", "apk", "brew" ):
        if shutil.which( program ): say( f"   {program}: {shutil.which( program )}" )
    show( "sudo without a password (`sudo -n true`)", "sudo", "-n", "true" )
    for package in ( "bubblewrap", "coreutils" ):
        if shutil.which( "dpkg-query" ): show( f"package {package}", "dpkg-query", "-W", "-f=${Status} ${Version}", package )
        elif shutil.which( "rpm" ): show( f"package {package}", "rpm", "-q", package )
    if shutil.which( "apt-cache" ): show( "bubblewrap, the version the package manager offers", "apt-cache", "policy", "bubblewrap", first_line=False )

    say( "\n3. Bubblewrap" )
    bwrap = shutil.which( "bwrap" )
    say( f"   bwrap: {bwrap or 'absent'}" )
    if bwrap:
        show( "version", bwrap, "--version" )
        _, text = run( bwrap, "--help" )
        for option in ( "--as-pid-1", "--unshare-pid", "--die-with-parent", "--new-session", "--ro-bind", "--tmpfs", "--bind" ):
            say( f"   option {option}: {'offered' if option in text else 'NOT offered'}" )
        say( f"   set-user-id bit on the program: {'set' if os.stat( bwrap ).st_mode & 0o4000 else 'not set'}" )
        show( "a box that runs `true` (read-only root, own process table)", bwrap, "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--unshare-pid", "true" )
        show( "the same, its first process the command itself (`--as-pid-1`)", bwrap, "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--unshare-pid", "--as-pid-1", "true" )

    say( "\n4. Unprivileged user namespaces" )
    for key in ( "kernel/unprivileged_userns_clone", "kernel/apparmor_restrict_unprivileged_userns", "user/max_user_namespaces" ):
        path = "/proc/sys/" + key
        say( f"   {key.replace( '/', '.' )}: {read_first_line( path ) if os.path.exists( path ) else 'no such setting'}" )
    show( "one made by hand (`unshare --user --map-root-user true`)", "unshare", "--user", "--map-root-user", "true" )
    show( "AppArmor", "aa-enabled" )

    say( "\n5. Coreutils (the ruled launch line needs `env --ignore-signal`, 8.31 or later)" )
    show( "env", "env", "--version" )
    show( "`env --ignore-signal=INT true`", "env", "--ignore-signal=INT", "true" )
    show( "sh", "sh", "-c", "readlink -f \"$(command -v sh)\"" )

    say( "\n6. systemd" )
    say( f"   systemd-run: {shutil.which( 'systemd-run' ) or 'absent'}" )
    show( "systemd's version", "systemctl", "--version" )
    show( "this account's user manager (`systemctl --user is-system-running`)", "systemctl", "--user", "is-system-running" )
    show( "linger for this account", "loginctl", "show-user", os.environ.get( "USER", "" ), "--property=Linger" )
    say( f"   memory control for this account: cgroup.controllers of the user slice: {read_first_line( f'/sys/fs/cgroup/user.slice/user-{os.getuid()}.slice/cgroup.controllers' )}" )

    say( "\n7. Where engines run" )
    for engine in ( "claude", "agy", "gemini", "codex", "jetski" ):
        path = shutil.which( engine )
        if path is None: say( f"   {engine}: not on this account's PATH" ); continue
        code, text = run( path, "--version" )
        say( f"   {engine}: {path} -> {os.path.realpath( path )}; version: {( text.splitlines() or [ '?' ] )[ 0 ]}" )
    say( f"   docker: {shutil.which( 'docker' ) or 'absent'}; podman: {shutil.which( 'podman' ) or 'absent'}" )
    if shutil.which( "docker" ):
        code, text = run( "docker", "ps", "--format", "{{.Names}} | {{.Image}} | {{.Status}}" )
        say( f"   containers this account can see: exit {code}" )
        for line in text.splitlines()[ : 40 ]: say( f"      {line}" )
        code, text = run( "docker", "info", "--format", "security options: {{.SecurityOptions}}; cgroup: {{.CgroupDriver}} v{{.CgroupVersion}}" )
        say( f"   docker: exit {code}; {text.splitlines()[ -1 ] if text else ''}" )
    say( "   processes of this account that look like an engine or a Lupin server (program names only):" )
    code, text = run( "ps", "-u", str( os.getuid() ), "-o", "comm=" )
    names = sorted( { name for name in text.split() if any( word in name.lower() for word in ( "claude", "agy", "gemini", "codex", "uvicorn", "lupin", "tmux", "node", "python" ) ) } )
    say( f"      {', '.join( names ) or 'none'}" )

    say( "\n8. The parser's libraries, in each Python environment found" )
    lupins = [ os.environ.get( "LUPIN_ROOT", "" ), os.path.join( os.path.dirname( ROOT ), "lupin" ), "/mnt/lupin-data/lupin", "/mnt/DATA01/include/www.deepily.ai/projects/lupin" ]
    pythons = [ os.path.join( folder, ".venv", "bin", "python" ) for folder in dict.fromkeys( lupins ) if folder ]
    pythons += [ os.path.join( ROOT, ".venv", "bin", "python" ), os.path.expanduser( "~/.venv-lupin-mcp/bin/python" ), sys.executable ]
    probe = "import importlib.metadata as m, sys\nfor n in ( 'tree-sitter', 'tree-sitter-bash' ):\n    try: print( n, m.version( n ), end='; ' )\n    except Exception: print( n, 'absent', end='; ' )\nprint( 'Python', sys.version.split()[ 0 ] )"
    for python in dict.fromkeys( pythons ):
        if not os.path.exists( python ): say( f"   {python}: absent" ); continue
        code, text = run( python, "-c", probe )
        say( f"   {python}: {text.splitlines()[ -1 ] if text else f'exit {code}'}" )
        code, text = run( python, "-m", "pip", "--version" )
        say( f"      pip: {'exit ' + str( code ) if code else text.split( ' from ' )[ 0 ]}" )

    say( "\n9. The folders the box's lists will name (exists or absent; the file system each is on; nothing is listed or read)" )
    home = os.path.expanduser( "~" )
    folders = [ home, "/tmp", ROOT, os.path.dirname( ROOT ) ] + [ folder for folder in dict.fromkeys( lupins ) if folder ]
    folders += [ os.path.join( home, name ) for name in ( ".ssh", ".claude", ".gemini", ".lupin", ".config/gcloud", ".cache", ".npm", ".local", "projects" ) ]
    folders += [ "/mnt/lupin-data", "/mnt/lupin-data/uhw-asbuilt-reviews", "/mnt/DATA01" ]
    for folder in dict.fromkeys( folders ):
        if not os.path.exists( folder ): say( f"   {folder}: absent" ); continue
        code, text = run( "df", "--output=source,fstype,target", folder )
        say( f"   {folder}: exists{'; a link to ' + os.path.realpath( folder ) if os.path.islink( folder ) else ''}; on {' '.join( ( text.splitlines() or [ '?' ] )[ -1 ].split() )}" )
    for lupin in dict.fromkeys( lupins ):
        if not lupin or not os.path.isdir( os.path.join( lupin, ".git" ) ): continue
        code, text = run( "git", "-C", lupin, "worktree", "list", "--porcelain" )
        parents = sorted( { os.path.dirname( line.split( " ", 1 )[ 1 ] ) for line in text.splitlines() if line.startswith( "worktree " ) } )
        say( f"   worktrees of {lupin}: {sum( 1 for line in text.splitlines() if line.startswith( 'worktree ' ) )}, in the folders: {', '.join( parents )}" )
    say( f"   worktree folders under this account's home, by pattern: {len( glob.glob( os.path.join( home, '*', '.claude', 'worktrees', '*' ) ) )} found" )

    if "--file" in sys.argv:
        folder = os.path.join( HERE_FOLDER, "out" ); os.makedirs( folder, exist_ok=True )
        path   = os.path.join( folder, f"tg-box-host-facts-{socket.gethostname()}-{now:%Y%m%dT%H%M%S}.txt" )
        with open( path, "w", encoding="utf-8" ) as handle: handle.write( "\n".join( LINES ) + "\n" )
        print( f"\nwritten: {os.path.relpath( path, ROOT )}" )


if __name__ == "__main__":
    main()
