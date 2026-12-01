# Stage 6 Presentation Script

**When:** Wednesday, December 2, 2026 (final presentation and demo)  
**Length:** just under 14 minutes, including the clicking (limit is 10 to 15)  
**Speakers:** Dylan (slides 1 to 5 and the live demo, both parts), Andrew (slides 6 to 8 and 10 to 12). Swap any section if you prefer; the words do not change.

The class saw the basic functions at the initial demo in October, so this talk spends most of its time on what is new: the three advanced functions, a slide on what changed since October, and the schema diagram. The basic functions are still shown, because the final demo requires them, but quickly and with one rule we have not shown before (a duplicate being refused).

Lines in quote blocks are said out loud, word for word. Lines marked **DO** are actions. Lines marked **LAUNCH** are terminal commands.

All commands run from the repository folder: `~/CPSC475` if you cloned it as in `SETUP.md` (Andrew's laptop), or `~/Desktop/DB/CPSC475` on Dylan's laptop.

```bash
cd ~/CPSC475
```

## What the Talk Must Cover

From the Stage 6 assignment and the rubric. Each item is covered here:

| Requirement | Where in the talk |
| --- | --- |
| Insert, update and delete records | Live demo part 1: steps 2 (insert), 4 (update), 6 (delete) |
| At least one search query, one of them joining several tables | Step 5: the seven-table harvest vs. market join. Crop search in step 2 and Advanced Function 1 also search. |
| At least two advanced functions (three for 575), each useful, much harder than the basic functions, and new compared with similar apps | Slides 6 to 8, then live demo part 2: all three |
| "Make a case why your functions are advanced": define the problem, explain the solution in detail | Each of slides 6 to 8 states the problem, then the solution, then a measured result |
| Real data in the database | Slide 2 and step 1 (live row counts) |
| 10 to 15 minutes | Just under 14 minutes; see "Running long" at the end for what to skip |
| Rubric: practiced, clear, able to answer questions | Rehearse with this script; answers are in Part 7 and `qa-script.md` |

A user sign-in is not a requirement, but the app has a simple one: anyone can browse, and any change needs the shared farmer account (username `farmer`, password `123`). Step 2 shows it, so it needs no separate explanation.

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
3. Run the tests: `TEST_DATABASE_URL=postgresql:///postgres .venv/bin/pytest -q`. All 65 should pass.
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
4. **DO** Check the top right of the browser says **Sign in**. If it says *Signed in as farmer* (the app was still running from a rehearsal), click **Sign out**, so step 2 can show the sign-in. Starting the app always signs you out.
5. **DO** Click tab 1 (home page) so it is showing when you switch over.
6. **DO** Open the slides in full screen on slide 1: `slides.pptx` in PowerPoint (the speaker notes have every line below), or `slides.pdf` in any PDF viewer.
7. **DO** Silence your phone, close chat apps, and turn off notifications.

During the talk, switch between the slides and the browser with `Alt+Tab` (`Cmd+Tab` on a Mac).

## Part 2: Slides (Dylan)

### Slide 1: Almanac (0:00)

> "Good morning. We're Team Lesotho. I'm Dylan Montgomery, and this is Andrew Styles. Almanac is a farm record book that knows what your crops are worth. In October we showed you the basic functions. Today is mostly what came after: three advanced functions, all running on real data."

### Slide 2: Recap: three datasets, one shared key (0:20)

> "A quick reminder of how it fits together. Farm software has records but no prices. Auction reports have prices but no farms. Plant databases have the taxonomy and nothing else. Almanac joins all three on one key, the taxon.
>
> The data is real, and our own scripts collect it: 33,667 prices over 520 sale days at two Ohio auctions, 2,993 plant taxa from GBIF, and 107 real Ohio farms."

### Slide 3: Since the initial demo (0:55)

> "At the initial demo we promised three advanced functions. All three are built, and you'll see each one live: the price roll-up, the crop decision engine, and the label review ladder, which needed one new table. The tests went from 31 to 65, and the project now sets up from the repository on Ubuntu, macOS or Windows. Today's demo is running on Andrew's laptop.
>
> One thing we planned and haven't done: the site isn't online yet, so there are no records from outside growers. Everything you'll see runs on the public data.
>
> Last time you asked which keys stop duplicates. That's on the next slide, and we'll show it live."

### Slide 4: The schema: 13 tables around one shared key (1:40)

> "This is the whole schema. On the left is the auction data: each price has a source, and its label links to a product. On the right are the farm records. The green tables are the ones users change.
>
> In the middle is the taxon table, the plant tree. Products and farm records both point into it, and that's what lets us compare a harvest with auction prices. The dashed line is a match on the label, not a foreign key. Advanced Function 3 fills it in.
>
> On duplicates: every table gets an ID from the database and a UNIQUE rule on its real-world key. One farm can't have two plots with the same name, and one auction label links to only one product."

### Slide 5: The basic functions, briefly (2:30)

> "You saw these in October, so I'll go quickly. Two things are new: you sign in before changing anything, and a duplicate gets refused."

**DO** `Alt+Tab` to the browser. Tab 1, the home page, should be showing.

## Part 3: Live Demo, Basic Functions (Dylan)

### Step 1: Real data (2:40) · requirement: real data

**DO** On the home page, point at the `market_lot` row, then the second table.

> "This is the live database. Each number is a COUNT on that table. The second table comes from a view: the share of each source's prices that match a product. County Line is at 82.2 percent. Watch that number later."

### Step 2: Sign in, then insert (2:55) · requirement: insert

**DO** Click tab 2, the demo farm. Point at the line under the tabs: *Anyone can look at this farm. Sign in to add or change its records.* Click **Sign in** in that line. Username `farmer`, password `123`, click **Sign in**. You come back to the farm, and the top right says *Signed in as farmer*.

> "Anyone can browse the prices and the farms without an account. To change a farm's records, you sign in. For now every farmer shares one account."

**DO** Click the **Crop catalog** tab. Under *Add a crop*, type `onion` and press **Search**. Click **Add** on the *Allium cepa* row (it should be first).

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

> "Three INSERTs, on a real Ohio farm: a catalog entry, a plot and a harvest. Every value goes in as a bound parameter, so what I type never becomes part of the SQL."

### Step 3: A duplicate refused (3:55) · requirement: insert, plus the duplicates question from October

**DO** On the **Overview** tab, click **Add a plot** again. Plot name `North field`, area `800`. Click **Add plot**. A red message appears: *This farm already has a plot with that name.*

> "Here's the duplicates answer, live. The plot table has a UNIQUE rule on the farm and the plot name, so PostgreSQL refused the second North field, and the app turned the error into this message. The rule lives in the database, so no page and no script can get around it."

### Step 4: Update (4:25) · requirement: update

**DO** Click the **Activity history** tab. On the harvest row, click **Edit**. Change Quantity to `55` and click **Save**.

> "An UPDATE. It's limited to this farm's ID, so one farm can't change another farm's records."

### Step 5: Search and the multi-table join (4:40) · requirement: search

**DO** Click the **Harvest vs. market** tab.

> "And the search with the multi-table join. It goes from our harvest through the taxonomy to every onion lot sold within 30 days: seven tables. By the peck, that's 63 lots at a mean of 8 dollars 40. It matches on the taxon, not the name, so every onion lot counts however the auction worded it."

### Step 6: Delete (5:15) · requirement: delete

**DO** Click the **Overview** tab. In the Plots table, click **Delete** on *North field*, then **OK**. Click the **Activity history** tab and point at the harvest row: the Plot column is now blank.

> "I deleted the plot, and the harvest is still here, just without a plot. That foreign key is ON DELETE SET NULL, so a farm never loses its harvest history when it retires a field."

**DO** Click **Delete** on the harvest row, then **OK**.

> "And that deletes the event. Onion stays in this farm's catalog. We'll use it in a minute."

**DO** `Alt+Tab` to the slides and go to slide 6.

## Part 4: Slides, Advanced Functions (Andrew)

### Slide 6: Price roll-up for any branch of the tree (5:50)

> "Our first advanced function is the price roll-up. The problem: a grower wants prices for a whole group of plants, like a family or an order. The taxonomy is a tree, and the number of levels under a node depends on where you start. Some species have varieties under them, and others have nothing. So a query with a fixed number of joins can't cover every starting point.
>
> The solution is a recursive common table expression. It starts at the chosen node and keeps joining children until it reaches the bottom, all in one statement, and GROUPING SETS adds the total row.
>
> On the order Asparagales, it walks 305 taxa. Onion and garlic share no words, but they group together because they sit on the same branch. No farm app or price report can do this, because none of them has a taxonomy."

### Slide 7: What should I plant for this part of the year? (6:45)

> "The second is a crop decision engine. The problem: a grower asks what to plant to sell in late April. The answer should use every year of prices for those dates, and count a price that swings a lot as a risk.
>
> The solution is one query in six steps. It takes the group the grower picks, with the same recursion, and keeps the prices inside those dates in every year, even when the window wraps past New Year. For each product and unit it computes the mean and the standard deviation, and it drops anything with too little evidence. It scores each crop as the mean divided by one plus the coefficient of variation, and ranks them with a window function, RANK OVER.
>
> For late April it returns 18 candidates, led by marigolds, azaleas and tomato plants, which is what really sells at Ohio auctions in spring."

### Slide 8: Matching 1,445 auction labels without guessing (7:40)

> "The third is data resolution. The problem: our loaders parse every new report automatically, but 1,445 auction descriptions don't match any product, so 4,795 prices are invisible to every query. Matching by substring would guess wrong. Wild onion is not onion.
>
> The solution is a ladder of four rules, from most to least confident: the label spells a product's short name, it contains a product title, it contains a plant's common name, or it contains a scientific name. One candidate means a proposal. Two or more means the label is ambiguous, and the search stops instead of guessing.
>
> It proposes matches for 374 labels, and a person approves every one before it is written. If they were all approved, coverage would go from 85.8 to 89.6 percent. Dylan will show it."

**DO** (Dylan) `Alt+Tab` to the browser.

## Part 5: Live Demo, Advanced Functions (Dylan)

### Advanced Function 1: Price roll-up (8:35)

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

### Advanced Function 2: What to plant (9:45)

**DO** Click **What to plant** in the header. Leave the defaults (April 20 to May 15, within Plantae) and click **Rank crops**.

> "Late April across all plants: marigolds by the flat come first, with a mean of 9 dollars 28 and a low variation, then azaleas and tomato plants."

**DO** Change **From** to `Jul` `1` and **To** to `Jul` `31`. In **Only crops in**, pick the demo farm. Click **Rank crops**.

> "Now July, but only crops in the catalog of the farm we just set up, which has onion. Onions by the bushel rank first. Shallots appear too, because shallots sit beneath onion in the taxonomy, as a cultivar group. The catalog check uses the tree, not the name."

### Advanced Function 3: Label review (10:45)

**DO** Click tab 4, Label review, and press `F5` to refresh it.

> "This is the review screen. Coverage right now: 28,872 of 33,667 prices match a product. The ladder proposes 374 labels."

**DO** In the Proposed table, find **peppers mixed peck** (29 lots, rung 2, matches Peppers). Click **Link to Peppers**.

> "Peppers mixed peck: every word of the product title Peppers is in the label, and nothing else matches. I approve it. That writes one row to product_alias, and all 29 of those prices are now linked: County Line went up, and the total matched is now 28,901."

**DO** Point at the County Line row (82.3) and the All sources row (28,901).

**DO** Find **lily canna pot** (33 lots, matches Lilies). Click **Not a crop**.

> "This one is wrong. A canna lily isn't a lily at all, it's the genus Canna, and that isn't in our taxonomy, so the ladder couldn't know. That's why a person approves every match. Rejecting it records the label so it isn't offered again."

**DO** Click **ambiguous** in the Ladder results table.

> "And these are the ones the ladder refused to guess. Corn stalks match both sweet corn and ornamental corn, so it lists both and lets a person choose."

### Back home (11:45)

**DO** Click tab 1 and press `F5`.

> "And on the home page, County Line is now 82.3 percent instead of 82.2. Back to the slides."

**DO** `Alt+Tab` to the slides and go to slide 10.

## Part 6: Slides, Wrap-up (Andrew)

### Slide 10: Recursion or the materialized path? (12:05)

> "Here's the comparison from the roll-up page, for three starting points. Both methods return identical rows every time, and the path prefix is always faster: it's one index range scan, while the recursion does one join per level. The gap is biggest for a small subtree.
>
> We still use recursion as the main method, because the parent pointer is the source of truth. The path is a copy that has to be rebuilt whenever a node moves. At these speeds, either one is fast enough."

### Slide 11: What's next, and what we learned (12:45)

> "For the final submission, we'll review the rest of the ladder's proposals and report the new coverage, and put the site online so growers can enter real records.
>
> What we learned: real reports are messy. The USDA archive writes the date five different ways, and prices are typed by hand. Parsing each line by its shape, and quarantining bad rows instead of loosening the rules, is what made it work. And one shared key, the taxon, is what turns three separate datasets into one database."

### Slide 12: Questions? (13:25)

> "That's Almanac. We're happy to take questions."

## Part 7: Answers to Likely Questions

The full list, with the code to show for each answer, is in `qa-script.md`. The most likely ones:

| Question | Answer (either of us) |
| --- | --- |
| Why is the roll-up advanced? | "The user can start from any node, and the number of levels under it changes with the branch. A fixed number of joins can't express that. The recursive CTE handles any depth in one statement." |
| Why not match auction labels by substring? | "Wild onion isn't onion. And when two products match equally well, picking whichever row comes back first gives a wrong answer. The ladder stops and reports it instead." |
| How do you stop duplicates? | "Every table has a database-generated ID and a UNIQUE rule on its real-world key. For example, one farm can't have two plots with the same name, and one auction label can link to only one product, because the label is the primary key of product_alias." |
| Is "north field" a duplicate of "North field"? | "No. The rule compares the exact text, so capitals make it a different name. To make it case-insensitive, the UNIQUE rule would go on LOWER(name), a one-line change to the schema." |
| How do you prevent SQL injection? | "Every value is a bound parameter. User input never becomes part of the SQL text." |
| Where's the grower data from real users? | "The site isn't online yet. That's the next step before the final submission. The reference data, 33,667 prices, is all real." |
| How does the app know we can edit this farm? | "You sign in first. Browsing is public, but every change goes through one check that sends you to the sign-in page if you haven't. For now every farmer shares one account. Next is one account per farm, tied to the farm's owner email, which is already unique in the schema." |

## If Something Goes Wrong

| Problem | What to do |
| --- | --- |
| A page asks you to sign in | Username `farmer`, password `123`. It takes you back to the page you were on; if you had pressed a button, press it again. |
| The browser says it can't connect | The app stopped. In the terminal, run `scripts/demo.sh` again from the repository folder. It reopens the tabs. |
| Harvest vs. market is empty | The harvest date has no onion lots nearby. Click **Activity history**, **Edit** the harvest, and change the date to a month that has lots on the price curve. |
| The farm already has records, or a demo label is missing from the review page | A rehearsal was not cleared. Run `scripts/demo.sh reset`, then refresh the page. |
| The demo farm isn't in the *Only crops in* list | Onion was removed from its catalog. Skip the farm filter and show the July ranking for all plants instead. |
| Running long | Skip Step 3 (the duplicate), the "each" unit on the roll-up, and the ambiguous tab. Insert, update, delete, the join and the advanced functions are what's required. |

## After the Talk

In the terminal running the app, press `Ctrl+C` to stop it. Run `scripts/demo.sh reset` to empty the demo farm and undo the two label decisions.
