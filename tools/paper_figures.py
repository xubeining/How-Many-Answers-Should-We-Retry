"""Export the nine original vector drawings embedded in arXiv:2612.49050v1.

For new plots from the numerical records use src/select_crc/figures.py.
The preprint was typeset from standalone figures stored as PDF form objects.
Copy only each form and its own resources to a one-page PDF.
"""

import argparse
from pathlib import Path
import pymupdf as pdf

ROOT = Path(__file__).resolve().parents[1]


def extract(pdf_bytes, out):
    out.mkdir(parents=True, exist_ok=True)
    with pdf.open(stream=pdf_bytes, filetype="pdf") as document:
        objects = [
            (page.number + 1, xref, name, box)
            for page in document
            for xref, name, parent, box in page.get_xobjects()
            # arXiv adds a form to page 1 independently of the authors' figures.
            if parent == 0 and name != "ArXivWatermark"
        ]
    if [row[0] for row in objects] != [2, 4, 7, 8, 33, 33, 34, 35, 36]:
        raise ValueError("Expected the nine vector drawings in arXiv:2612.49050v1")
    for i, (page_number, xref, name, box) in enumerate(objects, 1):
        target = out / f"figure-{i:02d}.pdf"
        with pdf.open(stream=pdf_bytes, filetype="pdf") as doc:
            original = doc.xref_stream(xref)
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
            (drawing,) = check[0].get_xobjects()
            if check.xref_stream(drawing[0]) != original or drawing[3] != box:
                raise ValueError(f"Vector drawing differs from the paper: {target.name}")
            assert not check[0].get_links()
        print(f"Page {page_number:2d}   {name:4}   {target.name}")
    print(f"Verified {len(objects)} exported drawings against the source PDF.")
    return len(objects)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pdf", type=Path, required=True, help="Local copy of https://arxiv.org/pdf/2612.49050v1"
    )
    parser.add_argument("--out", type=Path, default=ROOT / "build/paper-figures")
    args = parser.parse_args()
    extract(args.pdf.read_bytes(), args.out)
