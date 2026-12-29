"""One command runs the chain: python3 code/run_all.py <inputs folder> [<out folder>] [<paper text file>]
Our code, written from the paper; never run on the authors' data (they are sold and not published)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chain  # noqa: E402


def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: python3 code/run_all.py <inputs folder> [<out folder>] [<paper text file>]")
    inputs = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(HERE), "out")
    paper = sys.argv[3] if len(sys.argv) > 3 else None
    S = json.load(open(os.path.join(HERE, "settings.json")))
    os.makedirs(out, exist_ok=True)
    r = chain.run_chain(inputs, S, paper_text=paper)
    with open(os.path.join(out, "results.tsv"), "w") as f:
        f.write("outcome\tcoef\tse\tstars\tp\tn\tclusters\tr2\n")
        for k, v in r["results"].items():
            f.write(f"{v['outcome']}\t{v['coef']:.6f}\t{v['se']:.6f}\t{v['stars']}\t{v['p']:.6g}\t{v['n']}\t{v['clusters']}\t{v['r2']:.4f}\n")
    with open(os.path.join(out, "counts.tsv"), "w") as f:
        f.write("step\tcount\n")
        for k, v in r["counts"].items():
            f.write(f"{k}\t{v}\n")
    with open(os.path.join(out, "table_a1_count.txt"), "w") as f:
        f.write(f"Table A1 entries read from the paper's text: {len(r['a1'])} (numbers {min(r['a1'])} to {max(r['a1'])}); "
                f"distinct skill names used: {len(set(r['a1'].values()))}\n")
    for k, v in r["results"].items():
        print(f"{v['outcome']}: {v['coef']:.4f} ({v['se']:.4f}){v['stars']}  N={v['n']}  clusters={v['clusters']}")


if __name__ == "__main__":
    main()
