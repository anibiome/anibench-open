"""Download the two public datasets, check every byte against a pinned hash, and unpack them for calibrate.py.

    python calibration/fetch.py --out private/calibration        (needs R; about 55 MB)

The files hold participant-level data. They stay on your machine: /private/ is ignored by git.
"""
import argparse
import hashlib
import subprocess
import urllib.request
from pathlib import Path

LYFSPN = "https://raw.githubusercontent.com/msfuentealba/lyfspn/3004ec018b845c044bd5bd33e885e0407256ba22/data/"
FILES = {   # local name: (address, sha256)
    "Multi_Omics_Seasonal.RData": ("https://ndownloader.figshare.com/files/22807673", "2763c0db3d98fed964435a190439a50257259f560e502601714bf49124b504e0"),
    "epi.rds": (LYFSPN + "epigenetic_age_acceleration.rds", "34aa6beae548e18404fce4901f0662928145bd6b2bac62e9b643ec20d7548c05"),
    **{f"{name}.rds": (f"{LYFSPN}{name}.rds", sha) for name, sha in {
        "cytomics_baseline": "c87230b880b1bb48fd83ba102f8819c0a8f27ad68aaaf3e1b056f427499c9e1a",
        "cytomics_difference": "a4d37c5291b258fe029a10d8e4cae9e998208acc70634b3f16df7b3a92691736",
        "glycomics_baseline": "ca23e99d6243d106ad4e8b0dc4983f5364cca1c158791a1d41021cc3ebba856b",
        "glycomics_difference": "d1b2bf9ef43c7c8fafce10838062bcbd3f8a915de0a81d017304e9a73ddb461c",
        "lipidomics_baseline": "9047735a908030922ac04f4413432e7346994ad78cd8aa606b8b58db35db78b1",
        "lipidomics_difference": "cf038c6394de994e001004256bf816a2a7b6fb8e7c5f116b63bd7e9aadca1a1e",
        "metabolomics_baseline": "8ce3d6234fec39e1f6c1a06c8b4cc1cc07f6b2909f62e9d90d8e9a0656e36649",
        "metabolomics_difference": "0130d2c92ae27d0237ddc61e290af055a029286401b7177455528efdf4b5fc5c",
        "proteomics_baseline": "b10b376135b296a1442adfffafdc92634a325232267998d82f78389a12a6e7f4",
        "proteomics_difference": "81a86a159a0c1e06d540a433218f51f0881c594fc2f126b49a676076ceab1604"}.items()},
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", required=True, type=Path)
    out = parser.parse_args().out
    source = out / "source"
    source.mkdir(mode=0o700, parents=True, exist_ok=True)
    for name, (url, sha) in FILES.items():
        path = source / name
        if not path.exists():
            print("downloading", name, flush=True)
            urllib.request.urlretrieve(url, path)
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            raise SystemExit(f"{name} is not the file we calibrated on. Delete it and try again.")
    subprocess.run(["Rscript", "--vanilla", str(Path(__file__).with_name("extract.R")), str(source), str(out)], check=True)
    print(f"All {len(FILES)} files match. Next: python calibration/calibrate.py --data {out} --out src/anibench/data")


if __name__ == "__main__":
    main()
