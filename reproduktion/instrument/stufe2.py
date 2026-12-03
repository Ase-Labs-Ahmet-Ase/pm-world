"""Stufe 2 der Rechenkern-Korrektur: Vorgaben des Urhebers vom 1. Dezember 2026 (Beschreibung in Methode.md).

Einstellung s['stufe2'] (fehlt sie, rechnet das Modell unverändert):
  staat_lohn      Anteil des Staates an den Löhnen im öffentlichen Dienst unter PM (OFF-03: 1.0; bisher fest .75)
  stadt_invest    Anteil der Investitionen, den die Stadt trägt (OFF-03: Gebäude und städtische Infrastruktur; OECD-Wert .55)
  gebuehr_anteil  Kosten der gebührenfähigen Leistungen in Anteilen des BIP (S-02: Müll .0036, Abwasser .0015, Wasser ~.002)
  gebuehr_tempo, gebuehr_abbau   Regler wie beim S-08-Zuschlag (.5 / .1)
  bloecke         P-08: Liste (Personalanteil, Lohnstufen des Blocks); Bezug ist die unterste Stufe des eigenen Blocks
  stadt_gebuehr, stadtwerke      städtische Gebühren / Stadtwerke-Überschuss in Anteilen des BIP
  dauer_3p        1.0: die drei Punkte werden immer erhoben („Jonglierbälle“); erst Rente, dann Staat, der Rest an die Stadt
  wohn_ziel       Obergrenze des städtischen Wohnungsbestands in Anteilen des nominalen BIP (Planung, Standard .45)
  miete           Mietertrag je Jahr auf den Wohnungsbestand (Standard .04); Mieter zahlen an die Stadt statt an private
                  Vermieter, daher aus der Kasse der Dienstleister (Branche 2), höchstens 30 % davon
  wohn_abschreibung  Abnutzung des Wohnungsbestands je Jahr (Standard .02)

Zwei Teile, weil regel_b2 jedes Jahr dreifach mit Schnappschuss rechnet: vor() läuft VOR patch_s08/patch_b2 (neue Zustände
werden Teil des Schnappschusses), nach() läuft NACH patch_b2 (dessen eigener Code enthält ebenfalls .75*pub_target).
"""

FELDER = ('st2_lohn_staat st2_stadt_soll st2_stadt_budget st2_stadt_bezahlt st2_stadt_offen st2_geb_kosten st2_geb_rate '
          'st2_geb_soll st2_geb_ein st2_geb_ueberschuss st2_geb_luecke st2_lohnfaktor st2_stadt_geb st2_stadtwerke st2_stadt_ueberschuss '
          'st2_3p_stadt st2_bau_budget st2_bau_bezahlt st2_wohnungen st2_miete st2_3p_rueck st2_vorrat st2_vorrat_anfang st2_vorrat_infrastruktur st2_vorrat_wohnen st2_vorrat_neu st2_vorrat_anpassung').split()


def _ersetzer(quelle):
    def einmal(a, b, anzahl=1):
        nonlocal_q = quelle_box[0]
        if nonlocal_q.count(a) != anzahl:
            raise ValueError(('Stufe 2: Stelle nicht eindeutig', a[:90], nonlocal_q.count(a)))
        quelle_box[0] = nonlocal_q.replace(a, b)
    quelle_box = [quelle]
    return quelle_box, einmal


