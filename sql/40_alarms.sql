-- Who gets a call this morning? Three questions, in this order.

-- 1. Is the data whole? What goes in must come out. A station with many entries and next to no exits has a broken feed.
create or replace table one_way as
select day, code, people_in, people_out,
       lag(day) over (partition by code order by day) as seen_before
from station_days
where greatest(people_in, people_out) >= 300 and least(people_in, people_out) < 0.10 * greatest(people_in, people_out);

-- 2. Did the whole network move? The typical station answers that: the middle change of all stations. One concert or one
--    closed station cannot shift it. If everything moved, that is one message and not 167.
create or replace table network_days as
select r.day, r.people, r.expected, r.kind, r.weekday, r.usual_miss, t.typical_change,
       greatest(4 * r.usual_miss, 0.08) as room,
       r.kind = 'ordinary' and abs(r.people / r.expected - 1) > greatest(4 * r.usual_miss, 0.08) as rings
from ranges r
join (select day, median(people / expected) - 1 as typical_change from ranges where code <> 'ALL' and expected >= 300 group by day) t using (day)
where r.code = 'ALL';

-- 3. Which stations did something that the typical station did not do?
create or replace table station_checks as
with own as (
  select r.day, r.code, s.station, s.line, s.line_name, s.stop, r.people, r.expected, r.usual_miss, n.typical_change, r.kind,
         r.expected * (1 + n.typical_change) as normal_today, o.day is not null as one_way
  from ranges r
  join stations s using (code)
  join network_days n using (day)
  left join one_way o on o.day = r.day and o.code = r.code
  where r.expected >= 300
)
select *, people - normal_today as gap, greatest(5 * usual_miss * expected, 0.10 * expected, 2000) as room,
       case
         when one_way then 'one way'
         when people < 0.05 * expected then 'zero'
         when people - normal_today > greatest(5 * usual_miss * expected, 0.10 * expected, 2000) then 'crowd'
         when normal_today - people > greatest(5 * usual_miss * expected, 0.10 * expected, 2000) then 'quiet'
         else 'normal'
       end as signal
from own;

-- A broken feed that has been open for four weeks is a known issue with an owner. It does not ring again every morning.
create or replace table alarms as
select c.day, c.code, c.station, c.line, c.line_name, c.signal, cast(c.people as int) as people,
       cast(round(c.normal_today) as int) as normal_today, cast(round(c.gap) as int) as gap,
       round(c.people / nullif(c.normal_today, 0) - 1, 3) as change,
       c.signal = 'one way' and exists (
         select 1 from one_way o where o.code = c.code and o.day between c.day - interval 42 day and c.day - interval 28 day
       ) as known
from station_checks c where c.signal <> 'normal';

-- One cause, one message: at most one per kind and morning.
create or replace table messages as
select day, 'network' as topic, 1 as stations from network_days where rings
union all
select day, signal, count(*) from alarms where not known group by day, signal;

-- The rule most dashboards start with: ring when today is more than 10% away from the same day last week.
create or replace table usual_rule as
with n as (select day, sum(people_in) as trips from station_days group by day)
select a.day, a.trips, b.trips as last_week, a.trips / b.trips - 1 as change, abs(a.trips / b.trips - 1) > 0.10 as rings,
       case when k.kind <> 'ordinary' then 'holiday' when p.kind <> 'ordinary' then 'echo' else 'other' end as reason
from n a join n b on b.day = a.day - 7 join day_kinds k on k.day = a.day join day_kinds p on p.day = b.day;
