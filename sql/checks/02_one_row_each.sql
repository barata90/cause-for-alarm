-- name: Nothing was loaded twice
-- owner: Data
-- level: stop
-- why: A file loaded twice doubles every number and still looks normal in a chart.
select day, origin, destination, count(*) as copies from raw_station_pairs group by all having count(*) > 1;
