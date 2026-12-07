"""Rechnet die fünf gefrorenen Tabellen der Demo mit demselben Code wie die App (Aufruf über tools/vzk_make_tabellen.py).

Jede Funktion gibt ein JSON-fähiges Wörterbuch zurück: {"parameter": ..., Zeilen}. Gerechnet wird exakt (Haushaltsmodell) oder mit SplitMix64 (Filiale, Raster).
Alle Zahlen sind Modellannahmen (erfundene Parameter), keine Handelsdaten."""

from __future__ import annotations

import numpy as np

import vzk_constants as C
import vzk_model as M
import vzk_pack as P
import vzk_rng as R
import vzk_store as ST

DATEIEN = C.DATEIEN
RASTER_SIGMA, RASTER_Q, RASTER_DELTA = (0.0, 0.1), (0.05, 0.2), (0.1, 0.3, 0.5)
RASTER_EPS = (0.0, 0.25, 0.5, 1.0, 2.0)
SCHWELLE_ZELLEN = ((0.0, 0.05, 0.3), (0.1, 0.05, 0.3), (0.0, 0.2, 0.3), (0.1, 0.2, 0.3))     # (σ, q, δ)
SCHWELLE_EPS = tuple(float(x) for x in np.arange(0, 8.01, 0.25))
ZUFALL_ANZAHL, ZUFALL_SEED = 300, 2026
LAGER_BREIT_ANZAHL = 80
SZENARIEN = (
    ("basis", "Basisszenario (ε 0)", dict(sigma=0.0, eps=0.0, q=0.1, delta=0.3)),
    ("eps1", "Verbrauch reagiert (ε 1)", dict(sigma=0.0, eps=1.0, q=0.1, delta=0.3)),
    ("verderb", "Verderb 0,1 und ε 0,5", dict(sigma=0.1, eps=0.5, q=0.1, delta=0.3)),
    ("haeufig", "häufige Aktionen (q 0,25)", dict(sigma=0.0, eps=0.0, q=0.25, delta=0.3)),
)


def _zeile(mi: dict, **kopf) -> dict:
    z = M.zerlegung(mi)
    return dict(**kopf, U=mi["U"], basis=mi["basis"], abbau4=M.abbau(mi, 4), abbau8=M.abbau(mi, 8), abbau26=M.abbau(mi, 26), **z)


