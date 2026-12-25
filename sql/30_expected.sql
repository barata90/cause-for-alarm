-- What would a normal day have been? Compare like with like.
--   an ordinary Tuesday      the last six ordinary Tuesdays
--   a public holiday         the last six ordinary Sundays, because that is how a holiday behaves
--   a quiet day              same weekday, but flagged: people take leave around the big holidays
-- The middle value (median) is used, so one concert or one breakdown does not move the comparison.
create or replace table day_kinds as
select d.day, coalesce(c.kind, 'ordinary') as kind, coalesce(c.name, '') as name, isodow(d.day) as weekday,
       case when c.kind = 'holiday' then 7 else isodow(d.day) end as compare_with
from (select distinct day from station_days) d left join calendar c using (day);

create or replace table measured as
select day, code, people from station_days
union all
select day, 'ALL' as code, sum(people_in) as people from station_days group by day;

create or replace table expected as
with like_days as (
  select m.day, m.code, m.people, k.kind, k.weekday, p.people as before,
         row_number() over (partition by m.code, m.day order by p.day desc) as back
  from measured m
  join day_kinds k using (day)
  join measured p on p.code = m.code and p.day < m.day and p.day >= m.day - interval 84 day
  join day_kinds pk on pk.day = p.day and pk.kind = 'ordinary' and pk.weekday = k.compare_with
)
select day, code, any_value(people) as people, any_value(kind) as kind, any_value(weekday) as weekday,
       median(before) as expected
from like_days where back <= 6
group by day, code having count(*) = 6;

-- How far off is this comparison usually? Half of all ordinary days in the last twelve weeks miss by less than this.
create or replace table ranges as
with misses as (
  select *, abs(people - expected) / nullif(expected, 0) as miss, weekday >= 6 or kind = 'holiday' as weekend from expected
)
select a.day, a.code, any_value(a.people) as people, any_value(a.expected) as expected, any_value(a.kind) as kind,
       any_value(a.weekday) as weekday, median(b.miss) as usual_miss
from misses a join misses b
  on b.code = a.code and b.kind = 'ordinary' and b.weekend = a.weekend and b.day < a.day and b.day >= a.day - interval 84 day
group by a.day, a.code having count(*) >= 10;
