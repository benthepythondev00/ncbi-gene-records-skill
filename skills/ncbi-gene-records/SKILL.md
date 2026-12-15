---
name: ncbi-gene-records
description: Search NCBI Gene with Entrez queries and return gene IDs with record URLs through the NCBI Gene Records Scraper Apify Actor. Use for gene lookup, gene symbol or organism searches, bioinformatics datasets and pipeline enrichment; optionally resolve symbols, names, organism, chromosome location and aliases from NCBI E-utilities.
---

# NCBI Gene Records

## What this skill does

NCBI Gene Records runs the public [NCBI Gene Records Scraper Apify Actor](https://apify.com/benthepythondev/ncbi-gene-records-scraper) with an NCBI Gene search expression and returns one row per matching gene: `gene_id`, the echoed `query`, a `record_url` pointing at the NCBI Gene page, `source` and `scraped_at`. The Actor calls the official NCBI E-utilities esearch endpoint (no API key required) and fails clearly when nothing matches.

| Field | Type | Meaning |
| --- | --- | --- |
| `gene_id` | string | Numeric NCBI Gene ID from the esearch result |
| `query` | string | The search expression you sent |
| `record_url` | string | `https://www.ncbi.nlm.nih.gov/gene/{gene_id}` |
| `source` | string | `NCBI Gene` |
| `scraped_at` | string | ISO 8601 UTC timestamp |

With the bundled script's `--enrich` flag, each row also gets free gene summary metadata from the NCBI E-utilities esummary endpoint: `symbol`, `gene_name`, `organism`, `chromosome`, `map_location` and `aliases`.

Use it when a task asks for an NCBI Gene ID, a gene symbol search restricted to an organism, a list of genes matching a disease or functional term, or gene IDs to join with other bioinformatics tables. Do not use it for DNA or protein sequences, full RefSeq records, clinical interpretation, or bulk downloads beyond the Actor's 1,000 result ceiling per run.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/account/integrations) and export it as `APIFY_TOKEN`, or sign in with the Apify CLI (`apify login`).
2. Install this skill:

```bash
npx skills add benthepythondev00/ncbi-gene-records-skill --skill ncbi-gene-records -y
```

3. Or connect to the Actor directly through the Apify MCP server:

`https://mcp.apify.com/?tools=benthepythondev/ncbi-gene-records-scraper`

## Cost rule

The Actor charges `$0.0025` per returned result on the Apify Free plan (`$2.50` per 1,000 results), plus a `$0.00005` one-time Actor Start event. Paid Apify plans get lower per-result prices, and the [Actor page](https://apify.com/benthepythondev/ncbi-gene-records-scraper) shows pricing from `$2.00` per 1,000 results. Before the first paid run, state the estimated cost (10 results is about `$0.0251`) and cap the run with `maxTotalChargeUsd`. The bundled script computes the cap from `--max-results` and accepts an explicit `--max-charge-usd`.

## Quick start with the bundled script

The script uses only the Python standard library.

```bash
export APIFY_TOKEN=...
python3 skills/ncbi-gene-records/scripts/query_ncbi_gene.py \
  --query "BRCA1[gene] AND human[organism]" --max-results 5
```

Preview the request and cost cap without spending:

```bash
python3 skills/ncbi-gene-records/scripts/query_ncbi_gene.py \
  --query "BRCA1[gene] AND human[organism]" --max-results 5 --dry-run
```

Add `--enrich` to resolve gene symbols and names from NCBI esummary (free, no Apify charge):

```bash
python3 skills/ncbi-gene-records/scripts/query_ncbi_gene.py \
  --query "TP53[gene] AND human[organism]" --max-results 5 --enrich
```

Other flags: `--max-charge-usd 0.10`, `--timeout 300`, `--output rows.json`, `--token ...`. Run `--help` for the full list.

## Direct Actor input

The Actor reads two keys (see [references/actor-inputs.md](references/actor-inputs.md)):

| Key | Type | Default | Notes |
| --- | --- | --- | --- |
| `query` | string | `BRCA1[gene] AND human[organism]` | NCBI Gene search expression, passed as the `term` parameter |
| `maxResults` | integer | `3` | 1 to 1,000, clamped by the Actor |

Direct synchronous API example:

```bash
curl -sS -X POST \
  "https://api.apify.com/v2/acts/benthepythondev~ncbi-gene-records-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.03" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"BRCA1[gene] AND human[organism]","maxResults":10}'
```

The `maxTotalChargeUsd` cap goes in the URL query string, never in the JSON body.

## Query syntax

NCBI Gene accepts Entrez field tags and boolean operators. Common patterns:

- Exact symbol: `BRCA1[gene] AND human[organism]`
- Disease and organism: `"breast cancer"[disease] AND human[organism]`
- Function term: `"DNA repair"[text word] AND human[organism]`
- Cross-species: `insulin[gene] AND mouse[organism]`
- Alias search: `p53[alias] AND human[organism]`

See [references/ncbi-query-syntax.md](references/ncbi-query-syntax.md) for the field tags and query-building tips.

## Workflow

1. Write the narrowest NCBI Gene query, usually with an organism filter.
2. Estimate cost from `maxResults` and run with `maxTotalChargeUsd` set.
3. Inspect the returned `gene_id` rows and `record_url` links. Use `--enrich` when you need symbols or gene names.
4. Verify any consequential result against the linked NCBI Gene page before using it.
5. Cite the gene IDs, the query and NCBI as the source.

## References

- [references/actor-inputs.md](references/actor-inputs.md): Actor input keys, request mapping, limits and retries.
- [references/output-fields.md](references/output-fields.md): exact output fields and enrichment fields.
- [references/ncbi-query-syntax.md](references/ncbi-query-syntax.md): NCBI Gene field tags, examples and rate-limit notes.
- [examples/input-brca1.json](examples/input-brca1.json): runnable Actor input.
- [examples/real-sample-output.json](examples/real-sample-output.json): one row built from a live NCBI Gene esearch response.

## Attribution

Built by Ben ([benthepythondev on Apify](https://apify.com/benthepythondev)). Live Actor, pricing and input schema: [NCBI Gene Records Scraper on Apify](https://apify.com/benthepythondev/ncbi-gene-records-scraper). Related Apify Actors: [PubChem Compounds Scraper](https://apify.com/benthepythondev/pubchem-compounds-scraper), [UniProt Proteins Scraper](https://apify.com/benthepythondev/uniprot-proteins-scraper), [NASA Space Intelligence](https://apify.com/benthepythondev/nasa-space-intelligence).
