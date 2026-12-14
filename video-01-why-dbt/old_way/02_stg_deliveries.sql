create or replace table stg_deliveries as
select match_id, batting_team, over_no, ball, runs_total
from raw.deliveries
where not super_over;