def vor(source):
    box, einmal = _ersetzer(source)
    # Hilfsfunktion P-08 nach Bereichen
    einmal('from haushalte import (oeffentlicher_lohnfaktor,', 'from haushalte import (WAGE_WEIGHTS as _ST2_W, oeffentlicher_lohnfaktor,')
    einmal('from versicherung import Versicherungsbetrieb,gewinnsatz\n', '''from versicherung import Versicherungsbetrieb,gewinnsatz


def _st2_lohnfaktor(working, gini, phase, spread, bloecke):
    """P-08 nach Bereichen (Stufe 2): In jedem Block (Personalanteil, Lohnstufen) höchstens spread × unterste Stufe des Blocks."""
    pub = working[:, :5]*np.array([.57, .85, 1.23, 1.20, .94])
    w = _ST2_W[None, :]**np.clip(gini[:, None]/.34, .65, 1.35)
    oben = np.zeros(len(gini)); unten = np.zeros(len(gini))
    for anteil, stufen in bloecke:
        m = np.zeros(5); m[list(stufen)] = 1.
        d = pub*m; d = d/np.maximum(d.sum(1, keepdims=True), 1e-12)
        lo = w[:, min(stufen)][:, None]
        skala = w*(1-phase)+np.minimum(w, lo*spread)*phase
        oben += anteil*(d*skala).sum(1); unten += anteil*(d*w).sum(1)
    return oben/np.maximum(unten, 1e-12)
''')
    # Zustände vor der Jahresschleife (werden Teil des Schnappschusses von regel_b2)
    einmal('        def liquid():', '''        _st2=s.get('stufe2') or {}
        _st2_slw=float(_st2.get('staat_lohn',.75)); _st2_c=float(_st2.get('stadt_invest',0.))
        _st2_ga=float(_st2.get('gebuehr_anteil',0.)); _st2_gt=float(_st2.get('gebuehr_tempo',.5)); _st2_gab=float(_st2.get('gebuehr_abbau',.1))
        _st2_sga=float(_st2.get('stadt_gebuehr',0.)); _st2_swa=float(_st2.get('stadtwerke',0.))
        _st2_sg_ein=np.zeros(n); _st2_sw=np.zeros(n); _st2_stadt_ueberschuss=np.zeros(n)
        _st2_geb_rate=np.zeros(n); _st2_lw=.75; _st2_lohnfaktor_ist=np.ones(n)
        _st2_stadt_soll=np.zeros(n); _st2_stadt_budget=np.zeros(n); _st2_stadt_bezahlt=np.zeros(n)
        _st2_geb_kosten=np.zeros(n); _st2_geb_soll=np.zeros(n); _st2_geb_ein=np.zeros(n); _st2_geb_ueberschuss=np.zeros(n); _st2_u=np.zeros(n)
        _st2_dauer=float(_st2.get('dauer_3p',0.)); _st2_wziel=float(_st2.get('wohn_ziel',.45)); _st2_mz=float(_st2.get('miete',.04))
        _st2_wab=float(_st2.get('wohn_abschreibung',.02)); _st2_hg=float(_st2.get('hunger_pause_3p',0.))
        _st2_wohnungen=np.zeros(n); _st2_vorrat=np.zeros(n); _st2_bau_budget=np.zeros(n); _st2_bau_bezahlt=np.zeros(n)
        _st2_vorrat_anfang=np.zeros(n); _st2_vorrat_infra_budget=np.zeros(n); _st2_vorrat_infrastruktur=np.zeros(n); _st2_vorrat_anpassung=np.zeros(n)
        _st2_miete=np.zeros(n); _st2_3p_stadt=np.zeros(n); _st2_c3=np.zeros(n); _st2_3p_rueck=np.zeros(n); _st2_wohn_real=np.zeros(n)
        def liquid():''')
    einmal('            start_br,start_gr,start_mr=', '            _st2_vorrat_anfang=_st2_vorrat.copy(); _st2_vorrat_anpassung=np.zeros(n)\n            start_br,start_gr,start_mr=')
    # P-08 nach Bereichen
    alt = "staatslohn_faktor=oeffentlicher_lohnfaktor(pop[:,1,:],d['gini'],phase,p['wage_spread'],s.get('staat_bloecke'))"
    einmal(alt, "staatslohn_faktor=(_st2_lohnfaktor(pop[:,1,:],d['gini'],phase,p['wage_spread'],_st2['bloecke']) if _st2.get('bloecke') else "
                + alt.split('=', 1)[1] + ");_st2_lohnfaktor_ist=staatslohn_faktor.copy()")
    # OFF-03: Lohnanteil des Staates (unter PM mit der Übergangsphase) und Investitionsanteil der Stadt
    einmal('            pub_target = base_public_wage*capacity_fiscal\n',
           '            pub_target = base_public_wage*capacity_fiscal\n            _st2_lw=.75+(_st2_slw-.75)*phase\n')
    a = "            investment_target = .26*operations_target+GDP*p['transition_cost']*max(0,phase-previous_phase)*price\n"
    einmal(a, a+'            _st2_stadt_soll=_st2_c*phase*investment_target;investment_target=investment_target-_st2_stadt_soll   # OFF-03: Stadt trägt Gebäude und städtische Infrastruktur\n')
    einmal('local_target+bildung_gemeinde_ausgabe+investment_target+debt_due+legacy_interest_due+',
           'local_target+bildung_gemeinde_ausgabe+investment_target+_st2_stadt_soll+debt_due+legacy_interest_due+')
    einmal('nominal_opening_due-local_target-bildung_gemeinde_ausgabe-', 'nominal_opening_due-local_target-_st2_stadt_soll-bildung_gemeinde_ausgabe-')
    # S-02: Gebühren nur für gebührenfähige Leistungen, nur bis zur Lücke (Regler wie S-08), nicht für die zwei untersten
    # Einkommensgruppen, Pause bei der Ernährungsschwelle (s08_freigabe). Eingang in die Staatskasse vor den Einkäufen.
    # Erhoben wie die Grundsteuer, also VOR der Einkaufsplanung der Haushalte (sonst planen sie mit Geld, das sie nicht mehr haben).
    einmal('            property_tax = assessed_property.sum(1)\n', '''            property_tax = assessed_property.sum(1)
            _st2_geb_kosten=_st2_ga*nominal*phase
            _st2_geb_soll=np.where(s08_freigabe,_st2_geb_rate,0.)*_st2_geb_kosten
            _st2_zahler=np.maximum(H[:,2:],0.)
            _st2_geb_ein=np.minimum(_st2_geb_soll,_st2_zahler.sum(1))
            _st2_geb_h=np.zeros_like(H); _st2_geb_h[:,2:]=_st2_zahler/np.maximum(_st2_zahler.sum(1,keepdims=True),1e-12)*_st2_geb_ein[:,None]
            H-=_st2_geb_h; G+=_st2_geb_ein; disposable=disposable-_st2_geb_h
            # Städtische Leistungen (Müll, Wasser, Abwasser, Nahverkehr): kostendeckende Gebühren an die Stadt, gleiche Befreiung und Pause
            _st2_sg_soll=np.where(s08_freigabe,_st2_sga,0.)*nominal*phase
            _st2_sz=np.maximum(H[:,2:],0.)
            _st2_sg_ein=np.minimum(_st2_sg_soll,_st2_sz.sum(1))
            _st2_sg_h=np.zeros_like(H); _st2_sg_h[:,2:]=_st2_sz/np.maximum(_st2_sz.sum(1,keepdims=True),1e-12)*_st2_sg_ein[:,None]
            H-=_st2_sg_h; M+=_st2_sg_ein; disposable=disposable-_st2_sg_h
            # Stadtwerke (Energie): Überschuss aus dem Energieverkauf, zur Hälfte Bürgertopf, zur Hälfte Stadt (Gewinnregel)
            _st2_fz=np.maximum(F,0.)
            _st2_sw=np.minimum(_st2_swa*nominal*phase,.5*_st2_fz.sum(1))
            F-=_st2_fz/np.maximum(_st2_fz.sum(1,keepdims=True),1e-12)*_st2_sw[:,None]; M+=.5*_st2_sw; B+=.5*_st2_sw
            # Städtische Wohnungen: Die Mieter zahlen ihre Miete an die Stadt statt an private Vermieter (Branche 2, Dienstleistungen)
            _st2_miete=np.minimum(_st2_mz*_st2_wohnungen*price,.3*np.maximum(F[:,2],0.))
            F[:,2]-=_st2_miete; M+=_st2_miete
''')
    # OFF-03: Die Stadt zahlt ihren Investitionsanteil aus dem, was nach ihren laufenden Aufgaben übrig ist (vor regel_b2)
    einmal('            aid_demand = np.minimum(A,', '''            _st2_vorrat_anpassung=np.maximum(0.,_st2_vorrat-np.maximum(M,0.))
            _st2_vorrat=np.minimum(_st2_vorrat,np.maximum(M,0.))
            _st2_stadt_budget=np.minimum(np.maximum(0.,M-local_target-bildung_gemeinde_ausgabe),_st2_stadt_soll)
            _st2_vorrat_infra_budget=np.minimum(_st2_vorrat,_st2_stadt_budget)
            _st2_vorrat-=_st2_vorrat_infra_budget
            M-=_st2_stadt_budget;G+=_st2_stadt_budget;budgets[:,P_INVEST]+=_st2_stadt_budget
            # Drei Punkte an die Stadt: Was nach dem Investitionsanteil frei ist, vergibt sie als Bauaufträge für Wohnungen
            # (Land der Stadt, Aufträge an Firmen im Land), bis zur geplanten Bestandsgröße
            _st2_bau_budget=float(_st2_dauer>0)*np.minimum(np.minimum(np.maximum(0.,M-local_target-bildung_gemeinde_ausgabe),_st2_vorrat),
                                                          np.maximum(0.,_st2_wziel*nominal-_st2_wohnungen*price))
            M-=_st2_bau_budget;G+=_st2_bau_budget;budgets[:,P_INVEST]+=_st2_bau_budget
            aid_demand = np.minimum(A,''')
    # Nach dem Markt: nicht gelieferter Stadtanteil geht an die Stadt zurück
    einmal('            G -= government_market\n', '''            _st2_q=np.clip(ratio(paid[:, P_INVEST], budgets[:, P_INVEST]),0,1)
            _st2_zurueck=pay(G,_st2_stadt_budget*(1-_st2_q));M+=_st2_zurueck;_st2_stadt_bezahlt=_st2_stadt_budget-_st2_zurueck
            _st2_bz=pay(G,_st2_bau_budget*(1-_st2_q));M+=_st2_bz;_st2_bau_bezahlt=_st2_bau_budget-_st2_bz
            _st2_vorrat_infrastruktur=_st2_vorrat_infra_budget*_st2_q
            _st2_vorrat+=_st2_vorrat_infra_budget-_st2_vorrat_infrastruktur
            _st2_vorrat=np.maximum(0.,_st2_vorrat-_st2_bau_bezahlt)
            G -= government_market
''')
    # Wohnungen sind Bauten der Stadt, keine Infrastruktur des Staates: eigener Bestand statt Produktivitätswirkung über S
    einmal("            S = S*(1-p['public_dep'])+public_capex\n", """            _st2_wohn_real=.81*buy[:,P_INVEST,:].sum(1)*np.clip(ratio(_st2_bau_bezahlt,paid[:,P_INVEST]),0,1)
            _st2_wohnungen=_st2_wohnungen*(1-_st2_wab)+_st2_wohn_real
            S = S*(1-p['public_dep'])+public_capex-_st2_wohn_real
""")
    # Lücke der Stadt (laufende Aufgaben + Investitionsanteil) hebt wie bisher die Grundabgabe (S-08)
    einmal('_ug=np.maximum(0.,local_target-paid[:,P_LOCAL])', '_ug=np.maximum(0.,local_target-paid[:,P_LOCAL])+np.maximum(0.,_st2_stadt_soll-_st2_stadt_bezahlt)')
    # Straßenzuschlag misst nur den Investitionsanteil des Staates
    einmal('_uw=np.maximum(0.,investment_target-budgets[:,P_INVEST])', '_uw=np.maximum(0.,investment_target+_st2_stadt_budget+_st2_bau_budget-budgets[:,P_INVEST])')
    einmal('investment_target+debt_due+legacy_interest_due-paid[:,P_INVEST]-principal_debt-interest_debt)',
           'investment_target+debt_due+legacy_interest_due-paid[:,P_INVEST]+_st2_stadt_bezahlt+_st2_bau_bezahlt-principal_debt-interest_debt)')
    einmal('-_ek*paid[:,P_NATIONAL]-principal_debt-interest_debt)', '-_ek*paid[:,P_NATIONAL]+_st2_stadt_bezahlt+_st2_bau_bezahlt-principal_debt-interest_debt)')
    # S-02 nach dem Markt: Lücke der Staatseinkäufe, Überschuss zur Hälfte in den Bürgertopf, Regler für das Folgejahr
    einmal('            remaining_public = np.maximum(0,nominal_opening_due-funded_public)\n', '''            _st2_u=np.clip(ratio(np.maximum(0.,national_target-paid[:,P_NATIONAL]),national_target),0.,1.)
            _st2_geb_ueberschuss=np.where(_st2_u<=1e-9,float(_st2.get('ueberschuss_b',.5))*np.minimum(_st2_geb_ein,np.maximum(G,0.)),0.)
            G-=_st2_geb_ueberschuss;B+=_st2_geb_ueberschuss
            _st2_geb_rate=np.where(_st2_u>1e-9,np.clip(_st2_geb_rate+_st2_gt*_st2_u,0.,1.),_st2_geb_rate*(1-_st2_gab))
            # Städtische Gebühren: Hat die Stadt keine offene Aufgabe (laufend und Investitionsanteil), geht die Hälfte des nicht Gebrauchten in den Bürgertopf
            _st2_stadt_luecke=np.maximum(0.,local_target-paid[:,P_LOCAL])+np.maximum(0.,_st2_stadt_soll-_st2_stadt_bezahlt)
            _st2_stadt_ueberschuss=np.where(_st2_stadt_luecke<=1e-9,.5*np.minimum(_st2_sg_ein+_st2_miete,np.maximum(M-_st2_vorrat,0.)),0.)
            M-=_st2_stadt_ueberschuss;B+=_st2_stadt_ueberschuss
            # Drei Punkte: Ist der geplante Wohnungsbestand erreicht, kehrt das nicht verbaute Geld zum Bürger zurück
            _st2_3p_rueck=np.where(np.maximum(0.,_st2_wziel*nominal-_st2_wohnungen*price)<=1e-9,np.minimum(_st2_vorrat,np.maximum(M,0.)),0.)
            M-=_st2_3p_rueck;B+=_st2_3p_rueck;_st2_vorrat=_st2_vorrat-_st2_3p_rueck
            remaining_public = np.maximum(0,nominal_opening_due-funded_public)
''')
    # Kontenabgleich: die neuen Flüsse sind Umbuchungen zwischen Stadt, Staat, Haushalten und Bürgertopf
    einmal('            m_error+=m_to_b;g_error+=g_to_b_spaet;b_error-=m_to_b+g_to_b_spaet\n', '''            m_error+=m_to_b;g_error+=g_to_b_spaet;b_error-=m_to_b+g_to_b_spaet
            m_error+=_st2_stadt_bezahlt;g_error-=_st2_stadt_bezahlt   # Stufe 2: Stadt trägt ihren Investitionsanteil
            g_error-=_st2_geb_ein   # Stufe 2: Gebühren (Haushaltsseite steckt in disposable)
            g_error+=_st2_geb_ueberschuss;b_error-=_st2_geb_ueberschuss   # Stufe 2: Überschuss der Gebühren zur Hälfte in den Bürgertopf
            m_error-=_st2_sg_ein   # Stufe 2: städtische Gebühren (Haushaltsseite steckt in disposable)
            firm_cash_error=firm_cash_error+_st2_sw;m_error-=.5*_st2_sw;b_error-=.5*_st2_sw   # Stufe 2: Stadtwerke
            m_error+=_st2_stadt_ueberschuss;b_error-=_st2_stadt_ueberschuss   # Stufe 2: Überschuss der Stadt zur Hälfte in den Bürgertopf
            b_error+=_st2_3p_stadt;m_error-=_st2_3p_stadt   # Stufe 2: drei Punkte an die Stadt
            m_error+=_st2_bau_bezahlt;g_error-=_st2_bau_bezahlt   # Stufe 2: Bauaufträge der Stadt
            firm_cash_error=firm_cash_error+_st2_miete;m_error-=_st2_miete   # Stufe 2: Mieten an die Stadt
            m_error+=_st2_3p_rueck;b_error-=_st2_3p_rueck   # Stufe 2: nicht verbautes Geld zurück zum Bürger
''')
    # Messfelder
    einmal('            measurements = dict(', '''            measurements = dict(st2_lohn_staat=np.full(n,_st2_lw),st2_stadt_soll=_st2_stadt_soll,st2_stadt_budget=_st2_stadt_budget,
                st2_stadt_bezahlt=_st2_stadt_bezahlt,st2_stadt_offen=np.maximum(0.,_st2_stadt_soll-_st2_stadt_bezahlt),st2_geb_kosten=_st2_geb_kosten,
                st2_geb_rate=_st2_geb_rate,st2_geb_soll=_st2_geb_soll,st2_geb_ein=_st2_geb_ein,st2_geb_ueberschuss=_st2_geb_ueberschuss,
                st2_geb_luecke=_st2_u,st2_lohnfaktor=_st2_lohnfaktor_ist,st2_stadt_geb=_st2_sg_ein,st2_stadtwerke=_st2_sw,
                st2_stadt_ueberschuss=_st2_stadt_ueberschuss,st2_3p_stadt=_st2_3p_stadt,st2_bau_budget=_st2_bau_budget,
                st2_bau_bezahlt=_st2_bau_bezahlt,st2_wohnungen=_st2_wohnungen*price,st2_miete=_st2_miete,st2_3p_rueck=_st2_3p_rueck,
                st2_vorrat=_st2_vorrat,st2_vorrat_anfang=_st2_vorrat_anfang,st2_vorrat_infrastruktur=_st2_vorrat_infrastruktur,
                st2_vorrat_wohnen=_st2_bau_bezahlt,st2_vorrat_neu=_st2_3p_stadt,st2_vorrat_anpassung=_st2_vorrat_anpassung,''')
    return box[0]


