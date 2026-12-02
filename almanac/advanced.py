"""The three advanced functions.

1. Taxonomic price roll-up: prices for everything under any taxon, found
   with a recursive CTE, timed against the materialized path.
2. Crop decision engine: ranks what has sold best and most steadily in a
   calendar window, across every season on record.
3. Taxon resolution ladder: proposes products for unmatched auction labels
   (see ladder.py) and writes the ones a person approves.
"""
import time

import psycopg
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from . import errors, forms, ladder
from .auth import login_required
from .db import execute, query, query_one
from .main import MONTH_NAMES, UNSPECIFIED, as_float

bp = Blueprint("advanced", __name__)

ROOT_TAXON_SQL = "SELECT taxon_id FROM taxon WHERE parent_taxon_id IS NULL ORDER BY path LIMIT 1"

# ---------------------------------------------------------------------------
# Advanced Function 1: recursive taxonomic price roll-up
# ---------------------------------------------------------------------------

ROLLUP_NODE_SQL = """
SELECT taxon_id, rank, scientific_name, common_name, path, depth
FROM taxon
WHERE taxon_id = %(taxon_id)s
"""

# Walk up from the node to the root for the breadcrumb.
ANCESTORS_SQL = """
WITH RECURSIVE up AS (
    SELECT taxon_id, parent_taxon_id, rank, scientific_name, depth
    FROM taxon
    WHERE taxon_id = %(taxon_id)s
    UNION ALL
    SELECT t.taxon_id, t.parent_taxon_id, t.rank, t.scientific_name, t.depth
    FROM taxon t
    JOIN up ON t.taxon_id = up.parent_taxon_id
)
SELECT taxon_id, rank, scientific_name
FROM up
WHERE taxon_id <> %(taxon_id)s
ORDER BY depth
"""

# Each child, with how many priced lots lie anywhere beneath it.
CHILDREN_SQL = """
SELECT c.taxon_id, c.rank, c.scientific_name, c.common_name,
       COUNT(v.lot_id) AS lots
FROM taxon c
LEFT JOIN taxon d        ON d.path = c.path OR d.path LIKE c.path || '.%%'
LEFT JOIN v_priced_lot v ON v.taxon_id = d.taxon_id
WHERE c.parent_taxon_id = %(taxon_id)s
GROUP BY c.taxon_id, c.rank, c.scientific_name, c.common_name
ORDER BY lots DESC, c.scientific_name
"""

SUBTREE_CTE = """
WITH RECURSIVE subtree AS (
    SELECT taxon_id, scientific_name, common_name, depth
    FROM taxon
    WHERE taxon_id = %(taxon_id)s
    UNION ALL
    SELECT c.taxon_id, c.scientific_name, c.common_name, c.depth
    FROM taxon c
    JOIN subtree s ON c.parent_taxon_id = s.taxon_id
)
"""

SUBTREE_SIZE_SQL = SUBTREE_CTE + """
SELECT COUNT(*) AS nodes, MAX(depth) - MIN(depth) AS levels
FROM subtree
"""

SUBTREE_UNITS_SQL = SUBTREE_CTE + """
SELECT v.unit, COUNT(*) AS lots
FROM subtree s
JOIN v_priced_lot v ON v.taxon_id = s.taxon_id
GROUP BY v.unit
ORDER BY lots DESC, v.unit
"""

# One row per taxon in the subtree that has prices in the chosen unit, plus
# a total row for the whole subtree (the empty grouping set).
ROLLUP_SQL = SUBTREE_CTE + """
SELECT s.taxon_id, s.scientific_name, s.common_name,
       GROUPING(s.taxon_id) = 1     AS is_total,
       COUNT(v.lot_id)              AS lots,
       COUNT(DISTINCT v.product_id) AS products,
       ROUND(AVG(v.avg_price), 2)   AS mean_price,
       MIN(v.low_price)             AS floor_price,
       MAX(v.high_price)            AS ceiling_price
FROM subtree s
JOIN v_priced_lot v ON v.taxon_id = s.taxon_id
WHERE v.unit IS NOT DISTINCT FROM CAST(%(unit)s AS VARCHAR)
GROUP BY GROUPING SETS ((s.taxon_id, s.scientific_name, s.common_name), ())
ORDER BY is_total, lots DESC, s.scientific_name
"""