def tab_abbau() -> dict:
    raster = []
    for sigma in RASTER_SIGMA:
        for q in RASTER_Q:
            for delta in RASTER_DELTA:
                for eps in RASTER_EPS:
                    mi, _ = M.zelle(sigma, eps, q, delta)
                    raster.append(_zeile(mi, sigma=sigma, q=q, delta=delta, eps=eps))
    schwelle = []
    for sigma, q, delta in SCHWELLE_ZELLEN:
        reihe = []
        for eps in SCHWELLE_EPS:
            mi, _ = M.zelle(sigma, eps, q, delta)
            ab = M.abbau(mi, 26)
            reihe.append([eps, None if ab != ab else ab, mi["U"]])      # ohne Mehrabsatz gibt es keinen Abbau (JSON: null statt NaN)
        schwelle.append(dict(sigma=sigma, q=q, delta=delta, reihe=reihe))
    # Wochenprofil der Standardzelle, Bilanz je Horizont, Zeit bis zum Abbau
    profil = []
    for eps in (0.0, 0.5, 1.0, 2.0):
        mi, _ = M.zelle(0.0, eps, 0.05, 0.3, W=52)
        c = mi["cum"]
        wochen = [int(np.argmax(c >= x * c[-1])) + 1 for x in (0.5, 0.9, 0.99)]
        profil.append(dict(eps=eps, U=mi["U"], minderkauf=[float(-x) for x in mi["dbuy"][1:13]], regulaer=[float(x) for x in mi["buy_b"][1:13]],
                           minderkauf_52=float(c[-1]), wochen_50_90_99=wochen))
    horizonte = []
    for eps in (0.0, 1.0):
        mi, _ = M.zelle(0.0, eps, 0.05, 0.3, W=52)
        for W in (2, 4, 8, 13, 26, 52):
            horizonte.append(dict(eps=eps, W=W, **M.zerlegung(mi, W)))
    wochen_verderb = []
    for sigma in (0.0, 0.1):
        for eps in (0.0, 0.5, 1.0, 2.0):
            mi, _ = M.zelle(sigma, eps, 0.05, 0.3, W=52)
            c = mi["cum"]
            wochen_verderb.append(dict(sigma=sigma, eps=eps, wochen_50_90_99=[int(np.argmax(c >= x * c[-1])) + 1 for x in (0.5, 0.9, 0.99)], minderkauf_52=float(c[-1])))
    typen = []
    for eps in (0.0, 0.5, 1.0):
        mi, je = M.zelle(0.0, eps, 0.05, 0.3)
        for p in je:
            typen.append(dict(eps=eps, h=p["h"], U=p["U"], abbau26=M.prozent(float(p["cum"][25]), p["U"]), mehrverbrauch=M.prozent(float(p["kum_wish"][C.W_HORIZONT]), p["U"]),
                              kaufziel=p["kaufziel"]))
    # Lagergrenze 14 gegen 28 beim Typ mit den niedrigsten Lagerkosten
    lager16 = []
    for sigma in (0.0, 0.1):
        for q in (0.05, 0.2):
            for delta in (0.3, 0.5):
                for eps in (0.0, 0.5):
                    zeile = dict(sigma=sigma, q=q, delta=delta, eps=eps)
                    for imax in (14, 28):
                        m = M.loesen(1.0, 0.01, sigma, eps, q, delta, imax)
                        zeile[f"kaufziel_{imax}"] = int(m["pol"][0, 1])
                        zeile[f"U_{imax}"] = M.ereignisstudie(m)["U"]
                    lager16.append(zeile)
    gen = R.SplitMix64(ZUFALL_SEED + 1)
    lager_breit = []
    for _ in range(LAGER_BREIT_ANZAHL):
        sigma, q, delta, eps, lam = (0.05 * gen.random(), 0.02 + 0.18 * gen.random(), 0.2 + 0.5 * gen.random(), 0.5 * gen.random(), 0.5 + 2.5 * gen.random())
        zeile = dict(sigma=sigma, q=q, delta=delta, eps=eps, lam=lam)
        for imax in (14, 28):
            m = M.loesen(lam, 0.01, sigma, eps, q, delta, imax)
            zeile[f"kaufziel_{imax}"] = int(m["pol"][0, 1])
            zeile[f"U_{imax}"] = M.ereignisstudie(m)["U"]
        lager_breit.append(zeile)
    # Haushalt gegen Filiale (gleiche Basis: Wochen 0 bis 26, nicht abgezinst, Preiseinheiten je Haushalt)
    gewinn = []
    for sigma in (0.0, 0.1):
        for delta in (0.1, 0.3):
            for eps in (0.0, 0.5, 1.0, 2.0):
                mi, _ = M.zelle(sigma, eps, 0.05, delta)
                hz = M.horizont(mi)
                gewinn.append(dict(sigma=sigma, delta=delta, eps=eps, U=mi["U"], ersparnis=hz["ersparnis"], ersparnis_abgezinst=hz["ersparnis_abgezinst"],
                                   umsatz=hz["dcash"], netto=hz["net"]))
    return dict(parameter=dict(typen_h=list(C.HS_STANDARD), lagergrenze=C.LAGER_STANDARD, horizont=C.W_HORIZONT, lam=1.0, beschreibung="exakt, kein Zufall"),
                raster=raster, schwelle=schwelle, profil=profil, horizonte=horizonte, wochen_verderb=wochen_verderb, typen=typen, lager16=lager16,
                lager_breit=lager_breit, gewinn=gewinn)


