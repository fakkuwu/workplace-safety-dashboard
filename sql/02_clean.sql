CREATE TABLE sites(site_id int PRIMARY KEY, site text UNIQUE, latitude float8, longitude float8);
INSERT INTO sites VALUES (1,'Seattle',47.61,-122.33),(2,'Oakland',37.80,-122.27),
 (3,'Phoenix',33.45,-112.07),(4,'Denver',39.74,-104.99),(5,'Dallas',32.78,-96.80),
 (6,'Chicago',41.88,-87.63),(7,'Atlanta',33.75,-84.39),(8,'Boston',42.36,-71.06);
CREATE TABLE calendar(day date PRIMARY KEY, month text, year int);
INSERT INTO calendar SELECT d::date,to_char(d,'YYYY-MM'),extract(year from d)
 FROM generate_series(date '2024-01-01',date '2025-12-31',interval '1 day') d;
CREATE TABLE categories(type_id int PRIMARY KEY, category text UNIQUE);
CREATE TABLE severities(severity_id int PRIMARY KEY, severity text UNIQUE);
INSERT INTO severities VALUES (0,'Unknown'),(1,'Low'),(2,'Moderate'),(3,'High'),(4,'Critical');

-- Prefer the most complete report, breaking ties by original file order.
CREATE TEMP TABLE kept ON COMMIT DROP AS
 SELECT DISTINCT ON (id) id, day, site AS original,
 initcap(regexp_replace(lower(trim(site)), ' dc$', '')) AS site,
 coalesce(nullif(trim(kind),''),'Unknown') AS category,
 coalesce(nullif(trim(severity),''),'Unknown') AS severity, minutes
 FROM raw ORDER BY id, num_nonnulls(site,kind,severity,minutes) DESC,line;
INSERT INTO categories SELECT row_number() over(order by category),category
 FROM (SELECT DISTINCT category FROM kept) t;
CREATE TABLE incidents(id text PRIMARY KEY,day date NOT NULL REFERENCES calendar,
 site_id int NOT NULL REFERENCES sites,type_id int NOT NULL REFERENCES categories,
 severity_id int NOT NULL REFERENCES severities,minutes float8 CHECK(minutes>=0));
-- Fail on missing dimension matches rather than silently losing reports.
INSERT INTO incidents SELECT id,day,site_id,type_id,severity_id,minutes
 FROM kept LEFT JOIN sites USING(site) LEFT JOIN categories USING(category)
 LEFT JOIN severities USING(severity);
CREATE TABLE quality AS
 SELECT 'Raw reports' AS action,count(*) AS records FROM raw UNION ALL
 SELECT 'Duplicate rows removed', (SELECT count(*) FROM raw)-count(*) FROM kept UNION ALL
 SELECT 'Unique incidents',count(*) FROM incidents UNION ALL
 SELECT 'Site names standardized',count(*) FROM kept WHERE site<>original UNION ALL
 SELECT 'Type set to Unknown',count(*) FROM kept WHERE category='Unknown' UNION ALL
 SELECT 'Severity set to Unknown',count(*) FROM kept WHERE severity='Unknown' UNION ALL
 SELECT 'Missing response retained',count(*) FROM kept WHERE minutes IS NULL;
