"""
The two classic controllers from the paper (Sec. VI-B).
Parameters below are the PAPER's (Iowa). They are re-tuned on 2023 in Phase B, step 4.
"""


class NoIrrigation:
    """u = 0 always. Only for tests (shows how fast the soil dries)."""
    name = "none"

    def reset(self):
        pass

    def act(self, k, x, time, v_hat):
        return 0.0


class RuleBased:
    """Water C mm when the soil is at or below the threshold delta, else nothing."""
    name = "rule"

    def __init__(self, delta=33.0, C=3.0):
        self.delta, self.C = delta, C

    def reset(self):
        pass

    def act(self, k, x, time, v_hat):
        return self.C if x <= self.delta else 0.0


class WeeklySchedule:
    """Open-loop: every 28 steps (one week) set u = max(b - a*x, 0) for the whole week."""
    name = "weekly"

    def __init__(self, a=0.07, b=6.4, period=28):
        self.a, self.b, self.period = a, b, period
        self.u_week = 0.0

    def reset(self):
        self.u_week = 0.0

    def act(self, k, x, time, v_hat):
        if k % self.period == 0:
            self.u_week = max(self.b - self.a * x, 0.0)
        return self.u_week
