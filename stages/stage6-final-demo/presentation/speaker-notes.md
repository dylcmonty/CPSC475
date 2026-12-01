# Speaker Notes

Notes for each slide in `slides.pdf`, in order. Plan for about 2 and a half minutes of opening slides, 3 minutes of basic-function demo, 2 and a half minutes on the advanced functions, 3 and a half minutes of advanced-function demo, and 1 and a half minutes to close.

## 1. Almanac

Introduce the team and the project in one sentence: Almanac is a farm record book where every entry is tied to a plant taxonomy, and that same taxonomy indexes eight seasons of real Ohio produce auction prices.

## 2. Recap: three datasets, one shared key

The class saw this in October, so keep it to two sentences: the three kinds of data, and the taxon as the key that joins them. Sources: USDA AMS Market News reports for the Mount Hope Auction (2019 to 2026), County Line Produce Auction market report PDFs (2024 to 2026), GBIF Backbone Taxonomy, OpenStreetMap farms with counties from the Census. 26 rows that broke a CHECK constraint are in market_lot_quarantine with the reason (example: a cabbage line with low $1.10, high $2.10 and average $19.50). 237 unit spellings map to 35 units.

## 3. Since the initial demo

Planned at Stage 4 (October 28) and delivered: Advanced Function 1 (/rollup, with the recursion vs. materialized path comparison the Stage 4 report promised), Advanced Function 2 (/decide), Advanced Function 3 (/resolve, plus the label_rejection table). Also new: a sign-in before any change (browsing stays public; one shared farmer account for now); tests 31 to 65; schema 12 to 13 tables plus an index on taxon.path; the data file is in git and SETUP.md covers Ubuntu, macOS and Windows (WSL). Not done: the site is not online, so the grower tables hold only what we type in the demo. Say that plainly. The Stage 4 question about which IDs stop duplicates is answered on slide 4 and in demo step 3.

## 4. The schema: 13 tables around one shared key

Read the diagram left to right: auction data, the taxon tree in the middle, farm records. Green tables are grower data (insert, update, delete); the rest is reference data our scripts load. Each line is one of the 15 foreign keys. taxon and region point to themselves (parent), which is how the plant tree and the county/state tree are stored. The dashed line is the label match from market_lot to product_alias: a join on label_norm, not a foreign key, because a lot is loaded before its label is matched. label_rejection has no foreign keys. Duplicates: every table has a generated ID plus a UNIQUE rule on its real-world key, such as plot (farm_id, name), crop_catalog (farm_id, taxon_id) as its primary key, and product_alias.label_norm as its primary key. The full diagram, with every column, is in ERD.md.

## 5. The basic functions, briefly

Switch to the browser. Follow Part 3 of the presentation script. New since October: signing in at the start of step 2 (farmer / 123), and step 3, adding a second plot named North field, which the UNIQUE rule refuses. Keep onion in the demo farm's catalog at the end; Advanced Function 2 uses it.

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

## 11. What's next, and what we learned

Be straightforward about what is left for the final submission: the remaining proposals need review, and the site is not online yet, so there are no records from outside users. Lessons: the reports are messy (five date formats in the USDA archive alone, prices typed by hand), so parse by the shape of each line and quarantine bad rows instead of loosening rules; and the shared taxon key is what makes the three datasets one database.

## 12. Questions?

See `qa-script.md`. Professor's note from Stage 4: expect questions about which IDs prevent duplicates and how the code enforces them, and be ready to show code for anything on the slides. Sign-in is not a requirement, but the demo shows one in step 2; if asked how it works or why one shared account, use the Login answers.
