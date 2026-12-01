# Stage 6 Presentation Script

**When:** week of November 30, 2026 (final presentation and demo)  
**Length:** about 13 and a half minutes, including the clicking (limit is 10 to 15)  
**Speakers:** Dylan (slides 1 to 5 and the live demo, both parts), Andrew (slides 6 to 8 and 10 to 12). Swap any section if you prefer; the words do not change.

Lines in quote blocks are said out loud, word for word. Lines marked **DO** are actions. Lines marked **LAUNCH** are terminal commands.

All commands run from the repository folder: `~/CPSC475` if you cloned it as in `SETUP.md` (Andrew's laptop), or `~/Desktop/DB/CPSC475` on Dylan's laptop.

```bash
cd ~/CPSC475
```

## Part 1: Before the Talk

### Setting up the presenting laptop

The demo runs from Andrew's laptop. Do this at least a day before, so there is time to fix anything.

**Andrew's laptop already ran the Stage 4 demo.** Follow [Updating a laptop set up for Stage 4](../../../SETUP.md#updating-a-laptop-set-up-for-stage-4) in `SETUP.md` (six short steps: pull, reload the database, run the tests, start the app once). Then rehearse the whole talk once with this script and run `scripts/demo.sh reset`.

**On a laptop that has never run Almanac**, do this instead:

1. Follow `SETUP.md` steps 1 to 4 (system packages, PostgreSQL role, clone, Python environment).
2. Load the database from the data file that is in the repository. Do not rebuild it from the public sources: newer auction reports would change the numbers in this script.

   ```bash
   scripts/demo.sh setup data/almanac.sqlite
   ```

   Answer `y` when it asks to create the database.
3. Run the tests: `TEST_DATABASE_URL=postgresql:///postgres .venv/bin/pytest -q`. All 47 should pass.
4. Rehearse the whole talk once with this script, then run `scripts/demo.sh reset`.

The demo farm is picked the same way on every machine (Bista Farm, Knox County), so the steps below match.

### The night before

Pull any last changes (`git pull`), then check everything:

```bash
scripts/demo.sh check
```

Every line should say `ok`. It prints the demo farm, the harvest date to type (2025-08-12) and the market product to pick (Onions). The last two lines say the two demo labels, `peppers mixed peck` and `lily canna pot`, are waiting on the Label review page.

**Rehearse the whole demo at least once.** After each rehearsal, clear the farm and undo the two label decisions:

```bash
scripts/demo.sh reset
```

`reset` touches only the demo farm and those two labels. Any other labels you have approved or rejected stay as they are.

If you review labels on your own before the talk, do not decide those two. If `check` says one was already decided and you want to keep that decision, change `DEMO_APPROVE` or `DEMO_REJECT` near the top of `scripts/demo.py` to another label from the review page.

### 15 minutes before the talk

1. **LAUNCH** Start the app:

   ```bash
   scripts/demo.sh
   ```

   This checks the database, starts the app at http://127.0.0.1:5000, and opens four browser tabs in order (on WSL they open in the Windows browser): **(1)** the home page, **(2)** the demo farm's overview, **(3)** crop search, **(4)** Label review. Leave this terminal open for the whole talk; closing it stops the app.

2. Check the terminal output. If any line says `!!`, read it and do what it says (usually `scripts/demo.sh reset`, then `scripts/demo.sh` again). One `!!` needs no action: "Port 5000 is taken" (AirPlay on a Mac) means the app moved to the next port, and the tabs and the address list under it already use the new one. If no tabs appear, open the four addresses listed in the terminal.
3. **DO** In the browser, press `Ctrl` and `+` (`Cmd` and `+` on a Mac) until the zoom is 125%, on each of the four tabs.
4. **DO** Click tab 1 (home page) so it is showing when you switch over.
5. **DO** Open `slides.pdf` in full screen on slide 1.
6. **DO** Silence your phone, close chat apps, and turn off notifications.

During the talk, switch between the slides and the browser with `Alt+Tab` (`Cmd+Tab` on a Mac).

## Part 2: Slides (Dylan)

### Slide 1: Almanac (0:00)

> "Good morning. We're Team Lesotho. I'm Dylan Montgomery, and this is Andrew Styles. Our project is Almanac, a farm record book that knows what your crops are worth."

### Slide 2: Three kinds of data, one shared key (0:15)

> "Farm software keeps records of what you planted and harvested, but it has no prices, and it treats crops as free text. Auction reports have prices, but no connection to any farm. Plant databases have the taxonomy, but neither of the other two.
>
> Almanac ties all three together on one key: the taxon. Every grower event and every auction price points to a node in the same plant taxonomy. That lets us ask questions at any level of the tree: one crop, a whole family, or everything a farm grows."

### Slide 3: Collected, cleaned and loaded (0:50)

> "All of the reference data is real, and our own scripts collect it from public sources: 33,667 auction prices from USDA reports for the Mount Hope Auction and from County Line Produce Auction, 520 sale days from 2019 to 2026. The taxonomy comes from GBIF, and the farms are 107 real Ohio farms from OpenStreetMap.
>
> If a row breaks a CHECK constraint, we don't drop it and we don't loosen the rule. It goes into a quarantine table with the reason. Units are spelled 237 different ways in the reports, so we standardize them to 35, and a price per peck is never averaged with a price per bushel. 85.8 percent of prices match a product. Our third advanced function is how we raise that."

### Slide 4: 13 tables, 15 foreign keys, 2 views (1:40)

> "The database has thirteen tables. Nine hold reference data, and four hold grower data that users create, change and delete. The taxon table stores both a parent pointer and a materialized path, so we can walk the tree two ways, and we'll compare them later.
>
> The SQL is written by hand with bound parameters, and the data rules live in the schema, so they hold no matter which page writes. There are 47 automated tests that run against a real PostgreSQL database."

### Slide 5: The basic functions (2:10)

> "Let's see it running."

**DO** `Alt+Tab` to the browser. Tab 1, the home page, should be showing.

## Part 3: Live Demo, Basic Functions (Dylan)

### Step 1: Real data (2:15) · requirement: real data

**DO** On the home page, point at the `market_lot` row, then the second table.

> "This is the live PostgreSQL database. Each number is a COUNT on that table: 33,667 auction prices, 2,993 taxonomy nodes, 107 farms. The second table comes from a view and shows how many prices from each source match a product. Remember the County Line number, 82.2 percent. We'll change it later."

### Step 2: Insert (2:40) · requirement: insert

**DO** Click tab 2, the demo farm.

> "This is a real Ohio farm from our data, with no records yet."

**DO** Click the **Crop catalog** tab. Under *Add a crop*, type `onion` and press **Search**. Click **Add** on the *Allium cepa* row (it should be first).

> "The search checks scientific names, common names and product titles, and ranks results by how many auction prices each one has, so the onion we actually grow comes first."

**DO** Click the **Overview** tab, then **Add a plot**. Plot name `North field`, area `1200`. Click **Add plot**.

**DO** Click **Record an event**. Fill in:

| Field | Value |
| --- | --- |
| Date | `2025-08-12` |
| Event | Harvest |
| Crop | onion |
| Plot | North field |
| Market product | Onions |
| Quantity | `40` |
| Unit | `lb` |

Click **Record event**.

> "That's three inserts: a catalog entry, a plot, and a harvest. Each one is an INSERT with bound parameters, so what I type never becomes part of the SQL."

### Step 3: A database rule (3:50) · requirement: constraints

**DO** Click **Record an event** again. Leave the crop as onion, type `10` in Quantity, leave Unit blank, and click **Record event**. A red message appears: *An event with a quantity must also have a unit.*

> "That message comes from a CHECK constraint in the schema. The app catches the database error and explains it."

### Step 4: Update (4:15) · requirement: update

**DO** Click the **Activity history** tab. On the harvest row, click **Edit**. Change Quantity to `55` and click **Save**.

> "That's an UPDATE. Every write is limited to this farm's ID, so one farm can't change another farm's records."

### Step 5: Search and the multi-table join (4:35) · requirement: search

**DO** Click the **Harvest vs. market** tab.

> "This is our multi-table join. For each harvest, it joins the event log, farm, event kind, taxonomy, products, product aliases and auction lots, and shows what onion sold for within 30 days of our harvest, one row per unit. By the peck, that's 63 lots at a mean of 8 dollars 40. It matches on the taxon, not the name, so every onion lot counts, however the auction worded it."

### Step 6: Delete (5:25) · requirement: delete

**DO** Click the **Overview** tab. In the Plots table, click **Delete** on *North field*, then **OK**.

**DO** Click the **Activity history** tab. Point at the harvest row: the Plot column is now blank.

> "The harvest is still here, just without a plot. The foreign key uses ON DELETE SET NULL, so a farm never loses its harvest history when it retires a field."

**DO** Click **Delete** on the harvest row, then **OK**.

> "And that's a delete on the event itself. Onion stays in this farm's catalog; we'll use it in a minute."

**DO** `Alt+Tab` to the slides and go to slide 6.

## Part 4: Slides, Advanced Functions (Andrew)

### Slide 6: Price roll-up for any branch of the tree (6:10)

> "Our first advanced function is a price roll-up. Pick any node in the taxonomy, like a plant family or an order, and get prices for everything beneath it.
>
> The hard part is that the number of levels under a node depends on where you start and which branch you're in. Some species have varieties and cultivar groups under them, and others have nothing. A fixed number of joins can't cover every starting point. So we use a recursive common table expression. It starts at the chosen node and keeps joining children until it reaches the bottom, all in one statement. GROUPING SETS adds a total row in the same query.
>
> On the order Asparagales, it walks 305 taxa. Onion and garlic have nothing in common in their names, but they group together because they sit on the same branch."

### Slide 7: What should I plant for this part of the year? (7:00)

> "The second is a crop decision engine. A grower asks: what should I plant to sell in late April?
>
> The query is a chain of six steps. It takes the group the grower picks, using the same recursion. It keeps the prices that fall inside those dates in every year, and the window can wrap past New Year. For each product and unit it computes the number of lots, the number of seasons, the mean and the standard deviation. It drops anything with too little evidence. It scores each crop as the mean divided by one plus the coefficient of variation, so a price that swings a lot counts for less. And it ranks them with a window function, RANK OVER.
>
> It can also stay within one farm's catalog. For late April across all plants, it returns 18 candidates, led by marigolds, azaleas and tomato plants, which is what really sells at Ohio auctions in spring."

### Slide 8: Matching 1,445 auction labels without guessing (7:50)

> "The third is data resolution. 1,445 auction descriptions don't match any product yet, so their prices are invisible to every query.
>
> Each label goes down a ladder of four rules, from most to least confident: it spells a product's short name, it contains a product title, it contains a plant's common name, it contains a scientific name. One candidate means a proposal. Two or more means the label is ambiguous, and the search stops instead of guessing. A name from an unrelated part of the tree also stops it, because wild onion is not onion.
>
> It proposes matches for 374 labels. A person approves every one before it is written. If they were all approved, coverage would go from 85.8 to 89.6 percent. Dylan will show it."

**DO** (Dylan) `Alt+Tab` to the browser.

## Part 5: Live Demo, Advanced Functions (Dylan)

### Advanced Function 1: Price roll-up (8:40)

**DO** Click tab 3, crop search. Type `onion`, press **Search**, and click **onion** on the *Allium cepa* row.

> "Here's onion's own price curve from before. At the top there's a new link: prices for everything under it."

**DO** Click **prices for everything under it**.

> "Under onion there are 11 taxa. Now I'll climb the tree."

**DO** In the breadcrumb at the top, click **Asparagales**.

> "This is the whole order Asparagales. The recursive query walked 305 taxa, four levels deep. By the peck, onion has 558 prices at a mean of 8 dollars 62, garlic has 29, and the total row at the bottom covers the whole order."

**DO** In the *Price per* line, click **each**.

> "Sold each, the same order gives four crops: garlic, onion, leek and shallot. That's four different products found through one branch of the tree."

**DO** Scroll down to the chart and the timing table.

> "The chart shows the mean price by season. And here we run the same roll-up two ways, recursion and the materialized path, five times each. They return identical rows, and the path is faster, about 2 milliseconds against 10. Andrew will come back to that."

### Advanced Function 2: What to plant (9:50)

**DO** Click **What to plant** in the header. Leave the defaults (April 20 to May 15, within Plantae) and click **Rank crops**.

> "Late April across all plants: marigolds by the flat come first, with a mean of 9 dollars 28 and a low variation, then azaleas and tomato plants."

**DO** Change **From** to `Jul` `1` and **To** to `Jul` `31`. In **Only crops in**, pick the demo farm. Click **Rank crops**.

> "Now July, but only crops in the catalog of the farm we just set up, which has onion. Onions by the bushel rank first. Shallots appear too, because shallots sit beneath onion in the taxonomy, as a cultivar group. The catalog check uses the tree, not the name."

### Advanced Function 3: Label review (10:50)

**DO** Click tab 4, Label review, and press `F5` to refresh it.

> "This is the review screen. Coverage right now: 28,872 of 33,667 prices match a product. The ladder proposes 374 labels."

**DO** In the Proposed table, find **peppers mixed peck** (29 lots, rung 2, matches Peppers). Click **Link to Peppers**.

> "Peppers mixed peck: every word of the product title Peppers is in the label, and nothing else matches. I approve it. That writes one row to product_alias, and all 29 of those prices are now linked: County Line went up, and the total matched is now 28,901."

**DO** Point at the County Line row (82.3) and the All sources row (28,901).

**DO** Find **lily canna pot** (33 lots, matches Lilies). Click **Not a crop**.

> "This one is wrong. A canna lily isn't a lily at all, it's the genus Canna, and that isn't in our taxonomy, so the ladder couldn't know. That's why a person approves every match. Rejecting it records the label so it isn't offered again."

**DO** Click **ambiguous** in the Ladder results table.

> "And these are the ones the ladder refused to guess. Corn stalks match both sweet corn and ornamental corn, so it lists both and lets a person choose."

### Back home (11:50)

**DO** Click tab 1 and press `F5`.

> "And on the home page, County Line is now 82.3 percent instead of 82.2. Back to the slides."

**DO** `Alt+Tab` to the slides and go to slide 10.

## Part 6: Slides, Wrap-up (Andrew)

### Slide 10: Recursion or the materialized path? (12:10)

> "Here's the comparison from the roll-up page, for three starting points. Both methods return identical rows every time, and the path prefix is always faster: it's one index range scan, while the recursion does one join per level. The gap is biggest for a small subtree.
>
> We still use recursion as the main method, because the parent pointer is the source of truth. The path is a copy that has to be rebuilt whenever a node moves. At these speeds, either one is fast enough."

### Slide 11: Where it stands, and what we learned (12:50)

> "Before the final submission, we'll review the rest of the ladder's proposals and report the new coverage, and put the site online for growers to enter real records.
>
> What we learned: real reports are messy. The USDA archive writes the date five different ways, and prices are typed by hand. Parsing each line by its shape, and quarantining bad rows instead of loosening the rules, is what made it work. And one shared key, the taxon, is what turns three separate datasets into one database."

### Slide 12: Questions? (13:30)

> "That's Almanac. We're happy to take questions."

## Part 7: Answers to Likely Questions

The full list, with the code to show for each answer, is in `qa-script.md`. The most likely ones:

| Question | Answer (either of us) |
| --- | --- |
| Why is the roll-up advanced? | "The user can start from any node, and the number of levels under it changes with the branch. A fixed number of joins can't express that. The recursive CTE handles any depth in one statement." |
| Why not match auction labels by substring? | "Wild onion isn't onion. And when two products match equally well, picking whichever row comes back first gives a wrong answer. The ladder stops and reports it instead." |
| How do you stop duplicates? | "Every table has a database-generated ID and a UNIQUE rule on its real-world key. For example, one farm can't have two plots with the same name, and one auction label can link to only one product, because the label is the primary key of product_alias." |
| How do you prevent SQL injection? | "Every value is a bound parameter. User input never becomes part of the SQL text." |
| Where's the grower data from real users? | "The site isn't online yet. That's the next step before the final submission. The reference data, 33,667 prices, is all real." |

## If Something Goes Wrong

| Problem | What to do |
| --- | --- |
| The browser says it can't connect | The app stopped. In the terminal, run `scripts/demo.sh` again from the repository folder. It reopens the tabs. |
| Harvest vs. market is empty | The harvest date has no onion lots nearby. Click **Activity history**, **Edit** the harvest, and change the date to a month that has lots on the price curve. |
| The farm already has records, or a demo label is missing from the review page | A rehearsal was not cleared. Run `scripts/demo.sh reset`, then refresh the page. |
| The demo farm isn't in the *Only crops in* list | Onion was removed from its catalog. Skip the farm filter and show the July ranking for all plants instead. |
| Running long | Skip Step 3 (the CHECK constraint), the "each" unit on the roll-up, and the ambiguous tab. |

## After the Talk

In the terminal running the app, press `Ctrl+C` to stop it. Run `scripts/demo.sh reset` to empty the demo farm and undo the two label decisions.
