# NCBI Gene query syntax

The Actor passes your `query` value as the `term` parameter to NCBI Gene esearch. NCBI's search syntax supports field tags in square brackets and boolean operators.

Common field tags:

| Tag | Matches | Example |
| --- | --- | --- |
| `[gene]` | gene symbol or name | `BRCA1[gene]` |
| `[alias]` | known gene aliases | `p53[alias]` |
| `[organism]` | organism name | `human[organism]` |
| `[taxonomy id]` | NCBI taxonomy ID | `9606[taxonomy id]` |
| `[disease]` | disease association | `"breast cancer"[disease]` |
| `[chromosome]` | chromosome | `17[chromosome]` |
| `[text word]` | words in gene records | `"DNA repair"[text word]` |
| `[accession]` | sequence or record accession | `NM_007294[accession]` |

Boolean operators: `AND`, `OR`, `NOT`. Quote multi-word phrases. Combine an organism filter with a symbol or disease term to keep results focused.

## Example queries

| Goal | Query |
| --- | --- |
| Human BRCA1 record | `BRCA1[gene] AND human[organism]` |
| Human TP53 record | `TP53[gene] AND human[organism]` |
| Mouse insulin genes | `insulin[gene] AND mouse[organism]` |
| Human genes linked to a disease | `"breast cancer"[disease] AND human[organism]` |
| Human genes matching a function | `"DNA repair"[text word] AND human[organism]` |
| Search by alias | `p53[alias] AND human[organism]` |

## Limits and rate guidance

- Keep `maxResults` small for the first run (3 to 10) and raise it only after the query returns the expected genes.
- NCBI E-utilities allows about 3 requests per second without an API key. The Actor retries HTTP 429 responses with backoff.
- The Actor caps `maxResults` at 1,000 per run. For larger result sets, narrow the query or split it into several runs.
- Always verify consequential results on the linked `https://www.ncbi.nlm.nih.gov/gene/{gene_id}` page.

## Official references

- NCBI Gene help: https://www.ncbi.nlm.nih.gov/books/NBK49540/
- Entrez help: https://www.ncbi.nlm.nih.gov/books/NBK3841/
- NCBI Gene search: https://www.ncbi.nlm.nih.gov/gene/
- E-utilities esearch: https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi
