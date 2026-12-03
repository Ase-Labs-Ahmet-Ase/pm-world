"""Stufe 3 der Rechenkern-Korrektur: städtische Betriebe, Energie und gemeinsame Beteiligungen der Städte („Kettenhemd“).

Auftrag des Urhebers vom 1. Dezember 2026 (Beschreibung in Methode.md). Baut auf Stufe 2 auf (Stadtgebühren, Mieten,
drei Punkte); stufe3.vor() läuft nach stufe2.vor() und vor den übrigen Patches.

Einstellung s['stufe3'] (fehlt sie, rechnet das Modell wie Stufe 2):
  anlage_quote  Anteil dessen, was die Stadtkasse seit der Anlage im Vorjahr dazugewonnen hat, der angelegt wird (Standard .5)
  ruecklage     Rücklage der Stadt in Jahren laufender Aufgaben, die nicht angelegt wird (Standard .5)
  aussen        Höchstanteil der Anlage außerhalb der eigenen Stadt (N-06: ein Drittel); geht über die Städtepartnerschaften
                des Rechenkerns (Projekte ST_*) an Partnerstädte in anderen Ländern
  sektoren      Aufteilung auf Landwirtschaft und Nahrung / Industrie, Energie und Bau (Stadtwerke) / Dienstleistungen
                (Standard .15/.55/.30)
  max_anteil    Höchstanteil aller Städte am Kapital einer Branche in einem Land (Standard .33, wie EIG-02)
  kapazitaet    höchstens dieser Anteil der gewöhnlichen Anlagenbestellung der Betriebe je Land und Branche (Standard .10),
                damit die Bestellungen der Städte Haushalte und Staat am Markt nicht verdrängen
                Neue Anteile nur in Ländern ohne Warenmangel bei Nahrung oder Industrie und Bau im Vorjahr (erst die Menschen).

Ablauf je Jahr:
  1. Freies Geld der Stadt = Zuwachs der Kasse seit der Anlage im Vorjahr, höchstens bis zur Rücklage (nach laufenden Aufgaben,
     Investitionsanteil und Wohnungsbau). Der angesammelte Bestand bleibt für Sozial- und Gesundheitsleistungen der Stadt.
     Solange im Land der Stadt oder der Partnerstadt gehungert wird (S-08-Schwelle), werden dort keine neuen Anteile gekauft (N-35).
  2. Die Stadt legt das Geld als Eigenkapital in die Betriebe der Zielbranche; die Betriebe kaufen damit Anlagen über ihre
     gewöhnliche Investitionsbestellung. Nicht Geliefertes geht an die Stadt zurück.
  3. Das so gebaute Kapital gehört anteilig der Stadt; sie erhält ihren Anteil an den Ausschüttungen der Betriebe
     (wie auswärtige Eigentümer nach EIG-02). Die Ausschüttung zählt zum Überschuss der Stadt (Gewinnregel: ohne offene
     Aufgabe die Hälfte in den Bürgertopf).
"""
import numpy as np

FELDER = ('st3_inv st3_inv_aussen st3_bezahlt st3_rueck st3_div st3_div_land st3_kapital st3_kapital_land st3_anteil '
          'st3_frei st3_grenz st3_inj_land st3_rueck_land st3_anlagen_bezahlt st3_anlagen_gesamt st3_anlagen_budget st3_kapital_neu').split()


def _ersetzer(quelle):
    box = [quelle]

    def einmal(a, b, anzahl=1):
        if box[0].count(a) != anzahl:
            raise ValueError(('Stufe 3: Stelle nicht eindeutig', a[:90], box[0].count(a)))
        box[0] = box[0].replace(a, b)
    return box, einmal


