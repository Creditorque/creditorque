"""Open Source Bond Asset Pricing (OSBAP): monthly corporate bond panel built from TRACE.

Public beta files from openbondassetpricing.com (zipped parquet). The site states no license and
asks users to cite Dickerson, Robotti & Rossetti; the raw panel is never committed or published,
only derived statistics (same rule as other restricted sources). See docs/backlog.md / ADR-0011.
"""

from __future__ import annotations

from pathlib import Path

from common.fetch.http import Fetcher

MONTHLY_MAIN = (
    "https://openbondassetpricing.com/wp-content/uploads/2026/01/"
    "osbap_main_data_2025_public_beta.zip"
)


def monthly_main() -> Path:
    """Download the monthly bond panel (about 1.2 GB); cached by file name."""
    f = Fetcher("osbap", None, rate_per_s=1)
    path = f.get(MONTHLY_MAIN, MONTHLY_MAIN.rsplit("/", 1)[1])
    f.log(file=path.name, bytes=path.stat().st_size)
    return path


if __name__ == "__main__":
    print(monthly_main())
