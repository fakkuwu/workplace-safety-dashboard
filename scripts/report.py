"""Build a portable import model with PostgreSQL refresh queries."""
import csv, datetime, json, zipfile, io
from pathlib import Path
from pbix_mcp.builder import PBIXBuilder
b=PBIXBuilder('Safety')
tables=['Sites','Calendar','Categories','Severities','Incidents','Quality']
def dtype(k):
    if k.endswith('_id') or k in ['year','records']: return 'Int64'
    if k in ['latitude','longitude','minutes']: return 'Double'
    return 'DateTime' if k=='day' else 'String'
def convert(k,v):
    if not v: return None
    return {'Int64':int,'Double':float,'String':str,'DateTime':datetime.datetime.fromisoformat}[dtype(k)](v)
for t in tables:
    with open('data/'+t.lower()+'.csv') as f:
        rows=[{k:convert(k,v) for k,v in r.items()} for r in csv.DictReader(f)]
    b.add_table(t,[dict(name=k,data_type=dtype(k)) for k in rows[0]],rows=rows,
        source_db=dict(type='postgresql',server='localhost',database='postgres',schema='safety_demo',table=t.lower(),port=5432))
for t,k in zip(tables,['site_id','day','type_id','severity_id']):
    b.add_relationship('Incidents',k,t,k)
measures={
'Incident count':'COUNTROWS(Incidents)',
'Incidents per site':'DIVIDE([Incident count], DISTINCTCOUNT(Sites[site_id]))',
'Avg response (min)':'AVERAGE(Incidents[minutes])',
'High or critical':'CALCULATE([Incident count], KEEPFILTERS(Severities[severity_id] >= 3)) + 0',
'High severity %':'DIVIDE([High or critical], [Incident count])',
'Rolling 90 days':"""VAR Cutoff = MAX('Calendar'[day])
RETURN CALCULATE([Incident count], FILTER(ALL('Calendar'), 'Calendar'[day] > Cutoff - 90 && 'Calendar'[day] <= Cutoff))""",
'MoM %':"""VAR Cutoff = EOMONTH(MAX('Calendar'[day]), 0)
VAR ThisMonth = CALCULATE([Incident count], FILTER(ALL('Calendar'), 'Calendar'[day] > EOMONTH(Cutoff,-1) && 'Calendar'[day] <= Cutoff))
VAR LastMonth = CALCULATE([Incident count], FILTER(ALL('Calendar'), 'Calendar'[day] > EOMONTH(Cutoff,-2) && 'Calendar'[day] <= EOMONTH(Cutoff,-1)))
RETURN DIVIDE(ThisMonth - LastMonth, LastMonth)""",
'Audit rows':'SUM(Quality[records])'}
for label in ['Raw reports','Duplicate rows removed','Unique incidents','Missing response retained']:
    measures[label]=f'CALCULATE([Audit rows], Quality[action] = "{label}")'
from preview import data, paths
places = data['sites']
for city,x,y in places:
    measures[city] = f'CALCULATE([Incident count], Sites[site] = "{city}") + 0'
for i,(name,expr) in enumerate(measures.items()):
    fmt='0.00%' if '%' in name else '0.00' if name.startswith(('Avg','Incidents per')) else '#,0'
    b.add_measure('Quality' if 7<=i<12 else 'Incidents',name,expr,format_string=fmt)
Path('powerbi/Measures.dax').write_text('\n\n'.join(k+' = '+v for k,v in measures.items())+'\n')
def col(t,c): return dict(table=t,column=c)
def m(n): return dict(measure=n)
site=col('Sites','site')
month=col('Calendar','month')
count='Incident count'
avg='Avg response (min)'
pct='High severity %'
titles={}
def v(kind,x,y,w,h,title='',**config):
    key=f'{len(titles)+1:020x}'
    titles[key]=title
    return dict(name=key,type=kind,x=x,y=y,width=w,height=h,config=config)
def cards(*names):
    return [v('card',20+i*312,12,303,110,measure=n) for i,n in enumerate(names)]
def chart(cat,measure,x,y,w,h,title,kind='clusteredBarChart'):
    return v(kind,x,y,w,h,title,category=cat,measure=measure)
b.add_page('Executive summary',cards(count,avg,pct,'MoM %')+[
 chart(month,count,20,135,800,265,'Monthly incidents','lineChart'),
 chart(col('Severities','severity'),count,830,135,430,265,'Severity mix','donutChart'),
 chart(col('Categories','category'),count,20,410,615,295,'Reports by incident type'),
 chart(site,count,645,410,615,295,'Volume by site')])
b.add_page('Site comparison',[
 *[v('card',round(75+x*.73)-46,round(63+y*.76)+3,92,44,measure=city) for city,x,y in places],
 chart(site,avg,750,15,510,430,'Average response in minutes'),
 v('tableEx',20,456,920,250,'Site performance',columns=[site,m(count),m('High or critical'),m(pct),m(avg)]),
 v('slicer',950,456,310,250,column=col('Severities','severity'))])
b.add_page('Trends over time',[
 chart(month,count,20,15,965,325,'Monthly reports','clusteredColumnChart'),
 chart(month,'Rolling 90 days',20,355,965,345,'Trailing 90 days at month end','lineChart'),
 v('slicer',995,15,265,325,column=site),v('tableEx',995,355,265,345,'Monthly change',columns=[month,m('MoM %')])])
b.add_page('Data quality',cards(*list(measures)[8:12])+[
 chart(col('Quality','action'),'Audit rows',20,140,710,555,'Cleanup and reconciliation counts'),
 v('tableEx',740,140,520,555,'Audit log  |  Actions can overlap',columns=[col('Quality','action'),col('Quality','records')])])