def vor(source):
    """Nach stufe2.vor(): nutzt dessen Zustände (_st2_*), Wohnungsbau und Kontenabgleich."""
    box, einmal = _ersetzer(source)
    einmal('import numpy as np', 'import numpy as np\nfrom stadtanlagen import resttermine_stadt')
    # Zustände vor der Jahresschleife (Teil des Schnappschusses von regel_b2)
    einmal('        def liquid():', '''        _st3=s.get('stufe3') or {}
        _st3_an=float(bool(_st3)); _st3_q=float(_st3.get('anlage_quote',.5)); _st3_res=float(_st3.get('ruecklage',.5))
        _st3_aus=float(_st3.get('aussen',1/3)); _st3_sek=np.asarray(_st3.get('sektoren',(.15,.55,.30)),dtype=float)
        _st3_max=float(_st3.get('max_anteil',.33)); _st3_kq=float(_st3.get('kapazitaet',.10)); _st3_mref=np.full(n,np.inf)
        _st3_P=np.zeros((n,n))
        for _st3_pj in self.projects:
            if str(_st3_pj[2].get('id','')).startswith('ST_') and _st3_pj[0]!=_st3_pj[1]:
                _st3_P[_st3_pj[0],_st3_pj[1]]+=float(_st3_pj[2].get('annual',0.))
        _st3_P=_st3_P/np.maximum(_st3_P.sum(1,keepdims=True),1e-12); _st3_hatp=(_st3_P.sum(1)>0).astype(float)
        _st3_E=np.zeros((n,n,3)); _st3_auf=np.zeros((n,n,3)); _st3_inj=np.zeros((n,3)); _st3_w=np.zeros((n,n,3))
        _st3_rf=np.zeros((n,3)); _st3_div=np.zeros(n); _st3_div_land=np.zeros((n,3)); _st3_inv=np.zeros(n)
        _st3_inv_aus=np.zeros(n); _st3_rueck_m=np.zeros(n); _st3_rueck_f=np.zeros(n); _st3_bez=np.zeros(n); _st3_frei=np.zeros(n)
        _st3_divm=np.zeros((n,n)); _st3_grenz=np.zeros(n)
        _st3_paid=np.zeros((n,3)); _st3_cap_budget=np.zeros((n,3)); _st3_kapital_neu=np.zeros((n,3))
        def liquid():''')
    # Ausschüttung: Die Städte erhalten den Anteil ihres Kapitals an den Dividenden der Betriebe (wie EIG-02 auswärtige Eigentümer)
    einmal('            public_div,dividend_rank,dividend_h=stakes.distribute(dividenden_dom)\n', '''            _st3_et=_st3_E.sum(0)
            _st3_div_land=dividends*np.clip(ratio(_st3_et,np.maximum(K,1e-12)),0.,_st3_max)
            if np.any(_st3_div_land>dividenden_dom+1e-8):raise ArithmeticError("Überzeichnete Dividendenansprüche der Stadt")
            dividenden_dom=dividenden_dom-_st3_div_land
            _st3_divm=(np.divide(_st3_E,_st3_et[None,:,:],out=np.zeros_like(_st3_E),where=_st3_et[None,:,:]>1e-12)*_st3_div_land[None,:,:]).sum(2)
            _st3_div=_st3_divm.sum(1)
            M+=_st3_div
            public_div,dividend_rank,dividend_h=stakes.distribute(dividenden_dom)
''')
    # Anlage (N-06, K-02, K-03; N-35) dort, wo die gewöhnliche Investitionsbestellung der Betriebe feststeht:
    # angelegt wird nur ein Teil dessen, was die Stadtkasse seit der Anlage im Vorjahr dazugewonnen hat (nicht der angesammelte
    # Bestand), über der Rücklage, und je Land und Branche höchstens _st3_kq der gewöhnlichen Anlagenbestellung (keine Verdrängung
    # von Haushalten und Staat am Markt) und höchstens _st3_max Eigentumsanteil aller Städte.
    einmal('            fixed_budget = np.minimum(np.maximum(0,F-input_budget),invest_demand)\n', '''            _st3_auf=np.zeros((n,n,3)); _st3_inj=np.zeros((n,3)); _st3_inv=np.zeros(n); _st3_inv_aus=np.zeros(n); _st3_frei=np.zeros(n)
            if _st3_an and phase>0:
                _st3_fr=np.asarray(s08_freigabe,dtype=float)
                _st3_frei=np.minimum(np.maximum(0.,M-_st3_mref),np.maximum(0.,M-_st2_vorrat-local_target-bildung_gemeinde_ausgabe-_st3_res*local_target))
                _st3_soll=_st3_q*_st3_frei*_st3_fr
                _st3_ziel=(1-_st3_aus*_st3_hatp)[:,None]*np.eye(n)+(_st3_aus*_st3_hatp)[:,None]*_st3_P*_st3_fr[None,:]
                _st3_wunsch=(_st3_soll[:,None]*_st3_ziel)[:,:,None]*_st3_sek[None,None,:]
                _st3_raum=np.minimum(np.maximum(0.,_st3_max*K-_st3_E.sum(0))*price[:,None],_st3_kq*np.maximum(invest_demand,0.))
                _st3_raum=_st3_raum*(~np.asarray(engpass_vorjahr)[:,:2].any(1)).astype(float)[:,None]   # nur ohne Mangel bei Nahrung, Industrie und Bau im Vorjahr
                _st3_sum=_st3_wunsch.sum(0)
                _st3_kf=np.minimum(1.,np.divide(_st3_raum,_st3_sum,out=np.ones_like(_st3_raum),where=_st3_sum>0))
                _st3_auf=_st3_wunsch*_st3_kf[None,:,:]
                _st3_inj=_st3_auf.sum(0)
                _st3_inv=_st3_auf.sum((1,2)); _st3_inv_aus=_st3_inv-np.einsum('iis->i',_st3_auf)
                M-=_st3_inv
            _st3_mref=M.copy()
            F+=_st3_inj; invest_demand=invest_demand+_st3_inj   # Stufe 3: Eigenkapital der Stadt in die Anlagenbestellung der Betriebe
            fixed_budget = np.minimum(np.maximum(0,F-input_budget),invest_demand)
            _st3_cap_budget=fixed_budget.copy(); _st3_paid=np.zeros_like(_st3_inj)
''')
    einmal('market=resttermine(frueh,F,budgets,mixes,capacity,input_at_price*1.024,invest_demand,marktrunde,direct,exc_satz)',
           'market,_st3_paid=resttermine_stadt(frueh,F,budgets,mixes,capacity,input_at_price*1.024,invest_demand,marktrunde,direct,exc_satz,_st3_inj)')
    # Nach dem Markt: nicht Geliefertes zurück an die Stadt
    einmal('            _st2_vorrat=np.maximum(0.,_st2_vorrat-_st2_bau_bezahlt)\n', '''            _st2_vorrat=np.maximum(0.,_st2_vorrat-_st2_bau_bezahlt)
            if not termine:
                _st3_qf=np.clip(np.divide(paid[:,P_FCAP],_st3_cap_budget,out=np.zeros_like(_st3_inj),where=_st3_cap_budget>1e-12),0.,1.)
                _st3_paid=_st3_inj*_st3_qf
            _st3_rf=np.maximum(0.,_st3_inj-_st3_paid)
            if np.any(_st3_paid>paid[:,P_FCAP]+1e-8):raise ArithmeticError("Stadtanlage übersteigt bezahlte Anlagen")
            if np.any(_st3_rf>F+1e-8):raise ArithmeticError("Rückgabe der städtischen Einlage nicht gedeckt")
            F-=_st3_rf
            _st3_w=np.divide(_st3_auf,_st3_inj[None,:,:],out=np.zeros_like(_st3_auf),where=_st3_inj[None,:,:]>1e-12)
            _st3_rueck_m=(_st3_w*_st3_rf[None,:,:]).sum((1,2)); M+=_st3_rueck_m; _st3_rueck_f=_st3_rf.sum(1)
            _st3_bez=_st3_inv-_st3_rueck_m
''')
    # Kapital der Stadt: ihr Anteil an den gelieferten Anlagen der Betriebe
    einmal("            K = K*(1-p['depreciation'])+capex\n", """            K = K*(1-p['depreciation'])+capex
            _st3_pz=np.clip(np.divide(_st3_inj-_st3_rf,paid[:,P_FCAP],out=np.zeros_like(_st3_inj),where=paid[:,P_FCAP]>1e-12),0.,1.)
            _st3_kapital_neu=capex*_st3_pz
            _st3_E=_st3_E*(1-p['depreciation'])+_st3_w*_st3_kapital_neu[None,:,:]
""")
    # Ströme über die Grenze (Kettenhemd) wie die privaten Ströme nach EIG-02 im Verrechnungskonto und in der Geldprüfung je Land
    einmal('            if aufbau_aktiv:clearing_flow=clearing_flow+privat_grenz;national_money_error=national_money_error-privat_grenz\n', '''            if aufbau_aktiv:clearing_flow=clearing_flow+privat_grenz;national_money_error=national_money_error-privat_grenz
            _st3_X=_st3_auf.sum(2)-(_st3_w*_st3_rf[None,:,:]).sum(2)-_st3_divm; _st3_X=_st3_X-np.diag(np.diag(_st3_X))
            _st3_grenz=_st3_X.sum(0)-_st3_X.sum(1)   # Nettozufluss je Land: Eigenkapital hinein, Rückgaben und Ausschüttungen hinaus
            clearing_flow=clearing_flow+_st3_grenz;national_money_error=national_money_error-_st3_grenz   # Stufe 3: Kettenhemd
''')
    # Gewinnregel der Stadt: Ausschüttungen zählen wie Gebühren und Mieten zum Überschuss
    einmal('.5*np.minimum(_st2_sg_ein+_st2_miete,np.maximum(M-_st2_vorrat,0.))',
           '.5*np.minimum(_st2_sg_ein+_st2_miete+_st3_div,np.maximum(M-_st2_vorrat,0.))')
    # Kontenabgleich
    einmal('            m_error+=_st2_3p_rueck;b_error-=_st2_3p_rueck   # Stufe 2: nicht verbautes Geld zurück zum Bürger\n', '''            m_error+=_st2_3p_rueck;b_error-=_st2_3p_rueck   # Stufe 2: nicht verbautes Geld zurück zum Bürger
            m_error+=_st3_inv;firm_cash_error=firm_cash_error-_st3_inj.sum(1)   # Stufe 3: Eigenkapital der Stadt in Betriebe
            m_error-=_st3_rueck_m;firm_cash_error=firm_cash_error+_st3_rueck_f   # Stufe 3: nicht Geliefertes zurück
            m_error-=_st3_div   # Stufe 3: Anteil der Stadt an den Ausschüttungen (Haushaltsseite steckt in dividenden_dom)
''')
    # Messfelder
    einmal('            measurements = dict(', '''            measurements = dict(st3_inv=_st3_inv,st3_inv_aussen=_st3_inv_aus,st3_bezahlt=_st3_bez,st3_rueck=_st3_rueck_m,
                st3_div=_st3_div,st3_div_land=_st3_div_land.sum(1),st3_kapital=(_st3_E.sum(2)*price[None,:]).sum(1),
                st3_kapital_land=(_st3_E.sum(0)*price[:,None]).sum(1),st3_anteil=ratio(_st3_E.sum((0,2)),np.maximum(K.sum(1),1e-12)),
                st3_frei=_st3_frei,st3_grenz=_st3_grenz,st3_inj_land=_st3_inj.sum(1),st3_rueck_land=_st3_rf.sum(1),
                st3_anlagen_bezahlt=_st3_paid.sum(1),st3_anlagen_gesamt=paid[:,P_FCAP].sum(1),st3_anlagen_budget=_st3_cap_budget.sum(1),st3_kapital_neu=_st3_kapital_neu.sum(1),''', 1)
    return box[0]
