"""Download a small sample of GH Archive into data/raw.

The sample is the second Wednesday of each month, January to September 2025,
at 00:00, 06:00, 12:00 and 18:00 UTC. That makes 36 files.
"""

import argparse
import base64
import calendar
import hashlib
import shutil
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
BASE_URL = "https://data.gharchive.org/"
MAX_TOTAL_GB = 6
SPARE_GB = 5  # always leave this much disk space free
HOURS = (0, 6, 12, 18)
GB = 1000**3


def second_wednesday(year, month):
    days = calendar.Calendar().itermonthdates(year, month)
    wednesdays = [d for d in days if d.month == month and d.weekday() == calendar.WEDNESDAY]
    return wednesdays[1]


def sample_files():
    """File names look like 2025-01-08-6.json.gz (the hour has no leading zero)."""
    return [
        f"{second_wednesday(2025, month):%Y-%m-%d}-{hour}.json.gz"
        for month in range(1, 10)
        for hour in HOURS
    ]


def open_url(name, method="GET"):
    request = urllib.request.Request(
        BASE_URL + name, method=method, headers={"User-Agent": "Mozilla/5.0"}
    )
    return urllib.request.urlopen(request, timeout=60)


def remote_size(name):
    with open_url(name, "HEAD") as response:
        return int(response.headers["Content-Length"])


def download(name, size, raw_dir):
    """Download to a .part file first, so a broken download never looks finished."""
    part = raw_dir / (name + ".part")
    md5 = hashlib.md5()
    with open_url(name) as response, open(part, "wb") as out:
        hashes = ",".join(response.headers.get_all("x-goog-hash") or [])
        while chunk := response.read(1024 * 1024):
            out.write(chunk)
            md5.update(chunk)

    if part.stat().st_size != size:
        raise RuntimeError(f"{name}: wrong size after download")
    expected = [h.strip()[4:] for h in hashes.split(",") if h.strip().startswith("md5=")]
    if expected and expected[0] != base64.b64encode(md5.digest()).decode():
        raise RuntimeError(f"{name}: file is damaged")
    part.replace(raw_dir / name)
    print(f"  done: {name} ({size / 1e6:.0f} MB)", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="only show sizes, download nothing")
    parser.add_argument("--raw", type=Path, default=RAW)
    args = parser.parse_args()
    args.raw.mkdir(parents=True, exist_ok=True)

    names = sample_files()
    with ThreadPoolExecutor(8) as pool:
        sizes = dict(zip(names, pool.map(remote_size, names)))

    def is_done(name):
        path = args.raw / name
        return path.exists() and path.stat().st_size == sizes[name]

    todo = [n for n in names if not is_done(n)]
    total = sum(sizes.values())
    needed = sum(sizes[n] for n in todo)
    free = shutil.disk_usage(args.raw).free
    print(f"Files: {len(names)}, total size: {total / GB:.2f} GB")
    print(f"Still to download: {len(todo)} files, {needed / GB:.2f} GB")
    print(f"Free disk space: {free / GB:.0f} GB")

    if total > MAX_TOTAL_GB * GB:
        raise SystemExit(f"Stopped: the total is over {MAX_TOTAL_GB} GB.")
    if needed + SPARE_GB * GB > free:
        raise SystemExit("Stopped: not enough free disk space.")
    if args.check:
        return

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda n: download(n, sizes[n], args.raw), todo))
    print("All files are ready.")


if __name__ == "__main__":
    main()
