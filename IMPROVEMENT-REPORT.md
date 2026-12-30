# Improvement report: AI adoption and firm performance, management versus IT

| | |
|---|---|
| Study | AI Adoption and Firm Performance: Management versus IT |
| Authors | Liudmila Alekseeva, Mireia Giné, Sampsa Samila and Bledi Taska, 2020 |
| Version used | Preliminary working paper, July 2020 (first draft 6 February 2020), https://www.oru.se/contentassets/9b13bda3e8f74b109c588558a2b4786e/alekseeva-ai-adoption-and-firm-performance-management-versus-it.pdf |
| Census score before | 2 of 6: method described with no materials; the job postings and company financials are commercial data and nothing is published |
| Census score after | 3 of 6: code written from the paper for the whole chain of the main number, tested on made-up files; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 5.37 dollars at API list prices: 2.67 for the searches, the code and its checks and 2.70 for the second check and this repository |

## 1. Summary
The authors published no code and no data, and their data are sold (Burning Glass job postings and Compustat). This improvement adds code, written from the paper, that runs the whole chain from posting records to the main number: the coefficient of 0.849 on the change in log sales in Table 6. The code was tested on made-up files only, so the score rises to 3: anyone with the data can now run the authors' method as the paper describes it, but no number of the paper has been computed again.

