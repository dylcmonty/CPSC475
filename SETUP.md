# Setup

Commands to get Almanac running on a new machine. Run each block in a terminal and wait for it to finish before the next one. Written for Ubuntu (22.04 or later); macOS and Windows notes are at the end.

> **Already set this up for the Stage 4 demo in October?** Skip steps 1 to 8. Go to [Updating a laptop set up for Stage 4](#updating-a-laptop-set-up-for-stage-4) further down. It has six short steps.

## 1. Install the system packages

Python 3.10 or later, PostgreSQL, git, and `pdftotext` (needed only to rebuild the data).

```bash
sudo apt update
sudo apt install -y git python3 python3-venv python3-pip postgresql poppler-utils
```

## 2. Start PostgreSQL and give yourself a database role

The app connects as your Linux user with no password, so create a matching superuser role once.

```bash
sudo systemctl enable --now postgresql
sudo -u postgres createuser --superuser "$USER"
```

If the second command says the role already exists, that is fine. Check that it works:

```bash
psql -d postgres -c "select version();"
```

## 3. Clone the repo

```bash
cd ~
git clone https://github.com/dylcmonty/CPSC475.git
cd CPSC475
```

## 4. Create the Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
```

Run `source .venv/bin/activate` again in every new terminal before using `flask`, `python` or `pytest`.

## 5. Get the data file

The loaded data is in the repository at `data/almanac.sqlite` (about 3 MB), so after cloning there is nothing to do. This is the exact file behind every number in the Stage 4 to 6 reports and the demo scripts. **Use it for the demo.**

To rebuild it from the public sources instead, run the loaders. This downloads about 75 MB of reports into `data/raw/` (not in git) and overwrites `data/almanac.sqlite`. The USDA archive is slow and sometimes returns errors; the script retries, and files already downloaded are skipped. Newer auction reports make the counts higher than 33,667 lots, so the demo scripts' numbers will no longer match; `git checkout data/almanac.sqlite` restores the original.

```bash
python3 loaders/fetch_usda.py
python3 loaders/fetch_county_line.py
python3 loaders/fetch_taxonomy.py
python3 loaders/fetch_farms.py
python3 loaders/build_sqlite.py
```

## 6. Load the database

This creates the `almanac` database, loads the schema and imports the data. It asks before dropping an existing `almanac` database.

```bash
scripts/demo.sh setup data/almanac.sqlite
```

It ends with a preflight check. Every line should be marked `ok`; a `FAIL` line says what to fix.

## 7. Run the app

```bash
scripts/demo.sh
```

This starts the app at http://127.0.0.1:5000 and opens the four demo tabs (home, demo farm, crop search, label review) in the browser. It also prints the four addresses, in case the browser does not open. If another program already holds port 5000 (AirPlay Receiver does on macOS), it says so and uses the next free port. Press Ctrl+C to stop it. For the Stage 6 presentation, follow `stages/stage6-final-demo/presentation/presentation-script.md`.

To run Flask directly instead:

```bash
source .venv/bin/activate
export DATABASE_URL=postgresql:///almanac
flask --app almanac run --debug
```

## 8. Run the tests

The tests create and drop their own `almanac_test` database, so they do not touch `almanac`.

```bash
source .venv/bin/activate
TEST_DATABASE_URL=postgresql:///postgres pytest
```

## Updating a laptop set up for Stage 4

Use this section if you followed this guide for the Stage 4 demo in October. Steps 1 to 4 are still done on your laptop (PostgreSQL, your database role, the clone and the Python environment), so do not repeat them.

Three things changed since Stage 4:

- The database has a new table, `label_rejection`, used by the Label review page. Your Stage 4 database does not have it, so it must be loaded again (step 4 below).
- The data file `data/almanac.sqlite` is now in git, so `git pull` gives you the exact file the demo numbers come from.
- Changing records now needs a sign-in: username `farmer`, password `123`. Browsing needs none.

Allow about 10 minutes. Run each block in a terminal, in order, and wait for it to finish before the next one.

### Step 1: Go to the repo folder and check PostgreSQL

```bash
cd ~/CPSC475
psql -d postgres -c "select 1;"
```

If you cloned the repo somewhere other than `~/CPSC475`, `cd` there instead. If `psql` prints a row with `1`, go to step 2. If it cannot connect, start PostgreSQL, then run the `psql` line again:

| Laptop | Command to start PostgreSQL |
| --- | --- |
| Ubuntu | `sudo systemctl start postgresql` |
| macOS | `brew services start postgresql@16` |
| Windows (inside the Ubuntu terminal) | `sudo service postgresql start` |

### Step 2: Get the latest code and data file

```bash
git pull
git status --short
```

`git pull` also replaces the `data/almanac.sqlite` you used for Stage 4 (the copy from Dylan or your own rebuild) with the one in git. That is what you want.

`git status --short` should print nothing. Lines that start with `??` are files git does not track, and you can ignore them. Otherwise:

- If `git pull` stops with `Your local changes to the following files would be overwritten`, run `git stash`, then `git pull` again. `git stash` sets your edits aside instead of deleting them.
- If `git status --short` lists `data/almanac.sqlite`, run `git checkout data/almanac.sqlite` to get the repository's copy back.

### Step 3: Update the Python packages

```bash
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
```

The package list has not changed since Stage 4, so this should print only `Requirement already satisfied` lines. Run it anyway in case the environment is missing something.

### Step 4: Load the database again

```bash
scripts/demo.sh setup data/almanac.sqlite
```

Type `y` when it asks to drop and recreate `almanac`. This deletes the Stage 4 database, including anything typed into it during Stage 4 rehearsals, then loads the current schema and the data file. It takes a few seconds and ends with the preflight check. Every line should say `ok`, like this:

```text
[  ok  ] market_lot has 33,667 rows (expected 33,667)
[  ok  ] Demo farm: Bista Farm (Knox County), farm id 7
[  ok  ] Onion has 117 auction lots within 30 days of 2025-08-12
[  ok  ]   Harvest date to type: 2025-08-12
[  ok  ]   Market product to pick: Onions (109 lots)
[  ok  ] Demo label 'peppers mixed peck' is waiting on the Label review page (29 lots)
[  ok  ] Demo label 'lily canna pot' is waiting on the Label review page (33 lots)
```

If the first line shows a number other than 33,667, the data file is not the one in git. Run `git checkout data/almanac.sqlite`, then repeat this step.

### Step 5: Run the tests

```bash
TEST_DATABASE_URL=postgresql:///postgres pytest -q
```

The last line should say `65 passed`. On a Mac, if it cannot connect, use the macOS row in Troubleshooting below.

### Step 6: Start the app once

```bash
scripts/demo.sh
```

Four browser tabs open: home, the demo farm, crop search and Label review (Stage 4 had three). Click each tab to make sure it loads. Just looking changes nothing. The top right shows **Sign in**; that is where the demo signs in as `farmer` / `123`. Then press Ctrl+C in the terminal to stop the app.

That is the whole update. Next, rehearse with `stages/stage6-final-demo/presentation/presentation-script.md`, starting at "The night before", and run `scripts/demo.sh reset` after each rehearsal.

## Everyday commands

```bash
cd ~/CPSC475
git pull                                 # get the latest changes
source .venv/bin/activate
scripts/demo.sh check                    # preflight only, changes nothing
scripts/demo.sh                          # start the app
scripts/demo.sh reset                    # clear the demo farm and demo label decisions after a rehearsal
psql almanac                             # open the database (\dt lists tables, \q quits)
```

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `connection refused` or `could not connect to server` | `sudo systemctl start postgresql` |
| `role "<name>" does not exist` | `sudo -u postgres createuser --superuser "$USER"` |
| `database "almanac" does not exist` | Run step 6 again |
| `relation "label_rejection" does not exist` | The database is still the Stage 4 one. Do step 4 of [Updating a laptop set up for Stage 4](#updating-a-laptop-set-up-for-stage-4) |
| `No module named flask` or `psycopg` | `source .venv/bin/activate`, then `pip install -r requirements.txt` |
| `pdftotext: not found` during step 5 | `sudo apt install poppler-utils` |
| Port 5000 already in use | `scripts/demo.sh` moves to the next free port on its own. With `flask run`, add `--port 5050` |
| `connection to server on socket ... failed: No such file or directory` (macOS) | Use TCP instead: `export DATABASE_URL=postgresql://localhost/almanac` and `export TEST_DATABASE_URL=postgresql://localhost/postgres`, then run the command again |
| `/usr/bin/env: 'bash\r': No such file or directory` (Windows) | The repo was cloned with Windows Git. Clone it again from inside the Ubuntu terminal (step 3) |
| `scripts/demo.sh: Permission denied` | `chmod +x scripts/demo.sh` |

## macOS

Use Homebrew for steps 1 and 2, then follow steps 3 to 8 as written.

```bash
brew install git python postgresql@16 poppler
brew services start postgresql@16
```

Homebrew's PostgreSQL already has a superuser role named after your Mac user, so skip `createuser`. If `psql` is not found, run `brew link --force postgresql@16`.

Check that `python3 --version` prints 3.10 or later. If it prints 3.9, that is Apple's copy; run `eval "$(/opt/homebrew/bin/brew shellenv)"` (Intel Macs: `/usr/local/bin/brew`) so Homebrew's Python comes first, then start step 4 again with `rm -rf .venv`.

macOS uses port 5000 for AirPlay Receiver, so `scripts/demo.sh` will say port 5000 is taken and use 5001. That is expected.

## Windows

Install WSL with Ubuntu, then do everything above inside the Ubuntu terminal:

```powershell
wsl --install -d Ubuntu
```

Restart when asked, open "Ubuntu" from the Start menu, and start at step 1. Clone the repo inside Ubuntu (step 3), not with Git for Windows, so the scripts keep their Linux line endings. If `systemctl` does not work in WSL, use `sudo service postgresql start` instead; WSL does not start PostgreSQL by itself after a restart unless systemd is on, so run that command again each time you open Ubuntu if `scripts/demo.sh check` cannot connect.

`scripts/demo.sh` opens the tabs in your Windows browser, and the app is at http://127.0.0.1:5000 there.
