# Output fields

Each dataset item is one NCBI Gene record returned by the esearch endpoint.

| Field | Type | Description |
| --- | --- | --- |
| `gene_id` | string | Numeric NCBI Gene ID from `esearchresult.idlist` |
| `query` | string | The search expression supplied in the input |
| `record_url` | string | `https://www.ncbi.nlm.nih.gov/gene/{gene_id}` |
| `source` | string | Always `NCBI Gene` |
| `scraped_at` | string | ISO 8601 UTC timestamp when the row was written |

The Actor itself returns only these fields. It does not fetch gene summaries, sequences, coordinates or RefSeq/UniProt accessions.

## Enrichment fields (bundled script only)

When the script runs with `--enrich`, it fetches the free NCBI E-utilities esummary endpoint for the returned gene IDs and adds these fields to each row:

| Field | Type | Description |
| --- | --- | --- |
| `symbol` | string or null | Official gene symbol, for example `BRCA1` |
| `gene_name` | string or null | Full gene name, for example `BRCA1 DNA repair associated` |
| `organism` | string or null | Scientific name, for example `Homo sapiens` |
| `chromosome` | string or null | Chromosome assignment from esummary |
| `map_location` | string or null | Cytogenetic map location, for example `17q21.31` |
| `aliases` | array of strings | Known aliases, empty when none are published |

Enrichment calls NCBI directly and adds no Apify cost. If the esummary request fails, the script prints a warning to stderr and returns the original Actor rows unchanged.
