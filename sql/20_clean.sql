-- One row per station and day.
-- Trap: the file also holds rows called "A0: All Stations". They repeat every trip twice, once by origin and once by
-- destination, so sum(ridership) over the whole file is exactly three times the truth.
create or replace table station_pairs as
select day, split_part(origin, ': ', 1) as origin, split_part(destination, ': ', 1) as destination, ridership as trips
from raw_station_pairs
where origin not like 'A0:%' and destination not like 'A0:%';

create or replace table lines as
select * from (values
  ('AG', 'Ampang',        1, '#E8702A'), ('SP', 'Sri Petaling', 2, '#7A2F3B'), ('KJ', 'Kelana Jaya', 3, '#D50032'),
  ('KG', 'Kajang',        4, '#1D8649'), ('MR', 'Monorail',     5, '#7AB800'), ('PYL', 'Putrajaya',  6, '#C9A400'),
  ('SA', 'Shah Alam',     7, '#2E9BD6')
) as t(line, line_name, line_order, colour);

-- The number in the code is the place on the line, so the neighbours of a station are the rows before and after it.
create or replace table stations as
with s as (
  select distinct split_part(origin, ': ', 1) as code, split_part(origin, ': ', 2) as station
  from raw_station_pairs where origin not like 'A0:%'
)
select code, replace(station, 'Cgc', 'CGC') as station, line, line_name, line_order,
       row_number() over (partition by line order by code) as stop
from s join lines on lines.line = regexp_extract(code, '^[A-Z]+');

create or replace table station_days as
with ins as (select day, origin as code, sum(trips) as people_in from station_pairs group by all),
     outs as (select day, destination as code, sum(trips) as people_out from station_pairs group by all)
select day, code, coalesce(people_in, 0) as people_in, coalesce(people_out, 0) as people_out,
       coalesce(people_in, 0) + coalesce(people_out, 0) as people
from ins full join outs using (day, code);

-- The monthly file has one column per service. Rows are easier to check, filter and add up.
create or replace table service_days as
with long as (
  unpivot raw_services on columns(* exclude (date)) into name column_name value boardings
)
select cast(date as date) as day, column_name, service, mode, service_order, cast(boardings as bigint) as boardings
from long join (values
  ('rail_mrt_kajang', 'MRT Kajang', 'Rail in the city', 1), ('rail_lrt_kj', 'LRT Kelana Jaya', 'Rail in the city', 2),
  ('rail_lrt_ampang', 'LRT Ampang and Sri Petaling', 'Rail in the city', 3), ('rail_mrt_pjy', 'MRT Putrajaya', 'Rail in the city', 4),
  ('rail_monorail', 'Monorail', 'Rail in the city', 5), ('rail_lrt_shah_alam', 'LRT Shah Alam', 'Rail in the city', 6),
  ('bus_rkl', 'Bus Kuala Lumpur', 'Bus', 7), ('bus_rpn', 'Bus Penang', 'Bus', 8), ('bus_rkn', 'Bus Kuantan', 'Bus', 9),
  ('rail_komuter', 'Komuter', 'Rail between cities', 10), ('rail_komuter_utara', 'Komuter Utara', 'Rail between cities', 11),
  ('rail_ets', 'ETS', 'Rail between cities', 12), ('rail_tebrau', 'Shuttle Tebrau', 'Rail between cities', 13),
  ('rail_intercity', 'Intercity', 'Rail between cities', 14)
) as t(column_name, service, mode, service_order) using (column_name);
