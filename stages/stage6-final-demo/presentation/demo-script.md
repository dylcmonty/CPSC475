# Stage 6 Demo Script

**When:** Wednesday, December 2, 2026  
**Length:** 10 to 15 minutes (aim for 14)  
**Slides:** `slides.pptx` (speaker notes included) or `slides.pdf` in this folder. Notes for each slide are in `speaker-notes.md`; the full spoken script is in `presentation-script.md`; answers with code references are in `qa-script.md`.

The assignment requires three things in the final demo: insert/update/delete, at least one search query, and at least two advanced functions (three for 575), and for each advanced function we must define the problem and explain the solution. We show all three advanced functions. Each step below is labeled with the requirement it covers. The class saw the basic functions in October, so Part 1 is short and adds one rule not shown before: a duplicate refused.

## Before the Talk

From the repository folder (`~/CPSC475` on Andrew's laptop):

- [ ] Presenting laptop already set up for Stage 4 (Andrew's): follow "Updating a laptop set up for Stage 4" in `SETUP.md`
- [ ] Presenting laptop never set up: `SETUP.md` steps 1 to 4, then `scripts/demo.sh setup data/almanac.sqlite` (use the file in the repository, not a rebuild, so the numbers match)
- [ ] Night before: `git pull`, then `scripts/demo.sh check`. Every line says `ok`, including the two demo labels
- [ ] After each rehearsal: `scripts/demo.sh reset` (empties the demo farm, undoes the two demo label decisions, touches nothing else)
- [ ] 15 minutes before: `scripts/demo.sh` checks the database, starts the app and opens four tabs (home, demo farm, crop search, Label review). Leave the terminal open.
- [ ] Zoom the browser to 125% on all four tabs so the back of the room can read it
- [ ] Top right of the browser says **Sign in**. If it says *Signed in as farmer*, click **Sign out** so step 2 can show the sign-in
- [ ] Close other windows and notifications

## Run of Show

| Time | Slide or page | What to do |
| --- | --- | --- |
| 0:00 | Slides 1-2 | Team; recap of the three kinds of data joined on the taxon, with the real-data numbers. |
| 0:55 | Slide 3 | What we planned at Stage 4 and what we did since. |
| 1:40 | Slide 4 | The schema diagram; the answer to October's duplicates question. |
| 2:30 | Slide 5 | "You saw these in October, so I'll go quickly." Switch to the browser. |
| 2:40 | App | Part 1, steps 1-6: the basic functions. |
| 5:50 | Slides 6-8 | The three advanced functions: problem, solution, result. |
| 8:35 | Slide 9 | Switch to the browser. |
| 8:35 | App | Part 2: roll-up, what to plant, label review, home page. |
| 12:05 | Slides 10-11 | Recursion vs. path timing; what's next and lessons. |
| 13:25 | Slide 12 | Questions. |

## Part 1: Basic Functions

### Step 1: Real data · requirement: real data in the database

Home page (tab 1). Point at the table counts, then the match rate per source. Note County Line's 82.2%.

### Step 2: Sign in, then insert · requirement: insert

On the demo farm (tab 2):

1. Point at *Anyone can look at this farm.* Click **Sign in**: `farmer`, `123`. Back on the farm, top right says *Signed in as farmer*.
2. **Crop catalog**, search `onion`, **Add** on *Allium cepa*.
3. **Overview**, **Add a plot**: `North field`, area `1200`.
4. **Record an event**: Harvest, onion, North field, market product Onions, date `2025-08-12`, quantity `40`, unit `lb`.

### Step 3: A duplicate refused · requirement: insert, plus October's duplicates question

**Overview**, **Add a plot** again: `North field`, area `800`. The UNIQUE rule on (farm_id, name) refuses it: *This farm already has a plot with that name.* Then click **Activity history**.

### Step 4: Update · requirement: update

**Activity history**, **Edit** the harvest, quantity `55`, **Save**.

### Step 5: Search and the multi-table join · requirement: search

**Harvest vs. market**: onion within 30 days of the harvest, per unit (peck: 63 lots, $8.40 mean). Seven tables joined on the taxon.

### Step 6: Delete · requirement: delete

**Overview**, **Delete** North field. **Activity history**: the harvest survives with no plot (ON DELETE SET NULL). Then **Delete** the harvest. Leave onion in the catalog for Part 2.

## Part 2: Advanced Functions

### Advanced Function 1: Price roll-up · requirement: advanced function

1. Tab 3, search `onion`, open *Allium cepa*, click **prices for everything under it** (11 taxa).
2. Breadcrumb: **Asparagales**. 305 taxa, 4 levels. Per peck: onion 558 lots at $8.62, garlic 29, total row.
3. Unit **each**: garlic, onion, leek, shallot.
4. Scroll: chart by season; recursion vs. path timing, identical rows.

### Advanced Function 2: What to plant · requirement: advanced function

1. **What to plant**, defaults (Apr 20 to May 15, Plantae), **Rank crops**: marigolds by the flat first.
2. July 1 to July 31, **Only crops in** the demo farm, **Rank crops**: Onions by the bushel first, and shallots appear because they sit beneath onion in the tree.

### Advanced Function 3: Label review · requirement: advanced function (575)

1. Tab 4, refresh. Coverage 28,872 of 33,667; 374 proposals.
2. **peppers mixed peck**: **Link to Peppers**. Matched rises to 28,901; County Line 82.3%.
3. **lily canna pot**: **Not a crop** (canna lilies are the genus *Canna*, not in our taxonomy).
4. **ambiguous**: corn stalks match both sweet corn and ornamental corn.

### Back home

Tab 1, refresh: County Line is now 82.3%.

## If Something Goes Wrong

- **A page asks you to sign in:** `farmer`, `123`. It returns you to the page; press the button again if you had pressed one.
- **App won't start:** check that PostgreSQL is running, then `scripts/demo.sh` again.
- **Harvest vs. market is empty:** edit the harvest date to a month with lots on the price curve.
- **A demo label is missing from Label review:** it was decided in a rehearsal. `scripts/demo.sh reset`, refresh.
- **Stuck for time:** skip Step 3 (the duplicate), the "each" unit on the roll-up, and the ambiguous tab. Insert, update, delete, the join and two advanced functions are what's required.

## Likely Questions

See `qa-script.md` for every answer with the code to show. The short versions are at the end of `presentation-script.md`.
