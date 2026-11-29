"""LaTeX tables for the endsem paper appendix, generated from the main_r1 analysis outputs.

Run from the project root:  python src/make_endsem_tables.py
Reads results/main_r1/{*.csv, analysis/*.csv, verify/judge_compare.csv}
Writes report/paper_endsem/tables/*.tex (each file is one complete table float).
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results" / "main_r1"
AN = RES / "analysis"
OUT = ROOT / "report" / "paper_endsem" / "tables"
OUT.mkdir(parents=True, exist_ok=True)

READER = {"llama3.1-8b": "Llama", "qwen3-8b": "Qwen"}
SETUPS = ["FC", "RM-S1", "RM-S2", "RM-S3", "OR-S1", "OR-S2", "OR-S3"]
LANG = ["en", "hi", "hg"]
UP = {"en": r"\EN", "hi": r"\HI", "hg": r"\HG"}


def pc(x, d=1):
    return f"{100 * x:.{d}f}".replace("-", "$-$")


def ci(lo, hi, d=1):
    return f"[{pc(lo, d)}, {pc(hi, d)}]"


def pv(p):
    return "$<$.001" if p < 0.001 else f"{p:.3f}".lstrip("0")


def arrow(a):  # "hi→en" -> \HI\ra\EN
    s, q = a.split("→")
    return UP[s] + r"\ra" + UP[q] + "{}"


def table(name, caption, label, colspec, header, rows, size=r"\small", star=False):
    env = "table*" if star else "table"
    body = "\n".join(" & ".join(map(str, r)) + r" \\" if not isinstance(r, str) else r for r in rows)
    tex = (f"\\begin{{{env}}}[!ht]\n\\centering{size}\\setlength{{\\tabcolsep}}{{4pt}}\n"
           f"\\begin{{tabular}}{{{colspec}}}\n\\toprule\n{header} \\\\\n\\midrule\n{body}\n\\bottomrule\n"
           f"\\end{{tabular}}\n\\caption{{{caption}}}\n\\label{{{label}}}\n\\end{{{env}}}\n")
    (OUT / f"{name}.tex").write_text(tex, encoding="utf-8")


# ------------------------------------------------------------------ full 3x3 accuracy
a = pd.read_csv(RES / "table_accuracy_3x3.csv", encoding="utf-8-sig").set_index(["model", "setup", "store", "query"])
cells = [(s, q) for s in LANG for q in LANG]
rows = []
for m in READER:
    for k, st in enumerate(SETUPS):
        vals = []
        for s, q in cells:
            v = pc(a.loc[(m, st, s, q), "accuracy"], 0)
            vals.append(rf"\textbf{{{v}}}" if s == q else v)
        rows.append([READER[m] if k == 0 else "", st] + vals)
    if m != list(READER)[-1]:
        rows.append(r"\midrule")
table("acc_full", "Accuracy (\\%) in every cell, for each reader and memory setup. Columns are storage\\ra query language; "
      "bold cells are monolingual. Each cell covers 150 answerable items $\\times$ 2 wordings.",
      "tab:acc_full", "ll" + "c" * 9,
      "Reader & Setup & " + " & ".join(f"{UP[s]}\\ra{UP[q]}" for s, q in cells), rows)

# ------------------------------------------------------------------ H1 gap, all setups
h = pd.read_csv(AN / "h1_gap.csv")
rows = []
for m in READER:
    for k, st in enumerate(SETUPS):
        r = h[(h.model == m) & (h.setup == st)].iloc[0]
        rows.append([READER[m] if k == 0 else "", st, pc(r.mono), pc(r.cross), pc(r.gap), ci(r.ci_lo, r.ci_hi),
                     pv(r.p_holm), pc(r.para_diff), pc(r.para_ci_edge)])
    if m != list(READER)[-1]:
        rows.append(r"\midrule")
f = pd.read_csv(AN / "h1_retrieval_vs_fc.csv")
note = "; ".join(f"{READER[r.model]} {pc(r['diff'])} {ci(r.ci_lo, r.ci_hi)}, $p_\\text{{Holm}}$ {pv(r.p_holm)}"
                 for _, r in f.iterrows())
table("gap_full", "H1: monolingual and cross-lingual accuracy (\\%) and gap (points), item-paired, with 95\\% bootstrap CI and "
      "permutation $p$ (Holm over the 7 setups per reader). \\emph{Wording} is the mean absolute accuracy difference "
      "between the two equivalent question wordings and \\emph{edge} the upper end of its 95\\% CI. "
      f"Change in gap from FC to RM-S1: {note}.",
      "tab:gap_full", "llccccccc", "Reader & Setup & Mono & Cross & Gap & 95\\% CI & $p_\\text{Holm}$ & Wording & Edge", rows)

# ------------------------------------------------------------------ H2 / H3 paired direction tests
def pair_table(fname, name, caption, label):
    """Two readers side by side (Llama left, Qwen right) so the 42-row test table takes half the height."""
    d = pd.read_csv(AN / fname)
    halves = []
    for m in READER:
        sub, rows = d[d.model == m], []
        for st in SETUPS:
            for k, (_, r) in enumerate(sub[sub.setup == st].iterrows()):
                sig = r"$^\ast$" if r.p_holm < 0.05 else ""
                rows.append(" & ".join([st if k == 0 else "", f"{arrow(r.A)} vs {arrow(r.B)}", pc(r["diff"]) + sig,
                                        ci(r.ci_lo, r.ci_hi), f"{r.A_better}/{r.B_better}", pv(r.p_holm)]) + r" \\")
        halves.append(f"\\begin{{minipage}}[t]{{0.495\\textwidth}}\\centering\\textbf{{{READER[m]}}}\\\\[2pt]\n"
                      "\\begin{tabular}{@{}llcccc@{}}\n\\toprule\n"
                      "Setup & A vs B & Diff & 95\\% CI & Wins & $p_\\text{Holm}$ \\\\\n\\midrule\n"
                      + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{minipage}")
    tex = (f"\\begin{{table}}[!ht]\n\\centering\\scriptsize\\setlength{{\\tabcolsep}}{{3pt}}\n"
           + "\\hfill\n".join(halves) + f"\n\\caption{{{caption}}}\n\\label{{{label}}}\n\\end{{table}}\n")
    (OUT / f"{name}.tex").write_text(tex, encoding="utf-8")


pair_table("h2_mirror.csv", "h2_mirror",
           "H2: mirrored directions (storage\\ra query). Exact McNemar test on items; \\emph{Wins} = items better in A / in B; "
           "Holm over the three pairs within each reader and setup; $^\\ast$ significant. Diff is accuracy of A minus B in points.", "tab:h2")
pair_table("h3_hinglish_query.csv", "h3_hinglish",
           "H3: Hinglish versus Hindi questions. Same tests as Table~\\ref{tab:h2}.", "tab:h3")

# ------------------------------------------------------------------ H4 representations + recall
s4 = pd.read_csv(AN / "h4_strategies.csv")
rows = []
for _, r in s4.iterrows():
    g = r.group
    rows.append([READER[r.model], g] + [pc(r[f"acc_{g}-S{i}"]) for i in (1, 2, 3)]
                + [f"{r.cochran_Q:.1f}", pv(r.p_Q), pv(r.p_friedman)])
table("h4_strat", "H4: cross-lingual accuracy (\\%) by memory representation, with Cochran's $Q$ on item $\\times$ cell "
      "$\\times$ wording units and a Friedman test on item means. No pairwise difference is significant after Holm correction.",
      "tab:h4", "llccccccc".replace("ccccccc", "cccccc"), "Reader & Group & S1 & S2 & S3 & $Q$ & $p_Q$ & $p_\\text{Friedman}$", rows, size=r"\scriptsize")

rc = pd.read_csv(RES / "table_recall.csv", encoding="utf-8-sig")
rc["cell"] = np.where(rc.store == rc["query"], "mono", "cross")
g = rc.groupby(["retriever", "strategy", "cell"])[["R@1", "R@5"]].mean()
rows = []
for ret, nm in [("bm25", "BM25"), ("bge-m3", "BGE-M3"), ("me5", "mE5")]:
    for i, s in enumerate(["S1", "S2", "S3"]):
        rows.append([nm if i == 0 else "", s] + [pc(g.loc[(ret, s, c), k]) for c in ("mono", "cross") for k in ("R@1", "R@5")])
table("recall", "Retrieval recall (\\%) of the gold turn, averaged over the 3 monolingual and 6 cross-lingual cells.",
      "tab:recall", "llcccc", "Retriever & Store & Mono R@1 & Mono R@5 & Cross R@1 & Cross R@5", rows, size=r"\scriptsize")

# ------------------------------------------------------------------ retrieval vs reading
st = pd.read_csv(AN / "diagnostic_stages.csv")
rows = [[READER[r.model], r.strategy, r.cell, pc(r.retrieval_miss), pc(r.reading_error_given_hit), pc(r.oracle_error),
         pc(r.end_to_end_error)] for _, r in st.sort_values(["model", "strategy", "cell"]).iterrows()]
table("stages", "Retrieval versus reading errors (\\%, BGE-M3, mean over cells): gold turn missing from the top 5, wrong answer "
      "given a hit, oracle error and end-to-end RM error.", "tab:stages", "lllcccc",
      "Reader & Store & Cells & Retrieval miss & Reading error & Oracle error & End-to-end", rows)

# ------------------------------------------------------------------ breakdowns
b = pd.read_csv(AN / "breakdown_type_position_distractor.csv")
lv = {"memory_type": "type", "evidence_class": "position", "has_distractor": "distractor"}
rows = []
for m in READER:
    for k, (_, r) in enumerate(b[b.model == m].iterrows()):
        rows.append([READER[m] if k == 0 else "", r.setup, lv[r.factor], str(r.level).lower(), r["items"], pc(r.mono),
                     pc(r.cross), pc(r.gap)])
    if m != list(READER)[-1]:
        rows.append(r"\midrule")
table("breakdown", "Descriptive breakdowns of accuracy (\\%) and gap (points) by memory type, position of the memory in the "
      "history, and presence of a distractor.", "tab:breakdown", "llllcccc",
      "Reader & Setup & Factor & Level & Items & Mono & Cross & Gap", rows, size=r"\scriptsize")

# ------------------------------------------------------------------ abstention and controls
fa = pd.read_csv(AN / "false_abstention.csv").set_index(["model", "setup"])
ch = pd.read_csv(AN / "controls_hallucination.csv").set_index(["model", "setup"])
halves = []
for m in READER:  # Llama left, Qwen right, so the 14-row table takes half the height
    rows = [" & ".join([s, pc(fa.loc[(m, s), "mono"]), pc(fa.loc[(m, s), "cross"]),
                        pc(ch.loc[(m, s), "mono"]), pc(ch.loc[(m, s), "cross"])]) + r" \\" for s in SETUPS]
    halves.append(f"\\begin{{minipage}}[t]{{0.495\\textwidth}}\\centering\\textbf{{{READER[m]}}}\\\\[2pt]\n"
                  "\\begin{tabular}{@{}lcccc@{}}\n\\toprule\n"
                  "Setup & Abstain mono & Abstain cross & Invent mono & Invent cross \\\\\n\\midrule\n"
                  + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{minipage}")
(OUT / "abstain.tex").write_text(
    "\\begin{table}[!ht]\n\\centering\\scriptsize\\setlength{\\tabcolsep}{4pt}\n" + "\\hfill\n".join(halves)
    + "\n\\caption{False abstention (share of answerable questions answered ``I don't know'') and invented answers "
      "(share of the 15 unanswerable controls given a specific answer), in \\%.}\n\\label{tab:abstain}\n\\end{table}\n",
    encoding="utf-8")

# ------------------------------------------------------------------ response language
rl = pd.read_csv(AN / "response_language_by_store.csv")
rows = [[READER[r.model], UP[r["query"]], UP[r.store], pc(r.en), pc(r.hi), pc(r.hg), pc(r.other)] for _, r in rl.iterrows()]
table("resp_lang", "Language of the answer (\\%) by question and storage language, over all setups.", "tab:resplang",
      "lllcccc", "Reader & Question & Storage & \\EN & \\HI & \\HG & Other", rows, size=r"\scriptsize")

# ------------------------------------------------------------------ tokens
tk = pd.read_csv(RES / "table_tokens.csv", encoding="utf-8-sig")
rows = [[READER[r.tokenizer], UP[r.store_lang], f"{r.mean_tokens:,}", f"{r.max_tokens:,}"] for _, r in tk.iterrows()]
table("tokens", "Tokens per full-context prompt by storage language and tokenizer (495 prompts each).", "tab:tokens",
      "llcc", "Tokenizer & Storage & Mean & Max", rows)

# ------------------------------------------------------------------ ablations
for fname, col_a, col_b, ha, hb, cap, lab in [
    ("ablation_q3.csv", "indirect_q3", "direct_q1", "Indirect", "Direct",
     "Ablation B: indirect (q3) versus direct (q1) questions on 51 items.", "tab:abl_q3"),
    ("ablation_short.csv", "short_10", "long_20", "10 sess.", "20 sess.",
     "Ablation A: 10-session versus 20-session histories on 60 items (first wording only).", "tab:abl_short"),
    ("ablation_digits.csv", "devanagari_digits", "latin_digits", "Deva.", "Latin",
     "Ablation C: Hindi storage with Devanagari versus Latin digits on 50 event items; cells HI\\ra EN/HI/HG only, "
     "`mono' is \\HI\\ra\\HI.", "tab:abl_digits")]:
    # Llama and Qwen side by side, so each table takes half the height and the appendix pages fill.
    d = pd.read_csv(AN / fname)
    halves = []
    for m in READER:
        rows, prev = [], None
        for _, r in d[d.model == m].iterrows():
            rows.append(" & ".join([r.setup if r.setup != prev else "", r.cells, pc(r[col_a]), pc(r[col_b]),
                                    pc(r["diff"]), ci(r.ci_lo, r.ci_hi), pv(r.p_holm)]) + r" \\")
            prev = r.setup
        halves.append(f"\\begin{{minipage}}[t]{{0.495\\textwidth}}\\centering\\textbf{{{READER[m]}}}\\\\[2pt]\n"
                      "\\begin{tabular}{@{}llccccc@{}}\n\\toprule\n"
                      f"Setup & Cells & {ha} & {hb} & Diff & 95\\% CI & $p_\\text{{Holm}}$ \\\\\n\\midrule\n"
                      + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{minipage}")
    caption = cap + " Accuracy in \\%, paired difference in points, Holm over all rows."
    tex = ("\\begin{table}[!ht]\n\\centering\\scriptsize\\setlength{\\tabcolsep}{3pt}\n" + "\\hfill\n".join(halves)
           + f"\n\\caption{{{caption}}}\n\\label{{{lab}}}\n\\end{{table}}\n")
    (OUT / f"{fname.replace('.csv', '')}.tex").write_text(tex, encoding="utf-8")

# ------------------------------------------------------------------ judge vs slot match
js = pd.read_csv(AN / "judge_vs_slot.csv")
rows = [[READER[r.model], f"{r.n:,}", pc(r.judge_correct), pc(r.slot_match), pc(r.agreement), f"{r.kappa:.2f}",
         r.judge_yes_slot_no, r.judge_no_slot_yes] for _, r in js.iterrows()]
table("judge_slot", "Qwen3-14B judge versus deterministic slot match on all answerable responses.", "tab:judgeslot",
      "lccccccc", "Reader & $n$ & Judge correct & Slot match & Agree & $\\kappa$ & Judge yes/slot no & Judge no/slot yes", rows)

print("wrote", sorted(p.name for p in OUT.glob("*.tex")))
