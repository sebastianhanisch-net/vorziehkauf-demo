"""Haushaltsmodell „Vorrat zu Hause unter Aktionen“: Tabellen, beste Politik, Ereignisstudie und Bilanz.

Modell (alle Zahlen erfunden, keine Handelsdaten):
* Wochentakt. Preis regulär 1; mit Wahrscheinlichkeit q je Woche gilt der Aktionspreis 1 − δ (unabhängig je Woche, für alle Haushalte gleich).
* Haushalt: Bestand I zu Wochenbeginn, Kauf bis Ia (I ≤ Ia ≤ Lagergrenze), Kosten Preis · (Ia − I).
* Verbrauchswunsch C ~ Poisson(λ · (1 + ε · Ia / 14)); 14 ist fest (auch bei Lagergrenze 28). ε = 0: fester Verbrauch.
* Aus dem Vorrat gedeckt wird min(C, Ia). Der Rest C − Ia ist Fehlmenge: Notkauf außerhalb der Filiale zu 1,5 je Stück (kein Absatz der Filiale).
* Lagerkosten h je Stück und Woche auf den Bestand nach dem Verbrauch (vor dem Verderb). Jedes übrige Stück verdirbt mit Wahrscheinlichkeit σ.
* Abzinsung 0,99 je Woche; die Politik maximiert den erwarteten abgezinsten Nutzen (minimiert die Kosten) über unendlich viele Wochen.
Die Ereignisstudie vergleicht Woche 0 mit Aktion (A) gegen Woche 0 regulär (B); danach laufen die Preise zufällig wie sonst (exakte Verteilungsfortschreibung).
Die Bilanz „Nettomehrkauf = Mehrverbrauch an gedecktem Bedarf + Verderb + Restbestand“ gilt in jeder Zelle exakt."""

from __future__ import annotations

import numpy as np
from scipy.stats import binom, poisson

import vzk_constants as C


def tabellen(lam: float, sigma: float, eps: float, imax: int = C.LAGER_STANDARD) -> dict:
    """Tabellen je Bestand nach dem Kauf Ia = 0..imax: Übergang T[Ia, I'] auf den Bestand der nächsten Woche, gedeckter Verbrauch E min(C, Ia),
    Verbrauchswunsch E C, Fehlmenge, erwarteter Bestand nach dem Verbrauch E[J]. Gedeckter Verbrauch als Summe der P(C > k), k < Ia (ohne Abschneiden von C)."""
    n = imax + 1
    T = np.zeros((n, n))
    cons = np.zeros(n)
    wish = np.zeros(n)
    B = np.zeros((n, n))                                # B[j, i2]: von j Stück am Wochenende überleben i2
    for j in range(n):
        B[j, : j + 1] = binom.pmf(np.arange(j + 1), j, 1 - sigma)
    for Ia in range(n):
        la = lam * (1 + eps * Ia / C.IREF)
        wish[Ia] = la
        cons[Ia] = poisson.sf(np.arange(Ia), la).sum()
        pj = np.zeros(n)                               # Verteilung des Bestands nach dem Verbrauch, J = max(Ia - C, 0)
        for j in range(1, Ia + 1):
            pj[j] = poisson.pmf(Ia - j, la)
        pj[0] = poisson.sf(Ia - 1, la) if Ia >= 1 else 1.0
        T[Ia] = pj @ B
    return dict(T=T, cons=cons, wish=wish, short=wish - cons, end=np.arange(n) - cons, imax=imax)


def loesen(lam: float, h: float, sigma: float, eps: float, q: float, delta: float, imax: int = C.LAGER_STANDARD, tab: dict | None = None,
           tol: float = 1e-13, g: int | None = None, fahrt: float | str | None = None) -> dict:
    """Beste Politik per Wertiteration. Gleichstand: kleinstes Ia innerhalb von 1e-9 des Maximums. pol[I, p]: Kaufziel bei Bestand I, Preiszustand p (0 regulär, 1 Aktion).
    Stückgrenze (nur Ansicht „Stückgrenze“): `g` Stück je Fahrt; `fahrt` = "hart": nur eine Fahrt je Woche; eine Zahl: jede weitere Fahrt kostet so viel."""
    tb = tab if tab is not None else tabellen(lam, sigma, eps, imax)
    n = imax + 1
    preise = np.array([1.0, 1.0 - delta])
    pp = np.array([1 - q, q])
    r = -h * tb["end"] - C.FEHLMENGE * tb["short"]     # Ertrag nach dem Kauf je Kaufziel Ia
    I = np.arange(n)
    kauf = I[None, :] - I[:, None]
    ok = kauf >= 0
    zusatz = np.zeros((n, n))                          # Kosten weiterer Fahrten
    if g is not None:
        fahrten = np.where(kauf > 0, np.ceil(np.maximum(kauf, 0) / g), 0)
        if fahrt == "hart":
            ok = ok & (fahrten <= 1)
        else:
            zusatz = float(fahrt) * np.maximum(fahrten - 1, 0)
    V = np.zeros((n, 2))
    for _ in range(200000):
        Wv = r + C.BETA * (tb["T"] @ (V @ pp))
        Vn = np.empty_like(V)
        for p in range(2):
            Vn[:, p] = np.where(ok, -preise[p] * kauf - zusatz + Wv[None, :], -np.inf).max(axis=1)
        d = np.abs(Vn - V).max()
        V = Vn
        if d < tol:
            break
    Wv = r + C.BETA * (tb["T"] @ (V @ pp))
    pol = np.zeros((n, 2), int)
    for p in range(2):
        M = np.where(ok, -preise[p] * kauf - zusatz + Wv[None, :], -np.inf)
        pol[:, p] = (M >= M.max(axis=1, keepdims=True) - 1e-9).argmax(axis=1)      # erste Spalte = kleinstes Ia
    return dict(tab=tb, pol=pol, V=V, r=r, pp=pp, preise=preise, imax=imax, h=h, sigma=sigma, params=(lam, h, sigma, eps, q, delta))


