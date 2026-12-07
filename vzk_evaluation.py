"""Kennzahlen und Verdikte. Jedes Verdikt ist eine reine Funktion (Art, Text): die App ruft st.<Art>(Text), tests/test_verdicts.py prüft Schwellen und jede Zahl im Text.

Aussagen gelten nur mit ihren Voraussetzungen: Alle Zahlen sind Modellannahmen (erfundene Parameter), kein Beleg über Läden. Zähleinheit, wenn nichts anderes steht:
Stück je Haushalt; Horizont 26 Wochen; „Abbau“ = Anteil des Mehrabsatzes der Aktionswoche, der in den Wochen 1 bis 26 als Minderkauf verschwindet."""

from __future__ import annotations

from dataclasses import dataclass

import vzk_constants as C
import vzk_frozen as F
import vzk_model as M
import vzk_pack as P

MIN_U = F.MIN_MEHRABSATZ


# --- Formatierung (Dezimalkomma) ---------------------------------------------------------------------------------------------------------------
def zahl(x: float, stellen: int = 2) -> str:
    """Zahl mit Dezimalkomma; negative mit Minuszeichen (−), was gerundet null ist, ohne Vorzeichen; nicht definierte Werte als „–“."""
    if x != x or x in (float("inf"), float("-inf")):
        return "–"
    t = f"{abs(x):.{stellen}f}".replace(".", ",")
    return f"−{t}" if x < 0 and float(f"{abs(x):.{stellen}f}") != 0 else t


def vorz(x: float, stellen: int = 2) -> str:
    """Zahl mit Vorzeichen (+ oder −); was gerundet null ist, ohne Vorzeichen."""
    t = zahl(x, stellen)
    return t if t.startswith("−") or float(f"{abs(x):.{stellen}f}") == 0 else f"+{t}"


def prozent(x: float, stellen: int = 1) -> str:
    """Prozentangabe; x ist schon in Prozent (nan wird als „–“ gezeigt)."""
    return "–" if x != x else f"{zahl(x, stellen)} %"


def kurz(x: float) -> str:
    """Zahl ohne überflüssige Nullen (ε = 1, 0,25, 1,5)."""
    return f"{x:g}".replace(".", ",")


# --- Einstellungen und Rechnungen ----------------------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Haushaltsmodell:
    delta: float = 0.3
    q: float = 0.05
    sigma: float = 0.0
    eps: float = 0.0
    lager: int = C.LAGER_STANDARD
    mischung: str = "alle"


@dataclass(frozen=True)
class Packung:
    lam: float = 0.5
    H: int = 14
    q: int = 4
    faktor: int = 3
    rabatt: float = 0.2
    eps: float = 0.0

    @property
    def m(self) -> int:
        return self.q * self.faktor


def aktion(hm: Haushaltsmodell, W: int = 52) -> dict:
    """Haushaltsrechnung (exakt) für eine Einstellung: Mittel über die gewählten Haushaltstypen, kumulierte Reihen bis Woche W, Bilanz und Abbau für 26 Wochen."""
    mi, je = M.zelle(hm.sigma, hm.eps, hm.q, hm.delta, imax=hm.lager, gew=M.gewichte(hm.mischung), W=W)
    hz = M.horizont(mi, C.W_HORIZONT)
    return dict(hm=hm, mittel=mi, je_typ=je, hz=hz, zerl=M.zerlegung(mi, C.W_HORIZONT), U=mi["U"], basis=mi["basis"],
                abbau={w: M.abbau(mi, w) for w in (4, 8, 26)}, minderkauf52=float(mi["cum"][51]) if W >= 52 else float("nan"))


def gewinn(a: dict, einstand: float) -> dict:
    """Haushalt gegen Filiale auf gleicher Basis: Wochen 0 bis 26, nicht abgezinst, Preiseinheiten je Haushalt. Haushalt: eingesparte Kosten (Kauf, Lagerkosten, Notkäufe);
    Filiale: Umsatzänderung − Einstandspreis · Nettomehrkauf. Nur bestehende Kundschaft: das Modell hat keine neuen Käufer (Konstruktion)."""
    hz = a["hz"]
    return dict(haushalt=hz["ersparnis"], filiale=hz["dcash"] - einstand * hz["net"], umsatz=hz["dcash"], netto=hz["net"], einstand=einstand)


