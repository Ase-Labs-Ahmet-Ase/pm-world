import sys, os, gzip, json, shutil, tempfile, argparse
from pathlib import Path
from regel import FIELDS, HASH, patch
from importlib.util import spec_from_file_location, module_from_spec
HERE=Path(__file__).resolve().parent
def module(name,path):
    spec=spec_from_file_location(name,path); m=module_from_spec(spec); spec.loader.exec_module(m); return m
def source(name,project_path):
    bundled=HERE/'hilfen'/name
    return bundled if bundled.is_file() else HERE.parent/project_path
helper=module('historienplan',source('historienplan.py','Zukunft_Deckung_2911/neurechnung.py'))
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--paket',type=Path,required=True)
    parser.add_argument('--bis',type=int)
    parser.add_argument('--historienreferenz',type=Path,help='Zusätzliches archiviertes H0 zum numerischen Abgleich')
    parser.add_argument('namen',nargs='+')
    parser.add_argument('--je',type=int,required=True,help='Schutzschwelle: eine Person je dieser Bevölkerungszahl.')
    parser.add_argument('--gleich-frei',action='store_true',help='Gleichheit gibt frei; sonst löst Gleichheit die Sperre aus.')
    args=parser.parse_args()
    if args.je<1:parser.error('Der Nenner muss positiv sein.')
    if any(f'_Q{args.je}_' not in name for name in args.namen):parser.error('Jede Laufkennung muss den tatsächlichen Nenner enthalten.')
    if any('_NAHRUNG_' not in name for name in args.namen):parser.error('Dieser Ordner rechnet nur die Ernährungsschwelle; die Kennung muss _NAHRUNG_ enthalten.')
    if os.getenv('ASE_RENTENSTART_REGELN'):raise ValueError('Zusätzliche Rentenquelle aktiv')
    root=args.paket.resolve(); sys.path.insert(0,str(root))
    import rechnen_197 as launcher, werkbank as bench, numpy as np
    try:
        import psutil
        if os.name=='nt': psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    except ImportError:
        pass
    for path,h in helper.HASHES.items():assert helper.digest(root/path)==h,path
    grundbedarf=json.loads((root/helper.KERNEL/'daten'/'grundbedarf_land.json').read_text(encoding='utf8'))
    assert len(grundbedarf['sigma_land'])==len(grundbedarf['voraus']['mu'])==len(grundbedarf['rueck']['mu'])==193
    official=root/helper.KERNEL/'laeufe'; stock=bench.atomar
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        temp=Path(temp)
        for file in ('KR_ROHNE.bezug','KR_OHNE2100.bezug','startabgleich.json'):shutil.copyfile(official/file,temp/file)
        frueh=module('restbasis',source('restbasis.py','Rueckschau_Schattenwirtschaft_2006/rueckschau.py'))
        origin=(root/helper.KERNEL/'kern/Modell/modell.py').read_text(encoding='utf8')
        model=temp/'modell_3p.py'; model.write_text(patch(frueh.patched(origin)),encoding='utf8')
        extra='s08_umbau_ruht s08_umbau_bestellt s08_umbau_geliefert s08_umbau_bezahlt s08_stadt_anfang s08_stadt_neu s08_stadt_ab s08_stadt_ende s08_stadt_bestellt s08_stadt_bezahlt s08_stadt_rot_ist s08_schwellen_nenner s08_gleich_frei s08_waren_brutto s08_erstattung s08_staat s08_grund_brutto s08_gemeinde s08_waren_satz s08_grund_satz s08_quote s08_vor_hilfe s08_vorjahr s08_frei s08_gruppen s08_linie s08_quote_breit s08_vor_hilfe_breit s08_gruppen_breit s08_linie_ernaehrung s08_streuung'.split()+frueh.EXTRA+'altvertrag_vorgemerkte_rate old_contract_end s3_staat_nachher s3_rente_nachher b_polster_ziel defense defense_due civil conversion old_contract old_military_rights defense_repay old_contract_due civil_capacity frei_militaer umst_inland rententopf_zahlt rententopf_rente'.split()
        extra+='altvertrag_anfang altvertrag_zugang altvertrag_bestellung altvertrag_lieferung_real'.split()
        extra+='b04_vorlauf_v b04_ist_v rente_ohne_b04 staat_ohne_b04 b04_vorlauf b04_ist b04_vorlauf_b b04_vorlauf_g b04_vorlauf_ziel b04_ist_b b04_ist_g b04_ist_ziel b04_quote s3_buerger_erstverteilung'.split()
        extra+='s3_zweck_lohn s3_zweck_zivil s3_zweck_national s3_zweck_infrastruktur s3_zweck_umbau s3_zweck_altlieferung s3_zweck_militaer s3_zweck_auftraege s3_zweck_saldo s3_zweck_kontrollrest'.split()
        extra+=['s3_'+kind+'_'+channel for kind in ('eigenbudget','zusatzauftrag','rechnung') for channel in ('zivil','national','infrastruktur','umbau')]
        extra+='debt_repay debt_interest old_rights_end'.split()
        import stufe2 as _stufe2; extra+=list(_stufe2.FELDER)
        import stufe3 as _stufe3; extra+=list(_stufe3.FELDER)
        extra+=['s3_lohn'+str(j)+'_'+f for j in (1,2) for f in ('rest','zwecksaldo','bezahlt')]
        early_class=module('modell_3p',model).Economy
        late_class=None
        if any('SPAET' in name for name in args.namen):
            spaet=module('spaet',source('spaet.py','Weltlauf_Zahlungsformen_2911/weltlauf.py'))
            other=temp/'modell_spaet.py'
            other.write_text(patch(spaet.patch(origin)),encoding='utf8')
            late_class=module('modell_spaet',other).Economy
            extra+=spaet.EXTRA
        bench.FELDER=list(dict.fromkeys(list(bench.FELDER)+['s3_'+k for k in FIELDS]+extra))
        bench.LAEUFE=temp
        bench.atomar=lambda target,write: None if target.name.endswith('.json.gz') else stock(target,write)
        for name in args.namen:
            hist=name.startswith('H'); shock='SCHOCK' in name; neutral='NEUTRAL' in name; rule='REGEL' in name or neutral
            ref='C197_GESAMT'+('_SCHOCK' if shock else '')
            plan=helper.historical_plan(launcher,bench,launcher.plaene()['KR_R196'],temp) if hist else dict(launcher.laufplan()[ref])
            if args.bis: plan['ende']=args.bis
            # Korrektur 01.12.2026 (Stufe 1, Freigabe des Urhebers): T-06 verlangt unterscheidbare Pfade. Ohne Kennung bleibt die
            # starre Übergangsstufe (vat_ladder=1). _T06B_ = daten- und bedarfsabhängiger Satz (dasselbe Verfahren wie im Vergleich
            # ohne Ordnung), _T06U_ = unveränderte bestehende Sätze. _W07B_ = Probe: Kreditbremse über dem Preisband (nicht bei Mangel).
            if '_T06B_' in name: plan['vat_ladder']=0
            if '_T06U_' in name: plan['vat_ladder']=0; plan['vat_keep']=1
            if '_W07B_' in name: plan['neues_geld']=dict(plan['neues_geld'],bremse=.5)
            # _W07R_ = Probe: Regler unter dem Band doppelt so stark (W-07: „Fehlen Käufer bei genug Ware, wird mehr Geld bereitgestellt“).
            if '_W07R_' in name: plan['neues_geld']=dict(plan['neues_geld'],kp=plan['neues_geld']['kp']*2,ki=plan['neues_geld']['ki']*2)
            # Stufe 2 (Vorgaben des Urhebers 01.12.2026): _ST2_ alle drei Regeln, _ST2L_ nur OFF-03, _ST2G_ nur S-02, _ST2B_ nur P-08.
            # Lohnblöcke (Personalanteil, Lohnstufen 0-4): Schule, Gesundheit, Verwaltung, Polizei, Bauhof, Gerichte, Parlament/Regierung.
            bloecke=[(.32,(1,2,3)),(.20,(0,1,2,3,4)),(.20,(0,1,2,3)),(.10,(1,2,3)),(.08,(0,1,2)),(.06,(1,2,3,4)),(.04,(2,3,4))]
            off03=dict(staat_lohn=1.0,stadt_invest=.55); s02=dict(gebuehr_anteil=.007,gebuehr_tempo=.5,gebuehr_abbau=.1); p08=dict(bloecke=bloecke)
            if '_ST2_' in name: plan['stufe2']={**off03,**s02,**p08}
            if '_ST2L_' in name: plan['stufe2']=dict(off03)
            if '_ST2G_' in name: plan['stufe2']=dict(s02)
            if '_ST2B_' in name: plan['stufe2']=dict(p08)
            if '_ST2GN_' in name: plan['stufe2']=dict(s02,ueberschuss_b=0.)   # Fehlersuche: Gebühren ohne Überschuss an den Bürgertopf
            # Stufe 2, Einnahmen folgen den Aufgaben (Probe, Freigabe des Urhebers „Yes, run them“): alle drei Regeln und höherer
            # Anteil der Städte an der kommunalen Steuerbasis (local_split, bisher .50).
            # Stufe 2, städtische Einnahmen (Frage des Urhebers nach Energieversorgung, Nahverkehr und städtischen Gebühren):
            # _ST2C_ = OFF-03 + P-08 + Gebühren der Stadt (1,2 % des BIP: Müll, Wasser, Abwasser, Nahverkehr) + Stadtwerke (0,25 %);
            # _ST2CG_ = ohne Stadtwerke. Müll und Wasser laufen hier über die Stadt, deshalb keine Staatsgebühren nach S-02.
            if '_ST2C_' in name: plan['stufe2']={**off03,**p08,'stadt_gebuehr':.012,'stadtwerke':.0025}
            if '_ST2CG_' in name: plan['stufe2']={**off03,**p08,'stadt_gebuehr':.012}
            # Drei Punkte als „Jonglierbälle“ (Vorschlag des Urhebers): immer erhoben, erst Rente, dann Staat, der Rest an die Stadt;
            # die Stadt zahlt ihren Investitionsanteil und vergibt mit dem Rest Bauaufträge für Wohnungen, später Mieten.
            # _ST2P_ = „nur Stadtgebühren“ + dauerhafte drei Punkte; _ST2PO_ = dasselbe ohne Mieten (Prüfung der Mietwirkung)
            if '_ST2P_' in name: plan['stufe2']={**off03,**p08,'stadt_gebuehr':.012,'dauer_3p':1.}
            if '_ST2PO_' in name: plan['stufe2']={**off03,**p08,'stadt_gebuehr':.012,'dauer_3p':1.,'miete':0.}
            # _ST2PH_ = _ST2P_ mit der Regel „erst die Menschen“ (S-08): Stadtanteil ruht, solange im Land gehungert wird
            if '_ST2PH_' in name: plan['stufe2']={**off03,**p08,'stadt_gebuehr':.012,'dauer_3p':1.,'hunger_pause_3p':1.}
            for _k,_ls in (('_ST2S60_',.60),('_ST2S70_',.70)):
                if _k in name:
                    plan['stufe2']={**off03,**s02,**p08}
                    plan['parameter']=dict(plan.get('parameter') or {},local_split=_ls)
            # GELTENDE FASSUNG Stufe 2 (Freigabe des Urhebers 01.12.2026: „Auf jeden Fall diese 3-Punkte-Regelung, das machen wir so fix
            # mit den letzten Vereinbarungen.“): OFF-03 + P-08 + Stadtgebühren 1,2 % des BIP (keine Stadtwerke, Steueranteil 50 %) +
            # drei Punkte immer erhoben (Rente, Staat, Rest an die Stadt: Investitionsanteil, dann Wohnungsbau bis 45 % des BIP, Miete 4 %).
            # Ohne Stufe-2-Kennung rechnet jeder Lauf mit dieser Fassung; _OHNEST2_ = Kern ohne Stufe 2 (Regression).
            # Verworfen: _ST2PH_ (Stadtanteil ruht bei Hunger) – mehr Menschen ohne Geld für Ernährung (4,01 statt 3,37 Mio., 2028–2057).
            if '_ST2' not in name and '_OHNEST2_' not in name:
                plan['stufe2']={**off03,**p08,'stadt_gebuehr':.012,'dauer_3p':1.}
            # Stufe 3 (Auftrag des Urhebers 01.12.2026, Probe): städtische Betriebe, Energie (Stadtwerke im Sektor Industrie, Energie
            # und Bau) und Kettenhemd (höchstens ein Drittel des freien Geldes an Partnerstädte über die Städtepartnerschaften ST_*).
            # _ST3_ = Grundeinstellung; _ST3L_ = nur im eigenen Land (ohne Kettenhemd), zum Vergleich.
            if '_ST3_' in name: plan['stufe3']={'anlage_quote':.5}
            if '_ST3L_' in name: plan['stufe3']={'anlage_quote':.5,'aussen':0.}
            # GELTENDE FASSUNG Stufe 3 (Freigabe des Urhebers 01.12.2026: „Publish as is“): ohne Stufe-3-Kennung rechnet jeder Lauf
            # mit städtischen Betrieben und Kettenhemd; _OHNEST3_ = Stand Stufe 2 (Regression).
            if '_ST3' not in name and '_OHNEST3_' not in name and '_OHNEST2_' not in name:
                plan['stufe3']={'anlage_quote':.5}
            reference=(args.historienreferenz or HERE.parent/'Zukunft_Deckung_2911/laeufe/H0.json.gz') if hist else official/(ref+'.json.gz')
            print('START',name,flush=True)
            strict='PLUS' in name
            zivil='ZIVIL' in name or rule or strict
            late='SPAET' in name
            if late and hist:raise ValueError('Später 2034-Start ist eine Zukunftsvariante.')
            last_token=name.rsplit('_',1)[-1]
            anteile={'REGEL':0.0,'REGEL25':.25,'REGEL50':.50}
            if last_token not in anteile:raise ValueError(('Unerwartete Erfassungskennung',last_token))
            q=anteile[last_token]
            bench.Economy=late_class if late else early_class
            data=bench.lauf(name,**plan,s08_nenner=args.je,s08_gleich_frei=args.gleich_frei,s08_start_frei="STARTFREI" in name,s08_mass='ernaehrung',s08_mu=list(grundbedarf['rueck' if hist else 'voraus']['mu']),s08_sigma=list(grundbedarf['sigma_land']),gemeinsame_3p=rule,keine_sonderzufuehrung=neutral,kontroll_wiederholung=not zivil,ohne_militaer=zivil,altlieferung_ruht=strict,umbau_aus_3p='UMBAU' in name,**{('zw_anteil' if late else 'hist_q'):q})
            ist=data['einstellungen'].get('hist_q')
            if ist is None:raise ValueError('Der tatsächliche Laufparameter hist_q fehlt.')
            assert float(ist)==q,(name,ist,q)
            sichtbar=sum(sum(werte) for werte in data['werte']['zus_lohn'].values())
            assert (sichtbar>0)==(q>0),(name,q,sichtbar)
            assert len(set(data['codes']))==193
            assert max(map(abs,data['pruefung'].values()))<1.e-6,data['pruefung']
            v=data['werte']; years=list(v['output'])
            rows=[]
            original=None
            if reference.exists():
                with gzip.open(reference,'rt',encoding='utf8') as fh: original=json.load(fh)
            elif not rule and not strict:
                raise FileNotFoundError('Für den historischen Originalabgleich --historienreferenz angeben.')
            checked=0
            for field, table in (original['werte'] if original else {}).items():
                if field not in v: continue
                if not rule and not strict:
                    for yr in years:
                        assert table[yr]==v[field][yr],(field,yr)
                checked+=1
            for yr in years:
                def x(key):return np.asarray(v['s3_'+key][yr])
                e=x('basis')+x('basis_spaet1')+x('basis_spaet2');r=x('rente_luecke');s=x('staat_luecke')
                qr=x('rente_ein');qs=x('staat_ein');q=qr+qs
                assert np.max(np.abs(x('basisfehler')))<1e-7
                if rule:
                    assert np.allclose(q,0 if neutral else np.minimum(.03*e,r+s),rtol=1e-11,atol=1e-9)
                    assert np.allclose(qr*(r+s),q*r,rtol=1e-10,atol=1e-7)
                    assert np.all(q<=.03*e+1e-9)
                if zivil: assert max(map(abs,v['defense'][yr]))==0,yr
                if strict: assert max(map(abs,v['old_contract'][yr]))==max(map(abs,v['old_contract_due'][yr]))==0,yr
                if strict:
                    for k in ('old_military_rights','s3_zweck_altlieferung','s3_zweck_militaer','s3_zweck_saldo','s3_zweck_kontrollrest'):
                        assert max(map(abs,v[k][yr]))<1e-7,(k,yr)
                checks=('ist','vorlauf') if rule else ('ist',)
                for case in checks:
                    prefix='b04_'+case
                    actual=np.asarray(v[prefix][yr]); b=np.asarray(v[prefix+'_b'][yr]);g=np.asarray(v[prefix+'_g'][yr])
                    goal=np.asarray(v[prefix+'_ziel'][yr]);rate=np.asarray(v['b04_quote'][yr]);verf=np.asarray(v[prefix+'_v'][yr])   # Korrektur 01.12.2026: bemessen an b, bezahlt höchstens aus dem Verfügbaren
                    assert np.allclose(actual,np.minimum(np.maximum(0,verf),np.maximum(0,np.minimum(np.maximum(0,goal-g),rate*b))),rtol=1e-11,atol=1e-8)
                # Stufe 2: die drei Punkte werden immer erhoben; der Stadtanteil (st2_3p_stadt) füllt höchstens bis 3 % auf
                stadt3=np.asarray(v['st2_3p_stadt'][yr]) if 'st2_3p_stadt' in v else np.zeros_like(q)
                assert np.allclose(v['s3_buerger_erstverteilung'][yr],.75*e-q-stadt3)
                assert np.all(q+stadt3<=.03*e+1e-9)
                if late and int(yr)<2034:
                    assert not any(any(v[k][yr]) for k in spaet.EXTRA)
                rows.append(dict(jahr=int(yr),gemeinsam=int(((r>1e-8)&(s>1e-8)).sum()),**{k:float(x(k).sum()/2) for k in FIELDS},
                        output=float(np.sum(v['output'][yr])),output_referenz=float(np.sum(original['werte']['output'][yr])) if original else None))
            label=name+(str(args.bis) if args.bis else '')
            stock(HERE/(label+'.json.gz'),lambda path: save(path,data))
            (HERE/(label+'_pruefung.json')).write_text(json.dumps(dict(gepruefte_originalfelder=checked if not rule and not strict else 0,pruefung=data['pruefung'],jahre=rows),indent=2),encoding='utf8')
            print('FERTIG',label,rows[-1],flush=True)
def save(path,data):
    with gzip.open(path,'wt',encoding='utf8',compresslevel=1) as f:json.dump(data,f,separators=(',',':'),allow_nan=False)
if __name__=='__main__':main()
