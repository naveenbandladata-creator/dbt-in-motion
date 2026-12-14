select match_id, batting_team, over_no, ball, runs_total
from {{ source('raw', 'deliveries') }}
where not super_over
