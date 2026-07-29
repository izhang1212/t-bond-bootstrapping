# Continously compounded zero curve 
    # Assumes linear interpolation between nodes, and flat beyond either end

from conventions import compounding, dates


class ZeroCurve:
    def __init__(self, valuation):
        self.valuation = valuation      # single time origin for the whole project
        self._times = []                # ascending float years
        self._zeros = []                # continuously compounded zero rates

    def add_node(self, t, zero_rate):
        self._times.append(t)
        self._zeros.append(zero_rate)
        order = sorted(range(len(self._times)), key=lambda i: self._times[i])
        self._times = [self._times[i] for i in order]
        self._zeros = [self._zeros[i] for i in order]

    def zero(self, t):
        times, zeros = self._times, self._zeros
        if t <= times[0]:
            return zeros[0]
        if t >= times[-1]:
            return zeros[-1]
        for i in range(1, len(times)):
            if t <= times[i]:
                t0, t1 = times[i - 1], times[i]
                z0, z1 = zeros[i - 1], zeros[i]
                w = (t - t0) / (t1 - t0)    # the interp weight you had to fix last time
                return z0 + w * (z1 - z0)

    def df(self, t):
        return compounding.df_from_zero(self.zero(t), t)

    # Implied forward rate from zero curve between times t_i and t_{i+1}
    def forward(self, t1, t2):
        return (self.zero(t2) * t2 - self.zero(t1) * t1) / (t2 - t1)

    # date-based convenience so consumers never re-derive the time origin
    def time(self, d):
        return dates.time_to(self.valuation, d)

    def df_at(self, d):
        return self.df(self.time(d))

    def nodes(self):
        return list(zip(self._times, self._zeros))