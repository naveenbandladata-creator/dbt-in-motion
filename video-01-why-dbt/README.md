# Episode 1: What is dbt (and why it exists)

Video: (link added when the episode goes public) · Series: dbt in Motion · Data: IPL ball-by-ball data from [Cricsheet](https://cricsheet.org)

Every command and output below is copied from a real run (dbt 2.0.19, DuckDB 1.5.4). The full logs are in [`proof/`](proof/).

## 0. One row, one question

In this data, one row is one ball:

```
│ batting_team │ over_no │ ball │    batter     │     bowler     │ runs_total │
│ Punjab Kings │ 0       │ 2    │ Priyansh Arya │ Mohammed Siraj │ 4          │
```

(Cricsheet counts overs from 0, so `over_no 0` is the first over.)

There are 295,732 rows like this. Say your manager asks which team scored the most runs in 2025. No single row can answer that. You have to take every ball Punjab Kings faced in 2025 and add them up:

```
│ deliveries │ matches │ runs │
│ 2032       │ 18      │ 3262 │
```

Do that for every team and every season and you get a small table (166 rows) that answers the question. Turning raw rows into useful tables like this is called **transformation**, and that's the job dbt does. Full output: [`proof/08_raw_rows_to_one_row.txt`](proof/08_raw_rows_to_one_row.txt).

Picture a kitchen. Groceries arriving at the back door is **extract + load** (E, L). Cooking is **transform** (T). The plated dish is the useful table. dbt only works in the kitchen.

## 1. Get the raw data in (E + L, not dbt)

dbt does not load data. A small Python script does that part:

```
$ python load_raw.py data/json warehouse.duckdb
matches 1243 deliveries 295732 seasons (datetime.date(2008, 4, 18), datetime.date(2026, 5, 31))
took 3.9 s
```

That gives two raw tables, `raw.matches` and `raw.deliveries`. (Download `ipl_json.zip` from cricsheet.org and unzip it into `data/json`.)

## 2. The old way: numbered scripts

[`old_way/`](old_way/) holds three scripts. Each one creates a table, and each one needs the table before it. If you run the third one first:

```
$ duckdb warehouse.duckdb < 03_team_season_runs.sql
Catalog Error: Table with name stg_deliveries does not exist!
Did you mean "raw.deliveries"?
```

In the right order (`bash run_all.sh`), it works:

```
│ Punjab Kings     │ 2025   │ 3262 │
│ Gujarat Titans   │ 2026   │ 3094 │
│ Rajasthan Royals │ 2026   │ 3076 │
```

`runs` counts every run a team scored in a season (extras included, super overs left out).

The order only lives in `run_all.sh` and in your head. Nothing tests the result, and nothing tells you what depends on what.

## 3. The same thing in dbt

[`ipl/`](ipl/) is a dbt project. Each script is now a **model**: one `select` in a `.sql` file. Instead of a table name, you write `ref()`:

```sql
select d.batting_team as team, m.season, sum(d.runs_total) as runs
from {{ ref('stg_deliveries') }} d
join {{ ref('stg_matches') }} m using (match_id)
group by all
```

`ref('stg_matches')` means two things: use that model, and build it first.

```
$ cd ipl
$ dbt build --profiles-dir .
 Succeeded model main.stg_deliveries (view) [2 of 8 in 0.02s]
 Succeeded model main.stg_matches (view) [1 of 8 in 0.02s]
    Passed test  not_null_stg_matches_match_id [5 of 8 in 0.01s]
    Passed test  not_null_stg_matches_season [4 of 8 in 0.01s]
    Passed test  unique_stg_matches_match_id [3 of 8 in 0.01s]
 Succeeded model main.team_season_runs (table) [6 of 8 in 0.03s]
    Passed test  not_null_team_season_runs_runs [7 of 8 in 0.00s]
    Passed test  not_null_team_season_runs_team [8 of 8 in 0.00s]
Finished 'build' successfully for target 'dev' [358ms]
Summary: 8 total | 8 success
```

Nobody wrote the order down. dbt read the refs and worked it out.

## 4. What dbt actually sends

dbt writes SQL and the database runs it. Here is what dbt ran for `team_season_runs` (from `target/run/`, blank lines removed):

```sql
create  table
  "warehouse"."main"."team_season_runs__dbt_tmp"
as (
  select d.batting_team as team, m.season, sum(d.runs_total) as runs
  from "warehouse"."main"."stg_deliveries" d
  join "warehouse"."main"."stg_matches" m using (match_id)
  group by all
);
```

Your `select` gets wrapped in a `create table`, and each `ref` turns into a real table name.

## 5. Common mistake: "dbt loads my data"

Here is the same project pointed at an empty database:

```
 Failed model main.stg_matches (view)
 Failed model main.stg_deliveries (view)
 Skipped model main.team_season_runs (table)
[error] [DbDriverFailed (dbt1308)]: Database Error in model stg_matches
  Catalog Error: Table with name "raw.matches" does not exist because schema "raw" does not exist.
Summary: 8 total | 2 error | 6 skipped
```

The fix isn't in dbt. Load the raw data first (step 1), then run dbt.

## What dbt costs you

- It only does the T. You still need a loader.
- dbt Core doesn't schedule itself. Run it from Airflow, cron or the dbt platform.
- You'll learn a little Jinja and YAML on top of SQL.
- For two or three scripts it can be overkill. It pays off as the project grows.

## Practice task

Add a fourth model, `models/marts/top_team_per_season.sql`, that returns the team with the most runs in each season. It should use `ref('team_season_runs')`. Run `dbt build` and check where dbt puts your new model in the order.

<details><summary>Solution</summary>

[`practice/solution/top_team_per_season.sql`](practice/solution/top_team_per_season.sql). The real run is in [`practice/solution/proof_dbt_build.txt`](practice/solution/proof_dbt_build.txt). dbt built the new model last (`9 of 9`), without being told:

```
│ 2026   │ Gujarat Titans      │ 3094 │
│ 2025   │ Punjab Kings        │ 3262 │
│ 2024   │ Sunrisers Hyderabad │ 3052 │
│ 2023   │ Gujarat Titans      │ 3054 │
│ 2022   │ Rajasthan Royals    │ 2943 │
```
</details>

## Run it yourself

```
pip install dbt duckdb==1.5.4 pandas      # dbt v2 (episode 2 explains the versions)
python load_raw.py data/json warehouse.duckdb
cd ipl && dbt build --profiles-dir .
```

Use DuckDB 1.5.4 to write the file. dbt v2's DuckDB driver can't read files written by a newer DuckDB.
