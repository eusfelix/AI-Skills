"""Offline lexical regression checks. No client, model, tools or network access."""

import csv
import json
import math
from collections import Counter
from itertools import combinations
from pathlib import Path
import re
import sys
import unicodedata


ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "evaluation/selection.tsv"
STOP = set("""
a an and are as at be but by can do does for from has have how i in into is it may
my of on or our out so that the this to up use we what when which why with you
ai al am ar are ca care cat ce cine cu cum da dar de din dupa e este fara fac fi
in la mai mi nu o pe pentru sa se si un unei unui vreau eu s sau ce imi
""".split())


def words(text):
    folded = unicodedata.normalize("NFKD", text.casefold())
    plain = "".join(c for c in folded if not unicodedata.combining(c))
    return [w for w in re.findall(r"[^\W_]+", plain) if len(w) > 1 and w not in STOP]


def features(text):
    terms = words(text)
    return set(terms) | set(zip(terms, terms[1:]))


class Index:
    """Rank unique matching words and adjacent word pairs by inverse document frequency."""

    def __init__(self, descriptions):
        self.docs = {name: features(name + " " + desc) for name, desc in descriptions.items()}
        df = Counter(term for doc in self.docs.values() for term in doc)
        self.weights = {term: 1 + math.log((len(self.docs) + 1) / (count + 1))
                        for term, count in df.items()}

    def rank(self, prompt):
        query = features(prompt)
        ranking = []
        for name, doc in self.docs.items():
            shared = query & doc
            # One isolated term is weak evidence, e.g. "container" in a poem.
            if sum(isinstance(term, str) for term in shared) < 2:
                continue
            score = math.fsum(self.weights[t] for t in shared)
            ranking.append((name, round(score, 6)))
        return sorted(ranking, key=lambda row: (-row[1], row[0]))


def description_errors(descriptions):
    errors = []
    terms = {}
    for name, text in descriptions.items():
        terms[name] = set(words(text))
        if not 200 <= len(text.strip()) <= 500:
            errors.append(f"{name}: expected 200-500 characters, got {len(text.strip())}")
        if len(terms[name]) < 12 or re.search(r"\b(?:TODO|TBD|FIXME)\b", text, re.I):
            errors.append(f"{name}: low vocabulary or unfinished description")
    for a, b in combinations(terms, 2):
        overlap = len(terms[a] & terms[b]) / max(1, len(terms[a] | terms[b]))
        if overlap >= 0.8:
            errors.append(f"{a} and {b}: duplicate or very similar descriptions ({overlap:.0%})")
    return errors


def read_cases(path, names):
    cases, seen, covered = [], set(), set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, delimiter="\t")
        if next(reader, None) != ["language", "expected", "prompt"]:
            raise ValueError("Invalid selection fixture header")
        for line, row in enumerate(reader, 2):
            if len(row) != 3:
                raise ValueError(f"Line {line}: expected three tab-separated fields")
            lang, expected, prompt = row
            key = tuple(words(prompt))
            if lang not in {"ro", "en"} or not key or key in seen:
                raise ValueError(f"Line {line}: invalid language, empty or duplicate prompt")
            seen.add(key)
            if expected != "-":
                ids = re.split(r"[+|]", expected)
                if (set(ids) - names or len(ids) != len(set(ids))
                        or ("+" in expected and "|" in expected)):
                    raise ValueError(f"Line {line}: invalid expected IDs {expected!r}")
                if len(ids) == 1:
                    covered.add((lang, expected))
            cases.append((lang, expected, prompt))
    missing = {(lang, name) for lang in ("en", "ro") for name in names} - covered
    if missing:
        raise ValueError(f"Missing individual selection cases: {sorted(missing)}")
    labels = {expected for _, expected, _ in cases}
    if "-" not in labels or not any("+" in s for s in labels) or not any("|" in s for s in labels):
        raise ValueError("Keep multi-skill, ambiguous and unrelated cases")
    return cases


def matches(expected, ranked):
    if expected == "-":
        return not ranked
    if "|" in expected:
        allowed = set(expected.split("|"))
        return bool(ranked) and all(name in allowed for name, score in ranked if score == ranked[0][1])
    required = set(expected.split("+"))
    k = len(required)
    if len(ranked) > k and ranked[k - 1][1] == ranked[k][1]:
        return False  # A tie at the cutoff must not pass by alphabetical order.
    return {name for name, score in ranked[:k]} == required


def evaluate(descriptions, cases):
    index = Index(descriptions)
    failures = []
    counts = Counter()
    for lang, expected, prompt in cases:
        ranked = index.rank(prompt)
        if matches(expected, ranked):
            counts[lang] += 1
        else:
            failures.append(f"[{lang}] {prompt}\n  expected {expected}, candidates {ranked[:3]}")
    return counts, failures


def main():
    rows = json.loads((ROOT / "catalog.json").read_bytes())["skills"]
    descriptions = {row["id"]: row["description"] for row in rows}
    if not descriptions or len(descriptions) != len(rows):
        raise ValueError("Missing or duplicate catalog IDs")
    cases = read_cases(CASES, set(descriptions))
    errors = description_errors(descriptions)
    counts, failures = evaluate(descriptions, cases)
    print(f"Offline lexical selection (no LLM): {sum(counts.values())}/{len(cases)} passed "
          f"(EN {counts['en']}, RO {counts['ro']}), {len(descriptions)} descriptions, "
          f"{len(errors)} description errors")
    for error in errors + failures:
        print(error)
    return int(bool(errors or failures))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