def zufall_markt(gen: R.SplitMix64) -> dict:
    """Ein Parametersatz des Zufallsrasters (kein Markt): σ ~ U(0; 0,15), q ~ U(0,03; 0,3), δ ~ U(0,1; 0,5), ε ~ U(0; 1,5), λ ~ U(0,5; 2), vier Lagerkostenwerte log-gleichverteilt (0,01 bis 0,3)."""
    sigma = 0.15 * gen.random()
    q = 0.03 + 0.27 * gen.random()
    delta = 0.1 + 0.4 * gen.random()
    eps = 1.5 * gen.random()
    lam = 0.5 + 1.5 * gen.random()
    hs = sorted(float(np.exp(np.log(0.01) + (np.log(0.3) - np.log(0.01)) * gen.random())) for _ in range(4))
    return dict(sigma=sigma, q=q, delta=delta, eps=eps, lam=lam, hs=hs)


def tab_zufall() -> dict:
    gen = R.SplitMix64(ZUFALL_SEED)
    maerkte = []
    for _ in range(ZUFALL_ANZAHL):
        mk = zufall_markt(gen)
        mi, _ = M.zelle(mk["sigma"], mk["eps"], mk["q"], mk["delta"], lam=mk["lam"], hs=mk["hs"])
        a4, a26 = M.abbau(mi, 4), M.abbau(mi, 26)
        mk.update(U=mi["U"], abbau4=None if a4 != a4 else a4, abbau26=None if a26 != a26 else a26, basis=mi["basis"])      # ohne Mehrabsatz: null statt NaN
        maerkte.append(mk)
    return dict(parameter=dict(zufalls_seed=ZUFALL_SEED, anzahl=ZUFALL_ANZAHL, horizont=C.W_HORIZONT,
                               beschreibung="σ~U(0; 0,15), q~U(0,03; 0,3), δ~U(0,1; 0,5), ε~U(0; 1,5), λ~U(0,5; 2), vier Lagerkosten log-gleichverteilt 0,01 bis 0,3"),
                maerkte=maerkte)


def _mw(x) -> list:
    x = np.asarray(x, float)
    return [float(x.mean()), float(x.std(ddof=1) / np.sqrt(len(x)))]


