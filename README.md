# Cross-Lingual Memory in LLM Agents

Does a chat assistant still remember what you told it if you **tell it in one language and ask in another**?

Many users switch between English, Hindi and Hinglish (Hindi written in Latin script, mixed with English). Long-term memory benchmarks such as [LongMemEval](https://arxiv.org/abs/2410.10813) and [LoCoMo](https://arxiv.org/abs/2402.17753) are English only. This repository contains a benchmark and the full pipeline for testing memory across these three languages, with the language of the **stored memory** and the language of the **question** varied independently.

## The benchmark

- **165 items**: 150 user memories adapted from LongMemEval (50 facts, 50 preferences, 50 dated events) plus 15 unanswerable controls. Each item exists in English (EN), Hindi in Devanagari (HI) and Hinglish (HG).
- **Histories**: each memory sits in a 20-session chat history, among 19 filler sessions from LongMemEval in the same language. Half the items also contain a distractor (a similar statement about someone else).
- **9 language pairs**: storage language × query language, so every comparison is the same question in a different language.
- **7 memory setups**:
  - **FC**: the full history goes into the prompt.
  - **RM-S1/S2/S3**: a retriever ranks the 40 user turns and the top 5 go into the prompt. Memory is stored in its original language (S1), translated into English (S2), or both (S3).
  - **OR-S1/S2/S3**: the oracle setting. Only the gold turn (and the distractor, if any) is given, which separates retrieval errors from reading errors.
- **Models**:
  - **Readers**: Llama-3.1-8B-Instruct and Qwen3-8B (reasoning off).
  - **Retrievers**: BGE-M3 (main), multilingual-E5 and BM25.
  - **Judge**: Qwen3-14B, checked against Aya Expanse 8B on 300 answers.
- **Scale**: 2 readers × 165 items × 9 pairs × 7 setups × 2 question wordings = **41,580 judged answers**.

## Main results

| | Llama-3.1-8B | Qwen3-8B |
|---|---|---|
| Cross-lingual gap, full history (points) | 7.9 | 4.2 |
| Cross-lingual gap, top-5 retrieval, S1 (points) | 1.8 | 2.6 |
| Cross-lingual gap, top-5 retrieval, S2 English pivot (points) | −0.2 (n.s.) | 0.6 (n.s.) |

- The cross-lingual penalty mostly comes from **reading a long history**. Retrieval removes most of it, and English-pivot storage removes the rest.
- **Hinglish questions are the hardest.** With the full history, Qwen scores 91% on Hinglish memory + English question, but 65% the other way round.
- **Keyword search fails across scripts:**
  - BM25 finds the gold turn in the top 5 for 46% of cross-lingual questions.
  - Translating memories into English raises that to 93%.
  - BGE-M3 and multilingual-E5 reach about 98% without translation.
- **About half of all errors are false "I don't know" answers**, given even though the answer is in context (48% overall, 66% under full context).

Full tables (accuracy per cell, gaps with item-paired 95% CIs and Holm-corrected tests, ablations) are in `results/main_r1/analysis/` and the paper in `report/paper_endsem/`.

## Repository layout

| Path | Contents |
|---|---|
| `data/raw/` | Not included (git-ignored). Download LongMemEval (MIT licence) from Hugging Face `xiaowu0162/longmemeval-cleaned` into this folder to rebuild the candidates |
| `data/candidates/` | Screened LongMemEval candidates and the final selection |
| `data/items/` | Item drafts (`drafts/`), built items (`items_main.jsonl` is the main set), automated QA reports |
| `data/haystacks/` | Frozen pool of 40 filler sessions in EN, HI and HG |
| `data/verify/` | Inputs for the independent judge and item checks |
| `src/` | Item building and checks (`build_items.py`, `verify_build.py`), notebook builders, analysis (`analyze_main.py`, `analyze_verify.py`, `analyze_errors.py`), figures |
| `src/clm/` | Experiment pipeline: `translate → retrieve → generate → judge → report` (`stages.py` is the entry point) |
| `kaggle/` | The notebooks that ran the main study and the checks on free Kaggle T4 GPUs |
| `results/main_r1/` | Raw generations, judgments, retrieval rankings, scored answers, analysis tables, ablations (`abl_*`) and checks (`verify/`) |
| `results/batch01_pilot_r2/` | Pilot run (30 items) |
| `phase1/`, `phase2/` | Literature review, pre-registered design (`design_spec.md`) and logged deviations (`DEVIATIONS.md`) |
| `report/` | Paper, figures and blog post |

## Reproducing

Run everything from the repository root.

```bash
# 1. Build the Kaggle notebooks for the main study (prep, two readers, judge)
python src/make_main_notebooks.py main_r1
# run kaggle/main_r1_1_prep.ipynb ... main_r1_4_judge.ipynb on Kaggle (T4 GPU, vLLM)

# 2. Analysis of the downloaded results (no GPU needed)
python3 src/analyze_main.py main_r1
python3 src/analyze_verify.py main_r1
python3 src/analyze_errors.py main_r1
```

The pipeline can be tested end to end on a CPU with `CLM_BACKEND=mock`. The analysis needs `numpy`, `pandas` and `scipy`; the GPU runs use `vllm` and `sentence-transformers`.

## Notes

- Hindi and Hinglish items and the English pivot translations were produced with LLMs. They were checked automatically (key fact kept, no answer leakage, Hindi gender agreement) and read by the team, but not labelled by multiple native speakers.
- The error taxonomy was coded automatically for abstentions and distractors, and by a single AI assistant for the rest. There is no inter-annotator agreement.
- The design was pre-registered in `phase2/design_spec.md`, and every later change is logged in `phase2/DEVIATIONS.md`.
