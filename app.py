"""Die Aktion verkauft viel, und danach? - interaktive Fall-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein erfundener Supermarkt-Artikel und seine Kundschaft. Haushalte kaufen bei einer Aktion auf Vorrat: Wie groß ist der Mehrabsatz, wie viel davon fehlt hinterher
(das Loch), woher kommt der Rest, wer hat etwas davon, was sieht die Filiale, wann lohnt eine Großpackung und was bewirkt eine Stückgrenze? Anwendungsbeispiel,
keine Beratung; alle Daten sind erfunden.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
from dataclasses import replace

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import vzk_constants as C
import vzk_evaluation as E
import vzk_frozen as F
import vzk_model as M
import vzk_presets as P
import vzk_store as ST
import vzk_texts as T
import vzk_visualization as V
from vzk_layout import dunkles_design, kopf_css

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Die Aktion verkauft viel, und danach? – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False, max_entries=32)
def _aktion(hm):
    return E.aktion(hm)


@st.cache_data(show_spinner=False, max_entries=32)
def _zerlegungen(hm):
    """Zerlegung des Mehrabsatzes für ε = 0, 0,5, 1, 2 und den gewählten Wert (alles andere wie eingestellt)."""
    werte = sorted({0.0, 0.5, 1.0, 2.0, hm.eps})
    return [(e, E.aktion(replace(hm, eps=e))) for e in werte]


@st.cache_data(show_spinner=False, max_entries=16)
def _filiale(regel, sigma, eps, q, delta, seed):
    return ST.lauf(regel, sigma, eps, q, delta, seed)


@st.cache_data(show_spinner=False, max_entries=8)
def _pruefung(hm, seed):
    return E.pruefsimulation(hm, seed)


def kasten(verdikt):
    art, text = verdikt
    getattr(st, art)(text)


def prozent_text(v):
    return f"{E.zahl(100 * v, 0)} %"


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in vzk_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🛒 Die Aktion verkauft viel, und danach?")
st.markdown(T.EINLEITUNG)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/vorziehkauf-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Eine Aktion verkauft in einer Woche mehr als sonst, danach fehlt Absatz: das Loch (englisch Post-Promotion-Dip). Die Demo rechnet das für einen erfundenen Artikel, Nudeln, und vier Arten von Haushalten, die jede Woche entscheiden, wie viel sie kaufen und wie viel sie lagern. Sie zeigt, welcher Teil des Mehrabsatzes bloß vorgezogener Kauf ist und welcher Teil aus mehr Verbrauch, weniger Notkäufen oder Verderb besteht. Entscheidend ist der Regler, ob der Verbrauch auf den Vorrat reagiert: Bleibt er fest, ist das Loch zum Teil Konstruktion des Modells. Es gibt keine neuen Käufer und keinen Markenwechsel. Alle Daten sind erfunden; es ist ein Anwendungsbeispiel, keine Beratung.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/vorziehkauf-erklaert.html)
        """
    )
# erklaerseite:einfach:end
st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

P.load_permalink_settings()
P.werte_sichern()
S = st.session_state

