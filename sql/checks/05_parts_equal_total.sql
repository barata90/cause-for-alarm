-- name: My sums match the totals in the file
-- owner: Data
-- level: stop
-- why: The file carries its own answer in the rows called "All Stations". My sum has to match it for every station and day.
with mine as (select day, origin as code, sum(trips) as trips from station_pairs group by all),
     theirs as (
       select day, split_part(origin, ': ', 1) as code, sum(ridership) as trips from raw_station_pairs
       where destination like 'A0:%' and origin not like 'A0:%' group by all
     )
select day, code, mine.trips as my_sum, theirs.trips as their_total
from mine full join theirs using (day, code) where mine.trips is distinct from theirs.trips;
