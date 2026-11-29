"""Advanced Function 3: the taxon resolution ladder.

Proposes a product for each auction label that no product claims yet.
Each label is tried against four rungs, from most to least confident:

    1. the label, minus unit words, spells a product slug
    2. every word of a product title appears in the label
    3. every word of a taxon's common name appears in the label
    4. every word of a taxon's scientific name appears in the label

At a rung, exactly one candidate product means a proposal; none sends the
label to the next rung; more than one stops the label as ambiguous, so a
weaker rung never gets the chance to make a wrong match. A proposal is
also stopped as ambiguous when the label matches a name, at any rung, from
an unrelated branch of the taxonomy: "wild onion" contains "onion", but
wild onion is a different species, and "lily canna" names both Lilium and
Canna.

Nothing is written here. A person approves each proposal on the review
screen, which writes the product_alias row.
"""
import re

PROPOSED, AMBIGUOUS, NOT_FOUND = "proposed", "ambiguous", "not found"

RUNG_NAMES = {
    1: "slug",
    2: "product title",
    3: "common name",
    4: "scientific name",
}

# Words that give the unit or container, not the crop. Only rung 1 drops
# them; the other rungs ignore extra words anyway.
UNIT_WORDS = {
    "each", "pot", "peck", "bushel", "box", "case", "bunch", "bundle", "piece",
    "lb", "oz", "flat", "tray", "bag", "crate", "half", "quart", "pint", "gallon",
    "dozen", "count", "pack", "bin", "planter", "hanging", "basket", "head",
}

# Words whose trailing s is not a plural.
KEEP_S = {"asparagus", "hibiscus", "impatiens", "sunpatiens", "brussels", "dianthus",
          "cactus", "grass", "citrus", "crocus", "coleus", "celosia", "lupinus", "iris"}

UNRESOLVED_LABELS_SQL = """
SELECT l.label_norm, COUNT(*) AS lots, MIN(l.raw_label) AS example
FROM market_lot l
LEFT JOIN product_alias a   ON a.label_norm = l.label_norm
LEFT JOIN label_rejection r ON r.label_norm = l.label_norm
WHERE a.label_norm IS NULL AND r.label_norm IS NULL
GROUP BY l.label_norm
ORDER BY lots DESC, l.label_norm
"""

PRODUCTS_SQL = """
SELECT p.product_id, p.slug, p.title, p.taxon_id, t.path
FROM product p
JOIN taxon t ON t.taxon_id = p.taxon_id
ORDER BY p.product_id
"""

TAXA_SQL = """
SELECT taxon_id, path, scientific_name, common_name
FROM taxon
"""


def singular(word):
    if word in KEEP_S or len(word) < 4:
        return word
    if word.endswith(("ches", "shes", "xes", "sses", "oes")):
        return word[:-2]
    if word.endswith("ies"):
        return word[:-3] + "y"
    if word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def words(text):
    """Lowercase words of a name, each made singular."""
    return [singular(w) for w in re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).split()]


class Name:
    """One name a label can match: a product title, common name or scientific name."""

    def __init__(self, rung, text, path, products):
        self.rung = rung
        self.text = text
        self.words = frozenset(words(text))
        self.path = path          # materialized path of the taxon it names
        self.products = products  # product ids this name stands for


def related(path_a, path_b):
    """True if one taxon is the other or lies beneath it."""
    return (path_a == path_b or path_a.startswith(path_b + ".")
            or path_b.startswith(path_a + "."))


class Ladder:
    def __init__(self, products, taxa):
        self.products = {p["product_id"]: p for p in products}
        self.slugs = {}
        for p in products:
            self.slugs.setdefault(tuple(words(p["slug"].replace("-", " "))), set()).add(p["product_id"])

        # A taxon stands for the products at it or anywhere beneath it.
        by_path = sorted(products, key=lambda p: p["path"])
        self.names = {2: [], 3: [], 4: []}
        for p in products:
            self.names[2].append(Name(2, p["title"], p["path"], {p["product_id"]}))
        for t in taxa:
            prefix = t["path"] + "."
            under = {p["product_id"] for p in by_path
                     if p["path"] == t["path"] or p["path"].startswith(prefix)}
            if t["common_name"]:
                self.names[3].append(Name(3, t["common_name"], t["path"], under))
            self.names[4].append(Name(4, t["scientific_name"], t["path"], under))
        self.all_names = [n for rung in self.names.values() for n in rung if n.words]

    def resolve(self, label):
        """Return dict(status, rung, product_ids, reason) for one label."""
        label_words = set(words(label))

        crop = tuple(w for w in words(label) if w not in UNIT_WORDS and not w.isdigit())
        hits = self.slugs.get(crop, set())
        if len(hits) == 1:
            return self._result(PROPOSED, 1, hits, "spells the slug " + "-".join(crop))
        if len(hits) > 1:
            return self._result(AMBIGUOUS, 1, hits, "spells more than one slug")

        for rung in (2, 3, 4):
            matched = [n for n in self.names[rung] if n.words and n.words <= label_words]
            # Keep the most specific names: drop any whose words are a strict
            # subset of another match at this rung ("pepper" under "bell pepper").
            matched = [n for n in matched if not any(n.words < m.words for m in matched)]
            candidates = set().union(*(n.products for n in matched)) if matched else set()
            if not candidates:
                continue
            texts = sorted({n.text for n in matched})
            if len(candidates) > 1:
                return self._result(AMBIGUOUS, rung, candidates,
                                    "matches " + ", ".join(texts))
            blocker = self._unrelated_name(label_words, candidates, matched)
            if blocker:
                return self._result(AMBIGUOUS, rung, candidates,
                                    f"matches {texts[0]}, but also {blocker.text}, "
                                    "an unrelated taxon")
            return self._result(PROPOSED, rung, candidates, "matches " + ", ".join(texts))
        return self._result(NOT_FOUND, None, set(), "no rung has a candidate")

    def _unrelated_name(self, label_words, candidates, matched):
        """A name, at any rung, that the label contains, that names a taxon
        unrelated to the candidate product's, and that uses a label word the
        winning match did not. (Another taxon also called just "onion" does
        not block the product Onions; "wild onion" does.)"""
        path = self.products[next(iter(candidates))]["path"]
        covered = set().union(*(m.words for m in matched))
        for n in self.all_names:
            if (n.words <= label_words and not n.words <= covered
                    and not related(n.path, path)):
                return n
        return None

    def _result(self, status, rung, product_ids, reason):
        return {
            "status": status,
            "rung": rung,
            "rung_name": RUNG_NAMES.get(rung),
            "products": sorted((self.products[i] for i in product_ids), key=lambda p: p["title"]),
            "reason": reason,
        }


def build(query):
    """A ladder over the current product and taxon tables."""
    return Ladder(query(PRODUCTS_SQL), query(TAXA_SQL))


def run(query):
    """Resolve every unresolved label. Returns a list of label rows with
    the ladder's result merged in."""
    ladder = build(query)
    rows = []
    for row in query(UNRESOLVED_LABELS_SQL):
        rows.append({**row, **ladder.resolve(row["label_norm"])})
    return rows
