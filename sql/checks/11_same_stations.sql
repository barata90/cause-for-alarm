-- name: No station disappears
-- owner: Data
-- level: warn
-- why: A renamed code drops out of a join without an error.
with y as (select year(day) as year, code from station_days group by all having sum(people) > 0),
     p as (select distinct year from y)
select y.code, y.year as last_year_seen from y
where y.year < (select max(year) from p) and not exists (select 1 from y n where n.code = y.code and n.year = y.year + 1);
