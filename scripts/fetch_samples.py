#!/usr/bin/env python3
"""Fetch the bundled IRS sample documents (BR1.9).

The two revenue procedures are public IRS publications. They ship beside the
parser in ``u1_extraction/assets`` so the one-click "Load Sample" path works
without a network connection at run time; this script is what restores them
when they are missing.

The download is idempotent: a file whose SHA-256 already matches is left
alone, so running it twice is free. A mismatch fails loudly instead of
leaving a subtly wrong document in place.

Usage:
    python scripts/fetch_samples.py [--dir u1_extraction/assets] [--force]
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import urllib.error
import urllib.request
from pathlib import Path

#: filename -> (URL, SHA-256, byte size) of the version the parser is tested
#: against. Rev. Proc. 2024-40 governs tax year 2025; 2025-32 governs 2026.
SAMPLES: dict[str, tuple[str, str, int]] = {
    "rev-proc-2024-40.pdf": (
        "https://www.irs.gov/pub/irs-drop/rp-24-40.pdf",
        "4de9db6b6662b5c305a59100a027051628823b42fd5817ea4e383ad4c302af1f",
        249076,
    ),
    "rev-proc-2025-32.pdf": (
        "https://www.irs.gov/pub/irs-drop/rp-25-32.pdf",
        "e9ada115fb43a4af5ea326ca91edd40ab0bf29b9be01d2c13d7b8fa96214635b",
        260406,
    ),
}

DEFAULT_DIR = Path(__file__).resolve().parent.parent / "u1_extraction" / "assets"
TIMEOUT_SECONDS = 120


def sha256_of(path: Path) -> str:
    """Return the hex digest of ``path``."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch_one(directory: Path, name: str, url: str, expected: str, force: bool) -> bool:
    """Download one sample; return ``True`` when the file changed on disk."""
    target = directory / name
    if target.is_file() and not force:
        if sha256_of(target) == expected:
            print(f"ok       {name} (already present)")
            return False
        print(f"mismatch {name} (local digest differs; re-downloading)")

    print(f"fetch    {name} <- {url}")
    request = urllib.request.Request(url, headers={"User-Agent": "TaxLensAI/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            payload = response.read()
    except (urllib.error.URLError, TimeoutError) as error:
        raise SystemExit(f"error    {name}: download failed ({error})") from error

    actual = hashlib.sha256(payload).hexdigest()
    if actual != expected:
        raise SystemExit(
            f"error    {name}: unexpected content (sha256 {actual}); "
            "the IRS may have republished the document - update SAMPLES"
        )
    target.write_bytes(payload)
    print(f"saved    {name} ({len(payload)} bytes)")
    return True


def main(argv: list[str] | None = None) -> int:
    """Fetch every sample, honouring ``--dir`` and ``--force``."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dir", type=Path, default=DEFAULT_DIR, help="destination directory")
    parser.add_argument("--force", action="store_true", help="re-download even when present")
    args = parser.parse_args(argv)

    directory: Path = args.dir
    directory.mkdir(parents=True, exist_ok=True)
    changed = False
    for name, (url, expected, _size) in SAMPLES.items():
        changed = fetch_one(directory, name, url, expected, args.force) or changed
    print("done" if changed else "all samples already present")
    return 0


if __name__ == "__main__":
    sys.exit(main())
