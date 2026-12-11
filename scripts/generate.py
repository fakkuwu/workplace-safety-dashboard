"""Deterministic simulated reports, January 2024 through December 2025."""
import random, datetime as dt, csv
from pathlib import Path
rng=random.Random(31415)
sites=['Seattle','Oakland','Phoenix','Denver','Dallas','Chicago','Atlanta','Boston']
types=['Access violation','Near miss','Slip or fall','Property damage','Theft','Medical aid']
rows=[]
for n in range(3600):
    day=dt.date(2024,1,1)+dt.timedelta(days=rng.randrange(731))
    site=rng.choices(sites,[9,12,17,10,18,14,13,7])[0]
    kind=rng.choices(types,[26,23,18,15,10,8])[0]
    severity=rng.choices(['Low','Moderate','High','Critical'],[50,33,21 if site=='Phoenix' else 10,3])[0]
    response=round(rng.gammavariate(3,2.4)+1+(site=='Dallas')*3.5+(site=='Atlanta')*1.5,1)
    site=rng.choice([site.upper(),' '+site+' ',site+' DC']) if rng.random()<.18 else site
    rows.append([f'INC-{n+10001}',day,site,kind if rng.random()>.02 else '',severity if rng.random()>.025 else '',response if rng.random()>.04 else ''])
rows.extend(rng.sample(rows,144))
rng.shuffle(rows)
with Path('data/raw.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['id','day','site','kind','severity','minutes'])
    w.writerows(rows)
