"""Explicit S-08 rules. The author selected the staged service restart on03Dec2026."""
import inspect
import math
import numpy as np

MODES = ("basis", "mittel2", "hysterese", "dienstegrad", "wiederanlauf")
DESCRIPTIONS = {
    "basis": "Unveränderte strenge Vorjahressperre q<0,002; volle Freigabe darunter.",
    "mittel2": "Gate nach Mittel der bis zu zwei letzten Abschlüsse; kann bei akut schlechtem Vorjahr verzögert sperren.",
    "hysterese": "Sperre weiter ab q>=0,002; Wiederfreigabe erst unter q<0,001.",
    "dienstegrad": "Strenges Schutzgate bleibt; nur Bürgertopf-Dienste mit clip(1-q/0,002,0,1), bei Hunger volle Pause.",
    "wiederanlauf": "Strenges Schutzgate bleibt; nur Bürgertopf-Dienste nach Freigabe um höchstens0,25/Jahr wieder öffnen; bei Hunger sofort volle Pause.",
}


def once(source, old, new):
    n = source.count(old)
    if n != 1:
        raise ValueError(f"Variant patch anchor count {n}: {old[:120]}")
    return source.replace(old, new)


def patch(source, mode, reach=1.0):
    """Called after patch_s08 and before regel_b2 snapshot generation.

    New state is therefore included in the existing replay snapshot. Probe stages
    cannot accidentally advance the history or hysteresis state.
    """
    if mode not in MODES or not 0 <= reach <= 1:
        raise ValueError((mode, reach))
    source = once(source, "        def liquid():", "        _s08v_history=[]\n        _s08v_prev_free=np.zeros(n,dtype=bool)\n        _s08v_prev_dienst=np.zeros(n)\n        def liquid():")
    old = '            s08_freigabe = ((s08_q_vor <= s08_limit) if s["s08_gleich_frei"] else (s08_q_vor < s08_limit)) if s08_hat_vorjahr else np.full(n,bool(s.get("s08_start_frei",False)),dtype=bool)'
    lines = ["            _s08v_signal=s08_q_vor.copy()"]
    if mode == "mittel2":
        lines += ["            if _s08v_history: _s08v_signal=np.mean(np.asarray(_s08v_history[-2:]),axis=0)"]
        lines += ['            s08_freigabe = (_s08v_signal < s08_limit) if s08_hat_vorjahr else np.full(n,bool(s.get("s08_start_frei",False)),dtype=bool)']
    elif mode == "hysterese":
        lines += ['            s08_freigabe = np.where(_s08v_prev_free,s08_q_vor<s08_limit,s08_q_vor<.5*s08_limit) if s08_hat_vorjahr else np.full(n,bool(s.get("s08_start_frei",False)),dtype=bool)']
    else:
        lines += [old]
    if mode == "dienstegrad":
        lines += ["            _s08v_dienst=np.clip(1.-s08_q_vor/s08_limit,0.,1.) if s08_hat_vorjahr else np.zeros(n)"]
    elif mode == "wiederanlauf":
        lines += ["            _s08v_dienst=np.where(s08_freigabe,np.minimum(1.,_s08v_prev_dienst+.25),0.)"]
    else:
        lines += ["            _s08v_dienst=s08_freigabe.astype(float)"]
    source = once(source, old, "\n".join(lines))
    # This is the unique state-core service transfer, not the levy or project gate.
    source = once(source, "_f=s08_freigabe.astype(float);_bed_m=_bed_m*_f;_bed_g=_bed_g*_f", "_f=_s08v_dienst;_bed_m=_bed_m*_f;_bed_g=_bed_g*_f")
    anchor = "            s08_linie_alt=s08_linie_jetzt.copy()"
    source = once(source, anchor, anchor + "\n            _s08v_history.append(s08_quote.copy())\n            _s08v_history=_s08v_history[-2:]\n            _s08v_prev_free=s08_freigabe.copy()\n            _s08v_prev_dienst=_s08v_dienst.copy()")
    source = once(source, "measurements = dict(s08_umbau_ruht=", f"measurements = dict(s08_service_faktor=_s08v_dienst,s08_gate_signal=_s08v_signal,s08_reichweite=np.full(n,{reach!r}),s08_umbau_ruht=")
    compile(source, f"s08_variant_{mode}.py", "exec")
    return source


def install_reach(module, reach):
    """Change only the published within-group reach multiplier, before gate feedback.

    Exactly matches hilfen/ernaehrung.scalar: non-reached persons retain the
    pre-help tail where the nutrition line is no higher than the local aid line.
    Budgets/group averages remain the model's aggregates; this is a targeting
    sensitivity, not a fully individual household model.
    """
    if not 0 <= reach <= 1:
        raise ValueError(reach)
    if reach == 1:
        return None
    code = inspect.getsource(module.ernaehrungsquote)
    old = "dk=np.clip(h*n/np.maximum(luecke,1e-12),0,1)"
    if code.count(old) != 1:
        raise ValueError("Reach formula changed; require source review")
    code = code.replace(old, f"dk={reach!r}*np.clip(h*n/np.maximum(luecke,1e-12),0,1)")
    namespace = dict(module.__dict__)
    exec(compile(code, "s08_reichweite.py", "exec"), namespace)
    module.ernaehrungsquote = namespace["ernaehrungsquote"]
    return code


# Nutzerentscheidung03.12.2026: wiederanlauf ist der geltende Standard.
MODE = "wiederanlauf"