## 2. What the authors published
The paper only. Nothing else was found on 28 December 2026: GitHub (four repository searches and one code search by the authors' names), DataCite (which indexes Harvard Dataverse, openICPSR, Zenodo and others), a web search, and the research pages of two authors (Alekseeva's page lists the paper as a permanent working paper; Giné's page lists it as a working paper with a fifth author, J. Azar, which suggests a later version). Neither page links code or data. The SSRN listing was not opened. A later paper of most of the same authors, "Artificial intelligence adoption and the demand for managerial expertise" (2024), estimates something else and cannot stand in for this one.

## 3. What was improved
The folder `code/` holds the chain. It reads the list of 71 AI skills of Table A1 from the paper's text at run time. It flags a posting as AI when any of its skills is on that list, drops internships, and computes each firm's yearly AI share (equation 1, page 8) and the share of postings asking for specialised software. It links employers to Compustat firms through a linking table, applies the sample rules of page 9 (no missing or negative assets or sales, no firms of NAICS 51 and 54, a firm present in 2010, 2011, 2017 and 2018), winsorizes the ratios, averages each variable over 2010-2011 and 2017-2018 and takes the change (equation 3, page 13). It then runs the regression of Table 6 with every control the table's note lists, 2-digit NAICS fixed effects and standard errors clustered by 2-digit NAICS. It reports Panel A column (2) (log sales, the main number) and Panel B columns (2) and (3) (log Capex and log total investment).
`code/settings.json` holds every choice the paper leaves open as a named switch, with its place in the paper.
The folder `test/` holds a generator of made-up files shaped like the real records (posting identifiers, dates, employer names, occupation codes, internship flags, commuting zones, skill names with the vendor's software flags, and Compustat items under their own names) and the tests.

## 4. How it was checked
All checks ran on made-up files, which never count for a score.
- The parse of Table A1 from the paper's text gives entries 1 to 71, each once (a check on values the paper prints).
- The sample equals the 968 firms the generator placed in it by design, after it planted firms that must leave (late entry, exit, negative assets, a year without postings, a year with internships only, no link, NAICS 51 or 54).
- The change in AI share computed by the chain equals, for each of the 968 firms, the generator's own count (largest gap 1e-16).
- The coefficient planted at 0.85 is recovered: 0.815 with a standard error of 0.016. Four other seeds gave 0.825, 0.834, 0.857 and 0.842. With 13 clusters the clustered standard error is small, and the gap is within sampling noise, since the regressor itself is exact.
- The price index does not move the coefficient (identical to ten decimals), as expected for changes of logs and ratios.
- The clustered standard error equals the one of the statsmodels library.
- Four planted errors are caught: keeping NAICS 51 and 54 (1,219 firms against 968), keeping internships (987 firms), joining Compustat to the postings of the year before (903 firms, coefficient 0.746), and summing instead of averaging the two years of the share (coefficient 0.407).
- The whole run was repeated from a clean copy in a new folder: identical outputs.
- Second check, by a new agent (28 December 2026). It wrote its own code for the chain from the paper and the frozen note, before reading ours, and ran it on the same made-up files: 0.8149 (standard error 0.0160), 968 firms, the same as ours to four decimals. It then planted two errors of its own in a copy of our code. Keeping a firm present in only one year of each period (a wrong filter) gave 1,054 firms against 968. Linking each firm through one employer name only (a wrong merge key) changed the AI share of some firms by up to 0.33 and the coefficient to 0.787 (z = -4.3). Both were caught. A wrong weight could not be tested: the made-up files plant one effect for all firms, so weights by employment barely move the estimate (0.861).
- The second check made the tests run without the paper's text (the made-up files' own skill names then stand in for Table A1, and the parse check is skipped), added a script that makes the text file from the PDF, and corrected the stated reason for log(1 + R&D). No number moved.

## 5. What it does not do
It does not compute 0.849 or any other number of the paper: the postings, the linking table and Compustat are sold or licensed. It does not redo the authors' manual additions to the linking table (page 9), which are unpublished. It does not build market capitalization, productivity (TFP) or EBITDA outcomes, or the management against IT results of Tables 7 and 8. It does not explain why Table 6 has 1,135 firms while page 9 counts 1,302. Table 1 suggests one cause: PPE over assets has 10,167 observations against 11,531 firm-years, so firms without PPE in some year would leave the regression. The code drops such firms in the regression, as Stata does.

## 6. Choices the paper does not state
Twenty choices are listed in `out/choices.tsv` with their defaults. Those that may matter most: the unit of AI share (a fraction, from the Table 6 note; a percent would divide the coefficient by 100); regression weights (none, as the Table 6 note says nothing, while Tables 2 to 5 are weighted by employment); winsorizing the ratios in levels before averaging; the year of a Compustat record (fiscal year); and the software share as postings with a specialised software skill.

## 7. How to get the data
- Job postings and their skills: Burning Glass Technologies, now Lightcast, by purchase or a research agreement. Not obtained.
- The linking table of employers to Compustat: provided by the vendor; the authors' manual additions are unpublished. Not obtained.
- Compustat North America annual fundamentals: through WRDS, with an institutional licence. Not obtained.
- Commuting-zone characteristics and industry wages as of 2010: sources not named in the paper. Not obtained.
- The paper's text, for Table A1: download the PDF from the link above and run `python3 code/paper_text.py <PDF> <inputs folder>/paper.txt` (needs PyMuPDF). The chain reads the list of 71 skills from that file. The repository holds no data and no text of the paper.

## 8. How to run it
Python 3.11 with pandas, numpy, scipy, statsmodels (only for a test) and PyMuPDF (only to make the text file of the paper). From the folder `improved/`:
- `python3 code/run_all.py <inputs folder> [<out folder>] [<paper text file>]` runs the chain on the files named in `code/settings.json`.
- `python3 code/paper_text.py <paper PDF> <inputs folder>/paper.txt` makes the text file the chain reads for Table A1.
- `python3 test/make_fake.py <folder> 7` makes the made-up files; `python3 test/run_tests.py <out folder> <folder> [<paper text file>]` runs the tests and writes `checks.txt`. Without the paper's text the tests still run, with the made-up skill names in place of Table A1.

## 9. Files
- `code/`: the chain (`chain.py`), the driver (`run_all.py`), the switches (`settings.json`), and `paper_text.py`, which makes the text file of the paper.
- `test/`: the generator of made-up files and the tests.
- `out/`: `checks.txt` (each check with its pair of numbers), `choices.tsv`, and the results and counts of the made-up run (seed 7), which are not results of the paper.
- `inputs/SOURCES.tsv`: each input, who holds it, and whether it was obtained.
- `log/frozen.txt`: the note written before any run, with the main number, the match rule, the inputs, every open choice and the tests, and dated lines added after it.
