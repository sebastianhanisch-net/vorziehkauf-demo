"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben. Dezimalkomma über `separators`."""

import numpy as np
import plotly.graph_objects as go

import vzk_constants as C
import vzk_pack as P


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.25), plot_bgcolor="rgba(0,0,0,0)", separators=",.")
    return lock_axes(fig)


def bau_wochenprofil(a: dict, wochen: int = 13):
    """Erwartete Käufe je Woche (Stück je Haushalt): Aktion in Woche 0 gegen reguläre Woche 0, danach gleiche Preise."""
    mi = a["mittel"]
    x = list(range(wochen))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=[float(v) for v in mi["buy_a"][:wochen]], mode="lines+markers", line=dict(color=C.COLOR_AKTION, width=3), name="mit Aktion in Woche 0",
                             hovertemplate="Woche %{x}: %{y:.2f} Stück<extra></extra>"))
    fig.add_trace(go.Scatter(x=x, y=[float(v) for v in mi["buy_b"][:wochen]], mode="lines+markers", line=dict(color=C.COLOR_REGULAER, width=3, dash="dot"),
                             name="Woche 0 regulär", hovertemplate="Woche %{x}: %{y:.2f} Stück<extra></extra>"))
    fig.update_xaxes(title_text="Woche (0 = Aktionswoche)", dtick=1)
    fig.update_yaxes(title_text="Käufe (Stück je Haushalt)")
    return _base(fig)


def bau_abbau_verlauf(a: dict, wochen: int = 26):
    """Abbau in Prozent des Mehrabsatzes über die Wochen 1 bis `wochen`; Marken nach 4, 8 und 26 Wochen."""
    mi = a["mittel"]
    U = mi["U"]
    x = list(range(1, wochen + 1))
    y = [100.0 * float(mi["cum"][w - 1]) / U for w in x]
    fig = go.Figure(go.Scatter(x=x, y=y, mode="lines", line=dict(color=C.COLOR_VERSCHIEBUNG, width=3), name="Abbau", hovertemplate="Woche %{x}: %{y:.1f} %<extra></extra>"))
    marken = [w for w in (4, 8, 26) if w <= wochen]
    fig.add_trace(go.Scatter(x=marken, y=[y[w - 1] for w in marken], mode="markers+text", marker=dict(size=10, color=C.COLOR_AKTION),
                             text=[f"{y[w - 1]:.1f} %".replace(".", ",") for w in marken], textposition="bottom right", name="nach 4, 8, 26 Wochen", hoverinfo="skip"))
    fig.update_xaxes(title_text="Wochen nach der Aktion")
    fig.update_yaxes(title_text="Abbau (% von U)", range=[min(0.0, min(y)) - 5, max(100.0, max(y)) + 8])
    return _base(fig, 320)


def bau_zerlegung(zeilen: list[tuple[str, dict]]):
    """Gestapelte Balken: Zerlegung des Mehrabsatzes (Prozent von U) je Zeile (Beschriftung, Zerlegung). Werte unter 0,05 sind Rundungsrauschen und zählen als 0."""
    posten = [("verschiebung", "Verschiebung (Minderkauf)", C.COLOR_VERSCHIEBUNG), ("mehrverbrauch", "Mehrverbrauch", C.COLOR_MEHRVERBRAUCH),
              ("notkaeufe", "weniger Notkäufe", C.COLOR_NOTKAUF), ("verderb", "Verderb", C.COLOR_VERDERB), ("rest", "Restbestand", C.COLOR_REST)]
    namen = [n for n, _ in zeilen]
    fig = go.Figure()
    for key, name, farbe in posten:
        werte = [0.0 if abs(z[key]) < 0.05 else z[key] for _, z in zeilen]
        fig.add_trace(go.Bar(y=namen, x=werte, orientation="h", name=name, marker_color=farbe,
                             hovertemplate="%{y}: %{x:.1f} %<extra>" + name + "</extra>"))
    fig.update_layout(barmode="relative")
    fig.update_xaxes(title_text="Anteil am Mehrabsatz U (%)")
    fig.update_yaxes(autorange="reversed")
    return _base(fig, 120 + 46 * len(namen))