def packung(p: Packung) -> dict:
    kn, kg = P.kosten_je_einheit(p.q, p.m, p.lam, p.H, p.rabatt, p.eps)
    return dict(p=p, rstar=P.mindestrabatt(p.q, p.m, p.lam, p.H, p.eps), kosten_normal=kn, kosten_gross=kg, rel=p.lam * p.H / p.m,
                verschwendung_normal=P.verschwendung(p.q, p.lam, p.H, p.eps), verschwendung_gross=P.verschwendung(p.m, p.lam, p.H, p.eps))


def stueckgrenze(hm: Haushaltsmodell, g: int, fahrt) -> dict:
    """Mehrabsatz mit Stückgrenze gegen ohne Grenze (gleiche Einstellung); Mittel über die gewählten Haushaltstypen."""
    gew = M.gewichte(hm.mischung)
    basis, _ = M.zelle(hm.sigma, hm.eps, hm.q, hm.delta, imax=hm.lager, gew=gew)
    mit, je = M.zelle(hm.sigma, hm.eps, hm.q, hm.delta, imax=hm.lager, gew=gew, g=g, fahrt=fahrt)
    return dict(g=g, fahrt=fahrt, U=mit["U"], U_basis=basis["U"], abbau=M.abbau(mit, 26), abbau_basis=M.abbau(basis, 26), kaufziele=[p["kaufziel"] for p in je])


# --- Verdikte ---------------------------------------------------------------------------------------------------------------------------------
def _typen_vorsatz(mischung: str) -> str:
    return "" if mischung == "alle" else f"Nur {C.TYP_NAMEN[mischung].replace('nur ', '')}: "


def verdict_loch(a: dict) -> tuple[str, str]:
    """E1: Wie groß ist der Mehrabsatz, und wie viel davon fehlt hinterher?"""
    hm, U = a["hm"], a["U"]
    vorsatz = _typen_vorsatz(hm.mischung)
    if U < MIN_U:
        return "info", (f"{vorsatz}Die Aktion bringt hier praktisch keinen Mehrabsatz (U = {zahl(U, 3)} Stück je Haushalt, unter {zahl(MIN_U)}): Die Haushalte nutzen sie nicht zum "
                        "Vorziehen. Ein Abbau in Prozent von U wird nicht gezeigt, weil sein Nenner fast null ist.")
    rel = 100 * U / a["basis"]
    kopf = (f"{vorsatz}Die Aktion bringt {zahl(U)} Stück je Haushalt mehr in der Aktionswoche ({zahl(rel, 0)} % über der mittleren Wochenmenge {zahl(a['basis'], 3)}). "
            f"Nach 26 Wochen sind {prozent(a['abbau'][26])} davon als Minderkauf wieder verschwunden, nach 4 Wochen {prozent(a['abbau'][4])}. ")
    if hm.eps == 0:
        return "info", kopf + "Voraussetzung: Der Verbrauch ist fest vorgegeben (ε = 0), ein Artikel, nur bestehende Kundschaft. Das Loch ist deshalb zum Teil Konstruktion."
    return "info", kopf + (f"Voraussetzung: ein Artikel, nur bestehende Kundschaft; der Verbrauch steigt mit dem Vorrat (ε = {kurz(hm.eps)}). Der Wert von ε ist nicht gemessen.")


