"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, Permalink, Reglerbereiche."""

import vzk_constants as C
import vzk_evaluation as ev
import vzk_presets as P


def test_jedes_preset_hat_hilfe_und_nur_bekannte_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) <= set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_presetwerte_liegen_in_den_reglerbereichen():
    for name in C.PRESETS:
        for key, wert in P.preset_werte(name).items():
            spec = P.SETTING_SPECS[key]
            if spec.choices is not None:
                assert wert in spec.choices, (name, key, wert)
            elif spec.lo is not None:
                assert spec.lo <= wert <= spec.hi, (name, key, wert)


def test_standard_preset_ist_die_voreinstellung():
    erstes = next(iter(C.PRESETS))
    assert C.PRESETS[erstes] == {}
    assert all(P.preset_werte(erstes)[k] == s.default for k, s in P.SETTING_SPECS.items())


def test_voreinstellung_ist_die_standardzelle():
    hm = ev.Haushaltsmodell()
    assert (hm.delta, hm.q, hm.sigma, hm.eps, hm.lager, hm.mischung) == (0.3, 0.05, 0.0, 0.0, C.LAGER_STANDARD, "alle")
    assert P.SETTING_SPECS["delta_select"].default == hm.delta and P.SETTING_SPECS["q_select"].default == hm.q
    assert P.SETTING_SPECS["lager_select"].default == hm.lager == 14


def test_kein_preset_ist_ein_doppelgaenger():
    werte = [tuple(sorted(P.preset_werte(n).items())) for n in C.PRESETS]
    assert len(set(werte)) == len(werte)


def test_jeder_schluessel_der_presets_zeigt_auf_eine_einstellung():
    assert set(P.PRESET_KEYS.values()) <= set(P.SETTING_SPECS)
    urls = [s.url_param for s in P.SETTING_SPECS.values()]
    assert len(set(urls)) == len(urls)


def test_aus_adresse_begrenzt_und_weist_unbrauchbares_ab():
    spec = P.SETTING_SPECS["pk_h_slider"]
    assert P.aus_adresse(spec, "999") == C.PK_H_MAX and P.aus_adresse(spec, "-5") == C.PK_H_MIN
    assert P.aus_adresse(spec, "x") is None and P.aus_adresse(spec, "nan") is None
    choice = P.SETTING_SPECS["eps_select"]
    assert P.aus_adresse(choice, "1.5") == 1.5 and P.aus_adresse(choice, "1.1") is None and P.aus_adresse(choice, "abc") is None
    assert P.aus_adresse(P.SETTING_SPECS["cap_fahrt_select"], "0.1") == "0.1" and P.aus_adresse(P.SETTING_SPECS["cap_fahrt_select"], "teuer") is None
    seed = P.SETTING_SPECS["seed_input"]
    assert P.aus_adresse(seed, "-3") == 0 and P.aus_adresse(seed, str(C.SEED_MAX + 5)) == C.SEED_MAX


def test_fahrtwerte():
    assert P.fahrt_wert("hart") == "hart" and P.fahrt_wert("0.03") == 0.03
    assert set(P.FAHRT_WERTE) == {"hart", "0.3", "0.1", "0.03"}
    assert "hart" in P.fahrt_name("hart") and P.fahrt_name("0.1").endswith("0,1")


def test_reglerbereiche_sind_geordnet_und_ohne_nullwahrscheinlichkeit():
    for werte in (C.DELTA_WERTE, C.Q_WERTE, C.SIGMA_WERTE, C.EPS_WERTE, C.EINSTAND_WERTE, C.LAGER_WERTE, C.PK_LAMBDA_WERTE, C.PK_RABATT_WERTE, C.PK_EPS_WERTE):
        assert list(werte) == sorted(set(werte))
    assert min(C.Q_WERTE) > 0 and max(C.Q_WERTE) < 1 and min(C.DELTA_WERTE) > 0 and max(C.DELTA_WERTE) < 1
    assert C.LAGER_STANDARD in C.LAGER_WERTE and min(C.EINSTAND_WERTE) > 0 and max(C.EINSTAND_WERTE) < 1