with st.sidebar:
    P.sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    ansicht = S["vzk_ansicht"]
    if ansicht == "aktion":
        st.markdown("**Aktion**")
        st.select_slider("Rabatt δ", C.DELTA_WERTE, key="delta_select", format_func=prozent_text,
                         help="Die Aktion senkt den Preis von 1 auf 1 − δ.")
        st.select_slider("Aktionswochen q", C.Q_WERTE, key="q_select", format_func=prozent_text,
                         help="Anteil der Wochen mit Aktion; unabhängig je Woche, für alle Haushalte gleich.")
        st.markdown("**Haushalt**")
        st.select_slider("Verderb σ je Woche", C.SIGMA_WERTE, key="sigma_select", format_func=prozent_text,
                         help="Jedes Stück im Lager verdirbt mit dieser Wahrscheinlichkeit je Woche.")
        st.select_slider("Verbrauch reagiert auf Vorrat (ε)", C.EPS_WERTE, key="eps_select", format_func=E.kurz,
                         help="Die Verbrauchsrate steigt bei 14 Stück Vorrat um das ε-Fache. 0: fester Verbrauch (das Loch ist dann zum Teil Konstruktion). Der Wert von ε ist nicht gemessen.")
        st.select_slider("Lagergrenze (Stück)", C.LAGER_WERTE, key="lager_select",
                         help="Höchstbestand nach dem Kauf. Der Bezug von ε bleibt 14 Stück.")
        st.selectbox("Haushaltstypen", list(C.TYP_MISCHUNGEN), key="mischung_select", format_func=C.TYP_NAMEN.get,
                     help="Vier Typen mit Lagerkosten 0,01 / 0,03 / 0,1 / 0,3 je Stück und Woche, gleiche Anteile; hier eine Auswahl.")
        st.markdown("**Filiale**")
        st.select_slider("Einstandspreis", C.EINSTAND_WERTE, key="einstand_select", format_func=E.zahl,
                         help="Erfunden. Der Verkaufspreis ist 1; die Filiale verdient je Stück Preis minus Einstandspreis.")
    elif ansicht == "filiale":
        st.markdown("**Prognose**")
        st.selectbox("Prognoseregel", C.REGELN, key="regel_select", format_func=C.REGEL_NAMEN.get,
                     help="Einwochenprognose der Wochennachfrage der Filiale. „Kalender“ kennt die Aktionswochen im Voraus.")
        st.markdown("**Aktion und Haushalt**")
        st.select_slider("Rabatt δ", C.DELTA_WERTE, key="delta_select", format_func=prozent_text)
        st.select_slider("Aktionswochen q", C.Q_WERTE, key="q_select", format_func=prozent_text)
        st.select_slider("Verderb σ je Woche", C.SIGMA_WERTE, key="sigma_select", format_func=prozent_text)
        st.select_slider("Verbrauch reagiert auf Vorrat (ε)", C.EPS_WERTE, key="eps_select", format_func=E.kurz,
                         help="Der Wert von ε ist nicht gemessen.")
        st.markdown("**Zufall**")
        st.number_input("Zufalls-Seed", *P.bounds("seed_input"), key="seed_input", step=1,
                        help="Startwert der Zufallszahlen des Laufs; gleiche Einstellungen ergeben gleiche Zahlen.")
        st.button("🎲 Neue Zufallszahlen", width="stretch", on_click=P.randomize_seed)
    elif ansicht == "grosspackung":
        st.markdown("**Haushalt**")
        st.select_slider("Verbrauch λ (Einheiten je Tag)", C.PK_LAMBDA_WERTE, key="pk_lam_select", format_func=E.kurz,
                         help="Mittlerer Bedarf je Tag, Poisson-verteilt.")
        st.slider("Haltbarkeit H (Tage)", *P.bounds("pk_h_slider"), key="pk_h_slider", help="Nach H Tagen verdirbt der Rest der Packung.")
        st.select_slider("Verbrauch reagiert auf den Rest (ε)", C.PK_EPS_WERTE, key="pk_eps_select", format_func=E.kurz,
                         help="Tage 2 bis H: Rate λ · (1 + ε · Rest / Packungsgröße). Der Wert von ε ist nicht gemessen.")
        st.markdown("**Packungen**")
        st.slider("Normalpackung (Einheiten)", *P.bounds("pk_q_slider"), key="pk_q_slider")
        st.selectbox("Großpackung (Vielfaches)", C.PK_FAKTOREN, key="pk_faktor_select", format_func=lambda f: f"{f}-fach",
                     help="Die Großpackung enthält so viele Normalpackungen.")
        st.select_slider("Rabatt auf die Großpackung", C.PK_RABATT_WERTE, key="pk_rabatt_select", format_func=prozent_text,
                         help="Preis je Einheit der Großpackung: 1 − Rabatt; Normalpackung: 1.")
    else:
        st.markdown("**Stückgrenze**")
        st.select_slider("Verbrauch reagiert auf Vorrat (ε)", P.CAP_EPS_WERTE, key="cap_eps_select", format_func=E.kurz,
                         help="Nur diese zwei Werte sind vorgerechnet. Der Wert von ε ist nicht gemessen.")
        st.slider("Höchstens g Stück je Fahrt", *P.bounds("cap_g_slider"), key="cap_g_slider")
        st.selectbox("Weitere Fahrt in derselben Woche", P.FAHRT_WERTE, key="cap_fahrt_select", format_func=P.fahrt_name,
                     help="Hart: keine weitere Fahrt. Sonst kostet jede weitere Fahrt diesen (erfundenen) Betrag; der Verkaufspreis ist 1.")

P.sync_query_params()

hm = E.Haushaltsmodell(delta=float(S["delta_select"]), q=float(S["q_select"]), sigma=float(S["sigma_select"]), eps=float(S["eps_select"]),
                       lager=int(S["lager_select"]), mischung=S["mischung_select"])
einstand = float(S["einstand_select"])
seed = int(S["seed_input"])

st.segmented_control("Ansicht", C.ANSICHTEN, key="vzk_ansicht", format_func=C.ANSICHT_NAMEN.get, label_visibility="collapsed")


# --- Ansicht 1: Aktion und Loch ---------------------------------------------------------------------------------------------------------------

