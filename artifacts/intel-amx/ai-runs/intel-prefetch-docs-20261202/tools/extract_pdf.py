"""Write the text of every page of one PDF file to one text file.

Usage: python3 -I extract_pdf.py <file.pdf> <out.txt>

The script runs in isolated mode (-I), so the folder of the PDF is never on
the module path. pypdf comes from the user's package folder, added by hand.
"""
import sys

sys.path.append("/home/jhan/.local/lib/python3.10/site-packages")

from pypdf import PdfReader  # noqa: E402


def main() -> int:
    pdf_path, out_path = sys.argv[1], sys.argv[2]
    reader = PdfReader(pdf_path)
    total = len(reader.pages)
    with open(out_path, "w", encoding="utf-8") as out:
        for number, page in enumerate(reader.pages, start=1):
            out.write(f"===== PDF page {number} of {total} =====\n")
            try:
                text = page.extract_text() or ""
            except Exception as error:  # one bad page must not stop the rest
                text = f"[no text: {type(error).__name__}: {error}]"
            out.write(text)
            out.write("\n")
    print(f"{pdf_path}: {total} pages -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
