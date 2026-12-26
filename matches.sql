-- Treat a URL and a bare slug as separate evidence. Do not pick the first hit.
WITH evidence AS (
    SELECT source_id, company_slug(company_url) AS token FROM source
    UNION
    SELECT source_id, normalize_slug(slug) AS token FROM source
), directory AS (
    SELECT DISTINCT firm_id, normalize_slug(slug) AS token FROM registry
), audit AS (
    SELECT source_id, count(DISTINCT e.token) AS keys_found,
        count(DISTINCT firm_id) AS firms_found,
        string_agg(DISTINCT firm_id, ', ' ORDER BY firm_id) AS candidates
    FROM evidence e LEFT JOIN directory d ON e.token=d.token
    GROUP BY source_id
), decisions AS (
    SELECT *, CASE
        WHEN keys_found=0 THEN 'no_valid_key'
        WHEN keys_found>1 THEN 'conflicting_keys'
        WHEN firms_found=0 THEN 'unmatched'
        WHEN firms_found>1 THEN 'ambiguous'
        ELSE 'matched'
    END AS decision
    FROM audit
)
SELECT source_id, decision,
       CASE WHEN decision='matched' THEN candidates END AS firm_id,
       keys_found, candidates
FROM decisions ORDER BY source_id;
