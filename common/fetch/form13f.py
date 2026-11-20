"""SEC Form 13F data sets: issuer name and CUSIP of every reported holding (one file per year).

Used only to link 6-digit issuer CUSIPs to issuer names, and through names to CIKs
(``common.cusip_map``). One fourth-quarter set per year keeps the download near 600 MB.
"""

from __future__ import annotations

import io
import zipfile

import pandas as pd

from common.fetch.edgar import sec_fetcher

BASE = "https://www.sec.gov/files/structureddata/data/form-13f-data-sets/"
FILES = [f"{y}q4_form13f.zip" for y in range(2013, 2024)] + ["01dec2024-28feb2025_form13f.zip"]


def issuer_names() -> pd.DataFrame:
    """(issuer_cusip, name, n): every name each 6-digit issuer CUSIP was reported under."""
    f = sec_fetcher()
    frames = []
    for name in FILES:
        path = f.get(BASE + name, f"form13f/{name}")
        with zipfile.ZipFile(path) as z:
            member = next(m for m in z.namelist() if m.upper().endswith("INFOTABLE.TSV"))
            df = pd.read_csv(
                io.BytesIO(z.read(member)), sep="\t", dtype=str, usecols=["NAMEOFISSUER", "CUSIP"]
            )
        df = df.dropna()
        frames.append(df.assign(issuer_cusip=df["CUSIP"].str.upper().str[:6]))
    f.log(table="form13f", files=len(FILES))
    allrows = pd.concat(frames, ignore_index=True)
    out = allrows.groupby(["issuer_cusip", "NAMEOFISSUER"]).size().rename("n").reset_index()
    return out.rename(columns={"NAMEOFISSUER": "name"})


if __name__ == "__main__":
    print(issuer_names().head())
