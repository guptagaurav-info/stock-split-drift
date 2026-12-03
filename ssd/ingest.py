"""Download the four mirror files into data/raw/ and check sha256. Then set RAW in ssd/panel.py (or pass raw=) to data/raw/."""
import hashlib, pathlib, urllib.request
HF = "https://huggingface.co/datasets/defeatbeta/yahoo-finance-data/resolve/main/data/US/"
FILES = {"stock_prices.parquet": "ef14bb755dfe0b0223d8282786940dc942cc744448b8f7511c51c12068146d5f",
         "stock_dividend_events.parquet": "ce90a534d8832716b4435cd6c16b207f66bc8607af4e28e5d244a2f3d26cbf4f",
         "stock_split_events.parquet": "a7c9d600e634fc8197c1c0853d4f7b24473d6c59f26139fa6efd392354cb405c",
         "stock_profile.parquet": "62df8339b1a5490daffa9ee0dd7a6af2fa1c613bee21b1dcdc240491518b0f7c"}


def main():
    raw = pathlib.Path("data/raw"); raw.mkdir(parents=True, exist_ok=True)
    for f, h in FILES.items():
        if not (raw / f).exists():
            urllib.request.urlretrieve(HF + f, raw / f)
        ok = hashlib.sha256((raw / f).read_bytes()).hexdigest() == h
        print(f, "ok" if ok else "WARNING: differs from the pinned file; results may differ")


if __name__ == "__main__":
    main()
