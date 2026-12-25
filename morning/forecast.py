"""Finance asks on the 24th what the month will close at. The days so far are known. Each day to come counts as the usual
day of its kind, and a named day (a holiday week, a crowd night) moves by what the same name did in earlier years."""

import pandas as pd


class Closing:
    def __init__(self, trips: pd.Series, calendar: pd.DataFrame):
        self.trips = trips.sort_index()
        self.kind, self.name = calendar["kind"], calendar["name"]

    def usual(self, day: pd.Timestamp, known: pd.Series) -> float:
        like = 6 if self.kind.get(day) == "holiday" else day.dayofweek
        same = [d for d in known.index[::-1][:120] if d.dayofweek == like and d not in self.kind.index][:6]
        return known.loc[same].median()

    def estimate(self, day: pd.Timestamp, known: pd.Series) -> float:
        base = self.usual(day, known)
        if self.kind.get(day) in ("quiet", "busy"):
            before = [d for d in self.name.index[self.name == self.name[day]] if d in known.index and d >= known.index[60]]
            # New Year's Eve on a Sunday says little about New Year's Eve on a Thursday.
            before = [d for d in before if (d.dayofweek >= 5) == (day.dayofweek >= 5)] or before
            moves = [known[d] / self.usual(d, known[: d - pd.Timedelta(days=1)]) for d in before]
            base *= sum(moves) / len(moves) if moves else 1
        return base

    def month(self, cut: pd.Timestamp) -> dict:
        days = pd.date_range(cut.replace(day=1), cut + pd.offsets.MonthEnd(0))
        known = self.trips[:cut]
        so_far = known[days[0] :].sum()
        rest = {d: self.estimate(d, known) for d in days if d > cut}
        return {"so_far": so_far, "closing": so_far + sum(rest.values()), "simple": so_far / cut.day * len(days), "rest": rest}

    def backtest(self, first: str, last: str, on: int = 24) -> pd.DataFrame:
        rows = []
        for m in pd.period_range(first, last, freq="M"):
            real = self.trips[m.start_time : m.end_time].sum()
            guess = self.month(pd.Timestamp(m.year, m.month, on))
            rows.append({"month": str(m), "real": real, "miss": guess["closing"] / real - 1, "simple_miss": guess["simple"] / real - 1})
        return pd.DataFrame(rows)
