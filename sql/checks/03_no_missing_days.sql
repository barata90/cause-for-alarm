-- name: No day is missing
-- owner: Data
-- level: stop
-- why: A missing Tuesday turns into a bad week.
select d::date as missing_day
from generate_series((select min(day) from station_days), (select max(day) from station_days), interval 1 day) as t(d)
where d::date not in (select day from station_days);
