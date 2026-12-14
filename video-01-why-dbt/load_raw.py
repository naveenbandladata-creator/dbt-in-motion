"""Load Cricsheet IPL JSON into a DuckDB file: raw.matches and raw.deliveries (as delivered, no cleaning).
This is the E+L part (extract + load). dbt only does the T.
usage: python load_raw.py <json_dir> <duckdb_file>
"""
import duckdb, glob, json, os, sys

src, db = sys.argv[1], sys.argv[2]
matches, deliveries = [], []
for fp in sorted(glob.glob(os.path.join(src, '*.json'))):
    mid = int(os.path.basename(fp).split('.')[0])
    j = json.load(open(fp))
    i = j['info']
    out = i.get('outcome', {})
    matches.append((mid, str(i.get('season')), i['dates'][0], i['teams'][0], i['teams'][1],
                    i.get('venue'), i.get('city'), out.get('winner'), out.get('result'),
                    i.get('toss', {}).get('winner'), i.get('toss', {}).get('decision')))
    for n, inn in enumerate(j['innings'], 1):
        for ov in inn.get('overs', []):
            for b, d in enumerate(ov['deliveries'], 1):
                w = d.get('wickets', [{}])[0] if d.get('wickets') else {}
                deliveries.append((mid, n, inn['team'], ov['over'], b, d['batter'], d['bowler'],
                                   d['runs']['batter'], d['runs']['extras'], d['runs']['total'],
                                   w.get('kind'), w.get('player_out'), bool(inn.get('super_over', False))))

con = duckdb.connect(db)
con.execute('create schema if not exists raw')
con.execute('create or replace table raw.matches (match_id int, season varchar, match_date date, team1 varchar, team2 varchar,'
            ' venue varchar, city varchar, winner varchar, result varchar, toss_winner varchar, toss_decision varchar)')
con.execute('create or replace table raw.deliveries (match_id int, innings int, batting_team varchar, over_no int, ball int,'
            ' batter varchar, bowler varchar, runs_batter int, runs_extras int, runs_total int, wicket_kind varchar,'
            ' player_out varchar, super_over boolean)')
con.executemany('insert into raw.matches values (?,?,?,?,?,?,?,?,?,?,?)', matches)
con.execute('create temp table d as select * from raw.deliveries limit 0')
import pandas as pd  # noqa: bulk insert is much faster through a DataFrame
df = pd.DataFrame(deliveries, columns=[c[0] for c in con.execute('select * from raw.deliveries limit 0').description])
con.execute('insert into raw.deliveries select * from df')
print('matches', con.execute('select count(*) from raw.matches').fetchone()[0],
      'deliveries', con.execute('select count(*) from raw.deliveries').fetchone()[0],
      'seasons', con.execute('select min(match_date), max(match_date) from raw.matches').fetchone())
con.close()