def bau_gewinn(g: dict):
    """Haushalt gegen Filiale (Wochen 0 bis 26, nicht abgezinst, Preiseinheiten je Haushalt)."""
    namen = ["Haushalt: Ersparnis", "Filiale: Umsatzänderung", "Filiale: Gewinnänderung"]
    werte = [g["haushalt"], g["umsatz"], g["filiale"]]
    farben = [C.COLOR_VERSCHIEBUNG, C.COLOR_REGULAER, C.COLOR_AKTION]
    fig = go.Figure(go.Bar(x=namen, y=werte, marker_color=farben, text=[f"{w:+.3f}".replace(".", ",") for w in werte], textposition="outside",
                           hovertemplate="%{x}: %{y:.3f}<extra></extra>"))
    fig.update_yaxes(title_text="Preiseinheiten je Haushalt", zeroline=True)
    return _base(fig, 320)


def bau_nachfrage(lauf: dict, von: int = 0, wochen: int = 104):
    """Wochennachfrage der Filiale mit Prognose (ab Woche `von` der Auswertung, `wochen` Wochen); Aktionswochen als Marken."""
    t0 = C.AUSWERTUNG_AB + von
    x = list(range(t0, t0 + wochen))
    d, y, pr = lauf["d"], lauf["y"], lauf["pr"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=[float(v) for v in d[t0:t0 + wochen]], mode="lines", line=dict(color=C.COLOR_LINE, width=2), name="Nachfrage der Filiale"))
    fig.add_trace(go.Scatter(x=x, y=[float(v) for v in y[t0:t0 + wochen]], mode="lines", line=dict(color=C.COLOR_AKTION, width=2, dash="dot"), name="Prognose"))
    akt = [w for w in x if pr[w]]
    fig.add_trace(go.Scatter(x=akt, y=[float(d[w]) for w in akt], mode="markers", marker=dict(size=8, color=C.COLOR_MEHRVERBRAUCH, symbol="diamond"), name="Aktionswoche"))
    fig.update_xaxes(title_text="Woche")
    fig.update_yaxes(title_text="Stück je Woche (400 Haushalte)")
    return _base(fig)


def bau_bestellung(lauf: dict, L: int = 1, von: int = 0, wochen: int = 104):
    """Bestellung nach der Regel q_t = d_{t−1} + (L+1)(ŷ_t − ŷ_{t−1}) gegen die Nachfrage; bei „Kalender“ schwingt diese Regel (Regelartefakt)."""
    t0 = C.AUSWERTUNG_AB + von
    d, y = lauf["d"], lauf["y"]
    x = list(range(t0, t0 + wochen))
    bestellung = [float(d[t - 1] + (L + 1) * (y[t] - y[t - 1])) for t in x]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=[float(d[t]) for t in x], mode="lines", line=dict(color=C.COLOR_LINE, width=2), name="Nachfrage"))
    fig.add_trace(go.Scatter(x=x, y=bestellung, mode="lines", line=dict(color=C.COLOR_AKTION, width=2), name=f"Bestellung (Vorlaufzeit {L})"))
    fig.update_xaxes(title_text="Woche")
    fig.update_yaxes(title_text="Stück je Woche")
    return _base(fig)


