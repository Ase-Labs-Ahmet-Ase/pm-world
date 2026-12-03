"""Instrument zur jährlichen gemeinsamen Abrechnung des staatlichen und Rentenbedarfs."""
import ast
import hashlib
import textwrap

HASH = '9e630ba3f2edb997e21ea19fb1961574644020cb9fa3a953d182053fc615a0f0'
FIELDS = 'basis basis_spaet1 basis_spaet2 rente_luecke staat_luecke rente_ein staat_ein rente_rueck staat_rueck basisfehler'.split()


def patch(source):
    tree = ast.parse(source)
    f = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'simulate')
    annual = next(n for n in f.body if isinstance(n, ast.For) and isinstance(n.target, ast.Name) and n.target.id == 'year')
    names = sorted({n.id for st in f.body if st.lineno < annual.lineno for n in ast.walk(st)
                    if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)} - {'self','s','sink','saved'})
    def edit(a,b,count=1):
        nonlocal source
        if source.count(a)!=count:raise ValueError(("Regel-B2: Stelle nicht eindeutig",a,source.count(a),count))
        source=source.replace(a,b)
    def before(a,block):
        ind=' '*(len(a)-len(a.lstrip()))
        edit(a,textwrap.indent(textwrap.dedent(block).strip()+'\n',ind)+a)
    edit('import numpy as np','import numpy as np\nimport copy as _copy\nimport types as _types')
    edit('defense_target = historic_defense*defense_phase',
         "zivil_ab_start=bool(s.get('ohne_militaer')) & (join>0)\n            defense_target = historic_defense*np.where(zivil_ab_start,0.,defense_phase)")
    edit("historic_defense-defense_target-convert_demand-contract_due-rights_due",
         "historic_defense-historic_defense*defense_phase-convert_demand-contract_due-_alt_nur_memo-rights_due")
    before('            rights_due = np.minimum', '''
        _alt_sperre=bool(s.get('altlieferung_ruht')) & zivil_ab_start
        _alt_nur_memo=np.where(_alt_sperre,contract_due,0.)
        contract_due=np.where(_alt_sperre,0.,contract_due)
    ''')
    before('            contract_claims += canceled_envelope', '''
        _alt_start=contract_claims.copy()
        _alt_zugang=canceled_envelope*p['defense_contract']*p['defense_contract_years']*price
    ''')
    edit('old_service_rights += canceled_envelope*',"old_service_rights += (1-zivil_ab_start)*canceled_envelope*")
    before('        def liquid():','_s3_escrow=np.zeros(n)')
    edit('januar_konto.sum(1)+rententopf+bildungskasse+wegekasse','januar_konto.sum(1)+rententopf+bildungskasse+wegekasse+_s3_escrow')
    header='        for year in range(self.first_year,until+1):\n'
    pre,body=source.split(header)
    body,end=body.split('        return saved',1)
    restore=''.join(f'                    if "{k}" in _snap: {k}=_snap["{k}"]\n' for k in names)
    source=pre+header+'''            _rule=bool(s.get('gemeinsame_3p'))
            _replay=bool(s.get('kontroll_wiederholung')) or _rule
            if _replay:
                _available=locals().copy()
                _originalsnap=_copy.deepcopy({k:_available[k] for k in _NAMES if k in _available and not callable(_available[k]) and not isinstance(_available[k],_types.ModuleType)})
            _R=np.zeros(n); _S=np.zeros(n); _R0=np.zeros(n); _S0=np.zeros(n)
            _b04vor=np.zeros(n); _b04vorB=np.zeros(n); _b04vorG=np.zeros(n); _b04vorZ=np.zeros(n); _b04vorV=np.zeros(n)
            _stages=('ohne','mit','ist') if _rule else (('mit','ist') if _replay else ('ist',))
            for _stage in _stages:
                _probe=_stage!='ist'
                if _stage!=_stages[0]:
                    _snap=_originalsnap if _stage=='ist' else _copy.deepcopy(_originalsnap)
'''.replace('_NAMES',repr(names))+restore+textwrap.indent(body,'    ')+'        return saved'+end
    a="                if s.get('rententopf') and phase>0:\n                    # Kern 1.9.6, Stufe 15 (B-03"
    edit(a,'''                _e0=legal*ordinary.sum(1); _s3e1=np.zeros(n); _s3e2=np.zeros(n)
                _sr=np.zeros(n); _ss=np.zeros(n); _ret=np.zeros(n); _s3_escrow=np.zeros(n); _s3_lohn=np.zeros(n)
                _s3_lohn_rest=np.zeros((2,n)); _s3_lohn_saldo=np.zeros((2,n)); _s3_lohn_geflossen=np.zeros((2,n))
                def _teile(e):
                    rest=np.maximum(0.,_R+_S-_sr-_ss)
                    q=np.zeros(n) if s.get('keine_sonderzufuehrung') else np.minimum(.03*e,rest)*(join>0)
                    rent=q*np.divide(_R,_R+_S,out=np.zeros(n),where=(_R+_S)>0)
                    return rent,q-rent
                if _rule and not _probe:
                    _sr,_ss=_teile(_e0)
                    B-=_sr+_ss; _s3_escrow+=_ss; rententopf+=_sr; rt_zufluss=_sr.copy()
                if not _rule and s.get('rententopf') and phase>0:
                    # Kern 1.9.6, Stufe 15 (B-03''')
    edit('citizen_new=citizen_new-rt_zufluss','citizen_new=citizen_new-rt_zufluss-_ss')
    edit("b_to_g=pay(B,np.minimum(np.maximum(0,GDP*.045*price-G),s['help_rate']*B))",
         # Korrektur 01.12.2026 (B-04 „die bisherige allgemeine Hilfe bleibt wirksam“): Die allgemeine Hilfe wird am Bürgertopf
         # VOR dem Abzug der drei Punkte bemessen. Stufe 2 ergänzt anschließend den ebenfalls abgezogenen kumulierten Stadtanteil.
         "_b04B=B+_sr+_ss; _b04V=B.copy(); _b04G=G.copy(); _b04Z=GDP*.045*price; b_to_g=np.zeros(n) if _stage=='ohne' else pay(B,np.minimum(np.maximum(0,_b04Z-G),s['help_rate']*_b04B)); _b04=b_to_g.copy()",2)
    key='_ls=_lh.sum(1);B+=_ls;_sp=sofort_binden(B,br,_ls,legal*p[\'reserve_rate\']);br_in+=_sp;br_due+=_sp;citizen_new+=_ls'
    lines=source.splitlines(True); seen=0
    for i,line in enumerate(lines):
        if key not in line: continue
        seen+=1; ind=line[:line.index('_ls=')]
        lines[i]=textwrap.indent(f"""_ls=_lh.sum(1); B+=_ls; _s3e{seen}=_ls/.75
if _rule and not _probe:
    _r,_g=_teile(_s3e{seen}); _sr+=_r; _ss+=_g
    B-=_r+_g; _s3_escrow+=_g; rententopf+=_r; rt_zufluss+=_r; _ls=_ls-_r-_g
_sp=sofort_binden(B,br,_ls,legal*p['reserve_rate']);br_in+=_sp;br_due+=_sp;citizen_new+=_ls
""",ind)
    if seen!=2:raise ValueError(('Regel-B2: erwartete zwei späte Lohnzuflüsse',seen))
    source=''.join(lines)
    for j,(quote,need) in enumerate((('_qz','_nw'),('_q2','_n2w'))):
        old=f'_x=pay(G,{quote}*{need});nat_salary='
        new=f'_x=pay(G,{quote}*{need});_s3_lohn_rest[{j}]=np.maximum(0.,{need}-_x);_s3_lohn_saldo[{j}]=_s3_escrow;_zz=np.minimum(_s3_escrow,_s3_lohn_rest[{j}]);_s3_lohn_geflossen[{j}]=_zz;_s3_escrow-=_zz;_s3_lohn+=_zz;_x=_x+_zz;nat_salary='
        edit(old,new)
    a='                aid_demand = np.minimum(A,'
    before(a,'''
        _money0=budgets.copy()
        _s3_order=np.zeros_like(budgets)
        _s3_order[:,P_CIVIL]=np.maximum(0.,civil_target+ueberhang_dienste+polster_soz-budgets[:,P_CIVIL])
        _s3_order[:,P_NATIONAL]=np.maximum(0.,national_target+bildung_ausgabe-budgets[:,P_NATIONAL]-bildungskasse)
        _s3_order[:,P_INVEST]=np.maximum(0.,investment_target+umst_inland-budgets[:,P_INVEST])
        if s.get('umbau_aus_3p'):
            _s3_order[:,P_CONVERT]=np.maximum(0.,convert_demand-budgets[:,P_CONVERT])
        _s3_sum=_s3_order.sum(1)
        _s3_order*=np.divide(np.minimum(_s3_escrow,_s3_sum),_s3_sum,out=np.zeros(n),where=_s3_sum>0)[:,None]
        budgets+=_s3_order
    ''')
    before('                G -= government_market','''
        _s3_paid=np.minimum(_s3_order,np.maximum(0.,paid-_money0))
        _s3_paid_sum=_s3_paid.sum(1)
        if not np.all(_s3_paid_sum<=_s3_escrow+1e-8):raise ArithmeticError("Ungedeckte Drei-Punkte-Zweckzahlung")
        _s3_escrow=np.maximum(0.,_s3_escrow-_s3_paid_sum)
        G+=_s3_paid_sum
    ''')
    for key in ('P_INVEST','P_NATIONAL'):
        old=f'ratio(paid[:,{key}],budgets[:,{key}])'
        edit(old,f'ratio(paid[:,{key}]-_s3_paid[:,{key}],_money0[:,{key}])')
    a='                remaining_public = np.maximum(0,nominal_opening_due-funded_public)'
    before(a,'''
        _pos=lambda x: np.maximum(0.,x)
        _s3_budget=_money0+_s3_paid
        _s3_national_bezahlt=_s3_budget[:,P_NATIONAL]
        _national=(_pos(.75*pub_target+extra_jobs_target-nat_salary)+_pos(civil_target+ueberhang_dienste+polster_soz-_s3_budget[:,P_CIVIL])+
                   _pos(national_target+bildung_ausgabe-_s3_national_bezahlt-bildungskasse)+
                   _pos(investment_target+umst_inland-_s3_budget[:,P_INVEST])+
                   int(bool(s.get('umbau_aus_3p')))*_pos(convert_demand-_s3_budget[:,P_CONVERT]))
        _rg=_pos(halbsoll-rente_g_ist-rentenbindung_g)
        _rb=_pos(halbsoll-rente_b_ist-rentenbindung_b-B)
        _total=_rg+_national
        _uncovered=np.divide(_pos(_total-G),_total,out=np.zeros(n),where=_total>0)
        if _stage=='ohne':
            _R0=(_rb+_rg*_uncovered).copy(); _S0=(_national*_uncovered).copy()
            continue
        if _stage=='mit':
            _R=(_rb+_rg*_uncovered).copy(); _S=(_national*_uncovered).copy()
            _neutral_free=_pos(G-_total).copy()
            _b04vor=_b04.copy(); _b04vorB=_b04B.copy(); _b04vorG=_b04G.copy(); _b04vorZ=_b04Z.copy(); _b04vorV=_b04V.copy()
        if _probe:
            continue
        if _rule:
            _ret=_s3_escrow.copy();_s3_escrow-=_ret; B+=_ret
            _sp=sofort_binden(B,br,_ret,legal*p['reserve_rate']); br_in+=_sp; br_due+=_sp; citizen_new+=_ret
            if bildungsregel:
                _bb=pay(B,bildungsregel['satz']*_ret); bildung_b=bildung_b+_bb; b_to_g=b_to_g+_bb; G+=_bb
                if _bgeb:
                    _x=pay(G,_bb); bildungskasse+=_x; bk_ein+=_x
                elif not s.get('durchlauf_frei'):
                    sofort_gr+=sofort_binden(G,gr,_bb,vorsorgesatz)
    ''')
    before('                b_error = B-', 'b_to_g=b_to_g+_ss-_ret')
    a='                measurements = dict('
    edit(a,a+'altvertrag_vorgemerkte_rate=_alt_nur_memo,s3_staat_nachher=_national*_uncovered,s3_rente_nachher=_rb+_rg*_uncovered,s3_basis=_e0,s3_basis_spaet1=_s3e1,s3_basis_spaet2=_s3e2,s3_rente_luecke=_R,s3_staat_luecke=_S,s3_rente_ein=_sr,s3_staat_ein=_ss,s3_rente_rueck=rt_rueck,s3_staat_rueck=_ret,s3_basisfehler=.75*(_e0+_s3e1+_s3e2)-citizen_levy.sum(1)+.5*top_excess.sum(1),')
    edit('altvertrag_vorgemerkte_rate=_alt_nur_memo,','altvertrag_anfang=_alt_start,altvertrag_zugang=_alt_zugang,altvertrag_bestellung=budgets[:,P_LEGACY],altvertrag_lieferung_real=buy[:,P_LEGACY].sum(1),altvertrag_vorgemerkte_rate=_alt_nur_memo,')
    edit('altvertrag_anfang=_alt_start,',"rente_ohne_b04=_R0,staat_ohne_b04=_S0,b04_vorlauf=_b04vor,b04_ist=_b04,b04_vorlauf_b=_b04vorB,b04_vorlauf_g=_b04vorG,b04_vorlauf_ziel=_b04vorZ,b04_ist_b=_b04B,b04_ist_g=_b04G,b04_ist_ziel=_b04Z,b04_vorlauf_v=_b04vorV,b04_ist_v=_b04V,b04_quote=np.full(n,s['help_rate']),s3_buerger_erstverteilung=.75*(_e0+_s3e1+_s3e2)-_sr-_ss,altvertrag_anfang=_alt_start,")
    edit('rente_ohne_b04=_R0,','s3_zweck_lohn=_s3_lohn,s3_zweck_zivil=_s3_paid[:,P_CIVIL],s3_zweck_national=_s3_paid[:,P_NATIONAL],s3_zweck_infrastruktur=_s3_paid[:,P_INVEST],s3_zweck_umbau=_s3_paid[:,P_CONVERT],s3_zweck_altlieferung=_s3_paid[:,P_LEGACY],s3_zweck_militaer=_s3_paid[:,P_DEFENSE],s3_zweck_auftraege=_s3_order.sum(1),s3_zweck_saldo=_s3_escrow,s3_zweck_kontrollrest=_ss-_s3_lohn-_s3_paid_sum-_ret,rente_ohne_b04=_R0,')
    for name,channel in [('zivil','P_CIVIL'),('national','P_NATIONAL'),('infrastruktur','P_INVEST'),('umbau','P_CONVERT')]:
        edit('s3_zweck_lohn=_s3_lohn,',
             f's3_eigenbudget_{name}=_money0[:,{channel}],s3_zusatzauftrag_{name}=_s3_order[:,{channel}],s3_rechnung_{name}=paid[:,{channel}],s3_zweck_lohn=_s3_lohn,')
    for j in (0,1):
        edit('s3_zweck_lohn=_s3_lohn,',f's3_lohn{j+1}_rest=_s3_lohn_rest[{j}],s3_lohn{j+1}_zwecksaldo=_s3_lohn_saldo[{j}],s3_lohn{j+1}_bezahlt=_s3_lohn_geflossen[{j}],s3_zweck_lohn=_s3_lohn,')
    compile(source,'modell_3p.py','exec')
    return source
