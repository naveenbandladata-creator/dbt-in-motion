create or replace table team_season_runs as
select d.batting_team as team, m.season, sum(d.runs_total) as runs
from stg_deliveries d
join stg_matches m using (match_id)
group by all
order by runs desc;
