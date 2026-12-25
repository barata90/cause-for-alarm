-- team: Customer service
-- asked: "When do we need people on the phones?"
-- agreed: Trips that start per hour on the five train services between cities, 2026, ordinary days. Calls are assumed to follow trips.
select hour,
       round(sum(trips) filter (where weekday <= 5) / (select count(*) from day_kinds where kind = 'ordinary' and weekday <= 5 and year(day) = 2026))::int as working_day,
       round(sum(trips) filter (where weekday >= 6) / (select count(*) from day_kinds where kind = 'ordinary' and weekday >= 6 and year(day) = 2026))::int as weekend_day
from raw_intercity_hours join day_kinds using (day)
where kind = 'ordinary' and year(day) = 2026
group by hour order by hour;
