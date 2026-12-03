"""Research metrics from actual raw runs; money /2 = Mrd. WE."""
import gzip
import json
from pathlib import Path
import numpy as np


def summarize(path):
    path = Path(path)
    with gzip.open(path, "rt", encoding="utf8") as f:
        data = json.load(f)
    v = data["werte"]
    inferred=[]
    if 's08_gate_signal' not in v:
        v['s08_gate_signal']=v['s08_vorjahr']; inferred.append('s08_gate_signal = baseline s08_vorjahr')
    if 's08_service_faktor' not in v:
        v['s08_service_faktor']=v['s08_frei']; inferred.append('s08_service_faktor = baseline s08_frei')
    years = sorted(map(int, v["output"]))
    codes = data["codes"]
    mode=data.get("einstellungen",{}).get("s08_variante","basis")
    def a(field, yr):
        return np.asarray(v[field][str(yr)], dtype=float)
    annual, realp, nominalp, free = [], [], [], []
    max_gate_signal_error = 0.
    for yr in years:
        pop = a("pop", yr)
        hungry = a("s08_gruppen", yr).sum(1)
        quote = a("s08_quote", yr)
        if not np.allclose(hungry, quote * pop, rtol=1e-9, atol=1e-8):
            raise ValueError(("nutrition quote/count", yr))
        gate = a("s08_frei", yr) > .5
        prior = a("s08_vorjahr", yr)
        idx=len(annual)
        expected_prior=a("s08_quote",years[idx-1]) if idx else np.full_like(prior,-1.)
        if not np.allclose(prior,expected_prior,rtol=0,atol=1e-14):
            raise ValueError(("prior-year replay history",yr))
        expected_signal=np.mean([a("s08_quote",y) for y in years[max(0,idx-2):idx]],axis=0) if mode=='mittel2' and idx else prior
        if not np.allclose(a("s08_gate_signal",yr),expected_signal,rtol=0,atol=1e-14):
            raise ValueError(("variant signal/replay",mode,yr))
        if not idx:
            expected_gate=np.zeros_like(gate)
        elif mode=='hysterese':
            expected_gate=np.where(free[-1],prior<.002,prior<.001)
        else:
            expected_gate=expected_signal<.002
        if not np.array_equal(gate,expected_gate):
            raise ValueError(("variant gate",mode,yr))
        if mode=='wiederanlauf':
            previous_service=a("s08_service_faktor",years[idx-1]) if idx else np.zeros_like(prior)
            expected_service=np.where(gate,np.minimum(1.,previous_service+.25),0.)
        else:
            expected_service=np.clip(1.-prior/.002,0,1) if mode=='dienstegrad' and idx else gate.astype(float)
        if not np.allclose(a("s08_service_faktor",yr),expected_service,rtol=0,atol=1e-14):
            raise ValueError(("service factor",mode,yr))
        # Per-capita real payout. Current prices are an aggregate deflator.
        payout = a("b_basis", yr) / 2
        pc = np.divide(1000 * payout, pop, out=np.zeros_like(pop), where=pop > 0)
        rp = np.divide(pc, a("price", yr), out=np.zeros_like(pc), where=a("price", yr) > 0)
        realp.append(rp)
        nominalp.append(payout)
        free.append(gate)
        blocked = ~gate
        guard_fields = ["s08_waren_brutto", "s08_grund_brutto", "s08_umbau_bestellt", "s08_stadt_bestellt"]
        guard_max = max(float(np.max(np.abs(a(k, yr)[blocked]), initial=0.)) for k in guard_fields)
        if guard_max > 1e-7:
            raise ValueError(("protective gate output", yr, guard_max))
        service = a("staat_betriebe", yr) + a("gemeinde_betriebe", yr)
        reserves = float(sum(a(k, yr).sum() for k in ("br", "gr", "mr"))) / 2
        annual.append(dict(jahr=yr, population_mio=float(pop.sum()), hunger_mio=float(hungry.sum()),
            production_mrd_we=float(a("output", yr).sum() / 2),
            purchases_we_person=float(500 * a("h_cons", yr).sum() / pop.sum()),
            payout_mrd_we=float(payout.sum()), real_payout_we_person=float((rp * pop).sum() / pop.sum()),
            public_due_mrd_we=float(a("public_obligation", yr).sum() / 2),
            public_paid_mrd_we=float(a("public_paid", yr).sum() / 2),
            public_unfunded_mrd_we=float(a("public_unfunded", yr).sum() / 2),
            blocked_countries=int(blocked.sum()),
            free_despite_prior_hunger=int((gate & (prior >= .002)).sum()),
            service_while_blocked_mrd_we=float(service[blocked].sum() / 2),
            protection_output_max=guard_max,
            food_short_countries=int((a("nahrung_engpass", yr) > 1e-8).sum()),
            citizen_state_city_reserves_mrd_we=reserves))
    realp, nominalp, free = map(np.asarray, (realp, nominalp, free))
    def volatility(p):
        logs = np.log(np.maximum(p, 1e-300))
        d = np.diff(logs, axis=0)
        valid = (p[1:] > 0) & (p[:-1] > 0)
        alt = (np.sign(d[1:]) != np.sign(d[:-1])) & (np.abs(d[1:]) > .15) & (np.abs(d[:-1]) > .15) & valid[1:] & valid[:-1]
        counts = alt.sum(0)
        return {"countries_with_at_least_four_alternations": int((counts >= 4).sum()),
                "alternations": int(alt.sum()), "mean_abs_log_change": float(np.mean(np.abs(d[valid]))),
                "p95_abs_log_change": float(np.quantile(np.abs(d[valid]), .95)),
                "country_alternations": {c: int(n) for c, n in zip(codes, counts) if n}}
    aggregate = dict(start=years[0], end=years[-1], years=len(years), countries=len(codes),
        hunger_million_person_years=sum(x["hunger_mio"] for x in annual),
        mean_hunger_mio=float(np.mean([x["hunger_mio"] for x in annual])),
        mean_hunger_after_start_mio=float(np.mean([x["hunger_mio"] for x in annual[1:]])) if len(annual)>1 else None,
        final_hunger_mio=annual[-1]["hunger_mio"],
        mean_production_mrd_we=float(np.mean([x["production_mrd_we"] for x in annual])),
        mean_purchases_we_person=float(np.mean([x["purchases_we_person"] for x in annual])),
        mean_public_unfunded_mrd_we=float(np.mean([x["public_unfunded_mrd_we"] for x in annual])),
        mean_public_paid_mrd_we=float(np.mean([x["public_paid_mrd_we"] for x in annual])),
        mean_public_unfunded_after_start_mrd_we=float(np.mean([x["public_unfunded_mrd_we"] for x in annual[1:]])) if len(annual)>1 else None,
        mean_public_paid_after_start_mrd_we=float(np.mean([x["public_paid_mrd_we"] for x in annual[1:]])) if len(annual)>1 else None,
        free_despite_prior_hunger_country_years=sum(x["free_despite_prior_hunger"] for x in annual),
        service_while_blocked_mrd_we_sum=sum(x["service_while_blocked_mrd_we"] for x in annual),
        gate_switches=int((free[1:] != free[:-1]).sum()),
        cash_error_max=max(abs(x) for x in data["pruefung"].values()),
        nominal_country_payout_volatility=volatility(nominalp),
        real_per_capita_payout_volatility=volatility(realp))
    sample={}
    for code in ("GBR", "JPN", "FRA", "FIN"):
        c=codes.index(code)
        sample[code]={str(y):{"payout_mrd_we":float(nominalp[i,c]),"real_payout_we_person":float(realp[i,c]),"gate_free":bool(free[i,c]),"hunger_quote":float(a("s08_quote",y)[c])} for i,y in enumerate(years)}
    return {"archive": str(path), "unit_note": "money_raw/2=Mrd.WE; persons are millions; real payout uses current model price and population; alternation criterion is consecutive absolute log-change>0.15 with sign reversal",
            "aggregate": aggregate, "annual": annual, "examples": sample,"inferred_baseline_observables":inferred}

