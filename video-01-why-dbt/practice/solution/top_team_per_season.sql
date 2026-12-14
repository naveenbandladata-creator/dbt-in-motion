-- practice solution: the team with the most runs in each season
select season, team, runs
from {{ ref('team_season_runs') }}
qualify row_number() over (partition by season order by runs desc) = 1
