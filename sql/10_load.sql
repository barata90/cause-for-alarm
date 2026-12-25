-- Raw copies of the files, one row in, one row out. Nothing is changed here.
create or replace table raw_station_pairs as
select cast(date as date) as day, origin, destination, ridership
from read_parquet(getvariable('rail_files'));

create or replace table raw_services as
select * from read_csv(getvariable('headline_file'), header = true, dateformat = '%Y-%m-%d');

create or replace table raw_intercity as
select cast(date as date) as day, service, ridership
from read_csv(getvariable('intercity_file'), header = true);

create or replace table raw_intercity_hours as
select cast(date as date) as day, regexp_extract(filename, '([a-z_]+)_\d{4}\.parquet$', 1) as service,
       cast(split_part(time, ':', 1) as int) as hour, sum(ridership) as trips
from read_parquet(getvariable('hour_files'), filename = true, union_by_name = true)
group by all;

create or replace table calendar as
select cast(date as date) as day, name, kind, source from read_csv(getvariable('calendar_file'), header = true);
