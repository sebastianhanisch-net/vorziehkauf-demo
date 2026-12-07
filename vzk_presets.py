"""Einstellungen, Permalink, Presets und Zufalls-Seed-Button.

Jede Ansicht zeigt nur ihre eigenen Regler. Streamlit verwirft den Zustand eines nicht gezeichneten Reglers; deshalb stehen alle Werte
zusätzlich unter KEPT und werden vor jedem Lauf von dort zurückgeholt (`werte_sichern`)."""

import random
from dataclasses import dataclass

import streamlit as st

import vzk_constants as C

KEPT = "vzk_werte"


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    choices: tuple | None = None


FAHRT_WERTE = tuple(str(x) for x in C.CAP_FAHRT)          # „hart“, „0.3“, „0.1“, „0.03“ (als Text, damit die Adresszeile eindeutig bleibt)
CAP_EPS_WERTE = (0.0, 0.5)                                # nur dafür gibt es vorgerechnete Zeilen (tools/vzk_make_tabellen.py stueckgrenze)

SETTING_SPECS = {
    "vzk_ansicht": SettingSpec("ansicht", str, C.ANSICHTEN[0], choices=C.ANSICHTEN),
    "delta_select": SettingSpec("delta", float, 0.3, choices=C.DELTA_WERTE),
    "q_select": SettingSpec("q", float, 0.05, choices=C.Q_WERTE),
    "sigma_select": SettingSpec("sigma", float, 0.0, choices=C.SIGMA_WERTE),
    "eps_select": SettingSpec("eps", float, 0.0, choices=C.EPS_WERTE),
    "lager_select": SettingSpec("lager", int, C.LAGER_STANDARD, choices=C.LAGER_WERTE),
    "mischung_select": SettingSpec("typen", str, "alle", choices=tuple(C.TYP_MISCHUNGEN)),
    "einstand_select": SettingSpec("einstand", float, 0.6, choices=C.EINSTAND_WERTE),
    "regel_select": SettingSpec("regel", str, "ma4", choices=C.REGELN),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
    "pk_lam_select": SettingSpec("pk_lam", float, 0.5, choices=C.PK_LAMBDA_WERTE),
    "pk_h_slider": SettingSpec("pk_h", int, 14, C.PK_H_MIN, C.PK_H_MAX),
    "pk_q_slider": SettingSpec("pk_q", int, 4, C.PK_Q_MIN, C.PK_Q_MAX),
    "pk_faktor_select": SettingSpec("pk_faktor", int, 3, choices=C.PK_FAKTOREN),
    "pk_rabatt_select": SettingSpec("pk_rabatt", float, 0.2, choices=C.PK_RABATT_WERTE),
    "pk_eps_select": SettingSpec("pk_eps", float, 0.0, choices=C.PK_EPS_WERTE),
    "cap_eps_select": SettingSpec("cap_eps", float, 0.0, choices=CAP_EPS_WERTE),
    "cap_g_slider": SettingSpec("cap_g", int, 2, C.CAP_G_MIN, C.CAP_G_MAX),
    "cap_fahrt_select": SettingSpec("cap_fahrt", str, "hart", choices=FAHRT_WERTE),
}
PRESET_KEYS = {
    "ansicht": "vzk_ansicht", "eps": "eps_select", "sigma": "sigma_select", "mischung": "mischung_select", "regel": "regel_select",
    "pk_h": "pk_h_slider", "pk_rabatt": "pk_rabatt_select", "cap_g": "cap_g_slider",
}


def fahrt_wert(text: str):
    """Fahrtkosten aus der Auswahl: „hart“ (keine weitere Fahrt) oder eine Zahl."""
    return "hart" if text == "hart" else float(text)


def fahrt_name(text: str) -> str:
    return "hart (keine weitere Fahrt)" if text == "hart" else f"weitere Fahrt kostet {text.replace('.', ',')}"


def preset_werte(name) -> dict:
    """Vollständige Einstellungen eines Presets: {state_key: Wert}; fehlende Angaben sind die Standardwerte."""
    angaben = {PRESET_KEYS[k]: v for k, v in C.PRESETS[name].items()}
    return {state_key: angaben.get(state_key, spec.default) for state_key, spec in SETTING_SPECS.items()}


def werte_sichern():
    """Vor dem Zeichnen: Werte gezeichneter Regler merken, Werte verworfener Regler zurückholen."""
    gemerkt = st.session_state.setdefault(KEPT, {})
    for key, spec in SETTING_SPECS.items():
        wert = st.session_state.get(key)
        if wert is not None:
            gemerkt[key] = wert
        st.session_state[key] = gemerkt.get(key, spec.default)


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def aus_adresse(spec: SettingSpec, text: str):
    """Wert eines Adressparameters, auf Grenzen bzw. Auswahl beschränkt; None, wenn er unbrauchbar ist."""
    try:
        wert = spec.caster(text)
    except (ValueError, TypeError):
        return None
    if spec.choices is not None:
        return next((c for c in spec.choices if c == wert), None)
    if wert != wert:                                            # "nan"
        return None
    if spec.lo is not None:
        wert = max(spec.lo, wert)
    if spec.hi is not None:
        wert = min(spec.hi, wert)
    return spec.caster(wert)


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            wert = aus_adresse(spec, qp[spec.url_param])
            if wert is not None:
                st.session_state[state_key] = wert
    st.session_state["permalink_loaded"] = True


def sync_query_params():
    """Die Adresszeile spiegelt die Konfiguration (nur Werte, die vom Standard abweichen, dazu die Ansicht und der Zufalls-Seed)."""
    try:
        neu = {}
        for state_key, spec in SETTING_SPECS.items():
            wert = st.session_state[state_key]
            if wert != spec.default or state_key in ("vzk_ansicht", "seed_input"):
                neu[spec.url_param] = str(wert)
        if dict(st.query_params) != neu:
            st.query_params.from_dict(neu)
    except Exception:
        pass


def apply_preset(name):
    gemerkt = st.session_state.setdefault(KEPT, {})
    for state_key, wert in preset_werte(name).items():
        st.session_state[state_key] = gemerkt[state_key] = wert


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None (jeder Eintrag in SETTING_SPECS zählt)."""
    for name in C.PRESETS:
        soll = preset_werte(name)
        if all(st.session_state.get(state_key, spec.default) == soll[state_key] for state_key, spec in SETTING_SPECS.items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    gemerkt = st.session_state.setdefault(KEPT, {})
    st.session_state["seed_input"] = gemerkt["seed_input"] = random.randint(0, C.SEED_MAX)
