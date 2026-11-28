Dylan Montgomery  
Dr. En Cheng  
Database Management 475/575  
28 November 2026

# Stage 5: Progress Report

**Team:** Lesotho  
**Captain:** Dylan Montgomery (dcm103@uakron.edu)  
**Member:** Andrew Styles (as978@uakron.edu)

## 1. Project Title

Almanac: A Taxonomy-Linked Farm Record Book with Historical Market Pricing

## 2. Current Status

### Functions

Almanac is a Flask web application on PostgreSQL. Every function below is working and covered by automated tests that run against a real PostgreSQL database. The test suite has 47 tests, and all of them pass.

| Function | Status | Page |
| --- | --- | --- |
| Insert, update and delete farm events, plots and crop catalog entries | Done, shown at the Stage 4 demo | Farm pages |
| Combined catalog search (scientific names, common names, product titles) | Done, shown at the Stage 4 demo | Crop search |
| Seasonal price curve for one crop, one unit at a time | Done, shown at the Stage 4 demo | Crop page |
| Farm activity history with optional filters | Done, shown at the Stage 4 demo | Farm events |
| Harvest compared with market price (six-table join) | Done, shown at the Stage 4 demo | Harvest vs. market |
| **Advanced Function 1:** recursive taxonomic price roll-up | Done | Price roll-up |
| **Advanced Function 2:** crop decision engine | Done | What to plant |
| **Advanced Function 3:** taxon resolution ladder with review screen | Done | Label review |

Two of the three advanced functions meet the 475 requirement, and the third meets the 575 requirement.

One table was added since Stage 4. `label_rejection` records auction labels that a reviewer decided are not a crop product (honey, metal art, firewood), so the resolution ladder stops offering them. The database now has thirteen tables, fifteen foreign keys and two views. We also added an index on `taxon.path` with the `varchar_pattern_ops` operator class so that prefix searches such as `path LIKE '1.2.3.7.%'` can use it.

### Real Data

The reference data is unchanged since Stage 4. All of it is real and comes from public sources, downloaded and loaded by our own scripts.

| Table | Rows | Source |
| --- | --- | --- |
| `market_lot` | 33,667 | USDA AMS Market News reports for the Mount Hope Auction (391 sale days, 2019 to 2026) and County Line Produce Auction PDF reports (219 sale days, 2024 to 2026). 520 sale days in all, from 2019-05-03 to 2026-10-22. |
| `market_lot_quarantine` | 26 | Report lines that broke a CHECK constraint, kept with the reason. |
| `taxon` | 2,993 | GBIF Backbone Taxonomy, kingdom down to subspecies, variety and cultivar group. |
| `product` | 95 | Canonical products, each tied to a taxon. |
| `farm` | 107 | Ohio farms, farm markets and orchards mapped in OpenStreetMap. |
| `region` | 90 | The United States, Ohio and Ohio's 88 counties (US Census Bureau). |

28,872 of the 33,667 prices (85.8%) are matched to a product: 95.0% of the USDA prices and 82.2% of County Line's. Advanced Function 3 is the tool for raising this number. Section 3.3 gives its results.

**Grower data.** The grower tables (`plot`, `crop_catalog`, `farm_event`) are empty in the live database right now. We planned to put the site online the week of November 9 and invite classmates and local growers to enter records, but that has not happened yet. It is the main remaining task before the final demo (section 4).

## 3. Implementation of Advanced Functions

All three functions are in `almanac/advanced.py`, with the ladder's matching logic in `almanac/ladder.py`. As with the basic functions, all SQL is written by hand and every user value is passed as a bound parameter (`%(name)s`).

### 3.1 Advanced Function 1: Recursive Taxonomic Price Roll-up

**Problem.** A user picks any node in the taxonomy (an order, a family, a genus) and wants prices for everything beneath it. How many levels lie below depends on the node and the branch. A fixed number of joins cannot express this for every starting point, and running one query per level from Python would move the work out of the database.