def ansicht_aktion():
    with st.spinner("Rechne die beste Kaufpolitik und die Ereignisstudie…"):
        a = _aktion(hm)
        zufall = F.zufall_auswertung()
    st.markdown("## 🎯 Wie viel fehlt hinterher?")
    st.markdown(f"Ein Artikel, Preis 1, Aktionspreis {E.zahl(1 - hm.delta)} in {prozent_text(hm.q)} der Wochen; Haushaltstypen: {C.TYP_NAMEN[hm.mischung]}; "
                f"Lagergrenze {hm.lager} Stück; Verbrauch reagiert auf Vorrat ε = {E.kurz(hm.eps)}; Verderb {prozent_text(hm.sigma)} je Woche. **Exakt gerechnet**, kein Zufall: "
                "Aktion in Woche 0 gegen dieselbe Woche ohne Aktion, danach zufällige Preise wie sonst.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Mehrabsatz U (Stück je Haushalt)", E.zahl(a["U"]), delta=f"{E.vorz(100 * a['U'] / a['basis'], 0)} % der mittleren Wochenmenge {E.zahl(a['basis'], 3)}",
              delta_color="off")
    if a["U"] >= E.MIN_U:
        c2.metric("Abbau nach 4 Wochen", E.prozent(a["abbau"][4]), delta="Minderkauf in % von U", delta_color="off")
        c3.metric("Abbau nach 8 Wochen", E.prozent(a["abbau"][8]), delta="Minderkauf in % von U", delta_color="off")
        c4.metric("Abbau nach 26 Wochen", E.prozent(a["abbau"][26]), delta="Minderkauf in % von U", delta_color="off")
    else:
        c2.metric("Abbau nach 4 Wochen", "–", delta="U unter 0,05", delta_color="off")
        c3.metric("Abbau nach 8 Wochen", "–", delta="U unter 0,05", delta_color="off")
        c4.metric("Abbau nach 26 Wochen", "–", delta="U unter 0,05", delta_color="off")
    kasten(E.verdict_loch(a))
    s1, s2 = st.columns(2)
    with s1:
        st.markdown("**Käufe je Woche** (Stück je Haushalt)")
        st.plotly_chart(V.bau_wochenprofil(a), width="stretch", key="chart_profil")
        st.caption("Die Differenz der beiden Linien in Woche 0 ist U, danach der Minderkauf. Die Wochen vor der Aktion sind in beiden Läufen gleich.")
    with s2:
        if a["U"] >= E.MIN_U:
            st.markdown("**Wie schnell das Loch verschwindet** (kumuliert, % von U)")
            st.plotly_chart(V.bau_abbau_verlauf(a), width="stretch", key="chart_abbau")
            st.caption("Der Restbestand im Lager lebt etwas länger als die Marken zeigen: Das Loch ist nicht scharf.")
        else:
            st.info("Ohne nennenswerten Mehrabsatz gibt es keinen Abbau in Prozent.")
    st.markdown("**Haushaltstypen der Auswahl**")
    st.dataframe([{"Lagerkosten h": t["Lagerkosten"], "Anteil": t["Anteil"], "Kaufziel bei leerem Lager (Aktionswoche)": t["Kaufziel"], "Mehrabsatz U": t["Mehrabsatz"],
                   "Abbau nach 26 Wochen": t["Abbau"]} for t in E.tabelle_typen(a)], width="stretch", hide_index=True)
    st.caption("Wer wenig Lagerkosten hat, kauft bei der Aktion viel auf Vorrat; wer viel hat, nur wenig. Kaufziel: Lagerbestand nach dem Kauf; die Lagergrenze ist " + f"{hm.lager}.")

    # --- E2 ---
    st.markdown("## 🔀 Woher kommt der Rest? Verbrauch reagiert auf Vorrat")
    st.markdown("Der Mehrabsatz U lässt sich in fünf Posten zerlegen (exakte Bilanz, nach 26 Wochen, Prozent von U). Mit festem Verbrauch (ε = 0) ist in der Standardzelle fast alles Verschiebung (92,6 %); über die 12 Zellen aus σ, q, δ liegt der Abbau bei ε = 0 zwischen 55,6 und 95,1 %; "
                "steigt der Verbrauch mit dem Vorrat, wird ein Teil Mehrverbrauch, und der Mehrabsatz selbst schrumpft. Alles andere wie in der Seitenleiste.")
    with st.spinner("Rechne die Zerlegung für ε = 0, 0,5, 1, 2 und den gewählten Wert…"):
        reihe = _zerlegungen(hm)
    zeilen = [(f"ε = {E.kurz(e)}" + (" (gewählt)" if e == hm.eps else ""), x["zerl"]) for e, x in reihe if x["U"] >= E.MIN_U]
    if zeilen:
        st.plotly_chart(V.bau_zerlegung(zeilen), width="stretch", key="chart_zerlegung")
    st.dataframe([{"ε": E.kurz(e), "Mehrabsatz U": E.zahl(x["U"]), "Abbau 26 Wochen": E.prozent(x["abbau"][26]), "Verschiebung": E.prozent(x["zerl"]["verschiebung"]),
                   "Mehrverbrauch": E.prozent(x["zerl"]["mehrverbrauch"]), "weniger Notkäufe": E.prozent(x["zerl"]["notkaeufe"]), "Verderb": E.prozent(x["zerl"]["verderb"]),
                   "Loch in 52 Wochen (Stück)": E.zahl(x["minderkauf52"])} for e, x in reihe], width="stretch", hide_index=True)
    a0 = next(x for e, x in reihe if e == 0.0)
    kasten(E.verdict_regler(a, a0, zufall))
    st.caption("Zum Vergleich, Feld (Abstract-Stand, andere Zähleinheit, Händler und Land unbekannt, keine Kalibrierung): Leeflang u. a. (2008) nennen 6 % Vorratskäufe am Mehrabsatz; "
               "van Heerde u. a. (Abstract der Vorfassung 1999) ein Loch von 4 bis 25 % des unmittelbaren Effekts. Die Demo erreicht solche Werte im Haushaltsmodell allein nur bei "
               "hohem ε (ab etwa 2,5 bei Verbrauchsrate 1) oder hohem Verderb; der Mehrabsatz ist dann kleiner als bei ε = 0, aber nicht klein. Ob der Rest der Lücke bei Markenwechsel "
               "oder neuen Käufern liegt, ist nicht gemessen.")
    st.markdown("**Bilanz nach Horizont** (Prozent von U; der Restbestand ist nach 26 Wochen praktisch null und bei 4 und 8 Wochen noch ein lebender Posten)")
    if a["U"] >= E.MIN_U:
        st.dataframe([{"Wochen": w, "Verschiebung": E.prozent(M.zerlegung(a["mittel"], w)["verschiebung"]), "Mehrverbrauch": E.prozent(M.zerlegung(a["mittel"], w)["mehrverbrauch"]),
                       "weniger Notkäufe": E.prozent(M.zerlegung(a["mittel"], w)["notkaeufe"]), "Verderb": E.prozent(M.zerlegung(a["mittel"], w)["verderb"]),
                       "Restbestand": E.prozent(M.zerlegung(a["mittel"], w)["rest"])} for w in (2, 4, 8, 13, 26, 52)], width="stretch", hide_index=True)
    st.markdown("**Vorgerechnetes Raster** (Abbau nach 26 Wochen in %, Standardlager, vier Typen; 12 Zellen aus Verderb σ, Aktionswochen q, Rabatt δ)")
    eps_liste = F.raster_zaehlung()["eps"]
    zellen = sorted({(z["sigma"], z["q"], z["delta"]) for z in F.abbau_tabelle()["raster"]})
    st.dataframe([{"σ": E.kurz(s), "q": E.kurz(q), "δ": E.kurz(d), **{f"ε = {E.kurz(e)}": E.zahl(F.raster_zeile(s, q, d, e)["abbau26"], 1) for e in eps_liste}}
                  for s, q, d in zellen], width="stretch", hide_index=True)
    zz = F.raster_zaehlung()
    st.caption(f"Auf diesem Raster fällt der Abbau mit ε in {zz['fallend']} von {zz['zellen']} Zellen; feiner kann der Verlauf lokal wieder steigen. "
               f"Zufallsraster ({zufall['anzahl']} erfundene Parametersätze, Zufalls-Seed {C.DEFAULT_SEED}; Raster ist Modellannahme): Median des Abbaus {E.prozent(zufall['median'])} "
               f"({E.prozent(zufall['q10'])} bis {E.prozent(zufall['q90'])} im 10-bis-90-%-Bereich).")

    # --- E3 ---
    st.markdown("## ⚖️ Wer hat etwas von der Aktion?")
    g = E.gewinn(a, einstand)
    e1, e2, e3 = st.columns(3)
    e1.metric("Haushalt: Ersparnis", E.zahl(g["haushalt"], 3), delta="Preiseinheiten je Haushalt, Wochen 0 bis 26", delta_color="off")
    e2.metric("Filiale: Umsatzänderung", E.vorz(g["umsatz"], 3), delta="Preiseinheiten je Haushalt", delta_color="off")
    e3.metric("Filiale: Gewinnänderung", E.vorz(g["filiale"], 3), delta=f"bei Einstandspreis {E.zahl(einstand)}", delta_color="off")
    st.plotly_chart(V.bau_gewinn(g), width="stretch", key="chart_gewinn")
    gz = F.gewinn_zaehlung(einstand)
    kasten(E.verdict_gewinn(g, a, gz))
    st.markdown(f"**Vorgerechnete Zeilen** (q = 5 %, vier Typen, Einstandspreis {E.zahl(einstand)}; Wochen 0 bis 26, nicht abgezinst)")
    st.dataframe([{"σ": E.kurz(z["sigma"]), "δ": E.kurz(z["delta"]), "ε": E.kurz(z["eps"]), "Mehrabsatz U": E.zahl(z["U"]), "Haushalt: Ersparnis": E.zahl(z["ersparnis"], 3),
                   "Filiale: Gewinnänderung": E.vorz(z["filiale"], 3)} for z in F.gewinn_zeilen(einstand)], width="stretch", hide_index=True)
    st.caption("Haushalt und Filiale stehen hier auf gleicher Basis (gleiche Wochen, nicht abgezinst; der Filialgewinn ist im Modell nicht abgezinst, die Politik des Haushalts selbst "
               f"rechnet mit β = {E.zahl(C.BETA)}). **Gewinnänderung der Filiale** = Umsatzänderung − Einstandspreis · Nettomehrkauf (Umsatz = Preis · Menge; jeweils Aktion minus regulär in Woche 0, "
               "Wochen 0 bis 26, je Haushalt). **Ersparnis des Haushalts** = eingesparte Ausgaben für Kauf, Lagerkosten und Fehlmengenkosten (Notkäufe); ein Wert des Mehrverbrauchs ist nicht enthalten. "
               "Vorzeichen: positive Ersparnis heißt, der Haushalt zahlt weniger; eine negative Gewinnänderung heißt, der Gewinn der Filiale sinkt. Neue Käufer, Markenwechsel, andere Artikel und die "
               "Kosten der Aktion außer dem Einstandspreis fehlen im Modell.")
    st.markdown(T.MARKENWECHSEL)


