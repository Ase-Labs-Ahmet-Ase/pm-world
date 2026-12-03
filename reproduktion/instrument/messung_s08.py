"""S-08-Personenquote: Menschen, denen das Geld für ausreichende Ernährung fehlt (Entscheidung vom 29.11.2026).

Die Sperre folgt der Ernährungsquote des letzten abgeschlossenen Jahres. Die frühere Messung an der örtlichen
Sicherungslinie mit Warenkorb und Wohnen wird daneben als *_breit ausgewiesen und steuert nichts.
"""
import math
import numpy as np
import s08_steuerung as _s08steuerung

def personenquote(kaeufe, menschen, hilfe, preis, keil, linie_real, streuung, laden):
    """Quellgleicher Zielhilfefall je_person.messen(grenze='linie')."""
    n=np.asarray(menschen,dtype=float)
    summe=np.sum(n,axis=1)
    if np.any(summe<=0): raise ValueError("Fehlender Bevölkerungsnenner")
    k=np.asarray(keil,dtype=float)
    if np.any(k<=0) or np.any(preis<=0):raise ValueError("Ungültige Ladenpreise")
    pro=np.divide(kaeufe,n,out=np.zeros_like(n),where=n>0)
    h=np.divide(hilfe/preis[:,None]/k,n,out=np.zeros_like(n),where=n>0)
    vorher=np.maximum(pro-h,1e-6)
    line=np.maximum(linie_real[:,None]/(k if laden else 1.),1e-12)
    def phi(z):return .5*(1+np.vectorize(math.erf,otypes=[float])(z/math.sqrt(2)))
    z=(np.log(line)-np.log(vorher)+streuung**2/2)/streuung
    offen=n*np.maximum(0.,line*phi(z)-vorher*phi(z-streuung))
    reich=np.clip(h*n/np.maximum(offen,1e-12),0,1)
    anteil_vor=phi(z)
    anzahl=n*(1-reich)*anteil_vor
    return np.sum(anzahl,axis=1)/summe, np.sum(n*anteil_vor,axis=1)/summe, anzahl


def ernaehrungsquote(kaeufe, menschen, hilfe, preis, keil, linie_real, streuung, laden, mu):
    """Anteil der Menschen, denen das Geld für ausreichende Ernährung fehlt.

    Quellgleich zur Auswertung je_person.messen(grenze='hunger', vorsichtig=False, reichweite=1):
    Grenze exp(mu) je Land; die gezielte Hilfe wird an der örtlichen Sicherungslinie bemessen.
    Rückgabe: Quote nach Hilfe je Land, Quote vor Hilfe je Land, Menschen nach Hilfe je Land und Gruppe.
    """
    n=np.asarray(menschen,dtype=float)
    summe=np.sum(n,axis=1)
    if np.any(summe<=0): raise ValueError("Fehlender Bevölkerungsnenner")
    k=np.asarray(keil,dtype=float)
    if np.any(k<=0) or np.any(preis<=0):raise ValueError("Ungültige Ladenpreise")
    sg=np.asarray(streuung,dtype=float)
    if sg.ndim==1: sg=sg[:,None]
    def phi(z):return .5*(1+np.vectorize(math.erf,otypes=[float])(z/math.sqrt(2)))
    kopf=np.divide(kaeufe,n,out=np.zeros_like(n),where=n>0)
    z=np.exp(np.asarray(mu,dtype=float))[:,None]
    nach=phi((np.log(z)-np.log(np.maximum(kopf,1e-12))+sg**2/2)/sg)
    h_roh=np.asarray(hilfe,dtype=float)
    if not h_roh.any():
        anteil=nach; vor_anteil=nach
    else:
        h=np.divide(h_roh/preis[:,None]/k,n,out=np.zeros_like(n),where=n>0)
        vor=np.maximum(kopf-h,1e-6)
        c=np.maximum(linie_real[:,None]/(k if laden else 1.),1e-12)*np.ones_like(n)
        d=(np.log(c)-np.log(vor)+sg**2/2)/sg
        luecke=n*np.maximum(0.,c*phi(d)-vor*phi(d-sg))
        dk=np.clip(h*n/np.maximum(luecke,1e-12),0,1)
        vor_anteil=phi((np.log(z)-np.log(vor)+sg**2/2)/sg)
        anteil=np.where(z<=c,(1-dk)*vor_anteil,nach)
    anzahl=n*anteil
    return np.sum(anzahl,axis=1)/summe, np.sum(n*vor_anteil,axis=1)/summe, anzahl