**Implementation.** A recursive common table expression starts at the chosen node and joins children on `parent_taxon_id` until it reaches the bottom of the subtree. The result is joined to the price view and aggregated in one statement. Prices are summarized one unit at a time, because a price per peck cannot be averaged with a price per bushel. `GROUPING SETS` adds a total row for the whole subtree in the same query.

```sql
WITH RECURSIVE subtree AS (
    SELECT taxon_id, scientific_name, common_name, depth
    FROM taxon
    WHERE taxon_id = %(taxon_id)s
    UNION ALL
    SELECT c.taxon_id, c.scientific_name, c.common_name, c.depth
    FROM taxon c
    JOIN subtree s ON c.parent_taxon_id = s.taxon_id
)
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
ORDER BY is_total, lots DESC, s.scientific_name;
```

The page also uses recursion in the other direction: a second recursive CTE walks from the node up to the root to build the breadcrumb trail. Below the results, each child taxon is listed with how many priced lots lie beneath it, so the user can move down the tree one level at a time. Every taxon page links to its roll-up.

The page shows:

- how many taxa the query walked and how many levels deep it went;
- a unit selector listing every unit sold in the subtree, most common first;
- the results table with the total row;
- a Chart.js chart of the mean price and number of lots by season for the subtree;
- a timing comparison with the materialized path (below).

**Result.** For the order Asparagales, the query walks 305 taxa, 4 levels deep. By the peck it finds onion (558 lots, $8.62 mean) and garlic (29 lots, $3.35 mean), for a subtree total of 587 lots at a mean of $8.36. Onion, garlic and shallot share no words in their names, so grouping them by name could not produce this result. Grouping them by their place in the taxonomy does.

**Recursive CTE compared with the materialized path.** In Stage 4 we said we would compare the recursive query with a lookup on the materialized path (`path = %(path)s OR path LIKE %(path)s || '.%'`). The page runs both versions of the roll-up five times and reports the median time of each. It also checks that the two return identical rows, and they do for every node we tried.

| Starting node | Taxa in subtree | Recursive CTE | Path prefix |
| --- | --- | --- | --- |
| Plantae (kingdom, whole tree) | 2,993 | 21.0 ms | 17.7 ms |
| Solanales (order) | 315 | 11.4 ms | 8.8 ms |
| Asparagales (order) | 305 | 10.9 ms | 2.5 ms |

The path prefix was faster in every case. The recursive query runs one join per level of the tree, while the prefix search is a single range scan on the new index. We still use the recursive CTE as the main method. `parent_taxon_id` is the source of truth for the tree, and `path` is a derived copy that has to be rebuilt whenever a node moves. At a few milliseconds per query, either method is fast enough for this page.

### 3.2 Advanced Function 2: Crop Decision Engine

**Problem.** "What should I plant to sell in late April?" A useful answer has to compare the same calendar window across several years, weigh price against how much it swings, leave out crops with too little data to judge, and stay within the crops the grower can actually grow.

**Implementation.** The form takes a start and end date (month and day), a taxonomy group to search within, an optional farm whose crop catalog limits the results, and two minimum evidence settings (12 lots and 2 seasons by default). One SQL statement does the rest in six steps, each a common table expression:

1. **subtree:** the chosen taxonomy group, with the same recursive CTE as Advanced Function 1.
2. **window_lots:** every priced lot in the subtree whose month and day fall inside the window, in any year. The window may wrap past December 31 (for example, December 1 to January 31). We compare `TO_CHAR(sale_date, 'MMDD')` instead of the day of the year so that leap years do not shift the window by a day. If a farm is chosen, a lot is kept only if its taxon is in the farm's crop catalog or lies beneath a catalog entry, which is checked with the materialized path.
3. **stats:** for each product and unit, the number of lots, the number of distinct seasons, the mean price and the sample standard deviation (`STDDEV_SAMP`). Prices in different units are never mixed.
4. **evidence:** drops any product and unit below the minimum lots or seasons.
5. **scored:** computes a stability score, the mean price divided by (1 + coefficient of variation). Two crops with the same mean price are ranked by how steady that price has been.
6. The final select ranks them with `RANK() OVER (ORDER BY score DESC)`.

