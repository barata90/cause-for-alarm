-- Where the extra riders of 12 December 2026 came from: that Saturday against three ordinary Saturdays before it.
with night as (select origin, sum(trips) as trips from station_pairs where destination = 'SP17' and day = '2026-12-12' group by origin),
     usual as (select origin, sum(trips) / 3 as trips from station_pairs where destination = 'SP17' and day in ('2026-11-14', '2026-11-21', '2026-11-28') group by origin)
select s.station, s.line_name, n.trips::int as that_night, round(coalesce(u.trips, 0))::int as usual,
       round((n.trips - coalesce(u.trips, 0)) / sum(n.trips - coalesce(u.trips, 0)) over (), 4) as share
from night n left join usual u using (origin) join stations s on s.code = n.origin order by that_night - usual desc, s.code;