def patch_s08_basis(source):
    def einmal(a,b):
        nonlocal source
        if source.count(a)!=1:raise ValueError((a, source.count(a)))
        source=source.replace(a,b)
    einmal('import numpy as np','import numpy as np\nfrom messung_s08 import personenquote, ernaehrungsquote')
    einmal('        hunger_vorjahr=None;', '''        s08_quote=None
        s08_linie_alt=None
        hunger_vorjahr=None;''')
    einmal('            start_br,start_gr,start_mr=', '''            s08_hat_vorjahr = s08_quote is not None
            s08_q_vor = s08_quote.copy() if s08_hat_vorjahr else np.full(n,-1.)
            s08_limit=1./s["s08_nenner"]
            s08_freigabe = ((s08_q_vor <= s08_limit) if s["s08_gleich_frei"] else (s08_q_vor < s08_limit)) if s08_hat_vorjahr else np.full(n,bool(s.get("s08_start_frei",False)),dtype=bool)
            if s.get('zweckabgaben') and s['zweckabgaben'].get('erst_menschen',0):
                exc_zusatz=np.where(s08_freigabe,exc_zusatz,0.)
                grund_zusatz=np.where(s08_freigabe,grund_zusatz,0.)
            s08_waren_ist=exc_zusatz.copy()
            s08_grund_ist=grund_zusatz.copy()
            start_br,start_gr,start_mr=''')
    einmal("np.clip(1-ratio(hunger_vorjahr.sum(1)*price,nominal*s['zweckabgaben'].get('hunger_schwelle',.001)),0.,1.)","s08_freigabe.astype(float)")
    einmal("np.clip(1-ratio(hunger_vorjahr.sum(1)*price,nominal*_sk.get('hunger_schwelle',.001)),0.,1.)","s08_freigabe.astype(float)")
    einmal("(hunger_vorjahr.sum(1)*price<=nominal*_za.get('hunger_schwelle',.001))","s08_freigabe")
    einmal('_okb=(hunger_vorjahr.sum(1)<=1e-9)','_okb=s08_freigabe.copy()')
    einmal('_ok=(hunger_vorjahr.sum(1)<=1e-9)','_ok=s08_freigabe.copy()')
    einmal("_lw=np.ones(n) if hunger_vorjahr is None else s08_freigabe.astype(float)","_lw=s08_freigabe.astype(float)")
    einmal("if _sk.get('erst_menschen',0) and hunger_vorjahr is not None:","if _sk.get('erst_menschen',0):")
    einmal("_satt=np.ones(n) if not _za.get('erst_menschen',0) or hunger_vorjahr is None else s08_freigabe","_satt=np.ones(n) if not _za.get('erst_menschen',0) else s08_freigabe")
    einmal("            if s.get('zweckabgaben') and grund_extra.any():","            s08_an_gemeinde=np.zeros(n)\n            if s.get('zweckabgaben') and grund_extra.any():")
    einmal("national_in=national_in-_gm;local_in=local_in+_gm","national_in=national_in-_gm;local_in=local_in+_gm;s08_an_gemeinde=_gm.copy()")
    einmal('            measurements = dict(','''            s08_linie_jetzt=(linie_korb+linie_wohnen)/np.maximum(price,1e-12)
            s08_linie_verwendet=s08_linie_jetzt if s08_linie_alt is None else s08_linie_alt
            s08_keil=sach_keil
            if s08_keil is None or np.allclose(s08_keil,1.):
                s08_keil=np.broadcast_to(np.clip(paid[:,:7].sum(1)/np.maximum(real_h_cons.sum(1)*price,1e-12),.8,2.)[:,None],real_h_cons.shape)
            s08_quote_breit,s08_vor_hilfe_breit,s08_gruppen_breit=personenquote(real_h_cons,pop.sum(1),hilfe_h,price,s08_keil,s08_linie_verwendet,_sg_land if _sg_land is not None else .4,s.get('sachleistung')==2)
            s08_quote,s08_vor_hilfe,s08_gruppen=ernaehrungsquote(real_h_cons,pop.sum(1),hilfe_h,price,s08_keil,s08_linie_verwendet,np.asarray(s['s08_sigma'],dtype=float),s.get('sachleistung')==2,np.asarray(s['s08_mu'],dtype=float))
            s08_linie_alt=s08_linie_jetzt.copy()
            measurements = dict(s08_schwellen_nenner=np.full(n,s["s08_nenner"]),s08_gleich_frei=np.full(n,s["s08_gleich_frei"]),s08_waren_brutto=zuschlag_ein,s08_erstattung=zuschlag_frei.sum(1),s08_staat=zuschlag_ein-zuschlag_frei.sum(1),s08_grund_brutto=grund_extra,s08_gemeinde=s08_an_gemeinde,s08_waren_satz=s08_waren_ist,s08_grund_satz=s08_grund_ist,s08_quote=s08_quote.copy(),s08_vor_hilfe=s08_vor_hilfe,s08_vorjahr=s08_q_vor,s08_frei=s08_freigabe.astype(float),s08_gruppen=s08_gruppen,s08_linie=s08_linie_verwendet,s08_quote_breit=s08_quote_breit,s08_vor_hilfe_breit=s08_vor_hilfe_breit,s08_gruppen_breit=s08_gruppen_breit,s08_linie_ernaehrung=np.exp(np.asarray(s['s08_mu'],dtype=float)),s08_streuung=np.asarray(s['s08_sigma'],dtype=float),''')
    einmal("        hunger_vorjahr=None;", "        s08_stadt_rest=np.zeros(self.n_projects)\n        hunger_vorjahr=None;")
    einmal("            convert_demand = np.minimum(conversion_tasks*price,GDP*d['military']*.28*price)", """            convert_demand = np.minimum(conversion_tasks*price,GDP*d['military']*.28*price)
            s08_umbau_ruht=np.where(s08_freigabe | (not s.get('mk_vorrang',True)),0.,convert_demand)
            convert_demand=convert_demand-s08_umbau_ruht""")
    einmal("            project_prepaid = np.zeros((self.n_projects,2))", """            project_prepaid = np.zeros((self.n_projects,2))
            s08_stadt_anfang=s08_stadt_rest.copy()
            s08_stadt_neu=np.zeros(self.n_projects);s08_stadt_ab=np.zeros(self.n_projects)
            s08_stadt_sp=np.zeros(self.n_projects,dtype=bool)
            s08_stadt_bestellt=np.zeros(n);s08_stadt_bezahlt=np.zeros(n);s08_stadt_rot_ist=np.zeros(n)""")
    einmal("                stadtanteil = project.get('kassenanteil',.38)", """                s08_stadt_sp[k]=bool(s.get('mk_vorrang',True) and not(s08_freigabe[sponsor] and s08_freigabe[receiver]))
                if s08_stadt_sp[k]:
                    s08_stadt_neu[k]=budget_bau/max(unit,1e-12)
                    s08_stadt_rest[k]+=s08_stadt_neu[k]
                    budget_bau=0.
                else:
                    budget_bau+=s08_stadt_rest[k]*unit
                stadtanteil = project.get('kassenanteil',.38)""")
    einmal("                actual = paid[receiver,pid]", """                actual = paid[receiver,pid]
                s08_stadt_bestellt[receiver]+=budgets[receiver,pid]
                s08_stadt_bezahlt[receiver]+=actual
                if s08_stadt_sp[k]:
                    s08_stadt_rot_ist[receiver]+=actual+budgets[receiver,pid]
                else:
                    s08_stadt_ab[k]=min(s08_stadt_rest[k],actual/max(price[receiver],1e-12))
                    s08_stadt_rest[k]-=s08_stadt_ab[k]""")
    einmal("            measurements = dict(", """            s08_pa=np.zeros(n);s08_pn=np.zeros(n);s08_pb=np.zeros(n);s08_pe=np.zeros(n)
            for ki,(_,empf,_) in enumerate(self.projects):
                s08_pa[empf]+=s08_stadt_anfang[ki];s08_pn[empf]+=s08_stadt_neu[ki];s08_pb[empf]+=s08_stadt_ab[ki];s08_pe[empf]+=s08_stadt_rest[ki]
            measurements = dict(s08_umbau_ruht=s08_umbau_ruht,s08_umbau_bestellt=budgets[:,P_CONVERT],s08_umbau_geliefert=buy[:,P_CONVERT].sum(1),s08_umbau_bezahlt=paid[:,P_CONVERT],s08_stadt_anfang=s08_pa,s08_stadt_neu=s08_pn,s08_stadt_ab=s08_pb,s08_stadt_ende=s08_pe,s08_stadt_bestellt=s08_stadt_bestellt,s08_stadt_bezahlt=s08_stadt_bezahlt,s08_stadt_rot_ist=s08_stadt_rot_ist,""")

    return source


def patch_s08(source):
    """Geltender Wiederanlauf; alternative Steuerung im Runner ausdrücklich wählbar."""
    return _s08steuerung.patch(patch_s08_basis(source), _s08steuerung.MODE, 1.0)
