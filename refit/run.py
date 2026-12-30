"""Reproduce the screen, four forecasts and the Relative/Guard orderings."""
import argparse
from functools import lru_cache
import os
from pathlib import Path
from time import perf_counter

for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS",
            "OMP_NUM_THREADS", "BLIS_NUM_THREADS"):
    os.environ[key] = "1"

import numpy as np
from sklearn.ensemble import ExtraTreesRegressor

HERE = Path(__file__).resolve().parent
REPLAY = HERE.parent / "replay" / "inputs"
GROUPS = ("ARC-Easy", "ARC-Challenge", "CRUXEval-O", "LCB-Execution-v2",
          "MMLU-Pro", "Spider", "BIRD", "HumanEval+", "MBPP+")
SEEDS = tuple(range(101, 106))


@lru_cache(maxsize=None)
def load(name):
    """Only numerical features and frozen screen flags, no labels or fitted scores."""
    with np.load(HERE / "inputs" / (name + ".npz"), allow_pickle=False) as a:
        data = {k: a[k] for k in a.files}
    with np.load(REPLAY / (name + ".npz"), allow_pickle=False) as a:
        data.update({k: a[k] for k in ("bad", "veto", "same")})
    assert data["aux"].shape == (len(data["bad"]), 209)
    return data


def views(name, i):
    """Form the two pre-call designs and a third that uses purchased retries."""
    d = load(name)
    early, scores, static, aux = d["early"], d["scores"][i], d["static"], d["aux"]
    greedy = aux[:, :71]
    both = np.column_stack([early, scores, static, aux])
    cheap = np.column_stack([early, scores[:, 7], static, greedy])
    post = np.column_stack([early, static, greedy, d["post"][i]])
    live = ~(d["veto"][i] | d["same"][i])
    assert both.shape[1] == 565 and post.shape[1] == 639
    return both, cheap, post, d["bad"], live


def training_rows(target, i):
    """Preserve the original donor order and target-specific exclusion masks."""
    blocks = []
    for name in GROUPS:
        if name == target or (name.startswith("ARC-") and target.startswith("ARC-")):
            continue
        mask = load(name)["use_" + target]
        assert mask.dtype == bool
        with np.load(REPLAY / (name + ".npz"), allow_pickle=False) as a:
            base, retry = a["base"][mask], a["target"][i, mask]
        gain = retry.astype("f") - base
        y = np.column_stack([base, retry, gain, abs(gain), gain > 0, gain < 0]).astype("f")
        blocks.append(tuple(x[mask] for x in views(name, i)) + (y,))
    return tuple(np.concatenate(x) for x in zip(*blocks))


def predict(x, y, test, trees, seed, fraction=.15):
    active = np.ptp(x, axis=0) > 1e-8
    forest = ExtraTreesRegressor(n_estimators=trees, random_state=seed,
                                 min_samples_leaf=6, max_features=fraction, n_jobs=1)
    return forest.fit(x[:, active], y).predict(test[:, active])


def standardize(x):
    return (x - x.mean()) / np.maximum(x.std(), 1e-7)


def order(target, augmented, first):
    """Use the original float32 forest outputs and the fixed tie permutation."""
    d = load(target)
    agreement, valid = d["aux"][:, 74], d["aux"][:, 186]
    blend = .5 * augmented + .5 * first
    confidence = standardize(-agreement - .3 * valid)
    relative = standardize(np.log1p(4 * blend[:, 4]) - np.log1p(12 * blend[:, 5]))
    relative += .4 * confidence
    relative += .25 * standardize(blend[:, 2])
    guard = standardize(augmented[:, 2] - augmented[:, 5]) + .4 * confidence
    return tuple(np.lexsort((d["tie"], -score)).argsort() for score in (guard, relative))


def fit(target, seed):
    i = seed - 101
    # Only these donor rows supply grades during training.
    both, cheap, post, bad, live, y = training_rows(target, i)
    x, first, after, flagged, valid = views(target, i)

    # Fit two independent views for ranking.
    augmented = predict(both, y, x, 52, 708, .18).astype("f")
    greedy = predict(cheap, y, first, 52, 708, .18).astype("f")
    guard, relative = order(target, augmented, greedy)

    # Fit the deployment screen using historical answer pairs.
    screen = predict(post[live], y[live], after, 48, 941).astype("f")
    keep = valid & (flagged | (screen[:, 4] > screen[:, 5]))

    # Cross-fit donor decisions before fitting the pre-purchase forecast.
    n = len(y)
    folds = np.random.default_rng([20261226, 901, GROUPS.index(target)]).permutation(n) % 3
    use = live & ~bad
    accepted = bad & live
    for j in range(3):
        train = (folds != j) & live
        test = (folds == j) & use
        assert not np.any(train & test)
        result = predict(post[train], y[train, 4:6].astype(float), post[test], 24, 941 + j)
        accepted[test] = result[:, 0] > result[:, 1]
    gain = y[:, 2]
    z = np.column_stack([bad & accepted & (gain > 0),
                         use & accepted & (gain > 0),
                         use & accepted & (gain < 0),
                         use & accepted & (gain == 0)]).astype(float)
    assert np.all(z.sum(axis=1) <= 1) and not (accepted & ~live).any()
    prob = np.zeros((len(x), 4), dtype=float)
    for flag in (False, True):
        train, test = bad == flag, flagged == flag
        if test.any():
            prob[test] = predict(both[train], z[train], x[test], 36, 958 + int(flag))
    assert not prob[flagged, 1:].any() and not prob[~flagged, 0].any()
    assert np.all(prob >= 0) and prob.sum(1).max() <= 1 + 1e-13
    prob /= np.maximum(1., prob.sum(1))[:, None]

    # The frozen predictions enter only the comparison after fitting.
    with np.load(REPLAY / (target + ".npz"), allow_pickle=False) as ref:
        np.testing.assert_array_equal(guard, ref["ranks"][i, :, -2])
        np.testing.assert_array_equal(relative, ref["ranks"][i, :, -1])
        np.testing.assert_array_equal(keep, ref["keep"][i])
        np.testing.assert_allclose(prob, ref["prob"][i], rtol=0, atol=1e-12)
        def increments(p):
            return np.rint(1e6 * (p[:, 0] + p[:, 1] - p[:, 2])).astype(np.int64)
        np.testing.assert_array_equal(increments(prob), increments(ref["prob"][i]))
    return dict(prob=prob, keep=keep, guard=guard, relative=relative)


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="Fit every dataset and round.")
    parser.add_argument("--dataset", choices=GROUPS)
    parser.add_argument("--seed", type=int, choices=SEEDS)
    parser.add_argument("--out", type=Path, default=Path("build/refit"))
    args = parser.parse_args()
    if args.all and (args.dataset or args.seed):
        parser.error("Use --all alone or specify a single dataset and seed.")
    groups = GROUPS if args.all else (args.dataset or "HumanEval+",)
    seeds = SEEDS if args.all else (args.seed or 101,)
    args.out.mkdir(exist_ok=True, parents=True)
    for target in groups:
        for seed in seeds:
            start = perf_counter()
            result = fit(target, seed)
            path = args.out / f"{target}_{seed}.npz"
            np.savez_compressed(path, **result)
            print(f"PASS {target} {seed}, {len(result['keep'])} tasks, "
                  f"{perf_counter()-start:.1f}s, saved {path}", flush=True)


if __name__ == "__main__":
    main()
