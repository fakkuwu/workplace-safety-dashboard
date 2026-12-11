"""Run from repository root. DATABASE_URL should point to a sandbox PostgreSQL database."""
import psycopg,os
from pathlib import Path
with psycopg.connect(os.environ['DATABASE_URL']) as db, db.cursor() as c:
    c.execute(Path('sql/01_stage.sql').read_text())
    with c.copy('COPY raw(id,day,site,kind,severity,minutes) FROM STDIN CSV HEADER') as stream:
        stream.write(Path('data/raw.csv').read_bytes())
    c.execute(Path('sql/02_clean.sql').read_text())
    c.execute('SELECT (SELECT count(distinct id) FROM raw) = (SELECT count(*) FROM incidents)')
    if not c.fetchone()[0]: raise ValueError('Incident count mismatch')
    c.execute(Path('sql/03_analysis.sql').read_text())
    while True:
        for row in c.fetchall(): print(*row)
        if not c.nextset(): break
    for name in ['sites','categories','severities','calendar','incidents','quality']:
        with c.copy(f'COPY (SELECT * FROM {name} ORDER BY 1) TO STDOUT CSV HEADER') as stream:
            Path(f'data/{name}.csv').write_bytes(b''.join(stream))
