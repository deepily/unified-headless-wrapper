#!/usr/bin/env python3
"""
repository_lines_by_category.py [REPOSITORY] [--json]

Counts every line and word of the repository by category (R&D, test code, app code, tooling,
capture output, history, docs, data), and measures the Python in each code category: executable
lines, docstring and comment lines per executable line, the share of definitions documented, and
the share of docstrings in the contract style. Zero tokens; reads nothing outside the repository.

Requires:
    - REPOSITORY (default: this script's repository) is a git working tree
Ensures:
    - files are those git tracks plus untracked files not ignored (`git ls-files -co --exclude-standard`)
    - each file lands in exactly one category, by the first rule of `get_category` that matches
    - prints the category table, the Python table and the reference Python inlined in markdown;
      with --json, prints one JSON record per file instead
"""
import argparse, ast, collections, io, json, pathlib, re, subprocess, tokenize

CONTRACT_WORDS = re.compile( r"Requires:|Ensures:|Raises:" )
PYTHON_FENCE = re.compile( r"\s*```(\w*)" )


def get_category( path ):
    """
    Requires:
        - path is relative to the repository root, with forward slashes
    Ensures:
        - returns one of: history, rnd, test, app, doc, capture_output, tooling, agent, data
        - the design record's transcripts, archive and chronicle are history; the rest of it is rnd
    """
    lowered = path.lower()
    if lowered.startswith( "src/rnd/" ):
        if re.search( r"/(archive|transcripts)/|chronicle\.md$", lowered ): return "history"
        return "rnd"
    if lowered.startswith( "src/uhw_kernel/tests/" ): return "test"
    if lowered.startswith( "src/uhw_kernel/" ): return "doc" if lowered.endswith( ".md" ) else "app"
    if lowered.startswith( "src/captures/out/" ): return "capture_output"
    if lowered.startswith( "src/captures/" ): return "doc" if lowered.endswith( ".md" ) else "tooling"
    if lowered in ( "src/test_headless.py", "src/fake_engine.py" ): return "test"
    if lowered.startswith( "src/" ) and lowered.endswith( ".py" ): return "app"
    if lowered in ( "claude.md", "agents.md" ): return "agent"
    if lowered.endswith( ".md" ): return "doc"
    return "data"


def measure_python( text ):
    """
    Requires:
        - text is the source of one Python file
    Ensures:
        - returns line counts by kind (code, docstring, comment, blank) and the definition counts,
          or None when the file does not parse
        - a docstring is the leading string of a module, class or function; a comment line holds only a comment
    """
    lines = text.splitlines()
    kinds = [ "blank" if not line.strip() else "code" for line in lines ]
    try:
        for token in tokenize.generate_tokens( io.StringIO( text ).readline ):
            if token.type == tokenize.COMMENT and not lines[ token.start[ 0 ] - 1 ][ :token.start[ 1 ] ].strip():
                kinds[ token.start[ 0 ] - 1 ] = "comment"
        tree = ast.parse( text )
    except ( SyntaxError, tokenize.TokenError ):
        return None
    definitions = documented = contract = 0
    for node in ast.walk( tree ):
        if not isinstance( node, ( ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef ) ): continue
        is_definition = not isinstance( node, ast.Module )
        definitions += is_definition
        docstring = ast.get_docstring( node, clean=False )
        if docstring is None: continue
        if is_definition:
            documented += 1
            contract += bool( CONTRACT_WORDS.search( docstring ) )
        first = node.body[ 0 ]
        for index in range( first.lineno - 1, first.end_lineno ): kinds[ index ] = "docstring"
    counts = collections.Counter( kinds )
    return dict( code=counts[ "code" ], docstring=counts[ "docstring" ], comment=counts[ "comment" ],
                 blank=counts[ "blank" ], definitions=definitions, documented=documented, contract=contract )


def count_fenced_python( text ):
    """
    Ensures:
        - returns the number of lines inside ```python fences in a markdown text
    """
    count, fence = 0, None
    for line in text.splitlines():
        match = PYTHON_FENCE.match( line )
        if match:
            fence = None if fence is not None else match.group( 1 )
        elif fence == "python":
            count += 1
    return count


