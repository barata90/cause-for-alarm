-- name: The newest day is recent
-- owner: Data
-- level: stop
-- why: A late file looks like a quiet morning.
select max(day) as newest_day, current_date - max(day) as days_old from station_days having current_date - max(day) > 3;
