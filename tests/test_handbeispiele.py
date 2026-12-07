"""Handbeispiele H1 bis H6: von Hand gerechnet, ohne Zufall; wo die Demo dieselbe Größe rechnet, steht daneben die Prüfung gegen die Demo.

H1 Aktion bei festem Verbrauch, H2 Bilanz bei reagierendem Verbrauch, H3 Filiale (Fortsetzung H1), H4 Großpackung, H5 Prognose und Bestellung,
H6 Tabellen des Haushaltsmodells (ein Stück Bestand, Poisson(1))."""

import math

import numpy as np

import vzk_constants as C
import vzk_model as M
import vzk_pack as P
import vzk_store as ST


def close(a, b, tol=1e-12):
    return abs(a - b) <= tol


# --- H1: Preis 1, Woche 0 Aktionspreis 0,6, Verbrauch genau 1 Stück je Woche, Lagerkosten 0,1 je Stück und Woche auf den Bestand am Wochenende -----------
def _kosten_plan(k, T=10, p0=0.6, preg=1.0, h=0.1):
    bestand, kosten, kauf = 0, 0.0, []
    for w in range(T):
        preis = p0 if w == 0 else preg
        q = k if w == 0 else (1 if bestand == 0 else 0)
        kosten += preis * q
        bestand += q - 1
        kosten += h * bestand
        kauf.append(q)
    return kosten, kauf


def test_h1_aktion_bei_festem_verbrauch():
    kosten = {k: _kosten_plan(k)[0] for k in range(1, 11)}
    beste = min(kosten.values())
    assert close(kosten[4], 9.0) and close(kosten[5], 9.0)
    assert close(kosten[1], 9.6) and close(kosten[3], 9.1) and close(kosten[6], 9.1)
    assert close(beste, 9.0) and [k for k in kosten if close(kosten[k], beste)] == [4, 5]
    assert close(10 * 1.0 - beste, 1.0)                                  # Ersparnis 0,4 + 0,3 + 0,2 + 0,1
    kauf4, kauf1 = _kosten_plan(4)[1], _kosten_plan(1)[1]                # Gleichstand: kleinstes Ia
    assert kauf4[:6] == [4, 0, 0, 0, 1, 1] and kauf1[:6] == [1, 1, 1, 1, 1, 1]
    U = kauf4[0] - kauf1[0]
    loch = sum(kb - ka for ka, kb in zip(kauf4[1:], kauf1[1:]))
    assert U == 3 and loch == 3 and loch / U == 1.0                      # Abbau 100 % ist hier Konstruktion
    je_stueck = [0.6 + 0.1 * w for w in range(8)]
    assert [w for w, c in enumerate(je_stueck) if c < 1 - 1e-12] == [0, 1, 2, 3] and close(je_stueck[4], 1.0)


# --- H2: Wer nach dem Kauf mindestens 3 Stück hat, verbraucht 2 statt 1 -----------------------------------------------------------------------------
def _bilanz(plan, T=3):
    bestand, kauf, verbr = 0, [], []
    for w in range(T):
        q = plan(w, bestand)
        bestand += q
        c = min(2 if bestand >= 3 else 1, bestand)
        bestand -= c
        kauf.append(q)
        verbr.append(c)
    return kauf, verbr, bestand


def test_h2_bilanz_bei_reagierendem_verbrauch():
    kaufA, verbA, restA = _bilanz(lambda w, b: 3 if w == 0 else (1 if b == 0 else 0))
    kaufB, verbB, restB = _bilanz(lambda w, b: 1 if b == 0 else 0)
    assert kaufA == [3, 0, 1] and verbA == [2, 1, 1] and restA == 0
    assert kaufB == [1, 1, 1] and verbB == [1, 1, 1] and restB == 0
    U = kaufA[0] - kaufB[0]
    V = sum(kaufB[1:]) - sum(kaufA[1:])
    dverbr, drest = sum(verbA) - sum(verbB), restA - restB
    assert U == 2 and V == 1 and dverbr == 1 and drest == 0
    assert U == V + dverbr + drest
    assert V / U == 0.5                                                  # Abbau 50 % statt 100 %


# --- H3: Filiale, Einstandspreis 0,5 ------------------------------------------------------------------------------------------------------------------
def test_h3_filiale():
    gewinn_a, gewinn_b = 4 * (0.6 - 0.5), 4 * (1.0 - 0.5)
    assert close(gewinn_a, 0.4) and close(gewinn_b, 2.0) and close(gewinn_a - gewinn_b, -1.6)
    assert close(1.6 - 1.0, 0.1 * (0 + 1 + 2 + 3))                       # Differenz = Lagerkosten des Haushalts


