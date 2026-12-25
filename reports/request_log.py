"""The request log. The teams and their questions are invented examples; the answers behind them are real.
Read by the Excel workbook and by the page /requests, so both show the same order."""

# team, what they asked, what we agreed to answer, days until it is due, impact from 1 to 5, status
LOG = [
    ("Operations", "The concert was a mess. How many people do we plan for next time?", "Extra riders against a normal day, in and out, for every big night since 2023", 3, 5, "Answered"),
    ("Finance", "What will December close at?", "Total trips of the month with a range, on the 24th", 4, 4, "Answered"),
    ("Data owner", "From me to them: the exits of 32 stations are missing. Can you check the feed?", "A note with the stations, the dates and the query", 10, 5, "Waiting"),
    ("Strategy", "Did the new line bring new riders, or did they just switch?", "Working-day entries before and after the opening, against the rest of the network", 18, 5, "Answered"),
    ("Customer service", "When do we need people on the phones?", "Trips that start per hour, working days and weekends", 7, 3, "Answered"),
    ("Marketing", "We can pay for posters at five stations on weekends. Which five?", "Stations that are busier on a weekend than on a working day, from 8,000 people", 11, 3, "Answered"),
]  # fmt: skip


def score(due: int, impact: int) -> int:
    """The same sum as in the workbook: impact first, then up to 20 points for a close deadline."""
    return impact * 10 + max(0, 20 - 2 * due)


def ordered():
    # The workbook counts from the day after the newest data, so a request that is due in 3 days has 2 left.
    return sorted(((score(d - 1, i), t, a, g, d, i, s) for t, a, g, d, i, s in LOG), reverse=True)
