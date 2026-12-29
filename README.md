# Improvement of "AI Adoption and Firm Performance: Management versus IT" (Alekseeva, Giné, Samila and Taska)

Preliminary working paper, July 2020 (first draft 6 February 2020).

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, for the whole chain behind the main number (Table 6, the coefficient of 0.849 on the change in log sales), from the job
postings to the regression. The code was tested on made-up files only, and never run on the authors' data. Everything is in `improved/`. It holds
none of the authors' materials, no text of the paper and no input data.

## Where to get the original materials

- **The paper**: https://www.oru.se/contentassets/9b13bda3e8f74b109c588558a2b4786e/alekseeva-ai-adoption-and-firm-performance-management-versus-it.pdf.
  The authors published no code and no data for it. Section 2 of the report lists the places searched. The code reads the list of AI skills
  (Table A1) from a text file of this PDF, made with `code/paper_text.py`.
- **Job postings and their skills**: Burning Glass Technologies, now Lightcast, by purchase or a research agreement.
- **Linking table of employers to Compustat**: provided by the vendor. The authors' manual additions to it are unpublished.
- **Compustat North America annual fundamentals**: through WRDS, with an institutional licence.
- **Commuting-zone characteristics and industry wages as of 2010**: the paper does not name the sources.
- **Consumer price index** (optional: it does not move the coefficient): the paper does not name the series.

## Running

Python 3 with pandas, numpy and scipy (statsmodels for one test, PyMuPDF to make the text file of the paper). From `improved/`:

    python3 code/paper_text.py <paper PDF> <inputs folder>/paper.txt   # the text the chain reads for Table A1
    python3 code/run_all.py <inputs folder> [<out folder>]             # the chain, on the files named in code/settings.json
    python3 test/make_fake.py <folder> 7                               # made-up files shaped like the real records
    python3 test/run_tests.py <out folder> <folder> [<paper text file>]  # the tests; the paper's text is optional

The names and columns of the input files are in `log/frozen.txt` and `code/settings.json`.
