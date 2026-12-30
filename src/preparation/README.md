# From a prompt to a paired record

These offline functions document how the frozen observations in the [replay](../../replay/README.md) were prepared. The main reproduction starts from those observations. It does not call either model. This directory contains no benchmark examples, generated answers, weights, inference client or executable task runner.

| Inputs | Output cap | Included steps |
| --- | ---: | --- |
| ARC-Easy, ARC-Challenge, MMLU-Pro | 64 | Labeled options, response parsing, answer-key comparison |
| CRUXEval-O, LCB Execution v2 | 96 | Function-call prompt, echo check and bounded Python literal equality |
| HumanEval+, MBPP+ | 768 | Prompt from a supplied function header, extraction of the first Python candidate |
| Spider, BIRD | 384 | Schema rendering, primary and foreign keys, BIRD evidence when supplied |

## Generation settings

[Prompt builders](prompts.py) retain the original Qwen3 completion wrapper with thinking disabled and the SHA-256 weight digests for the Q4_K_M files. The study used llama.cpp. A greedy 0.6B original was paired with five separately evaluated 4B samples. Five additional 0.6B samples supplied auxiliary features. Both sampled runs used temperature 0.7, top-k 20 and top-p 0.8. The first sampled seed adds 101 to the first 32 digest bits of `dataset|id` reduced modulo 4,000,000,000. The remaining four offsets are 102 through 105.

[Preprocessing](features.py) reproduces the NumPy PCG64 largest-remainder subject sampling used to select 5,000 of 12,032 MMLU-Pro items, plus selected small-model token summaries. The entropy feature here pools the tail of the five recorded alternatives. The full-vocabulary ranking required a separate teacher-forcing pass.

## Grades and screening

[Parsing and screening](grading.py) separates the parser from the reference comparison. A valid multiple-choice reply has exactly one distinct matching label at line starts. A second label on the same line can be missed. [Output grading](literal.py) parses only bounded literals and compares Python values. It never runs task code. Failed parsing or echoing the supplied call invalidates an output prediction.

The screen rejects a vetoed retry or a known tie. Otherwise it accepts a replacement for a flagged original or when the predicted repair probability exceeds the regression probability. Only after selection are the grades used to compute the signed gain. A flag must identify an original that fails under the actual grader.

The snippets preserve the study's selection, prompting and grading rules with file I/O and serving removed. Independent regeneration of all records would additionally require the original dataset releases, MBPP headers, model runtime and weights, auxiliary scoring models, isolated EvalPlus WASI tests, pinned Python syntax checks, SQLite checks, Spider test suites and BIRD databases. The numerical replay already supplies the frozen flags, grades, rankings, screen and forecast inputs.

## Offline checks

Run `python -B src/preparation/test_preparation.py` from the repository root. The tests use synthetic inputs. Only the feature and sampling check requires NumPy. To run the other five checks using the standard library alone, use `python -B -S src/preparation/test_preparation.py`.