def nach(source):
    """Nach patch_b2: alle festen Lohnanteile (auch im Code von regel_b2) über den Stufe-2-Anteil; Investitionsbezug in regel_b2."""
    box, einmal = _ersetzer(source)
    n75 = source.count('.75*pub_target'); n25 = source.count('.25*pub_target')
    if (n75, n25) != (15, 6):   # modell.py 14/6, dazu regel_b2 1/0
        raise ValueError(('Stufe 2: unerwartete Zahl fester Lohnanteile', n75, n25))
    einmal('.75*pub_target', '_st2_lw*pub_target', n75)
    einmal('.25*pub_target', '(1-_st2_lw)*pub_target', n25)
    einmal('investment_target+umst_inland-budgets[:,P_INVEST]', 'investment_target+_st2_stadt_budget+_st2_bau_budget+umst_inland-budgets[:,P_INVEST]')
    einmal('investment_target+umst_inland-_s3_budget[:,P_INVEST]', 'investment_target+_st2_stadt_budget+_st2_bau_budget+umst_inland-_s3_budget[:,P_INVEST]')
    # Drei Punkte als „Jonglierbälle“ (Vorschlag des Urhebers): immer 3 % der Basis; erst Rente, dann Staat, der Rest an die Stadt
    einmal('_sr=np.zeros(n); _ss=np.zeros(n); _ret=np.zeros(n);', '_sr=np.zeros(n); _ss=np.zeros(n); _ret=np.zeros(n); _st2_3p_stadt=np.zeros(n); _st2_c3=np.zeros(n);')
    einmal('rententopf+=_sr; rt_zufluss=_sr.copy()',
           'rententopf+=_sr; rt_zufluss=_sr.copy(); _st2_c3=_st2_dauer*(join>0)*np.where(_st2_hg>0,s08_freigabe,True)*np.minimum(np.maximum(0.,.03*_e0-_sr-_ss),np.maximum(B,0.)); '
           'B-=_st2_c3; M+=_st2_c3; _st2_3p_stadt+=_st2_c3; _st2_vorrat+=_st2_c3')
    einmal('citizen_new=citizen_new-rt_zufluss-_ss', 'citizen_new=citizen_new-rt_zufluss-_ss-_st2_c3')
    # B-04: Die Basis enthält alle bis hier abgezweigten Drei-Punkte-Mittel, einschließlich der Stadt.
    einmal('_b04B=B+_sr+_ss;', '_b04B=B+_sr+_ss+_st2_3p_stadt;', 2)
    # Messfeld: Erstverteilung im Bürgertopf nach allen drei Punkten (auch dem Stadtanteil)
    einmal('s3_buerger_erstverteilung=.75*(_e0+_s3e1+_s3e2)-_sr-_ss,', 's3_buerger_erstverteilung=.75*(_e0+_s3e1+_s3e2)-_sr-_ss-_st2_3p_stadt,')
    for k in (1, 2):
        einmal(f'_r,_g=_teile(_s3e{k}); _sr+=_r; _ss+=_g',
               f'_r,_g=_teile(_s3e{k}); _sr+=_r; _ss+=_g; _c3=_st2_dauer*(join>0)*np.where(_st2_hg>0,s08_freigabe,True)*np.minimum(np.maximum(0.,.03*_s3e{k}-_r-_g),np.maximum(B-_r-_g,0.)); '
               f'B-=_c3; M+=_c3; _st2_3p_stadt+=_c3; _st2_vorrat+=_c3; _ls=_ls-_c3')
    return box[0]
