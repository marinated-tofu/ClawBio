"""Known-answer tests for the read-only SQL gate and the cost safeguards.

The expected answers come from Google's own documentation of BigQuery's statement categories,
not from this skill's behaviour:

- Data manipulation language: INSERT, DELETE, TRUNCATE TABLE, UPDATE, MERGE
  (https://cloud.google.com/bigquery/docs/reference/standard-sql/dml-syntax)
- Data definition language: CREATE / ALTER / DROP of schemas, tables, views, functions and more
  (https://cloud.google.com/bigquery/docs/reference/standard-sql/data-definition-language)
- Procedural language: DECLARE, SET, BEGIN...END, IF, WHILE, LOOP, CALL, EXECUTE IMMEDIATE,
  RAISE, RETURN (https://cloud.google.com/bigquery/docs/reference/standard-sql/procedural-language)
- Other statements that write outside the query: EXPORT DATA, LOAD DATA
  (https://cloud.google.com/bigquery/docs/reference/standard-sql/other-statements)

The skill promises "accepts SELECT / WITH queries only", so every statement that is not a query
has to be refused, whatever this implementation happens to check for. The accepted half of the
file matters just as much: a gate that refuses ordinary SQL sends the user to write their own
BigQuery client, which is the thing this skill exists to avoid.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR))

import bigquery_public as skill  # noqa: E402
from bigquery_models import DEFAULT_MAX_BYTES_BILLED, DEFAULT_MAX_ROWS  # noqa: E402


# --------------------------------------------------------------------------------------------
# Every statement that is not a query is refused
# --------------------------------------------------------------------------------------------

WRITING_STATEMENTS = [
    # DML
    "INSERT INTO dataset.table (x) VALUES (1)",
    "UPDATE dataset.table SET x = 1 WHERE TRUE",
    "DELETE FROM dataset.table WHERE TRUE",
    "TRUNCATE TABLE dataset.table",
    "MERGE dataset.target t USING dataset.source s ON t.id = s.id WHEN MATCHED THEN DELETE",
    # DDL
    "CREATE TABLE dataset.table (x INT64)",
    "CREATE OR REPLACE VIEW dataset.view AS SELECT 1",
    "CREATE SCHEMA dataset",
    "ALTER TABLE dataset.table ADD COLUMN y INT64",
    "DROP TABLE dataset.table",
    "DROP SCHEMA dataset",
    # Procedural
    "DECLARE x INT64 DEFAULT 1",
    "SET x = 1",
    "CALL dataset.my_procedure()",
    "BEGIN SELECT 1; END",
    "EXECUTE IMMEDIATE 'SELECT 1'",
    # Writes outside the query
    "EXPORT DATA OPTIONS(uri='gs://bucket/*.csv') AS SELECT 1",
    "LOAD DATA INTO dataset.table FROM FILES(uris=['gs://bucket/f.csv'])",
]


@pytest.mark.parametrize("statement", WRITING_STATEMENTS, ids=lambda s: s.split()[0].lower() + "-" + s.split()[1].lower())
def test_a_statement_that_is_not_a_query_is_refused(statement):
    with pytest.raises(skill.QueryValidationError):
        skill.validate_read_only_sql(statement)


@pytest.mark.parametrize(
    "statement",
    [
        "SELECT 1; DELETE FROM dataset.table",
        "SELECT 1;\nDROP TABLE dataset.table",
        "SELECT 1 AS x; EXPORT DATA OPTIONS(uri='gs://bucket/*.csv') AS SELECT 1",
        "WITH a AS (SELECT 1) SELECT * FROM a; UPDATE dataset.t SET x = 1 WHERE TRUE",
    ],
)
def test_a_write_smuggled_after_a_semicolon_is_refused(statement):
    """A second statement is where a read-only gate on the first statement alone would let a write
    through, so it is refused by the statement count rather than by keyword."""
    with pytest.raises(skill.QueryValidationError, match="Multiple SQL statements"):
        skill.validate_read_only_sql(statement)


# --------------------------------------------------------------------------------------------
# Ordinary queries are accepted, including ones that merely mention a forbidden word
# --------------------------------------------------------------------------------------------

@pytest.mark.parametrize(
    "query",
    [
        "SELECT corpus, word FROM `bigquery-public-data.samples.shakespeare` LIMIT 5",
        "WITH top AS (SELECT word FROM `bigquery-public-data.samples.shakespeare`) SELECT * FROM top",
        "SELECT COUNT(*) FROM `bigquery-public-data.samples.shakespeare`",
        "SELECT 1 UNION ALL SELECT 2",
        "SELECT * FROM UNNEST([1, 2, 3]) AS n",
        "SELECT CASE WHEN TRUE THEN 1 ELSE 0 END AS flag",
        "SELECT x FROM t WHERE x IN (SELECT y FROM u)",
        # A forbidden keyword inside a string literal is data, not a statement.
        "SELECT * FROM `p.d.t` WHERE note = 'DELETE FROM x'",
        # ... and inside a comment it is not executed at all.
        "SELECT 1 /* DROP TABLE t */",
        "SELECT 1 -- ; DROP TABLE t",
        # A backticked identifier that contains one is still an identifier.
        "SELECT * FROM `project.dataset.delete_me`",
        # Underscored names are not the keyword.
        "SELECT offset_set, settings FROM `p.d.t`",
        "SELECT 1;",  # one trailing semicolon is a complete single statement
    ],
)
def test_an_ordinary_query_is_accepted(query):
    assert skill.validate_read_only_sql(query)


def test_a_trailing_semicolon_is_dropped_rather_than_passed_to_bigquery():
    assert skill.validate_read_only_sql("SELECT 1 AS ok;") == "SELECT 1 AS ok"


def test_an_empty_query_is_refused():
    with pytest.raises(skill.QueryValidationError, match="empty"):
        skill.validate_read_only_sql("   \n  ")


@given(
    note=st.text(alphabet=st.characters(blacklist_characters="'\\\x00"), min_size=0, max_size=40),
    keyword=st.sampled_from(["DELETE FROM t", "DROP TABLE t", "INSERT INTO t", "UPDATE t SET x = 1"]),
)
@settings(max_examples=50, deadline=None)
def test_a_keyword_inside_a_string_literal_never_refuses_the_query(note, keyword):
    """Whatever a user puts in a WHERE clause is data: a gate that reads it as SQL is unusable."""
    query = f"SELECT * FROM `p.d.t` WHERE note = '{note}{keyword}'"
    assert skill.validate_read_only_sql(query)


# --------------------------------------------------------------------------------------------
# The cost safeguards the SKILL.md promises
# --------------------------------------------------------------------------------------------

def test_the_billed_byte_cap_is_one_gigabyte_by_default():
    """SKILL.md tells the user the cap is 1 GB, and BigQuery fails a job that would exceed it."""
    assert DEFAULT_MAX_BYTES_BILLED == 1_000_000_000
    assert DEFAULT_MAX_ROWS == 100


def test_dry_run_is_off_unless_asked_for():
    """The opposite of what SKILL.md said until 0.2.2: a query runs and is billed without it.

    Pinned so the documentation and the default cannot drift apart again: if someone makes
    --dry-run the default, this test fails and the Safety section has to be rewritten with it.
    """
    parser = skill.build_parser()
    defaults = parser.parse_args(["--query", "SELECT 1", "--output", "/tmp/x"])
    assert defaults.dry_run is False
    assert defaults.max_bytes_billed == DEFAULT_MAX_BYTES_BILLED
    assert parser.parse_args(["--query", "SELECT 1", "--output", "/tmp/x", "--dry-run"]).dry_run is True