# The same roll-up, finding the subtree by materialized path prefix
# instead of recursion. Used only to compare the two.
ROLLUP_BY_PATH_SQL = """
SELECT s.taxon_id, s.scientific_name, s.common_name,
       GROUPING(s.taxon_id) = 1     AS is_total,
       COUNT(v.lot_id)              AS lots,
       COUNT(DISTINCT v.product_id) AS products,
       ROUND(AVG(v.avg_price), 2)   AS mean_price,
       MIN(v.low_price)             AS floor_price,
       MAX(v.high_price)            AS ceiling_price
FROM taxon s
JOIN v_priced_lot v ON v.taxon_id = s.taxon_id
WHERE (s.path = %(path)s OR s.path LIKE %(path)s || '.%%')
  AND v.unit IS NOT DISTINCT FROM CAST(%(unit)s AS VARCHAR)
GROUP BY GROUPING SETS ((s.taxon_id, s.scientific_name, s.common_name), ())
ORDER BY is_total, lots DESC, s.scientific_name
"""

ROLLUP_BY_YEAR_SQL = SUBTREE_CTE + """
SELECT EXTRACT(YEAR FROM v.sale_date)::INT AS year,
       COUNT(*)                            AS lots,
       ROUND(AVG(v.avg_price), 2)          AS mean_price
FROM subtree s
JOIN v_priced_lot v ON v.taxon_id = s.taxon_id
WHERE v.unit IS NOT DISTINCT FROM CAST(%(unit)s AS VARCHAR)
GROUP BY EXTRACT(YEAR FROM v.sale_date)
ORDER BY year
"""

TIMING_RUNS = 5


