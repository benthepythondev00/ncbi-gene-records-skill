# Actor inputs

The Actor is `benthepythondev/ncbi-gene-records-scraper` (build 1.0.1). It reads two input keys.

| Key | Type | Required | Default | Limits |
| --- | --- | --- | --- | --- |
| `query` | string | yes in practice | `BRCA1[gene] AND human[organism]` | NCBI Gene search expression; keep under 2,000 characters |
| `maxResults` | integer | no | `3` | 1 to 1,000; values are clamped by the Actor |

If `query` is omitted or empty, NCBI receives an empty term and typically returns no rows, which the Actor reports as a clear failure.

## Request mapping

The Actor issues a GET request to:

`https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi`

with `db=gene`, `term=<query>`, `retmode=json` and `retmax=<maxResults>`. The rows come from the `esearchresult.idlist` array in the response.

- No NCBI API key or user login is required.
- No proxy is used; the request goes directly to the NCBI E-utilities endpoint.
- Transient failures (HTTP 408, 425, 429, 500, 502, 503, 504 and network timeouts) are retried up to four times with increasing backoff.
- A non-retryable error response or an empty result list fails the run with an explicit error instead of returning a misleading empty dataset.
- Each row is written separately to the default Apify dataset, where the pay-per-event result charge applies.

## Cost and caps

- `apify-actor-start`: `$0.00005` once per run on the Free plan.
- `apify-default-dataset-item`: `$0.0025` per returned result on the Free plan.
- Lower prices apply on Bronze, Silver, Gold, Platinum and Diamond plans.
- Pass `maxTotalChargeUsd` in the Apify request query string to cap spending.

The bundled script computes the worst-case cap as `maxResults * 0.0025 + 0.00005`, rounded to five decimals.