print(b.validate())
buf=io.BytesIO(b.build())
def lit(s):
    return dict(expr=dict(Literal=dict(Value=s)))
def props(**kw):
    return [dict(properties=kw)]
def color(hexcode):
    return {'solid':{'color':lit("'"+hexcode+"'")}}
def canvas(page,index):
    # Only the basemap and headers are static. Cards provide the data.
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" preserveAspectRatio="none" viewBox="0 0 1280 780">',
        '<rect width="1280" height="780" fill="#eef3f6"/><rect width="1280" height="60" fill="#113348"/>',
        '<rect x="20" y="16" width="5" height="28" fill="#48d5ba"/>',
        f'<text x="38" y="39" fill="white" font-family="Segoe UI" font-size="24" font-weight="600">{page["displayName"]}</text>',
        '<text x="1256" y="37" text-anchor="end" font-family="Segoe UI" font-size="15" fill="#d1e5ec">Workplace security &amp; safety    |    Jan 2024 – Dec 2025    |    Simulated data</text>']
    if index==1:
        svg+=['<rect x="20" y="75" width="720" height="430" fill="white"/>',
              '<text x="28" y="98" font-family="Segoe UI" font-size="17" font-weight="600" fill="#16384c">Incident count by site</text>',
              '<g transform="translate(75 123) scale(.73 .76)"><path d="'+''.join(paths)+'" fill="#d4e7ec" stroke="white" stroke-width="1.6"/></g>']
        for city,x,y in places:
            svg.append(f'<circle cx="{75+x*.73}" cy="{123+y*.76}" r="5" stroke="white" stroke-width="1.5" fill="#007f77"/>')
    return ''.join(svg)+'</svg>'
with zipfile.ZipFile(buf) as src, zipfile.ZipFile('powerbi/Workplace Safety.pbix','w',zipfile.ZIP_DEFLATED) as out:
    for file in src.namelist():
        payload=src.read(file)
        if file=='[Content_Types].xml':
            payload=payload.replace(b'</Types>',b'<Default Extension="svg" ContentType="image/svg+xml"/></Types>')
        if file=='Report/Layout':
            layout=json.loads(payload.decode('utf-16-le'))
            resources=[]
            layout['resourcePackages']=[{'resourcePackage':dict(name='RegisteredResources',type=1,disabled=False,items=resources)}]
            for index,page in enumerate(layout['sections']):
                page['height']=720
                page['displayOption']=1
                name=f'canvas{index}.svg'
                resources.append(dict(name=name,path=name,type=100))
                out.writestr('Report/StaticResources/RegisteredResources/'+name,canvas(page,index).encode())
                for j,visual in enumerate(page['visualContainers']):
                    visual['y']=round((visual['y']+60)*720/780)
                    visual['height']=round(visual['height']*720/780)
                    visual['z']=(j+1)*1000
                    cfg=json.loads(visual['config'])
                    title=titles.get(cfg['name'])
                    sv=cfg['singleVisual']
                    kind=sv['visualType']
                    obj=sv.setdefault('objects',{})
                    vc=sv.setdefault('vcObjects',{})
                    pin=index==1 and kind=='card'
                    if pin:
                        vc['background']=props(show=lit('false'),transparency=lit('100D'))
                    else:
                        vc['background']=props(show=lit('true'),color=color('#FFFFFF'),transparency=lit('0D'))
                    if title:
                        vc['title']=props(show=lit('true'),text=lit("'"+title+"'"),fontSize=lit('13D'),fontColor=color('#16384C'),bold=lit('true'))
                    if kind=='card':
                        obj['labels']=props(fontSize=lit('13D' if pin else '32D'),color=color('#0C5264'),labelDisplayUnits=lit('0D'))
                        obj['categoryLabels']=props(show=lit('true'),fontSize=lit('10D' if pin else '12D'),color=color('#1B4056'))
                        if pin:
                            vc['padding']=props(**{k:lit('0D') for k in ['top','left','bottom','right']})
                    if kind in ('clusteredBarChart','clusteredColumnChart','lineChart'):
                        obj['dataPoint']=props(defaultColor=color('#117F79' if index!=3 else '#326690'))
                        obj['categoryAxis']=props(showAxisTitle=lit('false'))
                        obj['valueAxis']=props(showAxisTitle=lit('false'),labelDisplayUnits=lit('0D'))
                    if kind=='clusteredBarChart':
                        obj['labels']=props(show=lit('true'),labelDisplayUnits=lit('0D'))
                    if kind=='donutChart':
                        obj['labels']=props(labelDisplayUnits=lit('0D'),labelStyle=lit("'Percent of total'"))
                    if kind=='tableEx' and index!=2:
                        size=lit('14D' if index==3 else '10D')
                        obj['values']=props(fontSize=size)
                        obj['columnHeaders']=props(fontSize=size)
                        obj['grid']=props(rowPadding=lit('8D' if index==3 else '1D'))
                    visual['config']=json.dumps(cfg)
                pos=dict(x=0,y=0,z=0,width=1280,height=720,tabOrder=99000)
                item={'ResourcePackageItem':dict(PackageName='RegisteredResources',PackageType=1,ItemName=name)}
                img=dict(visualType='image',drillFilterOtherVisuals=True,
                         objects=dict(general=props(imageUrl={'expr':item}),imageScaling=props(imageScalingType=lit("'Fit'"))),
                         vcObjects=dict(padding=props(**{k:lit('0D') for k in ['top','left','bottom','right']})))
                config=dict(name=f'abcde{index:015x}',layouts=[dict(id=0,position=pos)],singleVisual=img)
                page['visualContainers'].insert(0,dict(**pos,config=json.dumps(config),filters='[]'))
            payload=json.dumps(layout).encode('utf-16-le')
        out.writestr(file,payload)
