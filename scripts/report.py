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
for i,(name,expr) in enumerate(measures.items()):
    fmt='0.00%' if '%' in name else '0.00' if name.startswith(('Avg','Incidents per')) else '#,0'
    b.add_measure('Quality' if i>=7 else 'Incidents',name,expr,format_string=fmt)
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
 v('azureMap',20,15,720,430,'Reports by location',roles={'Category':[site],'X':[col('Sites','longitude')],'Y':[col('Sites','latitude')],'Size':[m(count)]}),
 chart(site,avg,750,15,510,430,'Average response in minutes'),
 v('tableEx',20,456,920,250,'Site performance',columns=[site,m(count),m('High or critical'),m(pct),m(avg)]),
 v('slicer',950,456,310,250,column=col('Severities','severity'))])
b.add_page('Trends over time',[
 chart(month,count,20,15,965,325,'Monthly reports','clusteredColumnChart'),
 chart(month,'Rolling 90 days',20,355,965,345,'Trailing 90 days at month end','lineChart'),
 v('slicer',995,15,265,325,column=site),v('tableEx',995,355,265,345,'Monthly change',columns=[month,m('MoM %')])])
b.add_page('Data quality',cards(*list(measures)[8:])+[
 chart(col('Quality','action'),'Audit rows',20,140,710,555,'Cleanup and reconciliation counts'),
 v('tableEx',740,140,520,555,'Audit log  |  Actions can overlap',columns=[col('Quality','action'),col('Quality','records')])])
print(b.validate())
buf=io.BytesIO(b.build())
with zipfile.ZipFile(buf) as src, zipfile.ZipFile('powerbi/Workplace Safety.pbix','w',zipfile.ZIP_DEFLATED) as out:
    for file in src.namelist():
        payload=src.read(file)
        if file=='Report/Layout':
            layout=json.loads(payload.decode('utf-16-le'))
            for page in layout['sections']:
                for visual in page['visualContainers']:
                    cfg=json.loads(visual['config'])
                    title=titles.get(cfg['name'])
                    if title:
                        lit=lambda s:dict(expr=dict(Literal=dict(Value=s)))
                        cfg['singleVisual']['vcObjects']={'title':[{'properties':{'show':lit('true'),'text':lit("'"+title+"'"),'fontSize':lit('13D')}}]}
                    visual['config']=json.dumps(cfg)
            payload=json.dumps(layout).encode('utf-16-le')
        out.writestr(file,payload)