def bau_pack_kosten(p, rstar: float):
    """Kosten je verbrauchter Einheit gegen den Rabatt: Normalpackung (waagerecht) gegen Großpackung; senkrechte Linie bei r*."""
    rabatte = np.linspace(0.0, 0.5, 51)
    kn = P.kosten_je_einheit(p.q, p.m, p.lam, p.H, 0.0, p.eps)[0]
    kg = [P.kosten_je_einheit(p.q, p.m, p.lam, p.H, float(r), p.eps)[1] for r in rabatte]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[100 * r for r in rabatte], y=[kn] * len(rabatte), mode="lines", line=dict(color=C.COLOR_REGULAER, width=3, dash="dot"), name=f"Normalpackung ({p.q} Stück)"))
    fig.add_trace(go.Scatter(x=[100 * r for r in rabatte], y=kg, mode="lines", line=dict(color=C.COLOR_AKTION, width=3), name=f"Großpackung ({p.m} Stück)"))
    fig.add_trace(go.Scatter(x=[100 * p.rabatt], y=[P.kosten_je_einheit(p.q, p.m, p.lam, p.H, p.rabatt, p.eps)[1]], mode="markers", marker=dict(size=11, color=C.COLOR_AKTION),
                             name="eingestellter Rabatt"))
    if 0 < rstar <= 0.5:
        fig.add_vline(x=100 * rstar, line_dash="dash", line_color=C.COLOR_VERSCHIEBUNG, annotation_text="r*", annotation_position="top")
    fig.update_xaxes(title_text="Rabatt auf die Großpackung (%)")
    fig.update_yaxes(title_text="Kosten je verbrauchter Einheit (Preis 1)")
    return _base(fig)


def bau_pack_klassen(breiten: dict):
    """Anteil der Fälle, in denen die Großpackung trotz Rabatt (5 bis 40 %) teurer war, je Klasse von λH/m und je Rasterbreite."""
    fig = go.Figure()
    farben = {"schmal": C.COLOR_REGULAER, "vormessung": C.COLOR_LINE, "breit": C.COLOR_AKTION}
    namen = {"schmal": "schmales Raster", "vormessung": "mittleres Raster", "breit": "breites Raster"}
    for name, b in breiten.items():
        labels = [f"{k['von']:g}".replace(".", ",") + (" bis " + f"{k['bis']:g}".replace(".", ",") if k["bis"] is not None else " und mehr") for k in b["klassen"]]
        fig.add_trace(go.Bar(x=labels, y=[100.0 * k["verluste"] / k["faelle"] for k in b["klassen"]], name=namen.get(name, name), marker_color=farben.get(name),
                             hovertemplate="λH/m %{x}: %{y:.1f} %<extra>" + namen.get(name, name) + "</extra>"))
    fig.update_layout(barmode="group")
    fig.update_xaxes(title_text="Klasse von λH/m")
    fig.update_yaxes(title_text="Großpackung teurer trotz Rabatt (% der Fälle)", range=[0, 105])
    return _base(fig, 320)


def bau_stueck(zeilen: list[dict], eps: float):
    """Mehrabsatz mit Stückgrenze in Prozent des Mehrabsatzes ohne Grenze, je Grenze g und Fahrtkosten (vorgerechnet)."""
    basis = next(z for z in zeilen if z["eps"] == eps and z["g"] is None)["U"]
    fig = go.Figure()
    farben = {"hart": C.COLOR_AKTION, "0.3": C.COLOR_MEHRVERBRAUCH, "0.1": C.COLOR_NOTKAUF, "0.03": C.COLOR_VERSCHIEBUNG}
    namen = {"hart": "hart (keine weitere Fahrt)", "0.3": "weitere Fahrt 0,3", "0.1": "weitere Fahrt 0,1", "0.03": "weitere Fahrt 0,03"}
    gs = sorted({z["g"] for z in zeilen if z["g"] is not None})
    for f in ("hart", "0.3", "0.1", "0.03"):
        ys = []
        for g in gs:
            z = next(z for z in zeilen if z["eps"] == eps and z["g"] == g and str(z["fahrt"]) == f)
            ys.append(100.0 * z["U"] / basis)
        fig.add_trace(go.Bar(x=[f"g = {g}" for g in gs], y=ys, name=namen[f], marker_color=farben[f], hovertemplate="%{x}: %{y:.0f} %<extra>" + namen[f] + "</extra>"))
    fig.update_layout(barmode="group")
    fig.update_xaxes(title_text="Höchstens g Stück je Fahrt")
    fig.update_yaxes(title_text="Mehrabsatz (% des Werts ohne Grenze)")
    return _base(fig, 320)