def tab_filiale() -> dict:
    szenarien = []
    for key, name, par in SZENARIEN:
        mods = ST.modelle(par["sigma"], par["eps"], par["q"], par["delta"])
        # Abstimmung der Regeln auf getrennten Zufalls-Seeds (nicht auf den bewerteten)
        abst_laeufe = [ST.simulieren(mods, s) for s in C.SEEDS_ABSTIMMUNG]
        kandidaten = {
            "MA": [("ma", dict(p=p)) for p in (2, 3, 4, 6, 8, 13, 26, 52)],
            "ES": [("es", dict(a=a)) for a in (0.05, 0.1, 0.2, 0.3, 0.5)],
            "KAL": [("kal", dict(k=k, g=g)) for k in (52, 104, 208) for g in (0, 1, 2, 4, 6)],
        }
        abstimmung = {}
        for fam, cand in kandidaten.items():
            res = []
            for art, pa in cand:
                fehler = []
                for d, pr in abst_laeufe:
                    y = ST.prognose_ma(d, pa["p"]) if art == "ma" else ST.prognose_es(d, pa["a"]) if art == "es" else ST.prognose_kal(d, pr, pa["k"], pa["g"])
                    fehler.append(ST.rmse_prozent(d, y))
                res.append((float(np.mean(fehler)), art, pa))
            res.sort(key=lambda x: x[0])
            fest = {"MA": ("ma", dict(p=C.MA_LANG)), "ES": ("es", dict(a=C.ES_ALPHA)), "KAL": ("kal", dict(k=C.KAL_FENSTER, g=C.KAL_FOLGEWOCHEN))}[fam]
            rf = next(r for r in res if r[1] == fest[0] and r[2] == fest[1])
            abstimmung[fam] = dict(beste=res[0][2], rmse_beste=res[0][0], rmse_fest=rf[0], fest=fest[1])
        # Bewertung auf den Zufalls-Seeds 7000 bis 7019
        sammel = {r: dict(rmse=[], boden=[], v1=[], v2=[], v1_ohne=[], v2_ohne=[], kv1=[], kv2=[], kneg=0) for r in C.REGELN}
        cv_mit, cv_ohne, m_mit, m_ohne = [], [], [], []
        for s in C.SEEDS_BEWERTUNG:
            d, pr = ST.simulieren(mods, s, True)
            d0, pr0 = ST.simulieren(mods, s, False)
            cv_mit.append(d[C.AUSWERTUNG_AB:].std(ddof=1) / d[C.AUSWERTUNG_AB:].mean())
            cv_ohne.append(d0[C.AUSWERTUNG_AB:].std(ddof=1) / d0[C.AUSWERTUNG_AB:].mean())
            m_mit.append(d[C.AUSWERTUNG_AB:].mean())
            m_ohne.append(d0[C.AUSWERTUNG_AB:].mean())
            for regel in C.REGELN:
                y = ST.prognose(regel, d, pr)
                y0 = ST.prognose("ma52" if regel == "kal" else regel, d0, pr0)
                a = sammel[regel]
                a["rmse"].append(ST.rmse_prozent(d, y))
                a["boden"].append(ST.rmse_prozent(d0, y0))
                a["v1"].append(ST.bestellverhaeltnis(d, y, 1))
                a["v2"].append(ST.bestellverhaeltnis(d, y, 2))
                a["v1_ohne"].append(ST.bestellverhaeltnis(d0, y0, 1))
                a["v2_ohne"].append(ST.bestellverhaeltnis(d0, y0, 2))
                if regel == "kal":
                    v1, n1 = ST.bestellverhaeltnis_kalender(d, pr, 1)
                    v2, _ = ST.bestellverhaeltnis_kalender(d, pr, 2)
                    a["kv1"].append(v1)
                    a["kv2"].append(v2)
                    a["kneg"] += int(n1)
        regeln = {}
        for regel, a in sammel.items():
            regeln[regel] = dict(rmse=_mw(a["rmse"]), boden=_mw(a["boden"]), verh1=_mw(a["v1"]), verh2=_mw(a["v2"]), verh1_ohne=_mw(a["v1_ohne"]),
                                 verh2_ohne=_mw(a["v2_ohne"]))
            if regel == "kal":
                regeln[regel].update(kal_verh1=_mw(a["kv1"]), kal_verh2=_mw(a["kv2"]), kal_negativ=a["kneg"])
        szenarien.append(dict(key=key, name=name, **par, abstimmung=abstimmung, regeln=regeln, cv_mit=_mw(cv_mit), cv_ohne=_mw(cv_ohne), mittel_mit=_mw(m_mit),
                              mittel_ohne=_mw(m_ohne)))
    return dict(parameter=dict(haushalte=C.HAUSHALTE, wochen=C.WOCHEN, einschwing=C.EINSCHWING, auswertung_ab=C.AUSWERTUNG_AB, laeufe=C.LAEUFE_TABELLE,
                               seeds_abstimmung=list(C.SEEDS_ABSTIMMUNG), seeds_bewertung=[C.SEEDS_BEWERTUNG[0], C.SEEDS_BEWERTUNG[-1]],
                               regeln=dict(ma_lang=C.MA_LANG, es_alpha=C.ES_ALPHA, kal_fenster=C.KAL_FENSTER, kal_folgewochen=C.KAL_FOLGEWOCHEN)),
                szenarien=szenarien)


GRUND_LAMBDA = tuple(0.25 * k for k in range(1, 17))                     # 0,25 bis 4
GRUND_M, GRUND_H = tuple(range(2, 25)), tuple(range(2, 41))


