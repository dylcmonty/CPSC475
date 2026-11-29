# Speaker Notes

Notes for each slide in `slides.pdf`, in order. Plan for about 2 minutes of opening slides, 4 minutes of basic-function demo, 2 and a half minutes on the advanced functions, 3 and a half minutes of advanced-function demo, and 1 and a half minutes to close.

## 1. Almanac

Introduce the team and the project in one sentence: Almanac is a farm record book where every entry is tied to a plant taxonomy, and that same taxonomy indexes eight seasons of real Ohio produce auction prices.

## 2. Three kinds of data, one shared key

Farm software keeps records but has no prices and treats crops as free text. Auction reports have prices but no connection to a farm. Plant databases have taxonomy but neither. Almanac joins all three on the taxon, so questions can be asked at any level of the tree.

## 3. Collected, cleaned and loaded by our own scripts

Our scripts in loaders/ download every USDA Market News report for the Mount Hope Auction (2019 to 2026) and every County Line Produce Auction market report PDF (2024 to 2026), pull out every price line, convert prices to whole cents, standardize 237 unit spellings to 35 units, and normalize each description. Taxonomy from GBIF; farms from OpenStreetMap with counties from the Census. 26 rows that broke a CHECK constraint are in market_lot_quarantine with the reason (example: a cabbage line with low $1.10, high $2.10 and average $19.50). The 1,445 unmatched labels are what Advanced Function 3 works on.

## 4. 13 tables, 15 foreign keys, 2 views

New since Stage 4: label_rejection, which records labels a reviewer decided are not a crop, and an index on taxon.path (varchar_pattern_ops) so prefix searches can use it. Every user value is a bound parameter. Data rules are CHECK constraints and foreign key actions, so they hold on every page. 47 tests run against a fresh PostgreSQL database.

## 5. The basic functions

Switch to the browser. Follow Part 3 of the presentation script. Keep onion in the demo farm's catalog at the end; Advanced Function 2 uses it.

## 6. Price roll-up for any branch of the tree

The recursive CTE starts at the chosen node and joins children on parent_taxon_id until the subtree is exhausted. Prices are summarized one unit at a time. GROUPING SETS ((taxon columns), ()) adds the total row in the same query. A second recursive CTE walks up for the breadcrumb. Asparagales: 305 taxa, 4 levels; by the peck, onion 558 lots at $8.62 and garlic 29 at $3.35, total 587 at $8.36.

## 7. What should I plant for this part of the year?

Six CTE steps: subtree, window_lots, stats, evidence, scored, then RANK() OVER. The window compares TO_CHAR(sale_date, 'MMDD') so leap years don't shift it, and wraps when the start is after the end. CV = standard deviation / mean. Minimums default to 12 lots and 2 seasons. The farm filter keeps a lot if its taxon is a catalog entry or beneath one (path prefix). Late April, all plants: 18 candidates, marigolds by the flat first ($9.28, CV 0.26, score 7.35). Limitation if asked: scores are dollars per unit, so a bushel crop can outrank a pint crop; the unit is shown on every row.

## 8. Matching 1,445 auction labels without guessing

Words are made singular before matching. Rung 1 drops unit words (each, pot, peck, hanging basket) and compares to product slugs. Rungs 3 and 4 map a taxon to every product at or beneath it. Only the most specific matching names count ("bell pepper" beats "pepper"). One candidate: proposed; none: next rung; more: ambiguous. Unrelated-branch check: if the label also contains a name from a branch unrelated to the candidate's, using a word the winning match did not, it is ambiguous ("wild onion"). Results: 374 proposed (1,301 lots), 52 ambiguous (193), 1,019 not found (3,301). By rung: 93 slug, 274 title, 1 common name, 6 scientific name. Approving all: 85.8% to 89.6%. Runs in about half a second.

## 9. The advanced functions (live)

Follow Part 5 of the presentation script. The timing numbers on the roll-up page change a little every run; say "about".

## 10. Recursion or the materialized path?

Same rows every time. Path prefix is faster (Asparagales 10.9 ms vs 2.5 ms; whole tree 21.0 vs 17.7) because it is one index range scan, while recursion does one join per level. We keep recursion as the main method because parent_taxon_id is the source of truth and the path must be rebuilt when a node moves.

## 11. Where it stands, and what we learned

Be straightforward about what is left: the remaining proposals need review, and the site is not online yet, so there are no records from outside users. Lessons: the reports are messy (five date formats in the USDA archive alone, prices typed by hand), so parse by the shape of each line and quarantine bad rows instead of loosening rules; and the shared taxon key is what makes the three datasets one database.

## 12. Questions?

See `qa-script.md`. Professor's note from Stage 4: expect questions about which IDs prevent duplicates and how the code enforces them, and be ready to show code for anything on the slides.
