"""Option A - Link prediction / KG completion with TransE (Bordes et al., 2013), implemented in NumPy.

Idea: every entity and relation gets a vector; a true triple (h, r, t) should satisfy h + r ≈ t.
Score(h, r, t) = -||h + r - t||_2. Training pushes true triples to score higher than corrupted ones
(margin ranking loss with negative sampling).

Evaluation protocol (Bordes et al. 2013; Ali et al. 2021 / PyKEEN):
  * target relations: kz:varietyListedInRegion (variety -> province) and kz:varietyBredBy (variety -> breeder)
  * 20 % of each target relation is hidden (10 % validation, 10 % test); heads and tails of hidden
    links still occur in the training graph
  * tail prediction, type-constrained candidates (only entities that occur as tails of that relation),
    filtered ranking (other known true tails are removed before ranking)
  * metrics: MRR, Hits@1/3/10, mean rank, averaged over 3 random seeds
  * baselines: random ranking and "most frequent tail for this relation"

Output: results/linkpred/metrics.json, test_predictions.csv, completion_predictions.csv,
        crop_similarity.csv, embeddings.npz
Predicted links are written with status PREDICTED; they are never added to the knowledge graph.
"""
from __future__ import annotations

import csv
import json
import time
from collections import Counter, defaultdict

import numpy as np
from rdflib import Dataset

from kisan.common import INFERRED, KZ, RDF, RDFS, RESULTS, STRUCTURED, load_graph

TARGETS = ["varietyListedInRegion", "varietyBredBy"]
CONTEXT = ["varietyOf", "varietyListedInZone", "cropHasWindowInZone", "affectsCrop", "resistantTo"]
CATEGORIES = ["CerealCrop", "PulseCrop", "OilseedCrop", "VegetableCrop", "FruitCrop", "FodderCrop",
              "FibreCrop", "SugarCrop", "MedicinalCrop", "FlowerCrop"]
OUT = RESULTS / "linkpred"


# ---------------------------------------------------------------------------- data
def entity_graph():
    """Entity-level triples (explicit + inferred shortcut links) used to train the embeddings."""
    g = load_graph(STRUCTURED)
    ds = Dataset()
    ds.parse(INFERRED, format="nquads")
    for s, p, o, _ in ds.quads():
        if p in {KZ[r] for r in TARGETS + CONTEXT}:
            g.add((s, p, o))
    triples = []
    for r in TARGETS + CONTEXT:
        for s, o in g.subject_objects(KZ[r]):
            triples.append((str(s), r, str(o)))
    for s, o in g.subject_objects(KZ.locatedIn):
        if (o, RDF.type, KZ.Province) in g:
            triples.append((str(s), "locatedIn", str(o)))
    for c in CATEGORIES:
        for s in g.subjects(RDF.type, KZ[c]):
            triples.append((str(s), "hasCategory", c))
    labels = {str(s): str(o) for s, o in g.subject_objects(RDFS.label)}
    labels.update({c: c for c in CATEGORIES})
    # varieties with no resolved region at all (KG-completion candidates)
    unresolved = []
    for v in g.subjects(RDF.type, KZ.SeedVariety):
        recs = list(g.subjects(KZ.describesVariety, v))
        if recs and not any(g.value(rec, KZ.listedForRegion) for rec in recs):
            unresolved.append(str(v))
    return sorted(set(triples)), labels, unresolved


def split(triples, seed):
    rng = np.random.default_rng(seed)
    train, valid, test = [], [], []
    by_rel = defaultdict(list)
    for t in triples:
        by_rel[t[1]].append(t)
    for r, ts in by_rel.items():          # context relations first, so degree checks see them
        if r not in TARGETS:
            train += ts
    for r in TARGETS:
        ts = list(by_rel.get(r, []))
        rng.shuffle(ts)
        n = len(ts)
        cand_hold = ts[: int(0.2 * n)]
        keep = ts[int(0.2 * n):]
        deg = Counter([h for h, _, _ in keep] + [t for _, _, t in keep])
        deg.update(h for h, _, _ in train)
        deg.update(t for _, _, t in train)
        hold = []
        for t in cand_hold:            # only hold out links whose head and tail stay in training
            if deg[t[0]] > 0 and deg[t[2]] > 0:
                hold.append(t)
            else:
                keep.append(t)
        half = len(hold) // 2
        valid += hold[:half]
        test += hold[half:]
        train += keep
    return train, valid, test


