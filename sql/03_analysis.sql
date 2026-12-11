-- Run with the demo schema on search_path.
SELECT site,count(*) AS reports, round(avg(minutes)::numeric,2) AS mean_minutes,
 count(minutes) AS timed, count(*) FILTER(WHERE severity_id>=3) AS serious,
 round(100.0*count(*) FILTER(WHERE severity_id>=3)/count(*),2) AS serious_pct
 FROM incidents JOIN sites USING(site_id) GROUP BY ROLLUP(site) ORDER BY reports DESC;
WITH daily AS (
 SELECT day,month,count(id) AS n FROM calendar LEFT JOIN incidents USING(day) GROUP BY day,month
), rolling AS (
 SELECT *,sum(n) OVER(ORDER BY day ROWS BETWEEN 89 PRECEDING AND CURRENT ROW) AS last90 FROM daily
), monthly AS (
 SELECT month,sum(n) AS reports,(array_agg(last90 ORDER BY day DESC))[1] AS rolling90 FROM rolling GROUP BY month
)
SELECT *,round(100*(reports/nullif(lag(reports) OVER(ORDER BY month),0)-1),2) AS change_pct
 FROM monthly ORDER BY month;
SELECT * FROM quality;
