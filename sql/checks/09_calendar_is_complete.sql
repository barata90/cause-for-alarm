-- name: The holiday calendar has no holes
-- owner: Data
-- level: warn
-- why: When a working day behaves like a Sunday, the calendar is usually wrong and not the network.
select n.day, dayname(n.day) as weekday, round(n.typical_change, 3) as typical_change
from network_days n where n.kind = 'ordinary' and n.weekday <= 5 and n.typical_change < -0.20;
