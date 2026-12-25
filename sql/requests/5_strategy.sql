-- team: Strategy
-- asked: "Did the new line bring new riders, or did they just switch?"
-- agreed: Entries on ordinary working days, before (24 Feb to 26 Jun) and after (from 3 Aug) the opening, against the same months of 2025.
-- The 23 old stations on the west side are compared with the rest of the network, which the new line does not touch.
with base as (
  select s.code, s.station, s.line, s.stop,
         s.line = 'KJ' and s.stop >= 20 or s.line = 'KG' and s.code <= 'KG12' as west,
         avg(people_in) filter (where day between '2026-02-24' and '2026-06-26') as before,
         avg(people_in) filter (where day between '2026-08-03' and '2026-12-24') as after,
         avg(people_in) filter (where day between '2025-02-24' and '2025-06-26') as before_2025,
         avg(people_in) filter (where day between '2025-08-04' and '2025-12-24') as after_2025
  from station_days join stations s using (code) join day_kinds using (day)
  where kind = 'ordinary' and weekday <= 5 group by all
), rest as (
  select sum(after) / sum(before) as now, sum(after_2025) / sum(before_2025) as then_ from base where not west and line <> 'SA'
)
select code, station, line, round(before) as before, round(after) as after,
       round(before * now * (after_2025 / before_2025) / then_) as expected,
       round(after - before * now * (after_2025 / before_2025) / then_) as effect
from base, rest where west or line = 'SA' order by effect, code;
