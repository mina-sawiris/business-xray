"""Allow exactly one read-only query on approved tables."""
import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from .schema_context import ALLOWED_TABLES

FORBIDDEN_NODES = (exp.Insert, exp.Update, exp.Delete, exp.Create, exp.Drop, exp.Alter,
                   exp.Merge, exp.Command, exp.Into, exp.Lock)
# Functions sqlglot does not recognise are rejected unless listed here.
EXTRA_FUNCTIONS = {"age", "date_part", "make_date", "percentile_cont", "width_bucket"}


class UnsafeSQL(ValueError):
    pass


def validate(sql: str) -> str:
    """Return a cleaned version of the query, or raise UnsafeSQL."""
    try:
        statements = [s for s in sqlglot.parse(sql, read="postgres") if s is not None]
    except SqlglotError as e:
        raise UnsafeSQL(f"Could not parse SQL: {e}") from e
    if len(statements) != 1:
        raise UnsafeSQL("Exactly one statement is allowed")
    tree = statements[0]
    if not isinstance(tree, (exp.Select, exp.SetOperation)):
        raise UnsafeSQL("Only SELECT queries are allowed")

    ctes = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
    for node in tree.walk():
        if isinstance(node, FORBIDDEN_NODES):
            raise UnsafeSQL(f"Forbidden operation: {type(node).__name__}")
        if isinstance(node, exp.Anonymous) and node.name.lower() not in EXTRA_FUNCTIONS:
            raise UnsafeSQL(f"Function not allowed: {node.name}")
        if isinstance(node, exp.Table):
            if not isinstance(node.this, exp.Identifier):
                continue  # table function, already checked as a function
            name, schema = node.name.lower(), node.db.lower()
            if node.catalog or schema not in ("", "public") or name.startswith("pg_"):
                raise UnsafeSQL(f"Table not allowed: {node.sql()}")
            if name not in ALLOWED_TABLES and not (name in ctes and not schema):
                raise UnsafeSQL(f"Table not allowed: {name}")
    return tree.sql(dialect="postgres", comments=False)
