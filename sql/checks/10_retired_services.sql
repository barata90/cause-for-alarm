-- name: No service sits at zero for weeks
-- owner: Dashboard owner
-- level: warn
-- why: Zero riders and no service are two different things. A service that ended should leave the average.
with z as (
  select service, day, boardings, day - (row_number() over (partition by service, boardings = 0 order by day))::int as run from service_days
)
select service, min(day) as first_zero, max(day) as last_zero, count(*) as days from z where boardings = 0 group by service, run having count(*) >= 28;
