# Prepared artifacts: local only

Run python -m reviewlens.prepare. This creates reviews.csv, duplicate_audit.csv, near_duplicate_edges.csv, quarantine.csv, and 11 candidate manifests. Run python -m reviewlens.simulate --prepare-batches for shared batch IDs.

Aggregate counts and hashes are in reports/. Candidate manifests await Ashok review before final freeze. Raw/processed review data and manifests remain ignored by Git.
