"""Export the nine original vector drawings embedded in the v16 preprint.

For new plots from the numerical records use src/select_crc/figures.py.
The preprint was typeset from standalone figures stored as PDF form objects.
Copy only each form and its own resources to a one-page PDF.
"""

import argparse
from pathlib import Path
import pymupdf as pdf

ROOT = Path(__file__).resolve().parents[1]


def extract(source, out):
    out.mkdir(parents=True, exist_ok=True)
    with pdf.open(source) as document:
        objects = [
            (page.number + 1, xref, name, box)
            for page in document
            for xref, name, parent, box in page.get_xobjects()
            if parent == 0
        ]
    if [row[0] for row in objects] != [2, 4, 7, 8, 33, 33, 34, 35, 36]:
        raise ValueError("Expected the nine vector drawings of the v16 preprint")
    for i, (page_number, xref, name, box) in enumerate(objects, 1):
        target = out / f"figure-{i:02d}.pdf"
        with pdf.open(source) as doc:
            page = doc.new_page(width=box[2] - box[0], height=box[3] - box[1])
            doc.xref_set_key(
                page.xref, "Resources", f"<</XObject <</Fig {xref} 0 R>>>>"
            )
            stream = doc.get_new_xref()
            doc.update_object(stream, "<<>>")
            doc.update_stream(stream, b"q /Fig Do Q")
            page.set_contents(stream)
            doc.select([len(doc) - 1])
            doc.set_toc([])
            doc.set_metadata({"title": f"Select CRC | Figure {i}"})
            target.write_bytes(doc.tobytes(garbage=4, deflate=True, no_new_id=True))
        with pdf.open(target) as check:
            assert len(check) == 1 and len(check[0].get_text()) > 30
            assert len(check[0].get_xobjects()) == 1
            assert not check[0].get_links()
        print(f"Page {page_number:2d}   {name:4}   {target.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, default=ROOT / "paper/Select-CRC-v16.pdf")
    parser.add_argument("--out", type=Path, default=ROOT / "build/paper-figures")
    args = parser.parse_args()
    extract(args.pdf, args.out)
