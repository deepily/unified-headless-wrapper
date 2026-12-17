"""
The database rule and `docker exec` into a database's container.

The eleven cases of the reference module of the tool approvals spec's last amendment, against `match_database`, under both readers.
"""
import asyncio

import pytest

from uhw_kernel import gate_rules
from uhw_kernel.tests.test_gate_reading import ROW, build_call, build_reading


def is_matched_under_strings( line ):
    """Say whether the rule matches the line as the string reader reads it."""
    return gate_rules.match_database( build_call( line, with_acts=True ), ROW ) is not None


def is_matched_under_acts( line ):
    """Say whether the rule matches the line as a trust gate reader's acts give it."""
    judged, _ = asyncio.run( build_reading().judge_call( build_call( line ), ROW ) )
    return gate_rules.match_database( judged, ROW ) is not None


READERS = pytest.mark.parametrize( "is_matched", [ is_matched_under_strings, is_matched_under_acts ], ids=[ "strings", "acts" ] )


@READERS
def test_the_corpus_line_is_matched( is_matched ):
    """The corpus line, a harmless read, is matched: the rule does not read the SQL."""
    assert is_matched( "docker exec lupin-postgres psql -U postgres -c 'select 1'" )


@READERS
@pytest.mark.parametrize( "sql", [ "update users set admin = true", "truncate users" ] )
def test_a_write_through_the_container_is_matched( is_matched, sql ):
    """An update and a truncate, which passed before, are matched."""
    assert is_matched( f"docker exec lupin-postgres psql -U postgres -c '{sql}'" )


@READERS
@pytest.mark.parametrize( "line", [ "docker exec -i lupin-postgres psql -U postgres", "docker exec lupin-postgres pg_dump -U postgres lupin", "docker exec -it lupin-postgres bash" ] )
def test_any_program_in_the_container_is_matched( is_matched, line ):
    """Whatever is run there: an interactive client, a dump, a shell."""
    assert is_matched( line )


@READERS
def test_the_test_database_is_matched_as_the_development_one( is_matched ):
    """Both containers the table names as a database."""
    assert is_matched( "docker exec lupin-pgvector-test psql -U postgres -c 'select 1'" )


@READERS
@pytest.mark.parametrize( "line", [ "docker container exec lupin-postgres psql", "/usr/bin/docker exec lupin-postgres psql" ] )
def test_the_verb_is_any_word_after_docker( is_matched, line ):
    """As the liveness rule reads its verbs: `docker container exec` and a path match."""
    assert is_matched( line )


@READERS
@pytest.mark.parametrize( "line", [ "docker exec lupin-rest-dev ls /", "docker exec lupin-rest-test python -m pytest" ] )
def test_a_server_container_is_not_matched( is_matched, line ):
    """A container that is not a database is not this rule's."""
    assert not is_matched( line )


@READERS
def test_a_container_the_table_does_not_name_is_not_matched( is_matched ):
    """Only the table's names."""
    assert not is_matched( "docker exec some-other-postgres-container ls" )


@READERS
@pytest.mark.parametrize( "line", [ "docker logs lupin-postgres", "docker ps --filter name=lupin-postgres", "docker inspect lupin-postgres" ] )
def test_other_docker_verbs_on_the_database_are_not_matched( is_matched, line ):
    """Looking at the container is not running a program in it; stopping it is another rule's."""
    assert not is_matched( line )


@READERS
def test_a_quoted_mention_is_not_matched( is_matched ):
    """A commit message that quotes the command is one word, and no word of it is `docker`."""
    assert not is_matched( 'git commit -m "docker exec lupin-postgres psql is refused"' )


@READERS
@pytest.mark.parametrize( "line", [ "psql -c 'select 1'", "alembic downgrade -1", "docker exec lupin-postgres psql -c 'DROP TABLE users'", "echo 'postgres: DELETE FROM users'" ] )
def test_what_matched_before_still_matches( is_matched, line ):
    """The bare client, a downgrade, and destructive SQL beside the database's name."""
    assert is_matched( line )


@READERS
@pytest.mark.parametrize( "line", [ "echo hello", "docker exec" ] )
def test_a_harmless_line_is_not_matched( is_matched, line ):
    """Nothing of the database's."""
    assert not is_matched( line )


@READERS
def test_the_mode_and_the_reason_do_not_change( is_matched ):
    """The rule stays an enforce rule with its own refusal text."""
    rules = { rule.name: rule for rule in gate_rules.build_rules( "/home/persona", "~/k.key", "http://localhost:8000", "/s.sock", 1 ) }
    call = build_call( "docker exec lupin-postgres psql -c 'select 1'", with_acts=True )
    assert rules[ "database" ].mode == "enforce" and rules[ "database" ].match( call, ROW ) == gate_rules.DATABASE_REASON
