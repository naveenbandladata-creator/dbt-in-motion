create or replace table stg_matches as
select match_id, year(match_date) as season, match_date, team1, team2, winner
from raw.matches;
