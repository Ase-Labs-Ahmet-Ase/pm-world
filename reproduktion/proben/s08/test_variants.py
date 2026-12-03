"""Meaningful boundary/replay/reach tests for the variant layer."""
import ast
import argparse
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path
import numpy as np
from variant_patch import patch, install_reach, MODES

HERE = Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument("--instrument",type=Path,required=True)
parser.add_argument("--paket",type=Path,required=True)
args=parser.parse_args()
INSTR=args.instrument.resolve()
sys.path.insert(0, str(INSTR))
import messung_s08
import stufe2
import stufe3
import regel_b2

source = (args.paket / "Rechnung/Kern_1-9-6_2026-11-24/kern/Modell/modell.py").read_text("utf8")
pre = getattr(messung_s08,"patch_s08_basis",messung_s08.patch_s08)(stufe3.vor(stufe2.vor(source)))
checks = []
for mode in MODES:
    text = patch(pre, mode)
    final = stufe2.nach(regel_b2.patch(text))
    compile(final, mode, "exec")
    # Snapshot list is literal in the transformed replay dictionary comprehension.
    if "'_s08v_history'" not in final or "'_s08v_prev_free'" not in final:
        raise ValueError("New state omitted from replay snapshot")
    # Execute exact generated decision section, isolated from the large economy.
    a = text.index("            _s08v_signal=")
    b = text.index("            if s.get('zweckabgaben')", a)
    decision = "\n".join(line[12:] for line in text[a:b].splitlines())
    def decide(q, history=(), priorfree=False, available=True, previous_service=0.):
        env = dict(np=np, n=1, s08_q_vor=np.array([q]), s08_limit=.002,
                   s08_hat_vorjahr=available, _s08v_history=[np.array([x]) for x in history],
                   _s08v_prev_free=np.array([priorfree]), _s08v_prev_dienst=np.array([previous_service]),s={"s08_gleich_frei": False})
        exec(decision, env)
        return bool(env['s08_freigabe'][0]), float(env['_s08v_dienst'][0])
    if decide(-1, available=False) != (False, 0.):
        raise ValueError((mode, "first year not protective"))
    if mode == "basis":
        if decide(.002)[0] or not decide(np.nextafter(.002, 0))[0]: raise ValueError("Strict equality boundary")
    if mode == "mittel2":
        if not decide(.003, [0., .003])[0]: raise ValueError("Mean2 test not using exactly prior history")
    if mode == "hysterese":
        if decide(.0015, priorfree=False)[0] or not decide(.0015, priorfree=True)[0] or decide(.002, priorfree=True)[0]:
            raise ValueError("Hysteresis state or upper boundary")
    if mode == "dienstegrad":
        if decide(.002)[1] != 0 or decide(.003)[1] != 0 or decide(.001)[1] != .5: raise ValueError("Service pause/gradient")
    if mode == "wiederanlauf":
        if decide(.002,previous_service=1)[1] != 0 or decide(0,previous_service=.25)[1] != .5 or decide(0,previous_service=.9)[1] != 1: raise ValueError("Service restart/cap/pause")
    checks.append({"mode":mode,"compile":True,"replay_state_captured":True,"exact_decision_boundaries":True,"patched_sha256":hashlib.sha256(final.encode()).hexdigest()})

original = messung_s08.ernaehrungsquote
n = np.full((1,7),100.)
aid = 1.026138699288011
inputs = [n*(1+aid), n, n*aid, np.ones(1), np.ones((1,7)), np.full(1,2.), np.full(1,.5), False, np.zeros(1)]
baseline = original(*inputs)
install_reach(messung_s08,.9)
reach90 = messung_s08.ernaehrungsquote(*inputs)
if not (abs(baseline[0][0])<1e-12 and math.isclose(reach90[0][0], .1*baseline[1][0],rel_tol=1e-9)):
    raise ValueError("Reach90 must preserve exactly the unreached pre-help tail")
# Above the local aid line, the published reference keeps the original after-tail.
inputs[-1] = np.full(1,math.log(3.))
if not np.allclose(original(*inputs)[0],messung_s08.ernaehrungsquote(*inputs)[0]): raise ValueError("Reach multiplier wrongly applied above aid line")
out={"variant_checks":checks,"reach90_exact_published_scalar_semantics":True,"base_reach100_quote":float(baseline[0][0]),"reach90_quote":float(reach90[0][0]),"before_quote":float(baseline[1][0]),"no_product_changes":True}
(HERE/'variant_tests.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
print(json.dumps(out,ensure_ascii=False))

