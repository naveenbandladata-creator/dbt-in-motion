select d.batting_team as team, m.season, sum(d.runs_total) as runs
from "warehouse"."main"."stg_deliveries" d
join "warehouse"."main"."stg_matches" m using (match_id)
group by all