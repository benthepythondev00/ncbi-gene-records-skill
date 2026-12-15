# NCBI Gene Records: Agent Skill (SKILL.md) for coding agents

NCBI Gene Records is an Apify Actor that runs NCBI Gene search expressions through the official NCBI E-utilities endpoint and returns clean JSON rows with gene IDs and NCBI record links. This repository packages it as a portable agent skill (`skills/ncbi-gene-records/SKILL.md`) so Claude Code, Cursor, Codex, Gemini CLI and other agents that load Agent Skills can look up genes and resolve symbols without writing request code.

The skill teaches an agent when to use the Actor, which input keys it reads, what each paid run costs and how to cap it. The bundled Python script uses only the standard library, prints JSON rows, and can optionally enrich rows with free gene summary metadata from NCBI esummary.

## Install

```bash
npx skills add benthepythondev00/ncbi-gene-records-skill --skill ncbi-gene-records -y
```

Requires an Apify API token in `APIFY_TOKEN` (or the Apify CLI sign-in) for live runs. A dry run needs no token.

## Quick start

```bash
export APIFY_TOKEN=...
python3 skills/ncbi-gene-records/scripts/query_ncbi_gene.py \
  --query "BRCA1[gene] AND human[organism]" --max-results 5
```

Preview the exact request and cost cap without spending:

```bash
python3 skills/ncbi-gene-records/scripts/query_ncbi_gene.py \
  --query "BRCA1[gene] AND human[organism]" --max-results 5 --dry-run
```

Add `--enrich` to merge gene symbol, name, organism, chromosome, map location and aliases from the free NCBI E-utilities esummary endpoint:

```bash
python3 skills/ncbi-gene-records/scripts/query_ncbi_gene.py \
  --query "TP53[gene] AND human[organism]" --max-results 5 --enrich
```

The Actor is billed at `$0.0025` per returned result plus a `$0.00005` start event on the Apify Free plan (`$2.50` per 1,000 results; lower tiers on paid plans, the [Actor page](https://apify.com/benthepythondev/ncbi-gene-records-scraper) shows from `$2.00` per 1,000). State the estimated cost before the first paid run and keep the `maxTotalChargeUsd` cap.

## What is inside

| File | Contents |
| --- | --- |
| [skills/ncbi-gene-records/SKILL.md](skills/ncbi-gene-records/SKILL.md) | Skill instructions with YAML frontmatter (`name`, `description`) and progressive disclosure to references. |
| [skills/ncbi-gene-records/scripts/query_ncbi_gene.py](skills/ncbi-gene-records/scripts/query_ncbi_gene.py) | Standard-library CLI: validates the query, estimates cost, enforces a charge cap, calls the Apify REST API, prints JSON rows, and optionally enriches with NCBI esummary. |
| [skills/ncbi-gene-records/references/actor-inputs.md](skills/ncbi-gene-records/references/actor-inputs.md) | Actor input keys, request mapping, limits, retries and cost. |
| [skills/ncbi-gene-records/references/output-fields.md](skills/ncbi-gene-records/references/output-fields.md) | Exact Actor output fields and optional enrichment fields. |
| [skills/ncbi-gene-records/references/ncbi-query-syntax.md](skills/ncbi-gene-records/references/ncbi-query-syntax.md) | NCBI Gene field tags, example queries and rate guidance. |
| [skills/ncbi-gene-records/examples/real-sample-output.json](skills/ncbi-gene-records/examples/real-sample-output.json) | One row built from a live NCBI Gene esearch response. |
| [scripts/generate_snapshot.py](scripts/generate_snapshot.py) | Refreshes `data/actor.json` from the public Apify Store API and fails on drift with `--check`. |
| [tests/test_skill.py](tests/test_skill.py) | Offline checks for frontmatter, links, script mapping, cost caps, enrichment and snapshot consistency. |

## Data source and limits

The Actor calls the public NCBI Gene esearch endpoint, needs no NCBI API key, and returns the gene IDs from `esearchresult.idlist` plus a direct NCBI Gene link for each ID. It does not return sequences, coordinates or full gene summaries; use the optional esummary enrichment or the linked NCBI page when you need those fields.

NCBI E-utilities allows about 3 requests per second without an API key. The Actor retries transient errors and rate limits with backoff, and fails clearly when a query returns no rows.

## Verify locally

```bash
python3 -m unittest discover -s tests -v
python3 scripts/generate_snapshot.py --check
```

The test suite is offline. `generate_snapshot.py --check` calls the public Apify Store API and confirms the committed metadata still matches the live Actor.

## Attribution and live product

Built and maintained by Ben ([benthepythondev on Apify](https://apify.com/benthepythondev)). Run the Actor, read pricing, or connect it through MCP:

- Actor page: https://apify.com/benthepythondev/ncbi-gene-records-scraper
- MCP endpoint: https://mcp.apify.com/?tools=benthepythondev/ncbi-gene-records-scraper
- Markdown twin: https://apify.com/benthepythondev/ncbi-gene-records-scraper.md

Related Apify Actors: [PubChem Compounds Scraper](https://apify.com/benthepythondev/pubchem-compounds-scraper), [UniProt Proteins Scraper](https://apify.com/benthepythondev/uniprot-proteins-scraper), [NASA Space Intelligence](https://apify.com/benthepythondev/nasa-space-intelligence).

## License

MIT for the skill package and scripts. NCBI Gene data is provided by the U.S. National Center for Biotechnology Information; review NCBI's terms at https://www.ncbi.nlm.nih.gov/home/about/policies/ before redistributing records.