def stationaer(m: dict) -> np.ndarray:
    """Stationäre Verteilung des Bestands zu Wochenbeginn bei zufälligem Preis (lineares System)."""
    n = m["imax"] + 1
    P = sum(m["pp"][p] * m["tab"]["T"][m["pol"][:, p]] for p in range(2))
    A = np.vstack([P.T - np.eye(n), np.ones(n)])
    b = np.zeros(n + 1)
    b[-1] = 1.0
    x = np.clip(np.linalg.lstsq(A, b, rcond=None)[0], 0.0, None)
    return x / x.sum()


def wochengroessen(m: dict, p: int) -> dict:
    """Erwartete Größen je Bestand I zu Wochenbeginn, wenn in dieser Woche der Preiszustand p gilt."""
    tb, pol = m["tab"], m["pol"]
    I = np.arange(m["imax"] + 1)
    Ia = pol[:, p]
    kauf = (Ia - I).astype(float)
    return dict(buy=kauf, cash=m["preise"][p] * kauf, wish=tb["wish"][Ia], cons=tb["cons"][Ia], short=tb["short"][Ia],
                spoil=m["sigma"] * tb["end"][Ia], hcost=m["h"] * tb["end"][Ia] + C.FEHLMENGE * tb["short"][Ia], P=tb["T"][Ia])


def ereignisstudie(m: dict, W: int = C.W_HORIZONT) -> dict:
    """Exakte Ereignisstudie über die Wochen 0..W je Haushalt (Verteilungsfortschreibung ab der stationären Verteilung).
    U = Mehrabsatz der Aktionswoche. Alle Größen gibt es kumuliert für jeden Horizont w ≤ W (Wochen 0..w): `kum[k][w]` = Summe der Differenz (A − B) der Größe k,
    `kum_end[w]` = Differenz des Bestands zu Beginn der Woche w + 1, `kum_net[w]` = Nettomehrkauf; `cum[w − 1]` = Minderkauf in den Wochen 1..w (Verschiebung)."""
    n = m["imax"] + 1
    pp = m["pp"]
    mu = stationaer(m)
    vec = [wochengroessen(m, p) for p in range(2)]
    schluessel = ("buy", "cash", "wish", "cons", "short", "spoil", "hcost")

    def lauf(erstes):
        dist = mu.copy()
        out = {k: [] for k in schluessel}
        out["stock_next"] = []
        for w in range(W + 1):
            ps = [(erstes, 1.0)] if w == 0 else [(0, pp[0]), (1, pp[1])]
            neu = np.zeros(n)
            acc = dict.fromkeys(schluessel, 0.0)
            for p, gew in ps:
                for k in schluessel:
                    acc[k] += gew * float(dist @ vec[p][k])
                neu += gew * (dist @ vec[p]["P"])
            for k in schluessel:
                out[k].append(acc[k])
            out["stock_next"].append(float(neu @ np.arange(n)))
            dist = neu
        return {k: np.array(v) for k, v in out.items()}

    A, B = lauf(1), lauf(0)
    dbuy = A["buy"] - B["buy"]
    kum = {k: np.cumsum(A[k] - B[k]) for k in ("cons", "wish", "short", "spoil", "cash", "hcost")}
    kum_end = A["stock_next"] - B["stock_next"]
    kum_net = np.cumsum(dbuy)
    kosten = (A["cash"] + A["hcost"]) - (B["cash"] + B["hcost"])
    wochen = np.arange(W + 1)
    return dict(U=float(dbuy[0]), dbuy=dbuy, A=A, B=B, cum=np.cumsum(-dbuy[1:]), kum=kum, kum_end=kum_end, kum_net=kum_net,
                bilanz_fehler=float(np.abs(kum_net - (kum["cons"] + kum["spoil"] + kum_end)).max()),
                basis=float(mu @ (pp[0] * vec[0]["buy"] + pp[1] * vec[1]["buy"])), kum_ersparnis=-np.cumsum(kosten),
                kum_ersparnis_abgezinst=-np.cumsum(kosten * C.BETA ** wochen), kaufziel_aktion=int(m["pol"][0, 1]), mu=mu)


def gewichte(mischung: str) -> np.ndarray:
    w = np.asarray(C.TYP_MISCHUNGEN[mischung], float)
    return w / w.sum()