def verdict_regler(a: dict, a0: dict, zufall: dict) -> tuple[str, str]:
    """E2: Verbrauch reagiert auf Vorrat. `a`: gewählte Einstellung, `a0`: dieselbe mit ε = 0, `zufall`: Auswertung des gefrorenen Zufallsrasters."""
    hm, U, z = a["hm"], a["U"], a["zerl"]
    vorsatz = _typen_vorsatz(hm.mischung)
    if U < MIN_U:
        return "info", (f"{vorsatz}Bei ε = {kurz(hm.eps)} bringt die Aktion praktisch keinen Mehrabsatz mehr (U = {zahl(U, 3)} Stück je Haushalt; bei ε = 0: {zahl(a0['U'])}): "
                        "Die Haushalte nutzen sie nicht zum Vorziehen, und eine Zerlegung in Prozent von U hätte einen Nenner fast null.")
    verderb = f", {prozent(z['verderb'])} Verderb" if abs(z["verderb"]) >= 0.05 else ""
    if hm.eps == 0:
        return "info", (f"{vorsatz}Bei ε = 0 sind {prozent(z['verschiebung'])} des Mehrabsatzes Verschiebung (Minderkauf in den Wochen danach) und "
                        f"{prozent(z['notkaeufe'])} weniger Notkäufe (Absatz, der sonst außerhalb der Filiale stattfände){verderb}. Das ist der Vergleichswert für alle ε > 0; "
                        "der fest vorgegebene Verbrauch macht das Loch zum Teil zur Konstruktion.")
    schwelle = F.schwelle_bereich(25)
    gegenfall = ""
    if schwelle:
        gegenfall = (f" Gegenfall: In den vier Zellen der Schwellensuche (Verbrauchsrate 1, σ bis 0,1) fällt der Abbau erst ab ε = {kurz(schwelle[0])} bis {kurz(schwelle[1])} unter 25 %; "
                     f"im Zufallsraster (ε bis 1,5, σ bis 0,15, Verbrauchsrate 0,5 bis 2) liegen {prozent(100 * zufall['unter25'])} der Parametersätze darunter.")
    return "info", (f"{vorsatz}Bei ε = {kurz(hm.eps)} sind {prozent(z['verschiebung'])} des Mehrabsatzes Verschiebung, {prozent(z['mehrverbrauch'])} Mehrverbrauch und "
                    f"{prozent(z['notkaeufe'])} weniger Notkäufe{verderb}. Der Mehrabsatz beträgt {zahl(U)} Stück je Haushalt (bei ε = 0: {zahl(a0['U'])}), das Loch in "
                    f"52 Wochen {zahl(a['minderkauf52'])} Stück (bei ε = 0: {zahl(a0['minderkauf52'])}). Der Wert von ε ist nicht gemessen.{gegenfall}")


def verdict_gewinn(g: dict, a: dict, gegenfall16: dict) -> tuple[str, str]:
    """E3: Wer hat etwas von der Aktion? `g`: Ergebnis von gewinn(), `gegenfall16`: Zählung der 16 gefrorenen Zeilen bei diesem Einstandspreis (F.gewinn_zaehlung)."""
    if a["U"] < MIN_U:
        return "info", (f"Hier gibt es praktisch keinen Mehrabsatz (U = {zahl(a['U'], 3)}). Der Haushalt spart {zahl(g['haushalt'], 3)}, die Filiale ändert ihren Gewinn um "
                        f"{vorz(g['filiale'], 3)} (Einstandspreis {zahl(g['einstand'])}, Wochen 0 bis 26, Preiseinheiten je Haushalt).")
    basis = f"(Einstandspreis {zahl(g['einstand'])}, Wochen 0 bis 26, Preiseinheiten je Haushalt, nicht abgezinst)"
    gegen = (f" Gegenfall: In den {gegenfall16['zeilen']} Zeilen der Tabelle unten (σ, δ, ε; q = 0,05) ist die Gewinnänderung bei Einstandspreis {zahl(g['einstand'])} "
             f"in {gegenfall16['nicht_negativ']} Zeilen nicht negativ.")
    if g["filiale"] < 0:
        return "info", (f"Im Modell ohne neue Käufer spart der Haushalt {zahl(g['haushalt'])} und die Filiale verliert {zahl(-g['filiale'])} {basis}. "
                        f"Das gilt im Modell ohne neue Käufer, Markenwechsel und andere Artikel (Konstruktion); es hängt zusätzlich an Rabatt und Einstandspreis.{gegen}")
    return "info", (f"Hier spart der Haushalt {zahl(g['haushalt'])}, und die Gewinnänderung der Filiale ist nicht negativ ({vorz(g['filiale'])}) {basis}. "
                    f"Auch das gilt nur im Modell ohne neue Käufer, Markenwechsel und andere Artikel.{gegen}")