def tab_grosspackung() -> dict:
    breiten = {}
    for name in P.BREITEN:
        f = P.raster_faelle(name)
        breiten[name] = P.zaehlung(f, P.raster_auswerten(f))
    rtab = []
    for lam, H in ((0.25, 14), (0.5, 7), (0.5, 14), (0.5, 30), (1.0, 7), (1.0, 14), (2.0, 7)):
        rtab.append(dict(lam=lam, H=H, rstar=[P.mindestrabatt(4, 12, lam, H, e) for e in C.PK_EPS_WERTE]))
    # Gitter: Normalpackung 1 Stück, Großpackung m = 2..24, λ 0,25..4, H 2..40; Eps = 0
    ec1 = {(lam, H): P.erwartet_verbraucht(1, lam, H) for lam in GRUND_LAMBDA for H in GRUND_H}
    klassen = [(1.0, 1.25), (1.25, 1.5), (1.5, 2.0), (2.0, 1e9)]
    beste = {k: dict(rstar=-1.0) for k in klassen}
    zahl = {k: 0 for k in klassen}
    ueber5 = {k: 0 for k in klassen}
    for m in GRUND_M:
        for lam in GRUND_LAMBDA:
            for H in GRUND_H:
                rel = lam * H / m
                kl = next((k for k in klassen if k[0] <= rel < k[1]), None)
                if kl is None:
                    continue
                rs = 1.0 - (P.erwartet_verbraucht(m, lam, H) / m) / ec1[(lam, H)]
                zahl[kl] += 1
                ueber5[kl] += int(rs > 0.05)
                if rs > beste[kl]["rstar"]:
                    beste[kl] = dict(rstar=float(rs), m=m, lam=lam, H=H, rel=rel)
    gitter = [dict(von=k[0], bis=k[1] if k[1] < 1e8 else None, punkte=zahl[k], ueber_5_prozent=ueber5[k], groesstes=beste[k]) for k in klassen]
    sims = []
    for (m, lam, H, eps) in ((12, 0.5, 14, 0.5), (12, 0.5, 14, 1.0), (4, 1.0, 14, 1.0), (12, 0.25, 30, 2.0)):
        ex = P.erwartet_verbraucht(m, lam, H, eps)
        mc, se = P.erwartet_verbraucht_simulation(m, lam, H, eps, 200000, 9)
        sims.append(dict(m=m, lam=lam, H=H, eps=eps, exakt=ex, simulation=mc, se=se))
    return dict(parameter=dict(raster_faelle=6000, zufalls_seed=61, breiten={k: list(v) for k, v in P.BREITEN.items()}, rabatte=list(P.RABATTE_RASTER),
                               gitter=dict(m=[GRUND_M[0], GRUND_M[-1]], H=[GRUND_H[0], GRUND_H[-1]], lam=[GRUND_LAMBDA[0], GRUND_LAMBDA[-1]], normalpackung=1)),
                breiten=breiten, r_tabelle=rtab, gitter=gitter, simulationen=sims)


def tab_stueckgrenze() -> dict:
    zeilen = []
    for eps in (0.0, 0.5):
        basis, je = M.zelle(0.0, eps, 0.05, 0.3)
        zeilen.append(dict(eps=eps, g=None, fahrt=None, U=basis["U"], abbau26=M.abbau(basis, 26), kaufziele=[p["kaufziel"] for p in je]))
        for g in (6, 4, 2, 1):
            for fahrt in C.CAP_FAHRT:
                mi, je = M.zelle(0.0, eps, 0.05, 0.3, g=g, fahrt=fahrt)
                zeilen.append(dict(eps=eps, g=g, fahrt=fahrt, U=mi["U"], abbau26=M.abbau(mi, 26), kaufziele=[p["kaufziel"] for p in je]))
    return dict(parameter=dict(sigma=0.0, q=0.05, delta=0.3, typen_h=list(C.HS_STANDARD), beschreibung="exakt, kein Zufall"), zeilen=zeilen)


BAUER = {"abbau": tab_abbau, "zufall": tab_zufall, "filiale": tab_filiale, "grosspackung": tab_grosspackung, "stueckgrenze": tab_stueckgrenze}
