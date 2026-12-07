"""Rechnet die gefrorenen Tabellen der Demo (vzk_tab_*.json) mit demselben Code wie die App.

    python tools/vzk_make_tabellen.py                 # alle fünf schreiben
    python tools/vzk_make_tabellen.py abbau zufall   # nur diese (abbau, zufall, filiale, grosspackung, stueckgrenze)
    python tools/vzk_make_tabellen.py --check        # neu rechnen und mit den Dateien vergleichen, Rückgabewert 1 bei Abweichung

Vergleich bei --check: Zählungen, Texte und Listenlängen exakt, Gleitkommazahlen mit relativer Toleranz 1e-7 (BLAS und Bibliotheksversionen weichen in den
letzten Stellen ab). Die Haushaltsrechnung ist exakt (kein Zufall); Filiale, Zufallsraster der Großpackung und Simulationen nutzen SplitMix64 (vzk_rng).
Rechenzeit grob: abbau 2 min, zufall 2 bis 3 min, filiale 4 min, grosspackung 1 min, stueckgrenze 15 s (ein Rechenkern)."""

import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import vzk_tabellen as T  # noqa: E402

TOL = 1e-7


def unterschiede(a, b, pfad="", ausgabe=None):
    """Alle Stellen, an denen zwei JSON-Bäume abweichen (Gleitkomma relativ TOL)."""
    ausgabe = [] if ausgabe is None else ausgabe
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            ausgabe.append(f"{pfad}: Schlüssel {sorted(set(a) ^ set(b))}")
        for k in a.keys() & b.keys():
            unterschiede(a[k], b[k], f"{pfad}/{k}", ausgabe)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            ausgabe.append(f"{pfad}: Länge {len(a)} gegen {len(b)}")
        for i, (x, y) in enumerate(zip(a, b)):
            unterschiede(x, y, f"{pfad}[{i}]", ausgabe)
    elif isinstance(a, float) or isinstance(b, float):
        if a is None or b is None or not math.isclose(a, b, rel_tol=TOL, abs_tol=1e-9):
            ausgabe.append(f"{pfad}: {a} gegen {b}")
    elif a != b:
        ausgabe.append(f"{pfad}: {a!r} gegen {b!r}")
    return ausgabe


def main(argv):
    pruefen = "--check" in argv
    namen = [a for a in argv if not a.startswith("--")] or list(T.BAUER)
    fehler = 0
    for name in namen:
        t0 = time.time()
        neu = json.loads(json.dumps(T.BAUER[name](), ensure_ascii=False))
        datei = ROOT / T.DATEIEN[name]
        if pruefen:
            alt = json.loads(datei.read_text(encoding="utf-8"))
            diff = unterschiede(alt, neu)
            print(f"{name}: {'gleich' if not diff else str(len(diff)) + ' Abweichungen'} ({time.time() - t0:.0f} s)", flush=True)
            for z in diff[:10]:
                print("   ", z)
            fehler += bool(diff)
        else:
            datei.write_text(json.dumps(neu, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            print(f"{name}: geschrieben nach {datei.name} ({datei.stat().st_size // 1024} KB, {time.time() - t0:.0f} s)", flush=True)
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