def verdict_filiale(r: dict, seed: int, eps: float) -> tuple[str, str]:
    """E4: Prognosefehler und Bestellschwankung in einem Lauf (400 Haushalte, 1040 Wochen)."""
    name = C.REGEL_NAMEN[r["regel"]]
    boden_name = C.REGEL_NAMEN[r["boden_regel"]]
    if not r["boden"] > 0:
        return "info", (f"In diesem Lauf (Zufalls-Seed {seed}; Regel: {name}) liegt der Prognosefehler bei {prozent(r['rmse'], 0)} der mittleren Wochennachfrage der Filiale. "
                        "Ohne Aktionen kauft hier kein Haushalt im Laden (bei regulärem Preis ist das Kaufziel null; der Verbrauch steigt so stark mit dem Vorrat, dass sich der Kauf nur "
                        "bei Aktion lohnt): Es gibt keinen Boden und keine Bestellschwankung ohne Aktionen zum Vergleich. Der Wert von ε ist nicht gemessen.")
    faktor = f", also das {zahl(r['rmse'] / r['boden'], 0)}-Fache" if r["boden"] > 0 else ""
    satz = (f"In diesem Lauf (Zufalls-Seed {seed}; Regel: {name}) liegt der Prognosefehler bei {prozent(r['rmse'], 0)} der mittleren Wochennachfrage der Filiale; "
            f"ohne Aktionen (Boden: {boden_name}) wären es {prozent(r['boden'])}{faktor}. ")
    if r["regel"] == "kal":
        satz += (f"Mit der Bestellregel q_t = d_{{t−1}} + (L+1)(ŷ_t − ŷ_{{t−1}}) schwingt die Bestellung bei bekanntem Kalender stark (Var(Bestellung)/Var(Nachfrage) = {zahl(r['verh1'])}): ein Regelartefakt, "
                 f"kein Peitscheneffekt, denn die Regel vervielfacht die bekannte Aktionsspitze. Bestellt die Filiale über die bekannte Nachfrage der Vorlaufzeit 1, sind es "
                 f"{zahl(r['kal_verh1'])} (ohne Aktionen, gleitendes Mittel 52 Wochen: {zahl(r['verh1_ohne'])}); "
                 f"{'mindestens eine Bestellung war dabei negativ (die Regel ist nicht auf null begrenzt)' if r['kal_neg1'] else 'keine Bestellung war negativ'}.")
    else:
        satz += (f"Die Bestellschwankung Var(Bestellung)/Var(Nachfrage) (Vorlaufzeit 1) ist {zahl(r['verh1'])} mit und {zahl(r['verh1_ohne'])} ohne Aktionen; "
                 "sie hängt an der Prognoseregel, die Tabelle unten zeigt alle vier Regeln.")
    if eps > 0:
        satz += f" Der Verbrauch steigt mit dem Vorrat (ε = {kurz(eps)}); der Wert von ε ist nicht gemessen."
    return "info", satz


def verdict_pack(e: dict) -> tuple[str, str]:
    """E5: Großpackung gegen Normalpackung: Mindestrabatt r* und die Wahl bei dem eingestellten Rabatt."""
    p, r = e["p"], e["rstar"]
    if r <= 0:
        aussage = f"Die Großpackung verschwendet hier nicht mehr als die Normalpackung (r* = {prozent(100 * r)}): Sie ist je verbrauchter Einheit schon ohne Rabatt nicht teurer."
    else:
        aussage = f"Die Großpackung braucht einen Mindestrabatt von r* = {prozent(100 * r)}, um je verbrauchter Einheit nicht teurer zu sein."
    kn, kg = e["kosten_normal"], e["kosten_gross"]
    wahl = "die Großpackung lohnt" if kg < kn - 1e-12 else "die Großpackung lohnt nicht" if kg > kn + 1e-12 else "beide kosten gleich viel"
    satz = (f"Bei λ = {kurz(p.lam)} Einheiten je Tag, Haltbarkeit {p.H} Tage und Packungen zu {p.q} und {p.m} Einheiten ist λH/m = {zahl(e['rel'])}. {aussage} "
            f"Bei {prozent(100 * p.rabatt, 0)} Rabatt kostet eine verbrauchte Einheit {zahl(kn, 3)} (Normalpackung) gegen {zahl(kg, 3)} (Großpackung): {wahl}.")
    if p.eps > 0:
        satz += f" Der Verbrauch steigt mit dem Rest in der Packung (ε = {kurz(p.eps)}); der Wert von ε ist nicht gemessen."
    return "info", satz


