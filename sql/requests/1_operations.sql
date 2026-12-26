-- team: Operations
-- asked: "The concert was a mess. How many people do we plan for next time?"
-- agreed: Extra riders compared with a normal day at Bukit Jalil, in and out, for every big night since 2023.
-- One row per night with more than 19,000 arrivals.
with arrivals as (
  select day, sum(trips) as arrived,
         -- Trips that END at these stations are not in the file, so the way back to them is invisible.
         sum(trips) filter (where origin in (select code from stations where line = 'PYL' and code not in ('PYL03', 'PYL04'))) as from_blind_stations
  from station_pairs where destination = 'SP17' group by day
)
select a.day, a.arrived::int as arrived, d.people_in::int as left_by_train, a.from_blind_stations::int as from_blind_stations,
       round(1 - d.people_in / a.arrived, 3) as seems_missing,
       round(1 - d.people_in / (a.arrived - a.from_blind_stations), 3) as really_missing
from arrivals a join station_days d on d.day = a.day and d.code = 'SP17'
where a.arrived > 19000 order by a.arrived desc, a.day desc;
