

METRICS = ["output","h_cons","new_capex","public_capex","personal_b","gewinnabgabe","state_in","local_in",
           "zw_lohnbasis","zw_gewinnbasis","zw_versicherungsbasis"]

EXTRA = METRICS[-3:]

def patch(text):
    anchor = "            recovered = _verdeckt_erfasst*identified[:,None]"
    calc = """            zw_delta = np.zeros_like(identified)
            if year >= 2034 and s.get('zw_anteil', 0):
                if np.any(_unerfasst != 0) or np.any(erfasst < 1 - 1e-12):
                    raise ValueError("Registration incomplete")
                zw_delta = (1 - identified) * s['zw_anteil']
                identified = identified + zw_delta
"""
    marker = "                profit=net_profit.sum(1)+vers.gewinn,"
    fields = """                zw_lohnbasis=(_verdeckt_erfasst*zw_delta[:,None]).sum(1),
                zw_gewinnbasis=assessed.sum(1)*np.clip(p['hidden_profit']*d['informal'],0,.45)*zw_delta,
                zw_versicherungsbasis=np.maximum(0,vers.gewinn)*np.clip(p['hidden_profit']*d['informal'],0,.45)*zw_delta,
"""
    for old,new in ((anchor,calc+anchor),(marker,fields+marker)):
        if text.count(old)!=1: raise ValueError("Unexpected model source")
        text=text.replace(old,new)
    return text