def verdict_stueck(s: dict, eps: float) -> tuple[str, str]:
    """E6: Stückgrenze je Fahrt: Mehrabsatz mit Grenze gegen ohne Grenze."""
    if s["U_basis"] < MIN_U:
        return "info", (f"Ohne Grenze gibt es hier praktisch keinen Mehrabsatz (U = {zahl(s['U_basis'], 3)}): Eine Grenze von {s['g']} Stück je Fahrt kann daran nichts Messbares ändern. "
                        "Das Modell hat keine erwartete Knappheit und sagt nichts über Hamsterkäufe.")
    anteil = 100 * s["U"] / s["U_basis"]
    if s["fahrt"] == "hart":
        wie = f"Eine harte Grenze von {s['g']} Stück je Fahrt (keine weitere Fahrt in der Woche)"
    else:
        wie = f"Mit höchstens {s['g']} Stück je Fahrt und weiteren Fahrten zu je {zahl(s['fahrt'])}"
    satz = (f"{wie} senkt den Mehrabsatz auf {prozent(anteil, 0)} des Werts ohne Grenze ({zahl(s['U'])} statt {zahl(s['U_basis'])} Stück je Haushalt); der Abbau nach 26 Wochen ist "
            f"{prozent(s['abbau'])} (ohne Grenze {prozent(s['abbau_basis'])}). Fahrtkosten sind erfunden; das Modell hat keine erwartete Knappheit und sagt nichts über Hamsterkäufe.")
    if eps > 0:
        satz += f" Der Wert von ε ({kurz(eps)}) ist nicht gemessen."
    return "info", satz


# --- Erklärtabellen je Auswahl ---------------------------------------------------------------------------------------------------------------
def tabelle_typen(a: dict) -> list[dict]:
    """Die Haushaltstypen der Auswahl: Lagerkosten, Mehrabsatz, Kaufziel bei Aktion mit leerem Lager, Abbau nach 26 Wochen."""
    return [dict(Lagerkosten=zahl(p["h"]), Anteil=prozent(100 * p["gewicht"], 0), Mehrabsatz=zahl(p["U"]), Kaufziel=p["kaufziel"],
                 Abbau=prozent(M.prozent(float(p["cum"][C.W_HORIZONT - 1]), p["U"]))) for p in a["je_typ"]]


def tabelle_verbrauch(eps: float, lager: int) -> list[dict]:
    """Verbrauchsrate je Woche bei 0, 7 und 14 Stück (und der Lagergrenze) Vorrat nach dem Kauf."""
    stufen = sorted({0, 7, C.IREF, lager})
    return [dict(Vorrat=s, Verbrauchsrate=zahl(1.0 * (1 + eps * s / C.IREF))) for s in stufen]


# --- Kernfragen (kurze Antworten aus denselben Rechnungen) --------------------------------------------------------------------------------------
def kern_loch(a: dict) -> tuple[str, str]:
    """Kernfrage 1: Wie viel vom Mehrabsatz fehlt hinterher?"""
    if a["U"] < MIN_U:
        return "info", f"Praktisch nichts: Der Mehrabsatz ist hier nur {zahl(a['U'], 3)} Stück je Haushalt, es gibt kein Vorziehen und kein Loch."
    return "info", (f"{prozent(a['abbau'][26])} nach 26 Wochen, {prozent(a['abbau'][8])} nach 8 und {prozent(a['abbau'][4])} nach 4 Wochen (Minderkauf in Prozent des Mehrabsatzes von "
                    f"{zahl(a['U'])} Stück je Haushalt; Bedingungen siehe Ansicht „Aktion und Loch“).")


def kern_rest(a: dict) -> tuple[str, str]:
    """Kernfrage 2: Woher kommt der Rest?"""
    if a["U"] < MIN_U:
        return "info", "Ohne nennenswerten Mehrabsatz gibt es keine Zerlegung."
    z = a["zerl"]
    return "info", (f"Nach 26 Wochen, in Prozent des Mehrabsatzes: Verschiebung {prozent(z['verschiebung'])}, Mehrverbrauch {prozent(z['mehrverbrauch'])}, weniger Notkäufe "
                    f"{prozent(z['notkaeufe'])}, Verderb {prozent(z['verderb'])}, Restbestand {prozent(z['rest'])}. „Weniger Notkäufe“ ist Absatz, der sonst außerhalb der Filiale stattfände.")


