-- Rank polymorphic JSON paths by conflict rate
SELECT
    collection_name,
    json_path,
    observed_types,
    conflict_docs,
    ROUND(100.0 * conflict_docs / total_docs, 3) AS conflict_pct
FROM mongo_schema_conflicts
ORDER BY conflict_docs DESC;
