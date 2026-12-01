# Q & A

Every **REF** opens the code on GitHub at the lines to show. The links point at the `main` branch, so they show the right lines once this work is merged.

## Quick Find

| Considered | Ref. |
| --- | --- |
| IDs, duplicates | [1. Keys and duplicates](#1-keys-and-duplicates) |
| How the code stops bad data | [2. How the code enforces a rule](#2-how-the-code-enforces-a-rule) |
| Where insert, update or delete happens | [3. Insert, update and delete](#3-insert-update-and-delete) |
| The search or the join | [4. Search queries](#4-search-queries) |
| SQL injection, security, other farms' data, login, sign in, password | [5. Security](#5-security) |
| Where the data came from, bad rows | [6. The data](#6-the-data) |
| The price roll-up | [7. Advanced Function 1: price roll-up](#7-advanced-function-1-price-roll-up) |
| What to plant | [8. Advanced Function 2: crop decision engine](#8-advanced-function-2-crop-decision-engine) |
| Label review, the ladder | [9. Advanced Function 3: resolution ladder](#9-advanced-function-3-resolution-ladder) |
| Tests, what's left | [10. Testing and status](#10-testing-and-status) |

## 1. Keys and Duplicates

### IDs that prevent duplication

> Every table has two layers. First, the database assigns each row its own ID, which cannot be typed in or reused. Second, each table has a UNIQUE rule on its real-world key. For a plot, that key is the farm plus the plot name, so one farm cannot have two plots called North field.

**REF:** [plot table](https://github.com/dylcmonty/CPSC475/blob/main/db/schema.sql#L121-L128)  
**FOCUS:** `GENERATED ALWAYS AS IDENTITY PRIMARY KEY` on line 122, then `UNIQUE (farm_id, name)` on line 127.

### Is "north field" a duplicate of "North field"?

> No. The UNIQUE rule compares the exact text, so a different capital makes a different name. To make it case-insensitive, the rule would go on LOWER(name) as a unique index: a one-line change to the schema.

**REF:** [plot_name_unique](https://github.com/dylcmonty/CPSC475/blob/main/db/schema.sql#L127)

### Keys on the other tables

> Each key matches what makes the record unique in the real world.

| Table | What can't repeat | REF |
| --- | --- | --- |
| crop_catalog | one farm + one plant | [schema.sql lines 130 to 139](https://github.com/dylcmonty/CPSC475/blob/main/db/schema.sql#L130-L139) |
| taxon | the full path, like 1.2.3.7.28.56.159 | [schema.sql lines 28 to 37](https://github.com/dylcmonty/CPSC475/blob/main/db/schema.sql#L28-L37) |
| product | the slug, always lowercase | [schema.sql lines 42 to 47](https://github.com/dylcmonty/CPSC475/blob/main/db/schema.sql#L42-L47) |
| product_alias | the cleaned auction label, so one label links to exactly one product | [schema.sql lines 50 to 56](https://github.com/dylcmonty/CPSC475/blob/main/db/schema.sql#L50-L56) |
| label_rejection | the cleaned auction label, so a label is rejected once | [schema.sql lines 61 to 64](https://github.com/dylcmonty/CPSC475/blob/main/db/schema.sql#L61-L64) |
| farm | web domain, owner email | [schema.sql lines 110 to 118](https://github.com/dylcmonty/CPSC475/blob/main/db/schema.sql#L110-L118) |

### Approving the same label twice

> The label is the primary key of product_alias, so a second approval cannot create a second link. The insert says ON CONFLICT DO NOTHING, and the page reports that the label was already linked.

**REF:** [APPROVE_SQL](https://github.com/dylcmonty/CPSC475/blob/main/almanac/advanced.py#L333-L337) and [resolve_approve()](https://github.com/dylcmonty/CPSC475/blob/main/almanac/advanced.py#L401-L420)

## 2. How the Code Enforces a Rule

### Where the rules live

> The rules live in the database, not in the Python, so every page and every script is held to them. The Python does two things: it rolls back a failed write, and it turns the database error into a message the user can read.

1. > The rule, in the schema.

   **REF:** [plot_name_unique](https://github.com/dylcmonty/CPSC475/blob/main/db/schema.sql#L127)

2. > Every write goes through one function. If PostgreSQL rejects the write, the transaction is rolled back and the error is passed up.

   **REF:** [execute() in db.py](https://github.com/dylcmonty/CPSC475/blob/main/almanac/db.py#L42-L58)

3. > The name of the broken rule is read from the error and mapped to a plain message.

   **REF:** [errors.py](https://github.com/dylcmonty/CPSC475/blob/main/almanac/errors.py#L8-L33)

### "Needs a unit" message origin

> A named CHECK constraint: an event with a quantity must also have a unit.

**REF:** [farm_event_unit_required](https://github.com/dylcmonty/CPSC475/blob/main/db/schema.sql#L159)

### The ladder's rung number

> match_rung has a CHECK constraint, 0 to 4. A forged form that sends rung 9 is refused by the database, and the page shows "The value breaks a data rule". There is a test for it.

**REF:** [match_rung](https://github.com/dylcmonty/CPSC475/blob/main/db/schema.sql#L54)

### Form checks before the database

> Forms check type and length, and the date window checks that the day exists in that month, so "February 30" never reaches SQL. The data rules stay in the database.

**REF:** [forms.py](https://github.com/dylcmonty/CPSC475/blob/main/almanac/forms.py) and [month_day()](https://github.com/dylcmonty/CPSC475/blob/main/almanac/advanced.py#L280-L289)

## 3. Insert, Update and Delete

> Each table the user changes has its own file. The SQL is written by hand at the top of the file, and the page functions below it run that SQL.

| Table | SQL | Page code |
| --- | --- | --- |
| farm_event | [INSERT, UPDATE, DELETE](https://github.com/dylcmonty/CPSC475/blob/main/almanac/events.py#L41-L63) | [event_new, event_edit, event_delete](https://github.com/dylcmonty/CPSC475/blob/main/almanac/events.py#L153-L197) |
| plot | [INSERT, UPDATE, DELETE](https://github.com/dylcmonty/CPSC475/blob/main/almanac/plots.py#L17-L31) | [plot_new, plot_edit, plot_delete](https://github.com/dylcmonty/CPSC475/blob/main/almanac/plots.py#L41-L81) |
| crop_catalog | [INSERT, UPDATE, DELETE](https://github.com/dylcmonty/CPSC475/blob/main/almanac/catalog.py#L29-L43) | [catalog_add, catalog_edit, catalog_delete](https://github.com/dylcmonty/CPSC475/blob/main/almanac/catalog.py#L61-L104) |
| product_alias, label_rejection | [APPROVE_SQL, REJECT_SQL](https://github.com/dylcmonty/CPSC475/blob/main/almanac/advanced.py#L333-L343) | [resolve_approve, resolve_reject](https://github.com/dylcmonty/CPSC475/blob/main/almanac/advanced.py#L401-L437) |

### Deleting a plot keeps its harvests

> The foreign key from an event to its plot is ON DELETE SET NULL. Deleting a plot clears the plot on its events instead of deleting them.

**REF:** [farm_event.plot_id](https://github.com/dylcmonty/CPSC475/blob/main/db/schema.sql#L145-L146)

### Deleting a farm

> A farm's plots, catalog and events are deleted with it, because those foreign keys are ON DELETE CASCADE.

**REF:** [plot.farm_id](https://github.com/dylcmonty/CPSC475/blob/main/db/schema.sql#L123-L124)

## 4. Search Queries

### Crop search

> Searches scientific name, common name and product title at once, ranked by how many auction prices each plant has.

**REF:** [CATALOG_SEARCH_SQL](https://github.com/dylcmonty/CPSC475/blob/main/almanac/main.py#L37-L50)

### Harvest vs. market join

> Joins seven tables: farm_event, farm, event_kind, taxon, product, product_alias and market_lot. Only yield events count, and only lots within 30 days of the harvest. The join is on the taxon, not the name.

**REF:** [HARVEST_PRICES_SQL](https://github.com/dylcmonty/CPSC475/blob/main/almanac/farms.py#L81-L106)

### Seasonal price curve

> Groups every price for a plant by month across all years, one unit at a time.

**REF:** [PRICE_CURVE_SQL](https://github.com/dylcmonty/CPSC475/blob/main/almanac/main.py#L69-L91)

## 5. Security

### SQL injection

> Every value is passed as a bound parameter, such as `%(farm_id)s`. PostgreSQL receives the SQL text and the values separately, so user input is always data and never runs as SQL. That includes the advanced functions: the dates, the taxon, the farm and the minimums are all parameters.

**REF:** [DECIDE_SQL](https://github.com/dylcmonty/CPSC475/blob/main/almanac/advanced.py#L223-L273), then [cur.execute(sql, params)](https://github.com/dylcmonty/CPSC475/blob/main/almanac/db.py#L52)

### One farm cannot change another farm's records

> Every UPDATE and DELETE on grower data includes `AND farm_id = %(farm_id)s`. If a record belongs to a different farm, nothing matches and nothing changes.

**REF:** [UPDATE_EVENT_SQL and DELETE_EVENT_SQL](https://github.com/dylcmonty/CPSC475/blob/main/almanac/events.py#L51-L63)

### Login: how does the app know we can edit this farm?

> Anyone can browse the prices, the taxonomy and every farm. Every change needs a sign-in: adding, editing or deleting a farm's records, adding a farm, and approving or rejecting labels. One decorator on each of those routes checks the session. If you aren't signed in, it sends you to the sign-in page and then back to where you were. For now every farmer shares one account, farmer and 123. The next step is one account per farm, tied to the farm's owner email, which is already unique in the schema.

**REF:** [login_required](https://github.com/dylcmonty/CPSC475/blob/main/almanac/auth.py#L45-L56), then [the farm table's owner_email](https://github.com/dylcmonty/CPSC475/blob/main/db/schema.sql#L110-L118)

### Isn't one shared password weak?

> Yes, for a public site. It's there so the app separates looking from changing, which is what a grower would expect. The username and password come from settings (FARMER_USERNAME and FARMER_PASSWORD), so they can be changed without touching the code, and per-farm accounts would replace them when the site goes online.

**REF:** [create_app()](https://github.com/dylcmonty/CPSC475/blob/main/almanac/__init__.py#L12-L20)

## 6. The Data

### Data sources

> Public sources, collected by the scripts in the loaders folder: the USDA Market News archive for Mount Hope, County Line Produce Auction's market reports, the GBIF plant taxonomy, and OpenStreetMap for Ohio farms.

**REF:** [the loaders folder](https://github.com/dylcmonty/CPSC475/tree/main/loaders)

### Bad rows

> Each price is tested against the schema's rules before it is loaded. A row that fails goes to the quarantine table with the reason. 26 rows were quarantined.

**REF:** [check_lot()](https://github.com/dylcmonty/CPSC475/blob/main/loaders/build_sqlite.py#L72-L82)

### Real user data

> The grower tables are empty except for what we enter in the demo. The site is not online yet; that is the next step. All of the reference data is real.

## 7. Advanced Function 1: Price Roll-up

### Why it needs recursion

> The number of levels under a node depends on the node and the branch, so a fixed number of joins can't cover every starting point. The recursive CTE starts at the node and keeps joining children on parent_taxon_id until the subtree is exhausted.

**REF:** [SUBTREE_CTE](https://github.com/dylcmonty/CPSC475/blob/main/almanac/advanced.py#L62-L72) and [ROLLUP_SQL](https://github.com/dylcmonty/CPSC475/blob/main/almanac/advanced.py#L89-L102)  
**FOCUS:** `UNION ALL` and `JOIN subtree s ON c.parent_taxon_id = s.taxon_id`, then `GROUPING SETS (..., ())` for the total row.

### The breadcrumb

> A second recursive CTE walks the other way, from the node up to the root.

**REF:** [ANCESTORS_SQL](https://github.com/dylcmonty/CPSC475/blob/main/almanac/advanced.py#L34-L48)

### Can the recursion loop forever?

> No. A CHECK stops a node from being its own parent, every node has a unique path, depth is limited to 0 through 11, and the loader builds the tree top-down from GBIF.

**REF:** [taxon table](https://github.com/dylcmonty/CPSC475/blob/main/db/schema.sql#L28-L37)

### The timing comparison

> The page runs the recursive version and a path-prefix version five times each, reports the median, and checks the rows are identical. The prefix search uses an index with varchar_pattern_ops.

**REF:** [ROLLUP_BY_PATH_SQL](https://github.com/dylcmonty/CPSC475/blob/main/almanac/advanced.py#L106-L120), [median_ms()](https://github.com/dylcmonty/CPSC475/blob/main/almanac/advanced.py#L136-L143), [the index](https://github.com/dylcmonty/CPSC475/blob/main/db/schema.sql#L39-L40)

## 8. Advanced Function 2: Crop Decision Engine

### How it works

> One statement in six steps: the subtree, the lots inside the window in every year, statistics per product and unit, a minimum-evidence filter, the score, and RANK() OVER.

**REF:** [DECIDE_SQL](https://github.com/dylcmonty/CPSC475/blob/main/almanac/advanced.py#L223-L273)  
**FOCUS:** the `CASE` on `TO_CHAR(v.sale_date, 'MMDD')` for the window, `STDDEV_SAMP`, and `RANK() OVER (ORDER BY score DESC)`.

### Why compare month and day instead of day of year

> In a leap year, every date after February has a day of year one higher, so a day-of-year window would shift by a day. Comparing 'MMDD' text does not. When the start comes after the end, the window wraps past December 31.

### What the score means

> Mean price divided by one plus the coefficient of variation. Two crops with the same mean rank by how steady the price has been.

### Limitation

> Scores are dollars per unit, so a crop sold by the bushel can outrank one sold by the pint. Every row shows its unit. Converting to a common weight would need a factor for every unit, which the reports don't give.

### The farm filter

> A lot is kept if its taxon is in the farm's catalog or beneath a catalog entry. That's why shallots appear for a farm that grows onion: shallots are a cultivar group under onion.

## 9. Advanced Function 3: Resolution Ladder

### The four rungs

> Product slug, product title, common name, scientific name, from most to least confident. One candidate is a proposal, none moves to the next rung, more than one stops as ambiguous.

**REF:** [Ladder.resolve()](https://github.com/dylcmonty/CPSC475/blob/main/almanac/ladder.py#L123-L152)  
**FOCUS:** `if len(candidates) > 1` returns ambiguous before any weaker rung runs.

### Wild onion

> If the label also contains a name from an unrelated branch of the tree that uses a word the match didn't, the label is ambiguous. Wild onion contains onion, but wild onion is a sibling species.

**REF:** [_unrelated_name()](https://github.com/dylcmonty/CPSC475/blob/main/almanac/ladder.py#L154-L165) and [related()](https://github.com/dylcmonty/CPSC475/blob/main/almanac/ladder.py#L96-L99)

### Why a person approves every match

> The ladder can only see names in our tables. Canna lilies are the genus Canna, which we didn't load, so "lily canna pot" looks like Lilies. A reviewer catches that.

### No hard-coded crops

> The ladder reads only the product and taxon tables. Adding a product or a taxon changes what it can match, with no code change.

### Is it fast enough?

> About half a second for all 1,445 labels.

## 10. Testing and Status

### Tests

> 65 automated tests: 16 for the advanced functions and 18 for the sign-in. Each test gets a fresh PostgreSQL database with a small synthetic fixture.

**REF:** [tests/test_advanced.py](https://github.com/dylcmonty/CPSC475/blob/main/tests/test_advanced.py)

### What's left

> Reviewing the rest of the ladder's proposals, and putting the site online so growers can enter real records.