def list_files( repository ):
    """
    Ensures:
        - returns the paths git tracks plus untracked paths not ignored, relative to the repository
    """
    output = subprocess.run( [ "git", "-C", str( repository ), "ls-files", "-co", "--exclude-standard", "-z" ],
                             check=True, capture_output=True ).stdout.decode()
    return [ path for path in output.split( "\0" ) if path ]


def measure_file( repository, path ):
    """
    Ensures:
        - returns one record for the file, or None when it is not UTF-8 text
    """
    try:
        text = ( repository / path ).read_text( encoding="utf-8" )
    except ( UnicodeDecodeError, OSError ):
        return None
    record = dict( path=path, category=get_category( path ), lines=len( text.splitlines() ), words=len( text.split() ) )
    if path.endswith( ".py" ):
        python = measure_python( text )
        record.update( python if python else dict( parse_failed=True ) )
    elif path.endswith( ".md" ):
        record[ "markdown_python" ] = count_fenced_python( text )
    elif path.endswith( ".sh" ):
        record[ "code" ] = sum( 1 for line in text.splitlines() if line.strip() and not line.strip().startswith( "#" ) )
    return record


def print_report( records ):
    """
    Ensures:
        - prints the category table, then the Python table for app, test and tooling, then the inlined Python
    """
    total_lines = sum( record[ "lines" ] for record in records )
    total_words = sum( record[ "words" ] for record in records )
    print( f"{len( records )} files, {total_lines:,} lines, {total_words:,} words\n" )
    print( "| Category | Files | Lines | % of lines | Words | % of words | Executable | % of lines |" )
    print( "|---|---:|---:|---:|---:|---:|---:|---:|" )
    totals = collections.defaultdict( collections.Counter )
    for record in records:
        total = totals[ record[ "category" ] ]
        total[ "files" ] += 1
        for key in ( "lines", "words", "code" ): total[ key ] += record.get( key, 0 )
    for category, total in sorted( totals.items(), key=lambda item: -item[ 1 ][ "lines" ] ):
        print( f"| {category} | {total['files']} | {total['lines']:,} | {100 * total['lines'] / total_lines:.1f}% "
               f"| {total['words']:,} | {100 * total['words'] / total_words:.1f}% "
               f"| {total['code']:,} | {100 * total['code'] / total_lines:.1f}% |" )
    print( "\n| Python | Files | Code lines | Docstring per code line | Comment per code line | Definitions documented | Contract style |" )
    print( "|---|---:|---:|---:|---:|---:|---:|" )
    for category in ( "app", "test", "tooling" ):
        group = [ record for record in records if record[ "category" ] == category and "definitions" in record ]
        if not group: continue
        summed = collections.Counter()
        for record in group:
            for key in ( "code", "docstring", "comment", "definitions", "documented", "contract" ): summed[ key ] += record[ key ]
        code = max( summed[ "code" ], 1 )
        print( f"| {category} | {len( group )} | {summed['code']:,} | {summed['docstring'] / code:.2f} | {summed['comment'] / code:.2f} "
               f"| {100 * summed['documented'] / max( summed['definitions'], 1 ):.0f}% "
               f"| {100 * summed['contract'] / max( summed['documented'], 1 ):.0f}% |" )
    inlined = sum( record.get( "markdown_python", 0 ) for record in records )
    failed = [ record[ "path" ] for record in records if record.get( "parse_failed" ) ]
    print( f"\nReference Python inlined in markdown: {inlined:,} lines" )
    if failed: print( f"Python files that did not parse ({len( failed )}): {', '.join( failed )}" )


def main():
    parser = argparse.ArgumentParser( description="Lines and words of the repository by category." )
    parser.add_argument( "repository", nargs="?", default=str( pathlib.Path( __file__ ).resolve().parents[ 2 ] ) )
    parser.add_argument( "--json", action="store_true", help="one JSON record per file instead of the tables" )
    arguments = parser.parse_args()
    repository = pathlib.Path( arguments.repository )
    records = [ record for record in ( measure_file( repository, path ) for path in list_files( repository ) ) if record ]
    if arguments.json:
        for record in records: print( json.dumps( record ) )
    else:
        print_report( records )


if __name__ == "__main__":
    main()
