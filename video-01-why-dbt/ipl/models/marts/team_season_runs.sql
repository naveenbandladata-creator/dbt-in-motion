select d.batting_team as team, m.season, sum(d.runs_total) as runs
from {{ ref('stg_deliveries') }} d
join {{ ref('stg_matches') }} m using (match_id)
group by all
