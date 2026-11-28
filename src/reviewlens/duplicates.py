"""Exact verification of high-Jaccard word-shingle matches with prefix indexing."""
import hashlib
from bisect import bisect_left
from collections import Counter, defaultdict
from fractions import Fraction
from .data import tokens

EDGE_FIELDS = ["left_row_id", "right_row_id", "similarity", "method"]

class UnionFind:
    def __init__(self, n):
        self.parent = list(range(n))
        self.size = [1] * n

    def find(self, item):
        while self.parent[item] != item:
            self.parent[item] = self.parent[self.parent[item]]
            item = self.parent[item]
        return item

    def union(self, left, right):
        left, right = self.find(left), self.find(right)
        if left == right:
            return
        if self.size[left] < self.size[right]:
            left, right = right, left
        self.parent[right] = left
        self.size[left] += self.size[right]

def shingle_set(words, width=3):
    return {tuple(words[index:index + width]) for index in range(len(words) - width + 1)}

def detect_families(rows, threshold=0.85, min_tokens=10, progress=None):
    if not 0 < threshold <= 1 or min_tokens < 3:
        raise ValueError("Jaccard threshold must be in (0,1] and min_tokens >=3.")
    fraction = Fraction(str(threshold))
    numerator, denominator = fraction.numerator, fraction.denominator
    union = UnionFind(len(rows))
    edges = []
    short_index = {}
    sets, vocabulary, frequency = {}, {}, Counter()
    for index, row in enumerate(rows):
        words = tokens(row["text"])
        if len(words) < min_tokens:
            key = tuple(words)
            if key and key in short_index:
                other = short_index[key]
                union.union(index, other)
                edges.append({"left_row_id": rows[other]["row_id"], "right_row_id": row["row_id"], "similarity": 1.0, "method": "short_token_exact"})
            elif key:
                short_index[key] = index
            continue
        ids = set()
        for shingle in sorted(shingle_set(words)):
            if shingle not in vocabulary:
                vocabulary[shingle] = len(vocabulary)
            ids.add(vocabulary[shingle])
        sets[index] = ids
        frequency.update(ids)
    # IDs are collision-free dictionary keys, not lossy shingle hashes.
    del vocabulary
    ordered = sorted(sets, key=lambda index: (len(sets[index]), rows[index]["row_id"]))
    postings = defaultdict(list)
    candidate_pairs = checked_pairs = 0
    for position, index in enumerate(ordered):
        current = sets[index]
        size = len(current)
        prefix_size = size - (numerator * size + denominator - 1) // denominator + 1
        prefix = sorted(current, key=lambda token: (frequency[token], token))[:prefix_size]
        minimum_size = (numerator * size + denominator - 1) // denominator
        candidates = set()
        for token in prefix:
            posting = postings[token]
            start = bisect_left(posting, (minimum_size, -1))
            candidates.update(other for _, other in posting[start:])
        candidate_pairs += len(candidates)
        for other in sorted(candidates):
            previous = sets[other]
            overlap = len(current.intersection(previous))
            total = size + len(previous) - overlap
            checked_pairs += 1
            if overlap * denominator >= numerator * total:
                union.union(index, other)
                edges.append({"left_row_id": rows[other]["row_id"], "right_row_id": rows[index]["row_id"], "similarity": overlap / total, "method": "word_trigram_jaccard"})
        for token in prefix:
            postings[token].append((size, index))
        if progress and (position + 1) % 10000 == 0:
            progress(f"Near-duplicate audit: {position + 1}/{len(ordered)} long reviews; {checked_pairs} candidate pairs checked.")
    components = defaultdict(list)
    for index in range(len(rows)):
        components[union.find(index)].append(index)
    for members in components.values():
        identity = "\0".join(sorted(rows[index]["row_id"] for index in members))
        family_id = hashlib.sha256(("family\0" + identity).encode()).hexdigest()
        for index in members:
            rows[index]["family_id"] = family_id
    nontrivial = [members for members in components.values() if len(members) > 1]
    audit = {
        "method": "exact word-trigram set Jaccard after global-frequency prefix candidate indexing",
        "threshold": threshold, "min_tokens": min_tokens,
        "short_review_rule": "identical nonempty token sequence for reviews below min_tokens",
        "candidate_completeness": "prefix and length filters cover every qualifying shingle-set pair among eligible reviews",
        "long_reviews": len(ordered), "candidate_pairs": candidate_pairs, "exact_pairs_checked": checked_pairs,
        "matched_edges": len(edges), "families": len(components),
        "non_singleton_families": len(nontrivial),
        "rows_in_non_singleton_families": sum(map(len, nontrivial)),
        "largest_family": max((len(members) for members in components.values()), default=0),
        "cross_category_families": sum(len({rows[i]["category"] for i in members}) > 1 for members in nontrivial),
        "mixed_label_families": sum(len({rows[i]["label"] for i in members}) > 1 for members in nontrivial),
        "limitations": "High lexical similarity only; semantic paraphrases and unknown source/generation families are not established.",
    }
    return edges, audit
