-- team: Marketing
-- asked: "We can pay for posters at five stations on weekends. Which five?"
-- agreed: Stations with at least 8,000 people on a weekend day, ranked by how much busier they are on a weekend than on a working day.
select s.station, s.line_name, s.code,
       round(avg(people) filter (where weekday <= 5))::int as working_day, round(avg(people) filter (where weekday >= 6))::int as weekend_day,
       round(avg(people) filter (where weekday >= 6) / avg(people) filter (where weekday <= 5), 3) as ratio
from station_days join stations s using (code) join day_kinds using (day)
where kind = 'ordinary' and day >= '2026-07-01'
group by all order by ratio desc, s.code;