# --- Ansicht 2: Was die Filiale sieht -------------------------------------------------------------------------------------------------------

def ansicht_filiale():
    regel = S["regel_select"]
    with st.spinner("Simuliere 400 Haushalte über 1040 Wochen…"):
        lauf = _filiale(regel, hm.sigma, hm.eps, hm.q, hm.delta, seed)
    st.markdown("## 🏬 Was die Filiale sieht")
    st.markdown(f"Die Filiale sieht nur die **Summe** der Käufe von 400 Haushalten (je 100 je Typ) über 1040 Wochen; die ersten 104 fallen weg, ausgewertet wird ab Woche "
                f"{C.AUSWERTUNG_AB}. Prognose: {C.REGEL_NAMEN[regel]}. Aktion {prozent_text(hm.delta)} Rabatt in {prozent_text(hm.q)} der Wochen, ε = {E.kurz(hm.eps)}, "
                f"Verderb {prozent_text(hm.sigma)}. **Ein Lauf mit Zufalls-Seed {seed}.**")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Prognosefehler (% der mittleren Nachfrage)", E.prozent(lauf["rmse"], 0), delta="Wurzel des mittleren quadratischen Fehlers", delta_color="off")
    c2.metric("Ohne Aktionen (Boden)", E.prozent(lauf["boden"]), delta=f"Regel: {C.REGEL_NAMEN[lauf['boden_regel']]}", delta_color="off")
    c3.metric("Aktionswochen im Lauf", f"{lauf['aktionswochen']}", delta=f"von {C.WOCHEN - C.AUSWERTUNG_AB} ausgewerteten Wochen", delta_color="off")
    c4.metric("Var(Bestellung) / Var(Nachfrage)", E.zahl(lauf["verh1"]), delta=f"ohne Aktionen: {E.zahl(lauf['verh1_ohne'])}", delta_color="off")
    kasten(E.verdict_filiale(lauf, seed, hm.eps))
    st.markdown("**Nachfrage und Prognose** (104 Wochen)")
    st.plotly_chart(V.bau_nachfrage(lauf), width="stretch", key="chart_nachfrage")
    st.markdown("**Bestellung** nach der Regel q_t = d_{t−1} + (L+1)(ŷ_t − ŷ_{t−1}), Vorlaufzeit L = 1 (q_t: Bestellmenge der Woche t, d: Nachfrage der Filiale, ŷ: Prognose der Wochennachfrage, "
                "L: Vorlaufzeit in Wochen)")
    st.plotly_chart(V.bau_bestellung(lauf), width="stretch", key="chart_bestellung")
    if regel == "kal":
        st.caption("Bei bekanntem Kalender vervielfacht diese Regel die bekannte Aktionsspitze mit (L + 1): Das ist ein **Regelartefakt, kein Peitscheneffekt**. Die Bestellung ist hier nicht auf "
                   "null begrenzt und kann negativ werden. Die Zahl „bei Bestellung über die bekannte Nachfrage der Vorlaufzeit“ steht in der Tabelle unten.")
    else:
        st.caption("Bestellregel ohne Sicherheitsbestand, nicht auf null begrenzt.")
    st.markdown(f"**Vorgerechnete Tabelle:** vier Szenarien, je {C.LAEUFE_TABELLE} Läufe (Zufalls-Seeds {C.SEEDS_BEWERTUNG[0]} bis {C.SEEDS_BEWERTUNG[-1]}); die Prognoseregeln sind fest "
                f"(Werte 52, 0,05, 208 und 6 auf den getrennten Zufalls-Seeds {C.SEEDS_ABSTIMMUNG[0]} bis {C.SEEDS_ABSTIMMUNG[-1]} aus einem Raster gewählt, am Rand des Rasters). "
                "Mittel ± Standardfehler der Läufe.")
    zeilen = []
    for s in F.filiale_tabelle()["szenarien"]:
        for r in C.REGELN:
            x = s["regeln"][r]
            kal = f"{E.zahl(x['kal_verh1'][0])} (negativ in {x['kal_negativ']} von {C.LAEUFE_TABELLE} Läufen)" if r == "kal" else "–"
            zeilen.append({"Szenario": s["name"], "Regel": C.REGEL_NAMEN[r], "Prognosefehler mit Aktionen": f"{E.zahl(x['rmse'][0], 1)} ± {E.zahl(x['rmse'][1], 1)} %",
                           "ohne Aktionen (Boden)": f"{E.zahl(x['boden'][0], 1)} %", "Faktor": E.zahl(x["rmse"][0] / x["boden"][0], 0),
                           "Var(Best.)/Var(Nachfr.) mit": E.zahl(x["verh1"][0]), "ohne Aktionen": E.zahl(x["verh1_ohne"][0]), "bei Kalender-Bestellung (L = 1)": kal})
    st.dataframe(zeilen, width="stretch", hide_index=True)
    st.caption("„Faktor“ = Prognosefehler mit Aktionen durch den Boden ohne Aktionen (Mittel der Läufe). Das Verhältnis der Bestellschwankung hängt bei den Regeln ohne Kalender stärker an der Prognoseregel als an den "
               "Aktionen; hier wird **eine** Stufe gemessen, keine Kette (`bullwhip-demo` zeigt die Kette, ohne Aktionen).")


