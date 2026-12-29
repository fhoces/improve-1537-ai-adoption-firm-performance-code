# AI Adoption and Firm Performance (Alekseeva, Giné, Samila and Taska, 2020): code written from the paper

The report, with what was done, how it was checked and every choice: [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

- `code/chain.py`: the chain, from postings and skills to the Table 6 regressions (Panel A column 2, Panel B columns 2 and 3).
- `code/run_all.py`: one command for the chain. `code/settings.json`: every open choice as a named switch, with its place in the paper.
- `code/paper_text.py`: makes the text file of the paper that the chain reads for Table A1.
- `test/make_fake.py`, `test/run_tests.py`: made-up files with a planted coefficient, the tests and four planted errors.
- `out/`: the checks, the choices, and the results of the made-up run (not results of the paper).
- `inputs/SOURCES.tsv`: each input and who holds it. `log/frozen.txt`: the note written before any run.

Commands: see the section "Running" of the top README.
