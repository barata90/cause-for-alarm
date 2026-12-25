-- name: No negative and no empty counts
-- owner: Data
-- level: stop
-- why: Both would pass silently through a sum.
select * from raw_station_pairs where ridership is null or ridership < 0;
