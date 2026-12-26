"""Resolve company identifiers from offline records, retaining ambiguous cases."""

import re
from pathlib import Path
from urllib.parse import urlsplit

import duckdb

SLUG = re.compile(r"[a-z0-9][a-z0-9_-]{0,99}")
MISSING = {"null", "none", "nan", "n/a", "na", "unknown", "undefined", "-", ""}


def normalize_slug(value):
    token = (value or "").strip().lower()
    if token not in MISSING and SLUG.fullmatch(token):
        return token
    return None


def company_slug(value):
    """Parse a company path or a company URL. Never look up a remote page."""
    raw = (value or "").strip().lower()
    if not raw or "\\" in raw or any(c.isspace() for c in raw):
        return None
    if raw.startswith("/company/"):
        raw = "https://www.linkedin.com" + raw
    elif "://" not in raw:
        raw = "https://" + raw
    try:
        parsed = urlsplit(raw)
        if parsed.scheme not in {"http", "https"} or parsed.username is not None:
            return None
        if not re.fullmatch(r"(?:[a-z0-9-]+\.)*linkedin\.com", parsed.netloc):
            return None
        parts = parsed.path.split("/")
        if len(parts) >= 3 and parts[1] == "company":
            return normalize_slug(parts[2])
    except ValueError:
        return None
    return None


def resolve(db):
    """Return one decision per source ID. Tables may contain repeated rows."""
    for name, fn in (
        ("company_slug", company_slug),
        ("normalize_slug", normalize_slug),
    ):
        db.create_function(name, fn, ["VARCHAR"], "VARCHAR", null_handling="special")
    try:
        return db.execute(
            Path(__file__).with_name("matches.sql").read_text(encoding="utf-8")
        ).fetchall()
    finally:
        db.remove_function("company_slug")
        db.remove_function("normalize_slug")


def example(db):
    db.execute("""
    CREATE TABLE registry(firm_id VARCHAR NOT NULL, slug VARCHAR);
    INSERT INTO registry VALUES ('A','demo-north-01'),('A','DEMO-NORTH-01'),
        ('B','demo-shared-02'),('C','demo-shared-02'),('D','demo-east-03');
    CREATE TABLE source(source_id VARCHAR NOT NULL, company_url VARCHAR, slug VARCHAR);
    INSERT INTO source VALUES
        ('01','https://www.linkedin.com/company/Demo-North-01/about/?ref=x',NULL),
        ('02',NULL,'demo-shared-02'),
        ('03','/company/demo-north-01','demo-east-03'),
        ('04','https://www.linkedin.com/in/person',NULL),
        ('05',NULL,'demo-new-04'),
        ('06',NULL,'demo-east-03'),('06',NULL,'DEMO-EAST-03');
    """)


if __name__ == "__main__":
    with duckdb.connect() as db:
        example(db)
        print("ID  decision             firm  keys  candidates")
        for row, decision, firm, keys, candidates in resolve(db):
            print(
                f"{row:3} {decision:20} {firm or '-':5} {keys:4}  {candidates or '-'}"
            )
