"""Make the text file of the paper that the chain reads for Table A1: python3 code/paper_text.py <paper PDF> <inputs folder>/paper.txt
Needs PyMuPDF (pip install pymupdf). The text stays on your machine; this repository holds no text of the paper."""
import sys

import fitz

doc = fitz.open(sys.argv[1])
with open(sys.argv[2], "w", encoding="utf-8") as f:
    f.write("\n".join(page.get_text() for page in doc))
