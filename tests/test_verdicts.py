"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jede Schwelle der Art steht hier.

Ein Verdikt ist eine reine Funktion (Art, Text) und bekommt fertige Zahlen, nicht Zufalls-Seeds. Damit prüft der Test die Grenzen (U ≥ 0,05, r* > 0) und jede genannte Zahl
direkt."""

import vzk_evaluation as ev

HM0 = ev.Haushaltsmodell()                                   # ε = 0, vier Typen
HM1 = ev.Haushaltsmodell(eps=1.0)
ZERL0 = dict(verschiebung=92.6, mehrverbrauch=0.0, notkaeufe=7.4, verderb=0.0, rest=0.0)
ZERL1 = dict(verschiebung=67.4, mehrverbrauch=14.1, notkaeufe=18.5, verderb=0.0, rest=0.0)


def _a(hm=HM0, U=4.31, basis=0.869, abbau=(53.2, 79.7, 92.6), zerl=ZERL0, m52=3.99):
    return dict(hm=hm, U=U, basis=basis, abbau={4: abbau[0], 8: abbau[1], 26: abbau[2]}, zerl=zerl, minderkauf52=m52)


# --- Formatierung ----------------------------------------------------------------------------------------------------------------------------------------
def test_zahl_hat_dezimalkomma_minuszeichen_und_keine_negative_null():
    assert ev.zahl(4.3095) == "4,31".replace(".", ",") and ev.zahl(-1.5) == "−1,50"
    assert ev.zahl(-2e-14) == "0,00" and ev.zahl(0.0) == "0,00" and ev.zahl(float("nan")) == "–" and ev.zahl(float("inf")) == "–"
    assert ev.vorz(2.0) == "+2,00" and ev.vorz(-2.0) == "−2,00" and ev.vorz(1e-9) == "0,00"
    assert ev.prozent(92.62) == "92,6 %" and ev.prozent(float("nan")) == "–" and ev.kurz(0.25) == "0,25" and ev.kurz(1.0) == "1"


# --- E1 ------------------------------------------------------------------------------------------------------------------------------------------------
def test_loch_bei_festem_verbrauch_nennt_zahlen_und_konstruktion():
    art, text = ev.verdict_loch(_a())
    assert art == "info"
    assert "4,31 Stück je Haushalt" in text and "(496 % über der mittleren Wochenmenge 0,869)" in text
    assert "92,6 %" in text and "53,2 %" in text and "26 Wochen" in text and "nach 4 Wochen" in text
    assert "zum Teil Konstruktion" in text and "ε = 0" in text


def test_loch_bei_reagierendem_verbrauch_nennt_den_nichtmessung_hinweis():
    text = ev.verdict_loch(_a(hm=HM1, U=2.37, abbau=(64.1, 67.4, 67.4)))[1]
    assert "67,4 %" in text and "ε = 1" in text and "nicht gemessen" in text and "Konstruktion" not in text


def test_loch_schwelle_bei_005_ist_inklusive_und_darunter_gibt_es_keinen_anteil():
    assert "Abbau in Prozent von U wird nicht gezeigt" in ev.verdict_loch(_a(U=0.0499))[1]
    text = ev.verdict_loch(_a(U=0.05))[1]
    assert "nicht gezeigt" not in text and "0,05 Stück" in text
    assert ev.verdict_loch(_a(U=0.0499))[1].count("%") == 0 and "U = 0,050" in ev.verdict_loch(_a(U=0.0499))[1]


def test_loch_mit_typenauswahl_nennt_die_auswahl():
    hm = ev.Haushaltsmodell(mischung="vorrat")
    assert ev.verdict_loch(_a(hm=hm))[1].startswith("Nur Vorratshaushalte (Lagerkosten 0,01 und 0,03): ")


# --- E2 ------------------------------------------------------------------------------------------------------------------------------------------------
ZUFALL = dict(unter25=0.017)


def test_regler_bei_eps0_nennt_den_vergleichswert():
    art, text = ev.verdict_regler(_a(), _a(), ZUFALL)
    assert art == "info" and "92,6 %" in text and "7,4 %" in text and "Vergleichswert" in text and "Verderb" not in text


def test_regler_bei_eps1_nennt_posten_gegenfall_und_nichtmessung():
    a = _a(hm=HM1, U=2.37, zerl=ZERL1, m52=1.60)
    text = ev.verdict_regler(a, _a(), ZUFALL)[1]
    for teil in ("ε = 1", "67,4 %", "14,1 %", "18,5 %", "2,37 Stück", "(bei ε = 0: 4,31)", "1,60 Stück", "(bei ε = 0: 3,99)", "nicht gemessen", "Gegenfall", "ε = 2,5 bis 3,25", "1,7 %"):
        assert teil in text, teil


def test_regler_nennt_verderb_erst_ab_005():
    z = dict(ZERL1, verderb=0.04)
    assert "Verderb" not in ev.verdict_regler(_a(hm=HM1, U=2.37, zerl=z), _a(), ZUFALL)[1]
    z = dict(ZERL1, verderb=0.05)
    assert "0,1 % Verderb" in ev.verdict_regler(_a(hm=HM1, U=2.37, zerl=z), _a(), ZUFALL)[1]


def test_regler_ohne_mehrabsatz_zeigt_keine_zerlegung():
    text = ev.verdict_regler(_a(hm=ev.Haushaltsmodell(eps=3.0), U=0.02, zerl=dict.fromkeys(ZERL1, float("nan"))), _a(), ZUFALL)[1]
    assert "U = 0,020" in text and "bei ε = 0: 4,31" in text and "nan" not in text and "Zerlegung in Prozent von U hätte einen Nenner fast null" in text


# --- E3 ------------------------------------------------------------------------------------------------------------------------------------------------
def _g(haushalt=0.89, filiale=-1.07, einstand=0.6, umsatz=-0.5, netto=1.0):
    return dict(haushalt=haushalt, filiale=filiale, einstand=einstand, umsatz=umsatz, netto=netto)


GEGEN = dict(zeilen=16, nicht_negativ=1)


def test_gewinn_negativ_nennt_konstruktion_und_gegenfall():
    text = ev.verdict_gewinn(_g(), _a(), GEGEN)[1]
    assert "spart der Haushalt 0,89" in text and "die Filiale verliert 1,07" in text and "Einstandspreis 0,60" in text and "Konstruktion" in text
    assert "In den 16 Zeilen" in text and "in 1 Zeilen nicht negativ" in text


def test_gewinn_nicht_negativ_wird_so_genannt():
    text = ev.verdict_gewinn(_g(filiale=0.02), _a(), GEGEN)[1]
    assert "nicht negativ (+0,02)" in text and "verliert" not in text


def test_gewinn_genau_null_ist_nicht_negativ():
    assert "nicht negativ" in ev.verdict_gewinn(_g(filiale=0.0), _a(), GEGEN)[1].split("Gegenfall")[0]


def test_gewinn_ohne_mehrabsatz():
    text = ev.verdict_gewinn(_g(), _a(U=0.01), GEGEN)[1]
    assert "praktisch kein" in text and "0,010" in text


# --- E4 ------------------------------------------------------------------------------------------------------------------------------------------------
def _r(regel="ma4", **kw):
    r = dict(regel=regel, boden_regel="ma52" if regel == "kal" else regel, rmse=153.0, boden=4.8, verh1=2.58, verh1_ohne=2.51, kal_verh1=1.06, kal_neg1=True)
    r.update(kw)
    return r


def test_filiale_nennt_lauf_seed_fehler_boden_und_faktor():
    art, text = ev.verdict_filiale(_r(), 2026, 0.0)
    assert art == "info" and text.startswith("In diesem Lauf (Zufalls-Seed 2026; Regel: gleitendes Mittel der letzten 4 Wochen)")
    assert "153 %" in text and "4,8 %" in text and "das 32-Fache" in text and "2,58" in text and "2,51" in text and "nicht gemessen" not in text


def test_filiale_kalender_nennt_regelartefakt_und_negative_bestellung():
    text = ev.verdict_filiale(_r("kal", verh1=5.25), 7, 1.0)[1]
    assert "Regel: Regression auf den bekannten Aktionskalender" in text and "Regelartefakt, kein Peitscheneffekt" in text and "5,25" in text and "1,06" in text
    assert "mindestens eine Bestellung war dabei negativ" in text and "ε = 1" in text and "nicht gemessen" in text
    assert "keine Bestellung war negativ" in ev.verdict_filiale(_r("kal", kal_neg1=False), 7, 0.0)[1]


def test_filiale_ohne_boden_meldet_keinen_faktor():
    text = ev.verdict_filiale(_r(boden=float("nan")), 5, 3.0)[1]
    assert "kein Haushalt im Laden" in text and "nan" not in text and "-Fache" not in text


# --- E5 ------------------------------------------------------------------------------------------------------------------------------------------------
def _e(rstar, kn=1.2, kg=1.1, **kw):
    return dict(p=ev.Packung(**kw), rstar=rstar, kosten_normal=kn, kosten_gross=kg, rel=0.58, verschwendung_normal=0.2, verschwendung_gross=0.3)


def test_pack_nennt_r_star_kosten_und_wahl():
    art, text = ev.verdict_pack(_e(0.352, kn=1.165, kg=1.0))
    assert art == "info" and "r* = 35,2 %" in text and "1,165 (Normalpackung) gegen 1,000 (Großpackung)" in text and "die Großpackung lohnt" in text and "λH/m = 0,58" in text
    assert "die Großpackung lohnt nicht" in ev.verdict_pack(_e(0.352, kn=1.0, kg=1.165))[1]
    assert "beide kosten gleich viel" in ev.verdict_pack(_e(0.352, kn=1.0, kg=1.0))[1]


def test_pack_bei_r_star_nicht_positiv_wird_kein_mindestrabatt_verlangt():
    text = ev.verdict_pack(_e(-0.01))[1]
    assert "schon ohne Rabatt nicht teurer" in text and "Mindestrabatt" not in text
    assert "Mindestrabatt von r* = 0,0 %" in ev.verdict_pack(_e(1e-9))[1]


def test_pack_nennt_eps_nur_wenn_gesetzt():
    assert "nicht gemessen" not in ev.verdict_pack(_e(0.2))[1]
    assert "ε = 0,5" in ev.verdict_pack(_e(0.2, eps=0.5))[1] and "nicht gemessen" in ev.verdict_pack(_e(0.2, eps=0.5))[1]


# --- E6 ------------------------------------------------------------------------------------------------------------------------------------------------
def test_stueck_nennt_anteil_abbau_und_grenze():
    s = dict(g=2, fahrt="hart", U=1.06, U_basis=4.31, abbau=85.7, abbau_basis=92.6)
    text = ev.verdict_stueck(s, 0.0)[1]
    assert "harte Grenze von 2 Stück" in text and "25 % des Werts ohne Grenze" in text and "1,06 statt 4,31" in text and "85,7 %" in text and "92,6 %" in text
    assert "Hamsterkäufe" in text and "nicht gemessen" not in text
    mit = ev.verdict_stueck(dict(s, fahrt=0.1, U=3.8), 0.5)[1]
    assert "weiteren Fahrten zu je 0,10" in mit and "88 %" in mit and "ε (0,5)" in mit


def test_stueck_ohne_mehrabsatz_ohne_grenze():
    assert "praktisch keinen Mehrabsatz" in ev.verdict_stueck(dict(g=2, fahrt="hart", U=0.0, U_basis=0.01, abbau=float("nan"), abbau_basis=float("nan")), 0.0)[1]


# --- Kernfragen ------------------------------------------------------------------------------------------------------------------------------------
def test_kernantworten():
    assert "92,6 % nach 26 Wochen, 79,7 % nach 8 und 53,2 % nach 4 Wochen" in ev.kern_loch(_a())[1]
    assert "Praktisch nichts" in ev.kern_loch(_a(U=0.0))[1]
    text = ev.kern_rest(_a(hm=HM1, zerl=ZERL1))[1]
    assert "Verschiebung 67,4 %, Mehrverbrauch 14,1 %, weniger Notkäufe 18,5 %, Verderb 0,0 %, Restbestand 0,0 %" in text
    assert "keine Zerlegung" in ev.kern_rest(_a(U=0.01))[1]
    assert "spart der Haushalt 0,89" in ev.kern_gewinn(_g())[1] and "−1,07" in ev.kern_gewinn(_g())[1]
