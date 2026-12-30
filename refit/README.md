# Refit the decision models

This optional step rebuilds the two ranking models, the deployed screen and the pre-purchase probability estimates described in Appendix E.2. It uses local numerical features aligned with the [per-item grades and decisions](../replay/inputs). The replay itself can run without fitting these models.

## Run from the repository root

Use CPython 3.12 and keep assertions enabled. The version pins matter for reproducibility of randomized decision trees.

~~~sh
python -m pip install -r refit/requirements.txt
python -B refit/run.py --out build/refit
python -B refit/run.py --dataset MMLU-Pro --seed 103 --out build/refit
python -B refit/run.py --all --out build/refit
~~~

By default the program fits the HumanEval+ target in round 101. The second example selects another target and round. The final command runs all 45 dataset and round combinations sequentially. Use --help for dataset names and the five supported offsets, 101 to 105. The output directory contains one NPZ per successfully verified combination. Repeating a run replaces that combination's output.

## What each run checks

| Output array | Compared with the corresponding replay archive | Acceptance test |
| --- | --- | --- |
| guard, relative | Last two columns of ranks | Exact per-item order |
| keep | Frozen acceptance mask | Exact Boolean decisions |
| prob | Four pre-purchase probabilities | Absolute tolerance 1e-12, zero relative tolerance |
| Derived forecast increment | Rounded difference between repair and regression probabilities in millionths | Exact integers |

For each target, training excludes that dataset. Both ARC datasets are held out together. Stored Boolean masks apply the original duplicate and similarity exclusions to every other donor. The target grades do not enter fitting. Frozen model predictions and ranking columns are opened only for the final checks. The probability forecast uses labels from three-fold cross-fitting on the donors, independent of the target's deployed screen.

| Model | Training inputs | Extra Trees configuration |
| --- | --- | --- |
| Augmented ranking view | 565 features available before purchase | 52 trees, seed 708, feature fraction .18 |
| First-answer ranking view | 419 features available before purchase | 52 trees, seed 708, feature fraction .18 |
| Deployed screening | 639 features including the retry, on eligible donor pairs | 48 trees, seed 941, feature fraction .15 |
| Out-of-fold screening | Same feature family, trained on the other two donor folds | 24 trees per fold, seeds 941?943, feature fraction .15 |
| Forecast | Augmented pre-purchase features, separate forests by initial flag | 36 trees each, seeds 958 and 959, feature fraction .15 |

All forests use minimum leaf size six and exclude columns whose training range is at most 1e-8. The ranking step blends the two predictions for Relative and uses only the augmented predictions for Guard. Both include a term based on the agreement and validity of five auxiliary small-model answers. The forecast columns are accepted repair on a flag, accepted repair without a flag, accepted regression without a flag, and accepted tie without a flag.

## Feature archive

The nine files under [inputs](inputs) contain only numeric arrays. [columns.csv](columns.csv) lists feature names with zero-based indices within each block.

| Key | Dimensions for n items | Contents |
| --- | --- | --- |
| early | n × 122 | Prompt and first-answer statistics including token features |
| scores | 5 × n × 9 | Uncertainty and routing scores ordered as in the first nine columns of replay ranks |
| static | n × 225 | Task-specific features of prompts and original answers |
| aux | n × 209 | 71 original-answer features, then auxiliary sampling features |
| post | 5 × n × 221 | Pair features visible to screening after purchase |
| tie | n | Ordinal tie priority, preserving the original tie ordering |
| use_TARGET | n | Donor inclusion mask for the named target |

The input matrices use the float32 precision supplied to the original forests. The first-answer view uses only score 09 (mean negative log likelihood) and the first 71 auxiliary columns. Screening concatenates early, static, the first 71 auxiliary columns and post. Other arrays used here come from [replay/inputs](../replay/inputs). The program can refit and verify all four decision outputs without text prompts, identifiers, API calls or serialized models.

The reproducibility boundary is feature extraction. The original raw generations, benchmark graders, embedding models, third-party router scores, duplicate detection and tuning of the ranking coefficients precede this stage. The numerical features, exclusion masks and coefficients are fixed. Refitting measures consistency with the archived experiment and makes no claim about new prompts or model versions.
