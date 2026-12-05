"""
MPC controllers (paper eq. for CEMPC; robust version = same problem with a margin).

At step k, with measured x and forecast v_hat[0..H-1], solve

    min  sum_i u_i^2
    s.t. x_{i+1} = A x_i + u_i + v_hat_i,   x_0 = x
         x_{i+1} >= X_MIN + m_{i+1}          (m = 0 for CEMPC)
         0 <= u_i <= U_MAX,                  i = 0..H-1

and apply u_0 (receding horizon). The forecast error w is taken as zero in the plan
("certainty equivalent"). The problem is built once with cvxpy Parameters, so each
step only updates x and v_hat and re-solves (fast, warm-started).
"""
import numpy as np
import cvxpy as cp
from config import A, X_MIN, U_MAX, HORIZON

DEFAULT_SOLVER = "CLARABEL"  # Decision Log D-25 (interior point: constraints met to ~1e-8)
SOLVER_OPTS = {"OSQP": dict(eps_abs=1e-6, eps_rel=1e-6, max_iter=20000, polish=True, warm_start=True),
               "CLARABEL": dict()}


class MPC:
    name = "mpc"

    def __init__(self, H=HORIZON, margin=None, solver=DEFAULT_SOLVER, name=None):
        self.H = H
        self.margin = np.zeros(H) if margin is None else np.asarray(margin, float)
        assert self.margin.shape == (H,)
        self.solver = solver
        if name:
            self.name = name
        self.m = cp.Parameter(H, name="margin")
        self.m.value = self.margin
        self.x0 = cp.Parameter(name="x0")
        self.v = cp.Parameter(H, name="v_hat")
        self.u = cp.Variable(H, name="u")
        x = cp.Variable(H + 1, name="x")
        cons = [x[0] == self.x0,
                x[1:] == A * x[:-1] + self.u + self.v,
                x[1:] >= X_MIN + self.m,
                self.u >= 0, self.u <= U_MAX]
        self.x = x
        self.prob = cp.Problem(cp.Minimize(cp.sum_squares(self.u)), cons)
        self.n_fallback = 0
        self.last_plan = None

    def reset(self):
        self.n_fallback = 0
        self.last_plan = None

    def act(self, k, x, time, v_hat):
        self.x0.value = float(x)
        self.v.value = np.asarray(v_hat[:self.H], float)
        try:
            self.prob.solve(solver=self.solver, **SOLVER_OPTS.get(self.solver, {}))
            ok = self.prob.status in ("optimal", "optimal_inaccurate") and self.u.value is not None
        except cp.error.SolverError:
            ok = False
        if not ok:                     # no plan keeps x >= limit: water as much as possible
            self.n_fallback += 1
            self.last_plan = None
            return U_MAX
        self.last_plan = self.u.value.copy()
        return float(max(0.0, self.u.value[0]))


def CEMPC(**kw):
    """Certainty-equivalent MPC (paper): trusts the forecast, no margin."""
    return MPC(margin=None, name="cempc", **kw)


def RobustMPC(margin, **kw):
    """Fixed safety-margin robust MPC (approved version, D-06): x_k >= 30 + m_k.
    Since D-32 it is reported only as a comparison; the main robust MPC is RainAwareRobustMPC."""
    return MPC(margin=margin, name="rmpc_fixed", **kw)


class RainAwareRobustMPC(MPC):
    """
    Robust MPC whose margin depends on the forecast (Decision Log D-32):
    m_rain if the 48-h forecast contains rain (any step > 0.1 mm), else m_dry.
    Same idea as the paper's conditional uncertainty set for rain, in margin form.
    """
    name = "rmpc"          # the project's robust MPC (controller 4) since D-32

    def __init__(self, m_rain, m_dry, **kw):
        super().__init__(margin=m_dry, name="rmpc", **kw)
        self.m_rain, self.m_dry = np.asarray(m_rain, float), np.asarray(m_dry, float)
        self.fc = None
        self.n_rainy = 0

    def bind_forecast(self, forecaster):
        self.fc = forecaster

    def reset(self):
        super().reset()
        self.n_rainy = 0

    def act(self, k, x, time, v_hat):
        rainy = self.fc is not None and (self.fc.rain_window(k, self.H) > 0.1).any()
        self.n_rainy += int(rainy)
        self.m.value = self.m_rain if rainy else self.m_dry
        return super().act(k, x, time, v_hat)