# --- H4: Normalpackung 1 Stück, Großpackung 2 Stück, Haltbarkeit 2 Tage, Bedarf Poisson(1) ------------------------------------------------
def test_h4_grosspackung_von_hand_und_in_der_demo():
    e1 = math.exp(-1)
    p_c1 = e1 / (1 - e1) * e1
    ec2 = 2 - p_c1
    assert close(p_c1, math.exp(-2) / (1 - e1)) and close(ec2, 1.785903, 1e-6)
    rstar = 1 - (ec2 / 2) / 1.0
    assert close(rstar, math.exp(-2) / (2 * (1 - e1))) and close(rstar, 0.107048, 1e-6)
    tot = ec = 0.0
    for d1 in range(1, 61):
        w1 = e1 / math.factorial(d1) / (1 - e1)
        for d2 in range(61):
            w2 = e1 / math.factorial(d2)
            ec += w1 * w2 * min(2, d1 + d2)
            tot += w1 * w2
    assert close(tot, 1.0) and close(ec, ec2)                            # Aufzählung aller Bedarfspaare
    assert 2 * 0.88 / ec2 < 1.0 < 2 * 0.90 / ec2
    # dieselben Größen in der Demo
    assert close(P.erwartet_verbraucht(2, 1.0, 2), ec2, 1e-12) and close(P.erwartet_verbraucht(1, 1.0, 2), 1.0)
    assert close(P.mindestrabatt(1, 2, 1.0, 2), rstar, 1e-12)
    kn, kg = P.kosten_je_einheit(1, 2, 1.0, 2, 0.12)
    assert close(kn, 1.0) and close(kg, 0.9855, 1e-4)
    assert close(P.kosten_je_einheit(1, 2, 1.0, 2, 0.10)[1], 1.0079, 1e-4)


# --- H5: Nachfrage 100, in Woche 5 gleich 300, ohne Loch ----------------------------------------------------------------------------------------
def test_h5_prognose_und_bestellung_von_hand_und_in_der_demo():
    d = np.array([100.0] * 5 + [300.0] + [100.0] * 7)
    fc_ma = np.array([d[t - 4:t].mean() if t >= 4 else np.nan for t in range(len(d))])
    err = d[4:] - fc_ma[4:]
    assert err[0] == 0.0 and err[1] == 200.0
    assert all(close(e, -50.0) for e in err[2:6]) and all(close(e, 0.0) for e in err[6:])
    assert close(np.sum(err ** 2), 40000 + 4 * 2500) and close(math.sqrt(np.mean(err ** 2)) / d[4:].mean(), 0.6097, 1e-3)
    fc_cal = np.where(np.arange(len(d)) == 5, 300.0, 100.0)
    assert np.allclose(d - fc_cal, 0.0)

    def bestell(fc, L):
        return np.array([d[t - 1] + (L + 1) * (fc[t] - fc[t - 1]) for t in range(5, 13)])

    assert list(bestell(fc_ma, 1)) == [100.0, 400.0, 100.0, 100.0, 100.0, 0.0, 100.0, 100.0]
    assert list(bestell(fc_cal, 1)) == [500.0, -100.0, 100.0, 100.0, 100.0, 100.0, 100.0, 100.0]       # negativ: Regelartefakt
    # die Demo
    y = ST.prognose_ma(d, 4)
    assert np.allclose(y[4:], fc_ma[4:])
    assert close(ST.rmse_prozent(d, y, start=4), 100 * math.sqrt(50000 / 9) / d[4:].mean(), 1e-9)
    q = bestell(fc_ma, 1)
    assert close(ST.bestellverhaeltnis(d, y, 1, start=5), np.var(q, ddof=1) / np.var(d[5:], ddof=1), 1e-12)
    qc = bestell(fc_cal, 1)
    assert close(ST.bestellverhaeltnis(d, fc_cal, 1, start=5), np.var(qc, ddof=1) / np.var(d[5:], ddof=1), 1e-12)


# --- H6: ein Stück Bestand, Poisson(1) --------------------------------------------------------------------------------------------------------------
def test_h6_tabellen_des_haushaltsmodells():
    e1 = math.exp(-1)
    tb = M.tabellen(1.0, 0.0, 0.0, 14)
    assert close(tb["cons"][1], 1 - e1) and close(tb["short"][1], e1)
    assert close(tb["T"][1, 1], e1) and close(tb["T"][1, 0], 1 - e1)
    la1 = 1 * (1 + 1.0 * 1 / 14)
    tb2 = M.tabellen(1.0, 0.0, 1.0, 14)
    assert close(tb2["wish"][1], la1) and close(tb2["cons"][1], 1 - math.exp(-la1))
    tb3 = M.tabellen(1.0, 0.5, 0.0, 14)
    assert close(tb3["T"][1, 1], e1 * 0.5) and close(tb3["T"][1, 0], 1 - e1 * 0.5)
    assert close(tb["end"][2], 2 - tb["cons"][2]) and close(tb["cons"][2], (1 - e1) + (1 - e1 - e1))


def test_aktion_kauft_nie_weniger_als_regulaerer_preis():
    """Bei niedrigerem Preis ist das Kaufziel bei jedem Lager mindestens so hoch (Standardzelle, vier Lagerkosten)."""
    for h in C.HS_STANDARD:
        m = M.loesen(1.0, h, 0.0, 0.0, 0.05, 0.3)
        assert m["pol"].shape == (C.LAGER_STANDARD + 1, 2)
        assert (m["pol"][:, 1] >= m["pol"][:, 0]).all(), h
        assert (m["pol"][:, 0] >= np.arange(C.LAGER_STANDARD + 1)).all()        # nie weniger als das Lager