```sql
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
                AND (t.path = ct.path OR t.path LIKE ct.path || '.%')))
),
stats AS (
    SELECT product_id, title, taxon_id, unit,
           COUNT(*) AS lots, COUNT(DISTINCT year) AS seasons,
           AVG(avg_price) AS mean_price, STDDEV_SAMP(avg_price) AS sd_price
    FROM window_lots
    GROUP BY product_id, title, taxon_id, unit
),
evidence AS (
    SELECT * FROM stats
    WHERE lots >= %(min_lots)s AND seasons >= %(min_seasons)s
),
scored AS (
    SELECT *,
           COALESCE(sd_price / NULLIF(mean_price, 0), 0) AS cv,
           mean_price / (1 + COALESCE(sd_price / NULLIF(mean_price, 0), 0)) AS score
    FROM evidence
)
SELECT RANK() OVER (ORDER BY score DESC) AS place, ...
FROM scored ...
```

Every candidate must resolve to a taxon. The auctions also sell honey, firewood and metal art, and requiring a taxon removes them without a hand-written exclusion list. The form checks its input before running the query. For example, "February 30" is refused with a message instead of being passed to the database. Each result links to that crop's seasonal price curve in the same unit.

**Result.** For April 20 to May 15 across all plants, with the default minimums, the engine returns 18 ranked product-and-unit candidates. First are marigolds by the flat ($9.28 mean, coefficient of variation 0.26, score 7.35), then azaleas each and tomato plants by the flat. That matches what sells at Ohio auctions in spring: bedding plants and nursery stock. Limited to Asparagales, it returns one candidate, asparagus by the bunch. For July 1 to July 31, cherry and grape tomatoes by the flat rank first ($31.95 mean, score 23.76), followed by cherry tomatoes by the case and sweet corn by the five dozen.

One limitation: the score is in dollars per unit, so a crop sold by the bushel can outrank one sold by the pint because the unit is larger. The table shows the unit on every row so the user can see this. Normalizing prices to a common weight would need a conversion factor for every unit, which our data sources do not provide.

### 3.3 Advanced Function 3: Taxon Resolution Ladder

**Problem.** 4,795 auction prices carry 1,445 descriptions that no product claims, so their prices appear in none of the queries above. Simple substring matching gives wrong answers: "wild onion" contains "onion" but is a different species. A description that matches two products equally well should not go to whichever one the database returns first.

**Implementation.** Each unmatched label is split into words, and each word is made singular ("onions" becomes "onion"). The label is then tried against four rungs, from most to least confident:

1. **Slug:** the label, with unit and container words removed ("each", "pot", "peck", "hanging basket"), spells a product slug.
2. **Product title:** every word of a product title appears in the label.
3. **Common name:** every word of a taxon's common name appears in the label.
4. **Scientific name:** every word of a taxon's scientific name appears in the label.

For rungs 3 and 4, a taxon stands for every product at that taxon or beneath it, found with the materialized path. At each rung, only the most specific matching names are kept: if both "pepper" and "bell pepper" match, "pepper" is dropped. Then:

- exactly one candidate product means a match is **proposed**;
- no candidate sends the label to the next rung;
- more than one candidate stops the search and marks the label **ambiguous**, so a weaker rung never gets the chance to make a wrong match.

There is one more check. A proposal is also marked ambiguous when the label contains another name, from any rung, for a taxon in an unrelated branch of the tree, and that name uses a word the winning match did not. This catches "wild onion": the title "Onions" matches, but so does the common name "wild onion", which belongs to a sibling species. Labels that match nothing at any rung are reported as **not found**. "Not found" and "ambiguous" are reported separately because they are fixed in different ways: a not-found label usually needs a new product, and an ambiguous one needs a person to choose.

The ladder has no rules for particular crops. It reads only the `product` and `taxon` tables, so it keeps working as products and sources are added. Running it over all 1,445 labels takes about half a second.