# --- Ansicht 3: Großpackung ---------------------------------------------------------------------------------------------------------------------

def ansicht_grosspackung():
    p = E.Packung(lam=float(S["pk_lam_select"]), H=int(S["pk_h_slider"]), q=int(S["pk_q_slider"]), faktor=int(S["pk_faktor_select"]), rabatt=float(S["pk_rabatt_select"]),
                  eps=float(S["pk_eps_select"]))
    e = E.packung(p)
    st.markdown("## 📦 Wann lohnt sich die Großpackung?")
    st.markdown(f"Normalpackung {p.q} Einheiten (Preis 1 je Einheit), Großpackung {p.m} Einheiten mit {prozent_text(p.rabatt)} Rabatt; Bedarf Poisson({E.kurz(p.lam)}) je Tag, Haltbarkeit "
                f"{p.H} Tage, danach verdirbt der Rest. **Exakt gerechnet**, kein Zufall. Die Kennzahl **λH/m** (erwarteter Bedarf in der Haltbarkeit durch Packungsgröße) ordnet die Fälle.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Mindestrabatt r*", E.prozent(100 * e["rstar"]), delta="ab hier ist die Großpackung je verbrauchter Einheit billiger", delta_color="off")
    c2.metric("Kosten je verbrauchter Einheit, Normalpackung", E.zahl(e["kosten_normal"], 3), delta="Referenz", delta_color="off")
    c3.metric("Kosten je verbrauchter Einheit, Großpackung", E.zahl(e["kosten_gross"], 3), delta=f"{E.vorz(e['kosten_gross'] - e['kosten_normal'], 3)} gegen Normal", delta_color="inverse")
    c4.metric("λH/m", E.zahl(e["rel"]), delta=f"Verschwendung groß {E.prozent(100 * e['verschwendung_gross'])}, normal {E.prozent(100 * e['verschwendung_normal'])}", delta_color="off")
    kasten(E.verdict_pack(e))
    st.plotly_chart(V.bau_pack_kosten(p, e["rstar"]), width="stretch", key="chart_pack")
    st.markdown("**Mindestrabatt r\\* in Beispielen** (vorgerechnet: Normalpackung 4, Großpackung 12 Einheiten; Zeilen: Bedarf und Haltbarkeit; Spalten: Verbrauch reagiert, ε)")
    eps_liste = C.PK_EPS_WERTE
    st.dataframe([{"λ": E.kurz(z["lam"]), "H (Tage)": z["H"], "λH/m": E.zahl(z["lam"] * z["H"] / 12), **{f"ε = {E.kurz(e_)}": E.prozent(100 * r, 1) for e_, r in zip(eps_liste, z["rstar"])}}
                  for z in F.grosspackung_tabelle()["r_tabelle"]], width="stretch", hide_index=True)
    st.markdown("**Wo die Schwelle liegt** (vorgerechnet: Zufallsraster, je 6000 erfundene Fälle, Zufalls-Seed 61, Rabatte 5 bis 40 %)")
    st.plotly_chart(V.bau_pack_klassen(F.grosspackung_tabelle()["breiten"]), width="stretch", key="chart_klassen")
    kasten(E.verdict_schwelle())
    kasten(E.verdict_immer_nehmen())
    st.caption("Die Rasterbreiten (schmal, mittel, breit) sind Modellannahmen über die Streuung von λ und H. Wer schneller verbraucht, braucht weniger Rabatt; Haushalt und Packung "
               "sind erfunden, gebundenes Geld und Lagerplatz fehlen.")


