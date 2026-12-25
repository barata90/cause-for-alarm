-- name: The hours of a day add up to the day
-- owner: Data
-- level: warn
-- why: The hourly files feed the staffing answer. They have to give the same day totals as the daily file.
with hours as (select day, service, sum(trips) as trips from raw_intercity_hours group by all)
select h.day, h.service, h.trips as sum_of_hours, i.ridership as daily
from hours h join raw_intercity i using (day, service) where h.trips <> i.ridership;
