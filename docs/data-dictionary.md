# Data dictionary

One definition for each number, whoever shows it: the site, NusaBI, Power BI, Excel or the weekly report.

## Words

| Word | Meaning | Comes from |
| --- | --- | --- |
| Trip | One person going in at one station and out at another. A change of trains does not count twice | Station file |
| Boarding | One person on one line. A trip with one change is two boardings. The publisher calls this a trip too; the word boarding is mine, because the lines add up to about 1.5 times the trips between stations | Audited file of all services |
| People at a station | Entries plus exits | Station file |
| Normal | The middle value of the last six ordinary days of the same weekday. A holiday is compared with Sundays | `sql/30_expected.sql` |
| Usual miss | How far this number is from normal on half of all ordinary days in the last twelve weeks | `sql/30_expected.sql` |
| The network rings | More than four times the usual miss away from normal, and at least 8% | `sql/40_alarms.sql` |
| A station to look at | More than five times its usual miss away from normal, and at least 10% and 2,000 people, after the move of the whole network is taken out | `sql/40_alarms.sql` |
| One way | At least 300 people in one direction and less than a tenth of that in the other | `sql/40_alarms.sql` |
| Zero | Less than 5% of normal, at a station that normally has 300 people or more | `sql/40_alarms.sql` |
| Known | A one-way count that has been open for four weeks. It stays on the list and does not ring again | `sql/40_alarms.sql` |
| The usual rule | The total is more than 10% away from the same weekday of last week. It is only here to compare | `sql/40_alarms.sql` |
| Closing estimate | Trips so far plus a normal day of its kind for each day to come. Named weeks move as they did in earlier years | `morning/forecast.py` |

## Files

All of them come from [data.gov.my](https://data.gov.my), the open data portal of Malaysia, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

| File | One row is | Watch out for |
| --- | --- | --- |
| [Trips between stations](https://data.gov.my/data-catalogue/ridership_od_rapidrail_daily), one file a year since 2023 | A day, a start, an end, a number of trips | Rows with `A0: All Stations` repeat the sum. Adding up everything gives three times the truth. 32 stations of the Putrajaya line never appear as an end |
| [Boardings of all services](https://data.gov.my/data-catalogue/ridership_headline) | A day, one column per service | Services that ended stay in the file with zeros |
| [Trains between cities by day](https://data.gov.my/data-catalogue/ridership_ktmb_daily) and [by hour](https://data.gov.my/data-catalogue/ridership_od_ets) | A day (and an hour) and a service | Files start in different years |

## Tables in the warehouse

`raw_*` are copies of the files. `station_pairs`, `station_days`, `service_days` and `stations` are clean. `expected`, `ranges`, `network_days`, `station_checks`, `alarms` and `messages` hold the rules. `calendar.csv` lists holidays, quiet weeks and crowd nights with a source for each line.