# --- Ansicht 4: Stückgrenze -----------------------------------------------------------------------------------------------------------------------

def ansicht_stueckgrenze():
    eps = float(S["cap_eps_select"])
    g = int(S["cap_g_slider"])
    fahrt = S["cap_fahrt_select"]
    zeile = F.stueck_zeile(eps, g, P.fahrt_wert(fahrt))
    basis = F.stueck_zeile(eps, None, None)
    s = dict(g=g, fahrt=P.fahrt_wert(fahrt), U=zeile["U"], U_basis=basis["U"], abbau=zeile["abbau26"], abbau_basis=basis["abbau26"])
    st.markdown("## 🧺 Stückgrenze und Hamsterkäufe")
    st.markdown(f"Höchstens **{g} Stück je Fahrt**; {P.fahrt_name(fahrt)}. Vorgerechnet (exakt): Verderb 0, Aktionswochen 5 %, Rabatt 30 %, vier Haushaltstypen, ε = {E.kurz(eps)}. "
                "Bei ε = 0 wirkt eine Stückgrenze hier als **Obergrenze** des Mehrabsatzes; ist das Ausweichen billig (Fahrtkosten 0,03), bleibt davon fast nichts. "
                "Bei ε = 0,5 kann der Mehrabsatz mit Grenze über dem ohne Grenze liegen.")
    c1, c2, c3 = st.columns(3)
    c1.metric("Mehrabsatz mit Grenze (Stück je Haushalt)", E.zahl(s["U"]), delta=f"ohne Grenze: {E.zahl(s['U_basis'])}", delta_color="off")
    c2.metric("Anteil des Werts ohne Grenze", E.prozent(100 * s["U"] / s["U_basis"], 0))
    c3.metric("Abbau nach 26 Wochen", E.prozent(s["abbau"]), delta=f"ohne Grenze: {E.prozent(s['abbau_basis'])}", delta_color="off")
    kasten(E.verdict_stueck(s, eps))
    st.plotly_chart(V.bau_stueck(F.stueckgrenze_tabelle()["zeilen"], eps), width="stretch", key="chart_stueck")
    st.caption("Bei ε = 0,5 kann der Mehrabsatz mit Grenze und teurer weiterer Fahrt über dem Wert ohne Grenze liegen, weil die beste Politik mit der Grenze springt.")
    st.markdown(T.STUECK_LITERATUR)


