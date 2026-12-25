-- name: The audited file and the daily file agree
-- owner: Data
-- level: warn
-- why: Five services appear in both. They are published by different routes, so a difference means that one was corrected later.
with audited as (
  select day, replace(column_name, 'rail_', '') as service, boardings from service_days
  where column_name in ('rail_ets', 'rail_intercity', 'rail_komuter', 'rail_komuter_utara', 'rail_tebrau')
)
select a.day, a.service, a.boardings as audited, i.ridership as daily
from audited a join raw_intercity i on i.day = a.day and replace(i.service, 'shuttle_', '') = a.service
where a.boardings <> i.ridership;
