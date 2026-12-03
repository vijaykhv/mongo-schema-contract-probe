-- Semi-structured schema conflict register
CREATE TABLE IF NOT EXISTS mongo_schema_conflicts (
    collection_name TEXT NOT NULL,
    json_path TEXT NOT NULL,
    observed_types TEXT NOT NULL,
    conflict_docs INT NOT NULL,
    total_docs INT NOT NULL
);