def kern_gewinn(g: dict) -> tuple[str, str]:
    """Kernfrage 3: Wer hat etwas von der Aktion?"""
    return "info", (f"Im Modell ohne neue Käufer spart der Haushalt {zahl(g['haushalt'])} und die Gewinnänderung der Filiale ist {vorz(g['filiale'])} (Einstandspreis {zahl(g['einstand'])}, "
                    "Wochen 0 bis 26, Preiseinheiten je Haushalt). Das ist eine Aussage über das Modell, nicht über Läden.")


def verdict_schwelle() -> tuple[str, str]:
    """E5, Raster: Wo lohnt sich die Großpackung nie? (gefrorene Tabelle, Rabatt 5 bis 40 %; die Prozentzahlen hängen an der Rasterbreite)"""
    teile = []
    for name in ("schmal", "vormessung", "breit"):
        k = F.pack_klasse_ab_schwelle(name)
        teile.append(f"{k['verluste']} von {k['faelle']}")
    git = F.pack_gitter_ab_schwelle()
    g = git["groesstes"]
    return "info", (f"Im Zufallsraster (je {F.pack_breite('vormessung')['faelle']} Fälle, drei Rasterbreiten, Rabatt 5 bis 40 %) war die Großpackung bei λH/m ≥ {zahl(P.SCHWELLE, 1)} in "
                    f"{' / '.join(teile)} Fällen teurer (schmal / mittel / breit). Im feinen Gitter (Normalpackung 1 Stück, Großpackung 2 bis 24 Einheiten, λ 0,25 bis 4, H 2 bis 40) liegt das größte r* in diesem Bereich bei "
                    f"{prozent(100 * g['rstar'], 2)} (m = {g['m']}, λ = {kurz(g['lam'])}, H = {g['H']}), also {'gerade über' if g['rstar'] > 0.05 else 'unter'} der unteren Rabattgrenze 5 %; "
                    f"darüber liegen {git['ueber_5']} von {git['punkte']} Gitterpunkten. Die Schwelle ist ein Befund im Raster und an der Rabattgrenze, kein Satz „nie ein Verlust“.")


def verdict_immer_nehmen() -> tuple[str, str]:
    """E5, Regel „Großpackung immer nehmen“ (bei jedem Rabatt):Verlustanteil und Mehrkosten hängen an der Rasterbreite."""
    zeilen = []
    for name, wort in (("schmal", "schmal"), ("vormessung", "mittel"), ("breit", "breit")):
        b = F.pack_breite(name)
        zeilen.append(f"{wort}: {prozent(100 * b['verlustanteil'])} der Fälle mit Verlust, im Mittel {prozent(100 * b['mehrkosten_alle'])} mehr je verbrauchter Einheit")
    return "info", ("Wer die Großpackung bei jedem Rabatt von 5 bis 40 % nimmt (Regel „immer nehmen“), zahlt je nach Rasterbreite verschieden viel: " + "; ".join(zeilen)
                    + ". Die Prozentzahlen sind keine Aussage über Haushalte; die Lage der Schwelle λH/m ist die Aussage.")


def pruefsimulation(hm: Haushaltsmodell, seed: int = C.DEFAULT_SEED, wiederholungen: int = C.PRUEF_WIEDERHOLUNGEN, haushalte: int = C.PRUEF_HAUSHALTE) -> dict:
    """Gepaarte Simulation gegen die exakte Ereignisstudie für den ersten der gewählten Haushaltstypen (12 Folgewochen)."""
    import vzk_sim as S
    gew = M.gewichte(hm.mischung)
    h = next(h for h, g in zip(C.HS_STANDARD, gew) if g > 0)
    m = M.loesen(1.0, h, hm.sigma, hm.eps, hm.q, hm.delta, hm.lager)
    out = S.gepaarte_simulation(m, C.PRUEF_WOCHEN, wiederholungen, haushalte, seed)
    out["h"] = h
    return out
