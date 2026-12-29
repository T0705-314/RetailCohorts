"""Kaggle input. Verify files inside the ZIP so that ZIP metadata can change."""
from hashlib import sha256
from pathlib import Path
from shutil import copyfileobj
from urllib.request import Request, urlopen
from zipfile import ZipFile, is_zipfile

ROOT = Path(__file__).resolve().parent
DATASET = "carrie1/ecommerce-data"
VERSION = 1
URL = f"https://api.kaggle.com/v1/datasets/download/{DATASET}?datasetVersionNumber={VERSION}"
CACHE = ROOT / "data" / (DATASET.split("/")[1] + ".zip")
EXPECTED = {
    "data.csv": "d07aec9960083af2339975a3f9d3b26313b342dcd9f86cce0b919b1cde639a44"
}


def verified(path):
    if not is_zipfile(path):
        raise ValueError(f"Expected a ZIP. Download version {VERSION} of {DATASET} to {CACHE}.")
    with ZipFile(path) as source:
        for name, expected in EXPECTED.items():
            with source.open(name) as member:
                digest = sha256()
                for chunk in iter(lambda: member.read(1024 * 1024), b""):
                    digest.update(chunk)
            if digest.hexdigest() != expected:
                raise ValueError(f"Unexpected {name} checksum. Check the dataset version.")
    return path


def archive():
    if CACHE.is_file():
        return verified(CACHE)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    tmp = CACHE.with_suffix(".part")
    try:
        req = Request(URL, headers={"User-Agent": "Python/3 public-data-reproduction"})
        with urlopen(req, timeout=120) as stream, tmp.open("wb") as out:
            copyfileobj(stream, out)
        verified(tmp).replace(CACHE)
    finally:
        tmp.unlink(missing_ok=True)
    return CACHE


if __name__ == "__main__":
    print(archive().name, "verified")
