"""Independently compare the embedded Power BI model against PostgreSQL exports."""
from pathlib import Path
from zipfile import ZipFile
import json
import pandas as pd
from pbixray import PBIXRay
path='powerbi/Workplace Safety.pbix'
b=PBIXRay(path)
assert len(b.tables)==6 and len(b.dax_measures)==20
assert len(b.relationships)==4 and b.relationships.IsActive.sum()==4
for table in b.tables:
    source=pd.read_csv('data/'+table.lower()+'.csv')
    embedded=b.get_table(table)
    if 'day' in source:
        for frame in [source,embedded]:
            frame['day']=pd.to_datetime(frame.day).dt.strftime('%Y-%m-%d')
    if 'minutes' in embedded: embedded['minutes']=embedded.minutes.astype('float64')
    key=source.columns[0]
    pd.testing.assert_frame_equal(source.sort_values(key).reset_index(drop=True),embedded.sort_values(key).reset_index(drop=True),check_dtype=False)
d=b.get_table('Incidents')
assert len(d)==d.id.nunique()==3600 and d.minutes.isna().sum()==136
assert round(d.minutes.mean(),2)==9.01 and (d.severity_id>=3).sum()==505
assert (pd.to_datetime(d.day) > pd.Timestamp('2025-12-31')-pd.Timedelta(days=90)).sum()==437
with ZipFile(path) as z:
    assert z.testzip() is None
    pages=json.loads(z.read('Report/Layout').decode('utf-16-le'))['sections']
    assert len(pages)==4
    for page in pages:
        for v in page['visualContainers']:
            visual=json.loads(v['config'])['singleVisual']
            if visual['visualType']=='image':
                item=visual['objects']['general'][0]['properties']['imageUrl']['expr']['ResourcePackageItem']['ItemName']
                assert 'Report/StaticResources/RegisteredResources/'+item in z.namelist()
            else:
                assert visual['projections']
print('Model, all six table exports, KPI checks and four page definitions passed.')
Path('powerbi/PowerQuery.m').write_text('section Safety;\n\n'+'\n\n'.join('shared '+r.TableName+' = '+r.Expression+';' for r in b.power_query.itertuples())+'\n')

