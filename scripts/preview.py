from pathlib import Path
import csv,json,math
def rows(n):
    with open('data/'+n+'.csv') as f: return list(csv.reader(f))[1:]
sites=rows('sites')
def xy(x,y):
    a=math.radians(x+96)*.63
    r=1450-15*(y-25)
    return round(420+0.96*r*math.sin(a)),round(r*math.cos(a)-1030)
def polygon(ring):
    return 'M'+' '.join(f'{x},{y}' for x,y in map(lambda p:xy(*p),ring))+'Z'
paths=[]
for f in json.loads(Path('scripts/states.json').read_text())['features']:
    if f['properties']['name'] in ['Hawaii','Alaska','Puerto Rico']: continue
    g=f['geometry']
    for p in g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]:
        paths.append(polygon(p[0]))
data=dict(sites=[[name,*xy(float(lon),float(lat))] for _,name,lat,lon in sites],
    types=[n for _,n in rows('categories')],audit=dict(rows('quality')),
    log=[[d,int(s)-1,int(t)-1,int(v),float(m) if m else None] for _,d,s,t,v,m in rows('incidents')])
Path('Dashboard.html').write_text(Path('scripts/view.html').read_text(encoding='utf8').replace('DATA_HERE',json.dumps(data,separators=(',',':'))).replace('MAP_HERE',''.join(paths)),encoding='utf8')


