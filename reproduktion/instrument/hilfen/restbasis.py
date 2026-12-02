

EXTRA=["zus_lohn","zus_gewinn","zus_gewinn_versicherung","registrierungsquote","phase_mess","teilnahme_mess"]

def patched(src):
    anchor="            recovered = _verdeckt_erfasst*identified[:,None]"
    part="""            hist_q = s.get('hist_q',0)
            hist_roll = hist_q * phase * join
            hist_lohn = (_verdeckt_erfasst * np.maximum(0., 1-_unerfasst-identified[:,None])
                         * hist_roll[:,None])
            hist_firma = hist_roll * (1-identified) * np.all(_unerfasst==0,axis=1)
            assert np.all(hist_lohn>=0) and np.all(hist_firma>=0)
            assert np.all(hist_lohn<=_verdeckt_erfasst*(1-_unerfasst)+1e-8)
            assert np.all(hist_firma+identified<=1+1e-12)
"""
    p="            formal_profit = np.minimum(1,1-np.clip(p['hidden_profit']*d['informal'],0,.45)*(1-identified))"
    m="                profit=net_profit.sum(1)+vers.gewinn,"
    for old,new in ((anchor,part+anchor+"\n            if hist_q: recovered = recovered + hist_lohn"),
                    (p,p+"\n            if hist_q: formal_profit=np.minimum(1,formal_profit+np.clip(p['hidden_profit']*d['informal'],0,.45)*hist_firma)"),
                    (m,"""                zus_lohn=hist_lohn.sum(1),zus_gewinn=assessed.sum(1)*np.clip(p['hidden_profit']*d['informal'],0,.45)*hist_firma,
                zus_gewinn_versicherung=np.maximum(0.,vers.gewinn)*np.clip(p['hidden_profit']*d['informal'],0,.45)*hist_firma,
                registrierungsquote=erfasst,phase_mess=np.full(n,phase),teilnahme_mess=join,
"""+m)):
        assert src.count(old)==1,old
        src=src.replace(old,new)
    return src
