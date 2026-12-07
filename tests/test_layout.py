"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben, Ansichten.

Die Hervorhebung ist zustandslos (`aktives_preset` vergleicht jeden Eintrag aus SETTING_SPECS mit dem Preset). Der Test unten prüft für jeden Regler in seiner
Ansicht, dass eine Änderung die Hervorhebung aufhebt."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import vzk_constants as C
import vzk_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")
STANDARD = next(iter(C.PRESETS))
# Preset, in dessen Ansicht der Regler sichtbar ist
ANSICHT_PRESET = {
    **dict.fromkeys(("delta_select", "q_select", "sigma_select", "eps_select", "lager_select", "mischung_select", "einstand_select"), STANDARD),
    **dict.fromkeys(("regel_select", "seed_input"), "Kalender bekannt"),
    **dict.fromkeys(("pk_lam_select", "pk_h_slider", "pk_q_slider", "pk_faktor_select", "pk_rabatt_select", "pk_eps_select"), "Großpackung, kurze Haltbarkeit"),
    **dict.fromkeys(("cap_eps_select", "cap_g_slider", "cap_fahrt_select"), "Stückgrenze 2"),
}


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at.sidebar, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} steht nicht in der Seitenleiste")


def _ist_preset(zustand: dict) -> bool:
    return any(all(zustand[k] == w for k, w in P.preset_werte(name).items()) for name in C.PRESETS)


def _anderer_wert(at, regler, key):
    """Ein anderer Wert, der die Einstellungen nicht zufällig in ein anderes Preset verwandelt (sonst bliebe dieses zu Recht hervorgehoben)."""
    spec = P.SETTING_SPECS[key]
    zustand = {k: at.session_state[k] for k in P.SETTING_SPECS}
    if spec.choices is not None:
        kandidaten = [c for c in spec.choices if c != regler.value]
    elif key == "seed_input":
        kandidaten = [int(regler.value) + 1]
    else:
        kandidaten = [spec.lo if regler.value != spec.lo else spec.hi]
        kandidaten = [float(k) if spec.caster is float else int(k) for k in kandidaten]
    for k in kandidaten:
        if not _ist_preset({**zustand, key: k}):
            return k
    raise AssertionError(key)


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    typen = _typen(_app())
    assert [name for name, typ in typen.items() if typ == "primary"] == [STANDARD]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    at.run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    for key, wert in P.preset_werte(name).items():
        assert at.session_state[key] == wert, key


def test_jeder_regler_aller_ansichten_steht_in_setting_specs_und_ist_erreichbar():
    gesehen = set()
    for name in set(ANSICHT_PRESET.values()):
        at = _app()
        at.sidebar.button(key=f"preset_{name}").click().run()
        gesehen |= {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
    assert not gesehen - set(P.SETTING_SPECS), "Regler ohne Eintrag in SETTING_SPECS"
    assert gesehen == set(P.SETTING_SPECS) - {"vzk_ansicht"} == set(ANSICHT_PRESET)


@pytest.mark.parametrize("key", list(ANSICHT_PRESET))
def test_jede_aenderung_eines_reglers_hebt_die_hervorhebung_auf(key):
    at = _app()
    name = ANSICHT_PRESET[key]
    at.sidebar.button(key=f"preset_{name}").click().run()
    regler = _regler(at, key)
    regler.set_value(_anderer_wert(at, regler, key)).run()
    assert not at.exception, [str(e) for e in at.exception]
    assert "primary" not in _typen(at).values(), key
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _typen(at)[name] == "primary"


def test_ansichtswechsel_hebt_auf_und_behaelt_die_werte():
    at = _app()
    at.sidebar.select_slider(key="eps_select").set_value(1.0).run()
    at.get("button_group")[0].set_value("grosspackung").run()
    assert not at.exception, [str(e) for e in at.exception]
    assert "primary" not in _typen(at).values()
    assert {w.key for w in at.sidebar.select_slider} == {"pk_lam_select", "pk_rabatt_select", "pk_eps_select"}
    at.get("button_group")[0].set_value("aktion").run()
    assert at.sidebar.select_slider(key="eps_select").value == 1.0


def test_zufalls_seed_knopf_aendert_den_seed():
    at = _app()
    at.sidebar.button(key="preset_Kalender bekannt").click().run()
    vorher = at.session_state["seed_input"]
    at.sidebar.button[len(C.PRESETS)].click().run()
    assert not at.exception
    assert at.session_state["seed_input"] != vorher
    assert at.query_params["seed"] == str(at.session_state["seed_input"])


def test_permalink_wird_uebernommen_und_begrenzt():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.query_params["ansicht"] = "grosspackung"
    at.query_params["pk_h"] = "999"
    at.query_params["pk_lam"] = "x"
    at.query_params["pk_rabatt"] = "0.25"
    at.run()
    assert not at.exception
    assert at.session_state["vzk_ansicht"] == "grosspackung" and at.session_state["pk_h_slider"] == C.PK_H_MAX
    assert at.session_state["pk_lam_select"] == P.SETTING_SPECS["pk_lam_select"].default and at.session_state["pk_rabatt_select"] == 0.25


def test_expander_und_kernfragen():
    at = _app()
    titel = [e.label for e in at.expander]
    for t in ("💬 In einfachen Worten", "🔧 Wie wir das erreichen – vollständiger Methodenvergleich", "⚠️ Annahmen, Grenzen und bekannte Probleme", "📐 Mathematische Formulierung"):
        assert t in titel
    assert titel[0] == "💬 In einfachen Worten"
    assert titel[-1] == "📐 Mathematische Formulierung"
    assert any("Kernfragen" in m.value for m in at.markdown)
    assert sum(1 for m in at.markdown if m.value.startswith(("**1. ", "**2. ", "**3. "))) == 3


def test_exakt_knopf_zeigt_den_vergleich():
    at = _app()
    vorher = len(at.dataframe)
    at.button(key="exakt_start").click().run()
    assert not at.exception and len(at.dataframe) == vorher + 1
    tabellen = [d.value for d in at.dataframe if "Simulation" in d.value.columns]
    assert len(tabellen) == 1 and list(tabellen[0]["Größe (Stück je Haushalt)"].str[:6]) == ["Mehrab", "Minder", "Differ"]
    assert (tabellen[0]["z"].str.replace("−", "-").str.replace(",", ".").astype(float).abs() <= 3.5).all()
