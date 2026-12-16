"""Download a Dewey project (Advan Weekly Patterns Plus) with the Dewey bulk API.

Standard library only, so it runs on the HPC's python3 (3.9). Dewey's own
`deweypy` client needs Python 3.12-3.13, which the cluster does not have.
Same endpoints deweypy 0.8.1 uses:
    GET https://api.deweydata.io/api/v1/external/data/{project_id}/metadata
    GET https://api.deweydata.io/api/v1/external/data/{project_id}/files?page=N
        &partition_key_after=YYYY-MM-DD&partition_key_before=YYYY-MM-DD

Usage (API key from the environment, never on the command line):
    export DEWEY_API_KEY=$(cat ~/.dewey_key)
    python3 src/b1_dewey_download.py prj_XXXX --meta-only
    python3 src/b1_dewey_download.py prj_XXXX --sample          # first file only
    python3 src/b1_dewey_download.py prj_XXXX --after 2023-01-01 --out data/raw/advan
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = "https://api.deweydata.io/api/v1/external/data"


def api_get(path: str, key: str, params: dict | None = None) -> dict:
    url = f"{BASE}/{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "X-API-Key": key, "Accept": "application/json", "User-Agent": "yale-esai-pf-gym/0.1"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404):
                sys.exit(f"HTTP {e.code} for {url}\n{e.read()[:500]!r}\n"
                         "Check DEWEY_API_KEY and the project id (prj_...).")
            err = e
        except urllib.error.URLError as e:
            err = e
        time.sleep(2 ** attempt)
    sys.exit(f"Giving up on {url}: {err}")


def download(link: str, dest: Path, size: int | None) -> None:
    if dest.exists() and (size is None or dest.stat().st_size == size):
        print(f"  skip (exists) {dest.name}")
        return
    tmp = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(5):
        try:
            # downloads.deweydata.io sits behind Cloudflare, which rejects urllib's default UA (error 1010).
            req = urllib.request.Request(link, headers={"User-Agent": "yale-esai-pf-gym/0.1"})
            with urllib.request.urlopen(req, timeout=300) as r, open(tmp, "wb") as f:
                while chunk := r.read(1 << 22):
                    f.write(chunk)
            tmp.rename(dest)
            return
        except (urllib.error.URLError, OSError) as e:
            print(f"  retry {attempt + 1} {dest.name}: {e}")
            time.sleep(2 ** attempt)
    sys.exit(f"Failed to download {dest.name}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("project", help="Dewey project id, e.g. prj_abc123")
    ap.add_argument("--after", help="partition_key_after, inclusive (YYYY-MM-DD)")
    ap.add_argument("--before", help="partition_key_before, inclusive (YYYY-MM-DD)")
    ap.add_argument("--out", default="data/raw/advan")
    ap.add_argument("--meta-only", action="store_true")
    ap.add_argument("--sample", action="store_true", help="download only the first file")
    ap.add_argument("--workers", type=int, default=1, help="parallel downloads")
    a = ap.parse_args()

    key = os.environ.get("DEWEY_API_KEY") or sys.exit("Set DEWEY_API_KEY first.")
    meta = api_get(f"{a.project}/metadata", key)
    print(json.dumps(meta, indent=2))
    if a.meta_only:
        return

    params = {k: v for k, v in [("partition_key_after", a.after),
                                ("partition_key_before", a.before)] if v}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    links, page, total_pages = [], 1, 1
    while page <= total_pages:
        batch = api_get(f"{a.project}/files", key, {**params, "page": page})
        total_pages = batch["total_pages"]
        links += batch["download_links"]
        print(f"page {page}/{total_pages}: {len(batch['download_links'])} files")
        page += 1
    gb = sum(d.get("file_size_bytes") or 0 for d in links) / 1e9
    print(f"{len(links)} files, {gb:.1f} GB (links expire ~24 h after listing)")
    if a.sample:
        links = links[:1]

    # Prefix with the partition key so files from different months never collide.
    def one(i_d):
        i, d = i_d
        name = d["file_name"]
        if d.get("partition_key") and d["partition_key"] not in name:
            name = f"{d['partition_key']}__{name}"
        print(f"[{i}/{len(links)}] {name} ({(d.get('file_size_bytes') or 0) / 1e6:.0f} MB)", flush=True)
        download(d["link"], out / name, d.get("file_size_bytes"))

    with ThreadPoolExecutor(max(1, a.workers)) as pool:
        list(pool.map(one, enumerate(links, 1)))   # list() re-raises a failed download
    manifest = [{k: d.get(k) for k in ("file_name", "partition_key", "file_size_bytes", "modified_at")}
                for d in links]
    (out / "_manifest.json").write_text(json.dumps({"project": a.project, "params": params,
                                                    "metadata": meta, "files": manifest}, indent=2))


if __name__ == "__main__":
    main()
