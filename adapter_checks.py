"""Requires the frozen private Phase 26 tree. No simulator trials."""
import unittest

from a2 import CADENCES, consume, drive, interval, np
from chem14 import Features
from shared15 import SharedReservoir15


def fixture(step):
    # Exercise the actual reservoir update with one feature and four nodes.
    r = SharedReservoir15.__new__(SharedReservoir15)
    r.taus = np.array([8., 35., 140.])
    r.nearest = np.arange(4)
    r.feat = Features(np.ones((4,2,3)), r.nearest)
    interval(r, step)
    r.ids = np.array([0])
    r.q = np.zeros((3,4,1))
    r.pool = np.eye(4)[:,None,:]
    r.n = 4
    r.d = dict(scale=1., sat=0., bulk_rest=np.zeros(4),
               read_rest=np.ones(4), gate_rest=np.ones(4),
               read_coef=np.ones((4,4)), gate_coef=np.ones((4,4)))
    return r


class Checks(unittest.TestCase):
    def test_constant_and_one_ms_pulse(self):
        for step in CADENCES:
            r = fixture(step)
            nodes = np.zeros((4,4))
            for j in range(1, int(4/step)+1):
                nodes[:,2] = -.001 if j*step <= 1 else 0
                r.step(nodes, 0, np.zeros(6), np.zeros(4), np.ones(3))
                t = j*step
                expected = (1-np.exp(-min(t,1)/r.taus))*np.exp(-max(0,t-1)/r.taus)
                np.testing.assert_allclose(r.q[:,0,0], expected, rtol=1e-12)

    def test_isolated_decay_and_derivative(self):
        for step in CADENCES:
            r = fixture(step)
            nodes = np.zeros((4,4))
            r.q[:] = 1
            for j in range(int(2/step)+1):
                nodes[:,1] = j*step*1e-4
                r.step(nodes, int(j==0), np.zeros(6), np.ones(4)*(j==0), np.ones(3))
            np.testing.assert_allclose(r.q[:,0,0], np.exp(-(2+step)/r.taus))
            for value, tau in ((r.feat.s8,8), (r.feat.s35,35), (r.feat.bp,12)):
                np.testing.assert_allclose(value, np.exp(-2/tau))
            nodes[:,1] += step*1e-4
            f = r.feat.step(nodes, 0, np.zeros(6), np.zeros(4), np.ones(3))
            np.testing.assert_allclose(f[:,2], 1+(2+step)/122)

    def test_boundary(self):
        for step in CADENCES:
            times = [0., step-.0125, step, step+.0125, 2*step]
            i = 0
            for j, count in enumerate([0,2,2,1]):
                end = consume(times, i, step*j)
                self.assertEqual(end-i, count)
                i = end

    def test_continuous_drive(self):
        u = np.array([[2.,0.],[2.,4.],[2.,0.]])
        for step in CADENCES:
            for t in np.arange(0, 2+step, step):
                np.testing.assert_array_equal(drive(u,t), [2,4*(1-abs(1-t))])
