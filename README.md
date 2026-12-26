# Company entity resolution

An offline Python and DuckDB workflow for linking company records to a registry. It normalizes company URLs and slugs, deduplicates repeated observations and preserves conflicting evidence for review.

[中文](README.zh-CN.md)

This is a standalone adaptation of the identifier-matching step in an accelerator research workflow. All examples are fictional. The code makes no web requests and includes no partner data, employee records or private crosswalks.

## Run locally

Use Python 3.11 in a fresh virtual environment.

```bash
python -m pip install -r requirements.txt
python -m unittest -v
python resolve.py
```

## When should a record match?

A source ID receives a firm ID only when it has exactly one valid normalized key and that key points to a single distinct firm. Repeated rows for the same firm are harmless. Two different keys trigger review even when just one appears in the registry.

| Example ID | Evidence | Decision | Assigned firm |
| --- | --- | --- | --- |
| 01 | Company URL with a trailing path and query string | `matched` | A |
| 02 | One slug shared by firms B and C | `ambiguous` | — |
| 03 | URL and slug point to different firms | `conflicting_keys` | — |
| 04 | A personal profile URL | `no_valid_key` | — |
| 05 | Well-formed slug absent from the registry | `unmatched` | — |
| 06 | Repeated rows with different capitalization | `matched` | D |

A collision stays visible in the candidate list. Keeping those rows separate prevents a many-to-many join from silently duplicating firms in a downstream panel.

## Use your own local tables

Create two DuckDB relations with text columns. Use a stable, non-null `source_id` and `firm_id`. Multiple rows per ID are allowed.

- `source(source_id, company_url, slug)` contains the records to link.
- `registry(firm_id, slug)` maps known identifiers to firms.

Call `resolve(db)` from [resolve.py](resolve.py) on that connection. The [SQL query](matches.sql) returns one row per source ID with a decision, nullable firm ID, distinct key count and ordered candidate list. Reserve the function names `company_slug` and `normalize_slug` for the resolver.

## Limits

This step assumes identifiers were collected separately. It accepts LinkedIn company paths and a conservative set of ASCII slugs. It does not infer identity from names, recover URL changes, detect reassigned slugs or validate time periods. A unique match can still be wrong. Audit a labeled sample before interpreting coverage as quality.

[Tests](test_resolution.py) cover invalid hosts, non-company paths, missing values, registry collisions, conflicting evidence and repeatability.