{"aktion": ansicht_aktion, "filiale": ansicht_filiale, "grosspackung": ansicht_grosspackung, "stueckgrenze": ansicht_stueckgrenze}[ansicht]()

# --- Kernfragen --------------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfragen")
st.caption("Antworten mit den Einstellungen der Ansicht „Aktion und Loch“ (Seitenleiste dort); Bedingungen und Gegenfälle stehen in der Ansicht.")
with st.spinner("Rechne die Antworten…"):
    a_kern = _aktion(hm)
    g_kern = E.gewinn(a_kern, einstand)
st.markdown("**1. Wie viel vom Mehrabsatz fehlt hinterher?**")
kasten(E.kern_loch(a_kern))
st.markdown("**2. Woher kommt der Rest?**")
kasten(E.kern_rest(a_kern))
st.markdown("**3. Wer hat etwas von der Aktion?**")
kasten(E.kern_gewinn(g_kern))

st.markdown("---")

# --- Methodenvergleich ---------------------------------------------------------------------------------------------------------------------

with st.expander("🔧 Wie wir das erreichen – vollständiger Methodenvergleich"):
    tab_politik, tab_exakt, tab_lit = st.tabs(["Erklärung der Politik", "🧮 Exakt gegen Simulation", "Grenzen und Literatur"])
    with tab_politik:
        st.markdown(T.erklaerung_politik(a_kern))
        st.dataframe([{"Lagerkosten h": t["Lagerkosten"], "Kaufziel bei leerem Lager in der Aktionswoche": t["Kaufziel"], "Mehrabsatz U": t["Mehrabsatz"]}
                      for t in E.tabelle_typen(a_kern)], width="stretch", hide_index=True)
        st.markdown("**Verbrauchsrate je Woche in Abhängigkeit vom Vorrat** (Bestand nach dem Kauf; Grundrate 1)")
        st.dataframe(E.tabelle_verbrauch(hm.eps, hm.lager), width="stretch", hide_index=True)
    with tab_exakt:
        st.markdown(T.EXAKT_SIM)
        szenario = (hm, seed)
        if st.button("Exakt rechnen und mit der Simulation vergleichen", key="exakt_start"):
            S["exakt_fuer"] = szenario
        if S.get("exakt_fuer") == szenario:
            with st.spinner(f"Simuliere {C.PRUEF_WIEDERHOLUNGEN} Preispfade mit je {C.PRUEF_HAUSHALTE} Haushalten…"):
                pr = _pruefung(hm, seed)
            namen = {"U": "Mehrabsatz U (Woche 0)", "V": f"Minderkauf (Wochen 1 bis {pr['wochen']})", "cons": f"Differenz des gedeckten Verbrauchs (Wochen 0 bis {pr['wochen']})"}
            st.dataframe([{"Größe (Stück je Haushalt)": namen[k], "exakt": E.zahl(pr[k]["exakt"], 4), "Simulation": E.zahl(pr[k]["simulation"], 4),
                           "Standardfehler": E.zahl(pr[k]["se"], 4), "z": E.vorz(pr[k]["z"])} for k in ("U", "V", "cons")], width="stretch", hide_index=True)
            st.caption(f"Haushaltstyp mit Lagerkosten {E.zahl(pr['h'])} (erster der gewählten Typen), {pr['wiederholungen']} Preispfade zu je {pr['haushalte']} Haushalten, Zufalls-Seed {seed}.")
    with tab_lit:
        st.markdown(T.GRENZEN_LITERATUR)
        st.dataframe(T.literatur_tabelle(), width="stretch", hide_index=True)
        st.markdown(T.PANGV)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(T.KONVENTIONEN)
    st.markdown(T.grenzen_text())

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/vorziehkauf-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind ein Haushalt mit seinem Bestand, der Preis der Woche (regulär oder Aktion) und die Reaktion des Verbrauchs auf den Bestand. Gesucht ist die Kaufmenge, die den erwarteten abgezinsten Nutzen maximiert, und daraus der Mehrabsatz der Aktionswoche und das Loch danach.

