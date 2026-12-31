"""Versioned paper links and the optional, in-memory arXiv download."""

from pathlib import Path
from urllib.request import urlopen

ARXIV_ID = "2612.49050v1"
PDF_URL = f"https://arxiv.org/pdf/{ARXIV_ID}"


def read_pdf(source):
    """Only an explicit paper audit requests the PDF. Local paths stay offline."""
    if source == "arxiv":
        print(f"Reading {PDF_URL} in memory", flush=True)
        try:
            with urlopen(PDF_URL, timeout=60) as response:
                data = response.read()
        except OSError as exc:
            raise SystemExit(
                f"Could not read {PDF_URL} ({exc}). Download it separately and "
                "pass its path after --check-paper."
            ) from exc
    else:
        try:
            data = Path(source).expanduser().read_bytes()
        except OSError as exc:
            raise SystemExit(
                f"Could not read {source} ({exc}). Provide a local copy of {PDF_URL}."
            ) from exc
    if not data.startswith(b"%PDF-"):
        raise SystemExit(f"Expected a PDF. Use the version at {PDF_URL}.")
    return data