**Review screen.** Nothing is written until a person approves it. The Label review page shows:

- coverage per source and overall, from `v_resolution_coverage`;
- how many labels and lots ended in each result, and how many proposals came from each rung;
- the coverage that would result if every current proposal were approved.

Each label is listed with an example of the original report text, its number of lots, the rung, and the reason. A proposed label has a button to link it to its product. An ambiguous label has a drop-down list of its candidates. Any label can be marked "not a crop."

Approving writes one row:

```sql
INSERT INTO product_alias (label_norm, product_id, match_rung, confirmed_at)
VALUES (%(label_norm)s, %(product_id)s, %(rung)s, CURRENT_TIMESTAMP)
ON CONFLICT (label_norm) DO NOTHING;
```

That one row links every past and future lot with the label to the product, because `v_priced_lot` joins lots to products through `product_alias`. `match_rung` records which rung proposed it, and its CHECK constraint (`BETWEEN 0 AND 4`) is enforced by the database. Rejecting writes the label to `label_rejection`. Both actions first check that the label exists in `market_lot`.

**Results so far.**

| Result | Labels | Lots |
| --- | --- | --- |
| Proposed | 374 | 1,301 |
| Ambiguous | 52 | 193 |
| Not found | 1,019 | 3,301 |
| **Total unmatched** | **1,445** | **4,795** |

Of the 374 proposals, 93 came from rung 1 (slug), 274 from rung 2 (product title), 1 from rung 3 (common name), and 6 from rung 4 (scientific name). If every proposal is approved, coverage rises from **85.8% to 89.6%**. Typical proposals are "peppers mixed peck" to Peppers, "onions mixed peck" to Onions, and "basil plant pot" to Basil. Typical ambiguous labels are "corn stalks bundle" and "corn popcorn bunch", which match both Sweet corn and Ornamental corn. Most not-found labels are not one crop: "metal art each", "honey each", "hanging basket combo 12".

The review step matters. A few proposals are wrong in ways the ladder cannot see, because the other plant involved is not in our taxonomy. "Lily canna pot" is proposed as Lilies, but a canna lily is the genus *Canna*, which we did not load. "Misc seasonal apple gourds" is proposed as Apples, but an apple gourd is a gourd. A reviewer rejects these. We have not yet worked through the 374 proposals on the review screen, so the live coverage is still 85.8%. We will review them before the final demo and report the actual coverage then.

### 3.4 Testing

`tests/test_advanced.py` adds 16 tests to the 31 from Stage 4. Each runs against a fresh PostgreSQL database loaded with a small synthetic fixture. They check:

- that the roll-up finds every priced taxon under a node, and that its total row matches;
- that the recursive and path versions return identical rows;
- that the decision engine ranks by score, drops thin evidence, handles a window that wraps past December 31, limits results to a farm's catalog, and refuses impossible dates;
- that the ladder works through its rungs in order, marks two candidates as ambiguous, does not call "wild garlic" garlic, and reports not found;
- that approving and rejecting on the review screen write the right rows, and that bad input is refused with a message.

## 4. Remaining Work

| Week | Work |
| --- | --- |
| November 30 | Review the ladder's proposals and report the new coverage. Put the site online (Gunicorn behind Nginx with HTTPS), email Dr. Cheng the address, and invite classmates and local growers to enter records. Stage 6 final demo of the basic functions and all three advanced functions. |
| December 7 | Fix problems found by users. Stage 7 final submission. |

## Appendix: Screenshots

These are taken from the running application on the live database.

![Price roll-up for Asparagales](figures/rollup.png)

**Figure 1.** Advanced Function 1, the price roll-up for the order Asparagales, by the peck.

![Crop decision engine results](figures/decide.png)

**Figure 2.** Advanced Function 2, the crop decision engine for April 20 to May 15 across all plants.

![Label review screen](figures/resolve.png)

**Figure 3.** Advanced Function 3, the label review screen with coverage, ladder results and the first proposals.