# ---------------------------------------------------------------------------- model
class TransE:
    def __init__(self, n_ent, n_rel, dim=64, margin=1.0, lr=0.05, seed=0):
        rng = np.random.default_rng(seed)
        b = 6 / np.sqrt(dim)
        self.E = rng.uniform(-b, b, (n_ent, dim))
        self.R = rng.uniform(-b, b, (n_rel, dim))
        self.R /= np.linalg.norm(self.R, axis=1, keepdims=True)
        self.margin, self.lr, self.rng = margin, lr, rng
        self.gE = np.zeros_like(self.E) + 1e-8   # Adagrad accumulators
        self.gR = np.zeros_like(self.R) + 1e-8

    def dist(self, h, r, t):
        return np.linalg.norm(self.E[h] + self.R[r] - self.E[t], axis=-1)

    def fit(self, H, Rr, T, tails_of_rel, heads_of_rel, epochs=300, batch=256):
        n = len(H)
        losses = []
        for ep in range(epochs):
            self.E /= np.maximum(np.linalg.norm(self.E, axis=1, keepdims=True), 1.0)
            order = self.rng.permutation(n)
            total = 0.0
            for i in range(0, n, batch):
                idx = order[i:i + batch]
                h, r, t = H[idx], Rr[idx], T[idx]
                # type-constrained corruption of head or tail
                corrupt_tail = self.rng.random(len(idx)) < 0.5
                hn, tn = h.copy(), t.copy()
                for j in range(len(idx)):
                    pool = tails_of_rel[r[j]] if corrupt_tail[j] else heads_of_rel[r[j]]
                    if corrupt_tail[j]:
                        tn[j] = pool[self.rng.integers(len(pool))]
                    else:
                        hn[j] = pool[self.rng.integers(len(pool))]
                vp = self.E[h] + self.R[r] - self.E[t]
                vn = self.E[hn] + self.R[r] - self.E[tn]
                dp = np.linalg.norm(vp, axis=1) + 1e-9
                dn = np.linalg.norm(vn, axis=1) + 1e-9
                loss = self.margin + dp - dn
                active = loss > 0
                total += loss[active].sum()
                if not active.any():
                    continue
                gp = (vp / dp[:, None])[active]
                gn = (vn / dn[:, None])[active]
                a = np.where(active)[0]
                gE = np.zeros_like(self.E)
                gR = np.zeros_like(self.R)
                np.add.at(gE, h[a], gp)
                np.add.at(gE, t[a], -gp)
                np.add.at(gE, hn[a], -gn)
                np.add.at(gE, tn[a], gn)
                np.add.at(gR, r[a], gp - gn)
                self.gE += gE ** 2
                self.gR += gR ** 2
                self.E -= self.lr * gE / np.sqrt(self.gE)
                self.R -= self.lr * gR / np.sqrt(self.gR)
            losses.append(total / n)
        return losses


# ---------------------------------------------------------------------------- evaluation
def rank_metrics(ranks):
    ranks = np.asarray(ranks, dtype=float)
    return {"MRR": float(np.mean(1 / ranks)), "Hits@1": float(np.mean(ranks <= 1)),
            "Hits@3": float(np.mean(ranks <= 3)), "Hits@10": float(np.mean(ranks <= 10)),
            "MeanRank": float(np.mean(ranks)), "n": int(len(ranks))}


def evaluate(model, test, ent, rel, known, candidates, train_freq):
    out = {r: {"transe": [], "frequency": [], "random": []} for r in TARGETS}
    rows = []
    rng = np.random.default_rng(12345)
    for h, r, t in test:
        cand = candidates[r]
        hi, ri = ent[h], rel[r]
        d = model.dist(np.full(len(cand), hi), np.full(len(cand), ri), np.array([ent[c] for c in cand]))
        true_d = d[cand.index(t)]
        filt = [c for c in known[(h, r)] if c != t]
        mask = np.array([c not in filt for c in cand])
        rank = 1 + int(np.sum((d < true_d) & mask))
        out[r]["transe"].append(rank)
        freq_order = [c for c, _ in train_freq[r].most_common()] + [c for c in cand if c not in train_freq[r]]
        freq_order = [c for c in freq_order if c not in filt]
        out[r]["frequency"].append(freq_order.index(t) + 1)
        out[r]["random"].append(int(rng.integers(1, mask.sum() + 1)))   # uniformly random rank
        top = [cand[i] for i in np.argsort(d) if mask[i]][:3]
        rows.append((h, r, t, rank, top))
    metrics = {r: {m: rank_metrics(v) for m, v in d.items()} for r, d in out.items()}
    return metrics, rows


