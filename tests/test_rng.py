"""Zufallsquelle: SplitMix64 ist ganzzahlig und damit auf jeder Plattform bitgleich; die Blockfassung mit numpy liefert denselben Strom wie die Klasse."""

import numpy as np
from scipy.stats import poisson

import vzk_rng as R


def test_bekannter_referenzwert_von_splitmix64():
    assert R.SplitMix64(0).next_u64() == 16294208416658607535          # 0xE220A8397B1DCDAF, Referenzwert von SplitMix64 mit Startwert 0


def test_blockfassung_gleich_klasse():
    for start in (0, 1, 2026, 0xDEADBEEF, (1 << 64) - 1):
        gen = R.SplitMix64(start)
        erwartet = [gen.next_u64() for _ in range(50)]
        assert [int(x) for x in R.u64(start, 50)] == erwartet
        gen2 = R.SplitMix64(start)
        assert np.array_equal(R.gleich(start, 50), np.array([gen2.random() for _ in range(50)]))


def test_gleichverteilte_liegen_in_null_bis_eins_und_haben_das_richtige_mittel():
    u = R.gleich(R.schluessel(2026, 1), 200000)
    assert u.min() >= 0.0 and u.max() < 1.0
    assert abs(u.mean() - 0.5) < 0.005 and abs(u.var() - 1 / 12) < 0.002


def test_schluessel_unterscheidet_zweck_und_wiederholung_und_ist_stabil():
    assert R.schluessel(2026, 0, 1) != R.schluessel(2026, 1, 0)
    assert R.schluessel(2026, 5) == R.schluessel(2026, 5)
    assert R.schluessel(1, 2, 3) == 0x19183D2ABFECE8ED                  # festgehalten: ändert sich der Schlüssel, ändern sich alle gefrorenen Zufallszahlen


def test_inversion_gleich_ppf():
    mu = 2.7
    cdf = poisson.cdf(np.arange(60), mu)
    cdf[-1] = 1.0
    u = R.gleich(99, 20000)
    k = R.stufen(u, cdf)
    erwartet = poisson.ppf(u, mu)
    sicher = np.abs(u - cdf[np.clip(k, 0, 59)]) > 1e-12            # nicht genau auf einer Stufe
    assert np.array_equal(k[sicher], erwartet[sicher].astype(int))
    assert abs(k.mean() - mu) < 0.05