| Symbol | Bedeutung |
|---|---|
| $I$, $I_a$ | Bestand zu Wochenbeginn, Bestand nach dem Kauf (Kaufziel) |
| $K$ | Lagergrenze |
| $V(I,p)$ | Wert der besten Politik: erwarteter abgezinster Nutzen bei Bestand $I$ und Preiszustand $p$ |
| $p$, $c_p$ | Preiszustand (0 regulär, 1 Aktion) und Preis: $c_0 = 1$, $c_1 = 1-\delta$ |
| $\delta$, $q$, $\pi$ | Rabatt, Wahrscheinlichkeit einer Aktionswoche, $\pi_1 = q$ und $\pi_0 = 1-q$ |
| $C$, $\lambda$, $\varepsilon$ | Verbrauchswunsch einer Woche, Grundrate, Anstieg des Verbrauchs mit dem Bestand |
| $h$, $f$ | Lagerkosten je Stück und Woche auf den Rest nach dem Verbrauch, Fehlmengenkosten je Stück |
| $\bar r(I_a)$ | erwartete Lager- und Fehlmengenkosten einer Woche |
| $\sigma$, $\beta$ | Verderb je Stück und Woche, Abzinsung je Woche |
| $T(I_a, I')$ | Wahrscheinlichkeit, mit Bestand $I_a$ nach dem Kauf mit Bestand $I'$ in die nächste Woche zu gehen |
| $U$ | Mehrabsatz der Aktionswoche: Kauf mit minus Kauf ohne Aktion (Woche 0) |
| $V_w$, $\Delta W_w$, $\Delta F_w$, $\Delta S_w$, $\Delta R_w$ | Minderkauf, Verbrauchswunsch, Fehlmenge, Verderb, Restbestand (Aktion minus regulär), über die Wochen 1 bis $w$ bzw. 0 bis $w$ |
| $m$, $q$, $H$, $r^*$ | Größe der Großpackung, in der Großpackungsformel auch die Größe der Normalpackung (sonst ist $q$ die Wahrscheinlichkeit einer Aktionswoche), Haltbarkeit in Tagen, Mindestrabatt der Großpackung |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/vorziehkauf-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown("**Beste Politik des Haushalts** (Bellman-Gleichung; Gleichstand: kleinstes Kaufziel):")
    st.latex(T.FORMEL_BELLMAN)
    st.latex(T.FORMEL_KOSTEN)
    st.latex(T.FORMEL_UEBERGANG)
    st.markdown("**Bilanz des Mehrabsatzes** über die Wochen 0 bis w:")
    st.latex(T.FORMEL_BILANZ)
    st.markdown(T.BILANZ_HINWEIS)
    st.markdown("**Großpackung:**")
    st.latex(T.FORMEL_PACK)
    st.markdown("**Stückgrenze** (Ansicht „Stückgrenze und Hamsterkäufe“; im Maximum der Bellman-Gleichung):")
    st.latex(T.FORMEL_STUECK)
    st.markdown("**Bestellung der Filiale** (Ansicht „Was die Filiale sieht“) und **Kalenderregression** (Prognose „Regression auf den bekannten Aktionskalender“):")
    st.latex(T.FORMEL_BESTELLUNG)
    st.latex(T.FORMEL_KALENDER)
    st.markdown("**Weitere Symbole** (alle übrigen erklärt die Lesehilfe oben)")
    st.dataframe([{"Symbol": s_, "Bedeutung": b} for s_, b in T.SYMBOLE], width="stretch", hide_index=True)
    st.markdown(T.FESTWERTE)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zum Thema: [Handel und Filiale](https://sebastianhanisch.net/handel-filiale-optimierung.html)."
)
