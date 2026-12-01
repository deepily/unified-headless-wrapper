#!/usr/bin/env python3
"""Row 177 of "Outstanding actions": D50's (credential exposure) startup checks, run by hand against this host as the
spec's code states them, to see which the kernel could pass today and which name something no setting holds.
Zero tokens. Reads `~/.lupin/config` (section names and whether a section has an `email`; no value is printed),
lupin's settings file, file modes, and asks the server one thing every caller may ask (the approver map).

Run: python3 src/captures/t32_start_invariants_today.py [--lupin /mnt/lupin-data/lupin]
"""
import configparser, json, os, pathlib, re, stat, sys, urllib.request

DEFAULT_LUPIN = pathlib.Path( "/mnt/lupin-data/lupin" )
BLOCK         = "Lupin: Testing"
CONFIG        = pathlib.Path( "~/.lupin/config" ).expanduser()
# D50's three configuration names (framework Section 13; credential exposure spec, Section 4.4)
NAMES         = ( "owner_user_id", "credential_paths", "lupin_instances" )
# the paths the record calls credentials (credential exposure spec, Sections 4.1 and 4.2, and its Section 10), and one that is not
CANDIDATES    = ( ( "~/.lupin",                                    "Lupin's credential folder" ),
                  ( "~/.lupin/config",                             "the service logins" ),
                  ( "~/.lupin/notification-api.key",               "the fleet key" ),
                  ( "~/.lupin/kernel-owner-address",               "the owner file (an address, no credential)" ),
                  ( "~/.ssh",                                      "SSH keys" ),
                  ( "~/.config/gcloud/application_default_credentials.json", "gcloud's default credentials" ),
                  ( "~/.gemini/antigravity-cli",                   "the engine's folder" ),
                  ( "~/.gemini/antigravity-cli/antigravity-oauth-token", "the engine's sign-in" ) )

def read_kernel_settings( lupin ):
    """The kernel's settings in force under BLOCK, by a plain reading of the file's blocks and what each inherits."""
    parser = configparser.ConfigParser( interpolation=None ); parser.read( lupin / "src/conf/lupin-app.ini", encoding="utf-8" )
    chain = [ BLOCK ]
    while parser.has_option( chain[ -1 ], "inherits" ) and parser.get( chain[ -1 ], "inherits" ) in parser: chain.append( parser.get( chain[ -1 ], "inherits" ) )
    pairs = {}
    for block in reversed( chain ): pairs.update( { key: value for key, value in parser.items( block ) if key.startswith( "kernel " ) } )
    return pairs

def main( arguments ):
    lupin = pathlib.Path( arguments[ arguments.index( "--lupin" ) + 1 ] ) if "--lupin" in arguments else DEFAULT_LUPIN
    pairs = read_kernel_settings( lupin )
    print( f"the kernel's settings in force under [{BLOCK}]: {len( pairs )}" )

    print( "\n== A. D50's three configuration names, among the kernel's settings" )
    for name in NAMES:
        exact = "kernel " + name.replace( "_", " " )
        print( f"   {name:18} a setting `{exact}`: {'yes' if exact in pairs else 'no'}" )
    print( f"   settings whose name holds `owner`, `credential` or `instance`: {sorted( key for key in pairs if re.search( 'owner|credential|instance', key ) )}" )
    print( f"   settings that begin `kernel lupin`: {sorted( key for key in pairs if key.startswith( 'kernel lupin' ) )}" )
    record = "\n".join( path.read_text( encoding="utf-8" ) for path in sorted( ( pathlib.Path( __file__ ).resolve().parents[ 1 ] / "rnd/v0.0.1/specs" ).glob( "*.md" ) ) )
    for name in NAMES: print( f"   `{name}` in the specs: {record.count( name )} times; `kernel {name.replace( '_', ' ' )}`: {record.count( 'kernel ' + name.replace( '_', ' ' ) )}" )

    print( "\n== B. the four checks of Section 4.4, by hand" )
    parser = configparser.ConfigParser( interpolation=None ); parser.read( CONFIG )
    print( f"   1. an [owner] section in ~/.lupin/config: {'yes: the kernel refuses' if 'owner' in parser else 'no: passes'}" )
    print( "   2. `owner_user_id` in the kernel's configuration: no setting holds it: as written, the kernel refuses" )
    service = { parser[ section ].get( "email", "" ).lower() for section in parser.sections() if parser[ section ].get( "email" ) }
    url, key_file = pairs.get( "kernel lupin url" ), pairs.get( "kernel lupin key file" )
    try:
        request = urllib.request.Request( url.rstrip( "/" ) + "/api/tasks/approval-settings", headers={ "X-API-Key": pathlib.Path( key_file ).expanduser().read_text().strip() } )
        with urllib.request.urlopen( request, timeout=10 ) as reply: settings = json.loads( reply.read() )
        approvers = settings.get( "approver_accounts" ) or settings.get( "settings", {} ).get( "approver_accounts" ) or {}
        names = { str( account ).lower() for account in ( approvers if isinstance( approvers, ( list, dict ) ) else [] ) }
        print( f"   3. service logins on the approver map of {url}: {len( service )} service logins, {len( names )} approver accounts, {len( service & names )} in both: {'passes' if not service & names else 'the kernel refuses'}" )
    except Exception as error:
        print( f"   3. the approver map could not be read from {url}: {type( error ).__name__}" )
    print( "   4. file modes (the spec's loop refuses a path any other account can reach: mode & 007):" )
    for path, what in CANDIDATES:
        full = pathlib.Path( path ).expanduser()
        if not full.exists(): print( f"      {path:56} not there   ({what})" ); continue
        mode = stat.S_IMODE( full.stat().st_mode )
        print( f"      {path:56} {mode:o}  {'other accounts can reach it' if mode & 0o007 else 'closed to other accounts':28} ({what})" )
    return 0

if __name__ == "__main__":
    sys.exit( main( sys.argv[ 1: ] ) )
