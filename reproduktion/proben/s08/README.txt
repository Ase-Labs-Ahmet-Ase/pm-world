S-08 research variants / Untersuchungsvarianten

Requirements: Python 3.10+, NumPy; the corrected main instrument directory; the
public kernel/input archives unpacked together as described by LESEN.md.
No additional API, service, network request or model dependency is used.

The folder can be placed at reproduktion/proben/s08. Commands below work from it.
Replace PACKAGE with the unpacked PM_World_1-9-7 folder. OUTPUT must be a new
directory for every run. No existing result archive is overwritten.

Historical, 2006-2024:
  python -B -X utf8 run_variant.py --instrument ../../instrument --paket PACKAGE --out OUTPUT --mode wiederanlauf --reach 1 --historisch --bis 2024

Future, 2027-2100:
  python -B -X utf8 run_variant.py --instrument ../../instrument --paket PACKAGE --out OUTPUT --mode wiederanlauf --reach 1 --bis 2100

Modes: basis, mittel2, hysterese, dienstegrad, wiederanlauf.
Reach: 1.0 / 0.9 / 0.8. Each reach run feeds its measured quote back into future
S-08 decisions. The separately saved posthoc reach bands keep the macro path fixed.
Full definitions, tradeoffs, units and selection criteria: S08_Varianten_Methodik.txt.

Boundary, replay-state and targeting tests:
  python -B -X utf8 test_variants.py --instrument ../../instrument --paket PACKAGE

The runner stores the exact variant source and generated model, input hashes,
raw observations, the standard cash checks and summary.json. The raw money unit
is converted to billions WE by division by2; population numbers are millions.
Before reusing an extracted package, run the main package verification procedure.

The corrected main instrument now uses wiederanlauf by default (author decision
on3December2026). Its --s08-modus basis option retains the earlier hard service
switch. s08_integration.py is a portable bridge for other hosts and provides
configure(mode='wiederanlauf',reach=1.0),
restores the original functions before configuration and returns three extra
raw measurement fields. Call it before building the patched class, append those
fields to the measurement list, and persist the selected mode/reach in run settings.
The main CLI persists the selected mode in run settings. Each rule-changing
dataset/version must state its mode.
The integration proposal never changes taxes/projects independently of the
selected variant; wiederanlauf keeps their original strict protective gate.

No symmetric payout cap was half-implemented. A funded lower bound would require
an explicitly governed smoothing reserve and complete cash-account integration.
