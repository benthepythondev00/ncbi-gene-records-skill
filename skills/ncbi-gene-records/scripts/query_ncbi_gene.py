#!/usr/bin/env python3
"""Run the NCBI Gene Records Scraper Apify Actor from the command line.

Standard library only. Prints dataset rows as JSON. Use --dry-run to see the
exact request and cost cap without making a paid call. Add --enrich to merge
gene summary metadata from the free NCBI E-utilities esummary endpoint.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

ACTOR = "benthepythondev~ncbi-gene-records-scraper"
API_BASE = "https://api.apify.com/v2"
EUTILS_ESUMMARY = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
PRICE_PER_RESULT_USD = 0.0025
START_PRICE_USD = 0.00005
MAX_RESULTS_LIMIT = 1000


def build_payload(args: argparse.Namespace) -> dict:
    query = (args.query or "").strip()
    if not query:
        raise ValueError("--query is required (an NCBI Gene search expression)")
    if len(query) > 2000:
        raise ValueError("--query is too long (2000 characters max)")
    if not 1 <= args.max_results <= MAX_RESULTS_LIMIT:
        raise ValueError(f"--max-results must be between 1 and {MAX_RESULTS_LIMIT}")
    return {"query": query, "maxResults": args.max_results}


def cost_cap(payload: dict, max_charge_usd: float | None) -> float:
    if max_charge_usd is not None:
        if max_charge_usd <= 0:
            raise ValueError("--max-charge-usd must be greater than 0")
        return round(max_charge_usd, 5)
    estimate = payload["maxResults"] * PRICE_PER_RESULT_USD + START_PRICE_USD
    return round(max(START_PRICE_USD, estimate), 5)


def run_request(payload: dict, cap: float, timeout: int, token: str, base: str = API_BASE) -> list:
    query = urllib.parse.urlencode({"timeout": timeout, "maxTotalChargeUsd": cap})
    url = f"{base}/acts/{ACTOR}/run-sync-get-dataset-items?{query}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "ncbi-gene-records-skill/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout + 30) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:600]
        raise RuntimeError(f"Apify API HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Apify API request failed: {exc.reason}") from exc
    data = json.loads(body) if body.strip() else []
    if not isinstance(data, list):
        raise RuntimeError(f"unexpected Apify response: {body[:400]}")
    return data


def esummary_url(gene_ids: list[str]) -> str:
    query = urllib.parse.urlencode({
        "db": "gene",
        "id": ",".join(gene_ids),
        "retmode": "json",
    })
    return f"{EUTILS_ESUMMARY}?{query}"


def fetch_json(url: str, timeout: int = 30) -> dict:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "ncbi-gene-records-skill/1.0 (https://apify.com/benthepythondev)",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def merge_summary(row: dict, item: dict) -> dict:
    organism = item.get("organism") or {}
    aliases = item.get("otheraliases") or ""
    enriched = dict(row)
    enriched.update({
        "symbol": item.get("name"),
        "gene_name": item.get("description"),
        "organism": organism.get("scientificname") if isinstance(organism, dict) else None,
        "chromosome": item.get("chromosome"),
        "map_location": item.get("maplocation"),
        "aliases": [a.strip() for a in str(aliases).split(",") if a.strip()],
    })
    return enriched


def enrich_rows(rows: list, fetch=fetch_json) -> list:
    gene_ids = []
    for row in rows:
        gene_id = str(row.get("gene_id") or "").strip()
        if gene_id.isdigit() and gene_id not in gene_ids:
            gene_ids.append(gene_id)
    if not gene_ids:
        return rows
    try:
        data = fetch(esummary_url(gene_ids))
    except Exception as exc:  # enrichment is optional; keep the Actor rows
        print(f"warning: NCBI esummary enrichment failed: {exc}", file=sys.stderr)
        return rows
    result = data.get("result") or {}
    output = []
    for row in rows:
        item = result.get(str(row.get("gene_id") or ""))
        output.append(merge_summary(row, item) if isinstance(item, dict) else row)
    return output


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Run the NCBI Gene Records Scraper Apify Actor and print JSON rows.",
        epilog="Cost: $0.0025 per returned result plus a $0.00005 start event on the Apify Free plan.",
    )
    p.add_argument("--query", required=True,
                   help='NCBI Gene search expression, e.g. "BRCA1[gene] AND human[organism]".')
    p.add_argument("--max-results", type=int, default=10,
                   help="Maximum records to return (1-1000, default 10).")
    p.add_argument("--max-charge-usd", type=float,
                   help="Explicit maxTotalChargeUsd cap; defaults to the computed worst-case cost.")
    p.add_argument("--enrich", action="store_true",
                   help="Merge free gene summary metadata from NCBI E-utilities esummary.")
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--token", help="Apify API token (defaults to APIFY_TOKEN).")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--output", help="Write rows to this path instead of stdout (still prints a summary).")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        payload = build_payload(args)
        cap = cost_cap(payload, args.max_charge_usd)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.dry_run:
        out = {
            "dry_run": True,
            "method": "POST",
            "url": f"{API_BASE}/acts/{ACTOR}/run-sync-get-dataset-items?timeout={args.timeout}&maxTotalChargeUsd={cap}",
            "headers": {"Authorization": "Bearer <APIFY_TOKEN>", "Content-Type": "application/json"},
            "body": payload,
            "enrich": bool(args.enrich),
            "estimated_cost_usd": round(payload["maxResults"] * PRICE_PER_RESULT_USD + START_PRICE_USD, 5),
            "max_total_charge_usd": cap,
        }
        if args.enrich:
            out["enrich_url_template"] = esummary_url(["<gene_id>", "..."])
        print(json.dumps(out, indent=2))
        return 0

    token = args.token or os.environ.get("APIFY_TOKEN")
    if not token:
        print("error: set APIFY_TOKEN or pass --token", file=sys.stderr)
        return 2
    try:
        rows = run_request(payload, cap, args.timeout, token)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if args.enrich:
        rows = enrich_rows(rows)

    text = json.dumps(rows, indent=2)
    if args.output:
        pathlib.Path(args.output).write_text(text, encoding="utf-8")
        print(json.dumps({
            "rows": len(rows),
            "output": args.output,
            "max_total_charge_usd": cap,
            "enriched": bool(args.enrich),
        }))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
