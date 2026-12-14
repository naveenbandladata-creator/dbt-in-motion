# the order lives in your head (and in this file)
duckdb warehouse.duckdb < 01_stg_matches.sql
duckdb warehouse.duckdb < 02_stg_deliveries.sql
duckdb warehouse.duckdb < 03_team_season_runs.sql