def median_ms(sql, params):
    """Run a query several times; return (rows, median milliseconds)."""
    times = []
    for _ in range(TIMING_RUNS):
        start = time.perf_counter()
        rows = query(sql, params)
        times.append((time.perf_counter() - start) * 1000)
    return rows, sorted(times)[TIMING_RUNS // 2]


@bp.route("/rollup")
def rollup_root():
    root = query_one(ROOT_TAXON_SQL)
    if root is None:
        abort(404)
    return redirect(url_for("advanced.rollup", taxon_id=root["taxon_id"]))


@bp.route("/rollup/<int:taxon_id>")
def rollup(taxon_id):
    node = query_one(ROLLUP_NODE_SQL, {"taxon_id": taxon_id})
    if node is None:
        abort(404)
    params = {"taxon_id": taxon_id}
    units = query(SUBTREE_UNITS_SQL, params)
    unit_names = [row["unit"] or UNSPECIFIED for row in units]
    unit = request.args.get("unit")
    if unit not in unit_names:
        unit = unit_names[0] if unit_names else None
    params["unit"] = None if unit == UNSPECIFIED else unit

    rows, recursive_ms = median_ms(ROLLUP_SQL, params) if units else ([], None)
    comparison = None
    if units:
        path_rows, path_ms = median_ms(ROLLUP_BY_PATH_SQL, {**params, "path": node["path"]})
        comparison = {"recursive_ms": recursive_ms, "path_ms": path_ms,
                      "same": rows == path_rows}
    by_year = query(ROLLUP_BY_YEAR_SQL, params) if units else []
    chart = {
        "labels": [row["year"] for row in by_year],
        "mean": [as_float(row["mean_price"]) for row in by_year],
        "lots": [row["lots"] for row in by_year],
    }
    return render_template(
        "advanced/rollup.html",
        node=node,
        ancestors=query(ANCESTORS_SQL, params),
        children=query(CHILDREN_SQL, params),
        size=query_one(SUBTREE_SIZE_SQL, params),
        units=units,
        unit=unit,
        unspecified=UNSPECIFIED,
        rows=[r for r in rows if not r["is_total"]],
        total=next((r for r in rows if r["is_total"]), None),
        comparison=comparison,
        chart=chart,
    )


# ---------------------------------------------------------------------------
# Advanced Function 2: crop decision engine
# ---------------------------------------------------------------------------

# Taxa a grower can start the search from: the broad ranks that have
# priced lots somewhere beneath them.
DECIDE_ROOTS_SQL = """
SELECT r.taxon_id, r.rank, r.scientific_name, r.common_name, r.depth,
       COUNT(v.lot_id) AS lots
FROM taxon r
JOIN taxon d        ON d.path = r.path OR d.path LIKE r.path || '.%%'
JOIN v_priced_lot v ON v.taxon_id = d.taxon_id
WHERE r.rank IN ('kingdom', 'phylum', 'class', 'order', 'family')
GROUP BY r.taxon_id, r.rank, r.scientific_name, r.common_name, r.depth, r.path
ORDER BY r.path
"""

DECIDE_FARMS_SQL = """
SELECT f.farm_id, f.name, COUNT(c.taxon_id) AS crops
FROM farm f
JOIN crop_catalog c ON c.farm_id = f.farm_id
GROUP BY f.farm_id, f.name
ORDER BY f.name
"""

# 1. the chosen subtree; 2. priced lots in the calendar window, any year
# (the window may wrap past December 31); 3. statistics per product and
# unit; 4. drop thin evidence; 5. score; 6. rank.
DECIDE_SQL = SUBTREE_CTE + """,
window_lots AS (
    SELECT v.product_id, v.title, v.taxon_id, v.unit, v.avg_price,
           EXTRACT(YEAR FROM v.sale_date) AS year
    FROM subtree s
    JOIN v_priced_lot v ON v.taxon_id = s.taxon_id
    JOIN taxon t        ON t.taxon_id = v.taxon_id
    WHERE CASE WHEN %(start)s <= %(end)s
               THEN TO_CHAR(v.sale_date, 'MMDD') BETWEEN %(start)s AND %(end)s
               ELSE TO_CHAR(v.sale_date, 'MMDD') >= %(start)s
                 OR TO_CHAR(v.sale_date, 'MMDD') <= %(end)s
          END
      AND (CAST(%(farm_id)s AS INTEGER) IS NULL OR EXISTS (
              SELECT 1
              FROM crop_catalog c
              JOIN taxon ct ON ct.taxon_id = c.taxon_id
              WHERE c.farm_id = %(farm_id)s
                AND (t.path = ct.path OR t.path LIKE ct.path || '.%%')))
),
stats AS (
    SELECT product_id, title, taxon_id, unit,
           COUNT(*)             AS lots,
           COUNT(DISTINCT year) AS seasons,
           AVG(avg_price)       AS mean_price,
           STDDEV_SAMP(avg_price) AS sd_price
    FROM window_lots
    GROUP BY product_id, title, taxon_id, unit
),
evidence AS (
    SELECT *
    FROM stats
    WHERE lots >= %(min_lots)s AND seasons >= %(min_seasons)s
),
scored AS (
    SELECT *,
           COALESCE(sd_price / NULLIF(mean_price, 0), 0) AS cv,
           mean_price / (1 + COALESCE(sd_price / NULLIF(mean_price, 0), 0)) AS score
    FROM evidence
)
SELECT RANK() OVER (ORDER BY score DESC) AS place,
       sc.product_id, sc.title, sc.taxon_id, sc.unit, sc.lots, sc.seasons,
       ROUND(sc.mean_price, 2) AS mean_price,
       ROUND(sc.sd_price, 2)   AS sd_price,
       ROUND(sc.cv, 2)         AS cv,
       ROUND(sc.score, 2)      AS score,
       COALESCE(t.common_name, t.scientific_name) AS crop
FROM scored sc
JOIN taxon t ON t.taxon_id = sc.taxon_id
ORDER BY place, sc.title
LIMIT 50
"""

# The chosen farm's catalog, named in the results so a reader can see why
# one crop can fill several rows.
FARM_CROPS_SQL = """
SELECT f.name AS farm, COALESCE(t.common_name, t.scientific_name) AS crop
FROM farm f
JOIN crop_catalog c ON c.farm_id = f.farm_id
JOIN taxon t        ON t.taxon_id = c.taxon_id
WHERE f.farm_id = %(farm_id)s
ORDER BY crop
"""

DEFAULTS = {"from_month": "4", "from_day": "20", "to_month": "5", "to_day": "15",
            "min_lots": "12", "min_seasons": "2"}
DAYS_IN_MONTH = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def month_day(form, prefix, label):
    """Read a month and day pair as the 'MMDD' text compared in SQL."""
    month = forms.integer(form, f"{prefix}_month", f"{label} month", required=True)
    day = forms.integer(form, f"{prefix}_day", f"{label} day", required=True)
    if not 1 <= month <= 12:
        raise forms.FormError(f"{label} month must be 1 to 12.")
    if not 1 <= day <= DAYS_IN_MONTH[month - 1]:
        raise forms.FormError(f"{MONTH_NAMES[month - 1]} has no day {day}.")
    return f"{month:02d}{day:02d}"


@bp.route("/decide")
def decide():
    roots = query(DECIDE_ROOTS_SQL)
    form = {**DEFAULTS, **request.args.to_dict()}
    if "root" not in form and roots:
        form["root"] = str(roots[0]["taxon_id"])
    results, params, root, farm_crops = None, None, None, []
    if request.args:
        try:
            params = {
                "start": month_day(form, "from", "Start"),
                "end": month_day(form, "to", "End"),
                "taxon_id": forms.integer(form, "root", "Taxon", required=True),
                "farm_id": forms.integer(form, "farm_id", "Farm"),
                "min_lots": forms.integer(form, "min_lots", "Minimum lots", required=True),
                "min_seasons": forms.integer(form, "min_seasons", "Minimum seasons",
                                             required=True),
            }
            if params["min_lots"] < 1 or params["min_seasons"] < 1:
                raise forms.FormError("The minimum evidence settings must be at least 1.")
            root = query_one(ROLLUP_NODE_SQL, {"taxon_id": params["taxon_id"]})
            if root is None:
                raise forms.FormError("That taxon does not exist.")
            results = query(DECIDE_SQL, params)
            if params["farm_id"] is not None:
                farm_crops = query(FARM_CROPS_SQL, params)
        except forms.FormError as err:
            flash(str(err), "error")
    return render_template(
        "advanced/decide.html",
        roots=roots,
        farms=query(DECIDE_FARMS_SQL),
        form=form,
        root=root,
        results=results,
        farm_crops=farm_crops,
        month_names=MONTH_NAMES,
        unspecified=UNSPECIFIED,
    )


# ---------------------------------------------------------------------------
# Advanced Function 3: taxon resolution ladder and review screen
# ---------------------------------------------------------------------------

APPROVE_SQL = """
INSERT INTO product_alias (label_norm, product_id, match_rung, confirmed_at)
VALUES (%(label_norm)s, %(product_id)s, %(rung)s, CURRENT_TIMESTAMP)
ON CONFLICT (label_norm) DO NOTHING
"""

REJECT_SQL = """
INSERT INTO label_rejection (label_norm)
VALUES (%(label_norm)s)
ON CONFLICT (label_norm) DO NOTHING
"""

LABEL_EXISTS_SQL = "SELECT 1 FROM market_lot WHERE label_norm = %(label_norm)s LIMIT 1"

COVERAGE_SQL = """
SELECT source, total_lots, resolved_lots, pct_resolved
FROM v_resolution_coverage
ORDER BY source
"""

REVIEWED_SQL = """
SELECT (SELECT COUNT(*) FROM product_alias WHERE match_rung > 0) AS approved,
       (SELECT COUNT(*) FROM label_rejection)                    AS rejected
"""

STATUSES = [ladder.PROPOSED, ladder.AMBIGUOUS, ladder.NOT_FOUND]
ROW_LIMIT = 200


@bp.route("/resolve")
def resolve():
    status = request.args.get("status", ladder.PROPOSED)
    if status not in STATUSES:
        status = ladder.PROPOSED
    labels = ladder.run(query)

    summary = {s: {"labels": 0, "lots": 0} for s in STATUSES}
    by_rung = {}
    for row in labels:
        summary[row["status"]]["labels"] += 1
        summary[row["status"]]["lots"] += row["lots"]
        if row["status"] == ladder.PROPOSED:
            entry = by_rung.setdefault(row["rung"], {"name": row["rung_name"],
                                                     "labels": 0, "lots": 0})
            entry["labels"] += 1
            entry["lots"] += row["lots"]

    coverage = query(COVERAGE_SQL)
    total = sum(r["total_lots"] for r in coverage)
    resolved = sum(r["resolved_lots"] for r in coverage)
    projected = resolved + summary[ladder.PROPOSED]["lots"]
    shown = [row for row in labels if row["status"] == status]
    return render_template(
        "advanced/resolve.html",
        status=status,
        statuses=STATUSES,
        summary=summary,
        by_rung=dict(sorted(by_rung.items())),
        coverage=coverage,
        overall={"total": total, "resolved": resolved,
                 "pct": round(100 * resolved / total, 1) if total else None,
                 "projected_pct": round(100 * projected / total, 1) if total else None},
        reviewed=query_one(REVIEWED_SQL),
        rows=shown[:ROW_LIMIT],
        hidden=max(0, len(shown) - ROW_LIMIT),
    )


@bp.route("/resolve/approve", methods=["POST"])
@login_required
def resolve_approve():
    status = request.form.get("status", ladder.PROPOSED)
    try:
        values = {
            "label_norm": forms.text(request.form, "label_norm", "Label", 255, required=True),
            "product_id": forms.integer(request.form, "product_id", "Product", required=True),
            "rung": forms.integer(request.form, "rung", "Rung", required=True),
        }
        if query_one(LABEL_EXISTS_SQL, values) is None:
            raise forms.FormError("No auction lot has that label.")
        if execute(APPROVE_SQL, values):
            flash(f"Linked “{values['label_norm']}” to the product.")
        else:
            flash("That label was already linked to a product.", "error")
    except forms.FormError as err:
        flash(str(err), "error")
    except psycopg.Error as err:
        flash(errors.describe(err), "error")
    return redirect(url_for("advanced.resolve", status=status))


@bp.route("/resolve/reject", methods=["POST"])
@login_required
def resolve_reject():
    status = request.form.get("status", ladder.PROPOSED)
    try:
        values = {"label_norm": forms.text(request.form, "label_norm", "Label", 255,
                                           required=True)}
        if query_one(LABEL_EXISTS_SQL, values) is None:
            raise forms.FormError("No auction lot has that label.")
        execute(REJECT_SQL, values)
        flash(f"Marked “{values['label_norm']}” as not a crop product.")
    except forms.FormError as err:
        flash(str(err), "error")
    except psycopg.Error as err:
        flash(errors.describe(err), "error")
    return redirect(url_for("advanced.resolve", status=status))
