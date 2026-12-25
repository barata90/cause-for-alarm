-- name: What goes in comes out
-- owner: Operations and Data
-- level: warn
-- why: A station with many entries and no exits has a broken feed. Sums and averages do not show it.
select o.code, s.station, s.line_name, min(o.day) as first_day, max(o.day) as last_day, count(*) as days, sum(o.people_in)::bigint as people_in, sum(o.people_out)::bigint as people_out
from one_way o join stations s using (code) group by all having count(*) >= 3 order by people_in desc;