_SERIEN = ("cum", "dbuy", "buy_a", "buy_b", "kum_wish", "kum_short", "kum_cons", "kum_spoil", "kum_cash", "kum_end", "kum_net", "kum_ersparnis",
           "kum_ersparnis_abgezinst")


def zelle(sigma: float, eps: float, q: float, delta: float, imax: int = C.LAGER_STANDARD, lam: float = 1.0, hs=C.HS_STANDARD,
          gew=None, W: int = C.W_HORIZONT, g: int | None = None, fahrt: float | str | None = None) -> tuple[dict, list[dict]]:
    """Mittel über die Haushaltstypen (Gewichte `gew`, Voreinstellung gleiche Anteile); Rückgabe (Mittel, Liste je Typ). Zähleinheit: Stück je Haushalt.
    Das Mittel enthält die kumulierten Reihen (Wochen 0..W); `horizont(mittel, w)` liest die Bilanz für einen Horizont w ≤ W."""
    hs = tuple(hs)
    gw_alle = np.full(len(hs), 1 / len(hs)) if gew is None else np.asarray(gew, float)
    tab = tabellen(lam, sigma, eps, imax)
    je_typ = []
    for h, gw in zip(hs, gw_alle):
        if gw <= 0:
            continue
        m = loesen(lam, h, sigma, eps, q, delta, imax, tab=tab, g=g, fahrt=fahrt)
        ev = ereignisstudie(m, W)
        je_typ.append(dict(h=h, gewicht=float(gw), U=ev["U"], basis=ev["basis"], bil=ev["bilanz_fehler"], kaufziel=ev["kaufziel_aktion"], cum=ev["cum"],
                           dbuy=ev["dbuy"], buy_a=ev["A"]["buy"], buy_b=ev["B"]["buy"], kum_wish=ev["kum"]["wish"], kum_short=ev["kum"]["short"],
                           kum_cons=ev["kum"]["cons"], kum_spoil=ev["kum"]["spoil"], kum_cash=ev["kum"]["cash"], kum_end=ev["kum_end"], kum_net=ev["kum_net"],
                           kum_ersparnis=ev["kum_ersparnis"], kum_ersparnis_abgezinst=ev["kum_ersparnis_abgezinst"]))
    gs = np.array([p["gewicht"] for p in je_typ])
    gs = gs / gs.sum()
    mittel = {k: float(sum(x * p[k] for x, p in zip(gs, je_typ))) for k in ("U", "basis")}
    for k in _SERIEN:
        mittel[k] = sum(x * np.asarray(p[k]) for x, p in zip(gs, je_typ))
    mittel["bil"] = max(p["bil"] for p in je_typ)
    mittel["W"] = W
    return mittel, je_typ


def horizont(mittel: dict, w: int = C.W_HORIZONT) -> dict:
    """Die Größen der Bilanz über die Wochen 0..w (w ≤ W der Rechnung): U (Mehrabsatz der Aktionswoche), V (Minderkauf der Wochen 1..w), Verbrauchswunsch,
    Fehlmenge, Verderb, Umsatz (cash), Restbestand (end), Nettomehrkauf und die Ersparnis des Haushalts (nicht abgezinst und abgezinst)."""
    return dict(U=mittel["U"], V=float(mittel["cum"][w - 1]), dwish=float(mittel["kum_wish"][w]), dshort=float(mittel["kum_short"][w]),
                dcons=float(mittel["kum_cons"][w]), dspoil=float(mittel["kum_spoil"][w]), dcash=float(mittel["kum_cash"][w]), dend=float(mittel["kum_end"][w]),
                net=float(mittel["kum_net"][w]), ersparnis=float(mittel["kum_ersparnis"][w]), ersparnis_abgezinst=float(mittel["kum_ersparnis_abgezinst"][w]))


def prozent(x: float, U: float) -> float:
    """Anteil x am Mehrabsatz U in Prozent; ohne Mehrabsatz (U praktisch 0) gibt es keinen Anteil (nan)."""
    return 100.0 * x / U if U > 1e-12 else float("nan")


def zerlegung(mittel: dict, w: int = C.W_HORIZONT) -> dict:
    """Zerlegung des Mehrabsatzes U in Prozent von U (exakte Bilanz über die Wochen 0..w): Verschiebung (Minderkauf), Mehrverbrauch (Verbrauchswunsch),
    weniger Notkäufe, Verderb, Restbestand. Die fünf Posten ergeben 100 %."""
    hz = horizont(mittel, w)
    U = hz["U"]
    return dict(verschiebung=prozent(hz["V"], U), mehrverbrauch=prozent(hz["dwish"], U), notkaeufe=prozent(-hz["dshort"], U),
                verderb=prozent(hz["dspoil"], U), rest=prozent(hz["dend"], U))


def abbau(mittel: dict, wochen: int) -> float:
    """Abbau nach `wochen` Wochen: Minderkauf der Wochen 1..wochen in Prozent des Mehrabsatzes U (nan ohne Mehrabsatz)."""
    return prozent(float(mittel["cum"][wochen - 1]), mittel["U"])