def run(seeds=(0, 1, 2), dim=64, epochs=300) -> dict:
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    triples, labels, unresolved = entity_graph()
    ents = sorted({h for h, _, _ in triples} | {t for _, _, t in triples})
    rels = sorted({r for _, r, _ in triples})
    ent = {e: i for i, e in enumerate(ents)}
    rel = {r: i for i, r in enumerate(rels)}
    known = defaultdict(set)
    for h, r, t in triples:
        known[(h, r)].add(t)
    candidates = {r: sorted({t for h, rr, t in triples if rr == r}) for r in TARGETS}
    per_seed, all_rows = [], None
    for seed in seeds:
        train, valid, test = split(triples, seed)
        H = np.array([ent[h] for h, _, _ in train])
        Rr = np.array([rel[r] for _, r, _ in train])
        T = np.array([ent[t] for _, _, t in train])
        tails_of = defaultdict(set)
        heads_of = defaultdict(set)
        for h, r, t in train:
            tails_of[rel[r]].add(ent[t])
            heads_of[rel[r]].add(ent[h])
        tails_of = {k: np.array(sorted(v)) for k, v in tails_of.items()}
        heads_of = {k: np.array(sorted(v)) for k, v in heads_of.items()}
        model = TransE(len(ents), len(rels), dim=dim, seed=seed)
        losses = model.fit(H, Rr, T, tails_of, heads_of, epochs=epochs)
        train_freq = {r: Counter(t for _, rr, t in train if rr == r) for r in TARGETS}
        m, rows = evaluate(model, test, ent, rel, known, candidates, train_freq)
        mv, _ = evaluate(model, valid, ent, rel, known, candidates, train_freq)
        per_seed.append({"seed": seed, "train_triples": len(train), "valid_triples": len(valid), "test_triples": len(test),
                         "final_loss": losses[-1], "test": m, "valid": mv})
        if seed == seeds[0]:
            all_rows, best_model, best_train = rows, model, train
    # aggregate
    agg = {}
    for r in TARGETS:
        agg[r] = {}
        for method in ("transe", "frequency", "random"):
            agg[r][method] = {}
            for k in ("MRR", "Hits@1", "Hits@3", "Hits@10", "MeanRank"):
                vals = [s["test"][r][method][k] for s in per_seed]
                agg[r][method][k] = {"mean": round(float(np.mean(vals)), 4), "std": round(float(np.std(vals)), 4)}
    L = lambda x: labels.get(x, x.rsplit("/", 1)[-1])
    with open(OUT / "test_predictions.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["head", "relation", "held_out_true_tail", "rank_of_true_tail", "top1", "top2", "top3", "status"])
        for h, r, t, rank, top in all_rows:
            w.writerow([L(h), r, L(t), rank, *[L(x) for x in top], "PREDICTED (evaluation on held-out link)"])
    # KG completion: varieties whose region could not be resolved from the source
    model, rr = best_model, "varietyListedInRegion"
    cand = candidates[rr]
    with open(OUT / "completion_predictions.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["variety", "crop", "relation", "prediction", "score", "relative_plausibility", "rank", "status"])
        crop_of = {h: t for h, r, t in triples if r == "varietyOf"}
        for v in unresolved:
            if v not in ent:
                continue
            d = model.dist(np.full(len(cand), ent[v]), np.full(len(cand), rel[rr]), np.array([ent[c] for c in cand]))
            p = np.exp(-d) / np.exp(-d).sum()
            for k, i in enumerate(np.argsort(d)[:2], 1):
                w.writerow([L(v), L(crop_of.get(v, "")), rr, L(cand[i]), round(float(-d[i]), 4),
                            round(float(p[i]), 3), k, "PREDICTED - not a verified fact"])
    # semantic similarity of crops (cosine)
    crops = sorted({t for h, r, t in triples if r == "varietyOf"})
    V = model.E[[ent[c] for c in crops]]
    V = V / np.linalg.norm(V, axis=1, keepdims=True)
    S = V @ V.T
    with open(OUT / "crop_similarity.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["crop", "most_similar_1", "cos_1", "most_similar_2", "cos_2", "most_similar_3", "cos_3"])
        for i, c in enumerate(crops):
            order = [j for j in np.argsort(-S[i]) if j != i][:3]
            w.writerow([L(c)] + sum([[L(crops[j]), round(float(S[i, j]), 3)] for j in order], []))
    np.savez_compressed(OUT / "embeddings.npz", entities=np.array(ents), relations=np.array(rels),
                        E=model.E, R=model.R)
    metrics = {"model": "TransE (L2, margin 1.0, Adagrad lr 0.05, dim %d, %d epochs, type-constrained negatives)" % (dim, epochs),
               "entities": len(ents), "relations": rels, "triples": len(triples), "seeds": list(seeds),
               "test_metrics_mean_std": agg, "per_seed": per_seed, "unresolved_region_varieties": len(unresolved),
               "seconds": round(time.time() - t0, 1)}
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(f"triples={len(triples)} entities={len(ents)} test links per seed="
          f"{[s['test'][r]['transe']['n'] for s in per_seed for r in TARGETS]}")
    for r in TARGETS:
        for method in ("transe", "frequency", "random"):
            a = agg[r][method]
            print(f"{r:24s} {method:10s} MRR={a['MRR']['mean']:.3f}±{a['MRR']['std']:.3f} "
                  f"H@1={a['Hits@1']['mean']:.3f} H@3={a['Hits@3']['mean']:.3f} "
                  f"H@10={a['Hits@10']['mean']:.3f} MR={a['MeanRank']['mean']:.1f}")
    return metrics


if __name__ == "__main__":
    run()
