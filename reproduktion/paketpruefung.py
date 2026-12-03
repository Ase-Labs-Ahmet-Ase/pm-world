"""Standardbibliotheksprüfung der veröffentlichten PM-World-Tabellen."""
import csv, gzip, hashlib, io, json, math
from pathlib import Path

HIST='H_PLUS_UMBAU_NAHRUNG_Q500_REGEL'
ZUK='PLUS_UMBAU_NAHRUNG_Q500_REGEL'
RUNS={'KR_ROHNE':(2006,2024,'OHNE','KR_ROHNE'),HIST:(2006,2024,'PM0','KR_ROHNE'),HIST+'50':(2006,2024,'PM50','KR_ROHNE'),
      'KR_OHNE2100':(2027,2100,'OHNE','KR_OHNE2100'),ZUK:(2027,2100,'PM0','KR_OHNE2100'),ZUK+'50':(2027,2100,'PM50','KR_OHNE2100')}
CODES=frozenset('''AFG AGO ALB AND ARE ARG ARM ATG AUS AUT AZE BDI BEL BEN BFA BGD BGR BHR BHS BIH BLR BLZ BOL BRA BRB BRN BTN BWA CAF CAN CHE CHL CHN CIV CMR COD COG COL COM CPV CRI CUB CYP CZE DEU DJI DMA DNK DOM DZA ECU EGY ERI ESP EST ETH FIN FJI FRA FSM GAB GBR GEO GHA GIN GMB GNB GNQ GRC GRD GTM GUY HND HRV HTI HUN IDN IND IRL IRN IRQ ISL ISR ITA JAM JOR JPN KAZ KEN KGZ KHM KIR KNA KOR KWT LAO LBN LBR LBY LCA LIE LKA LSO LTU LUX LVA MAR MCO MDA MDG MDV MEX MHL MKD MLI MLT MMR MNE MNG MOZ MRT MUS MWI MYS NAM NER NGA NIC NLD NOR NPL NRU NZL OMN PAK PAN PER PHL PLW PNG POL PRK PRT PRY QAT ROU RUS RWA SAU SDN SEN SGP SLB SLE SLV SMR SOM SRB SSD STP SUR SVK SVN SWE SWZ SYC SYR TCD TGO THA TJK TKM TLS TON TTO TUN TUR TUV TZA UGA UKR URY USA UZB VCT VEN VNM VUT WSM YEM ZAF ZMB ZWE'''.split())
TEXT={'lauf','rolle','zeitraum','vergleich_ohne','land'}
RATIO={'output_index_ohne_start_100','reale_marktkaeufe_we_pro_person','unter_oertlicher_linie_je_1000'}
META=TEXT|RATIO|{'jahr','nennerjahr','laenderzahl'}
NUT='unter_kalibrierter_kaufkraftgrenze_zielhilfe_mio'
REQUIRED={'jahr','nennerjahr','bevoelkerung_mio','reale_erzeugung_mrd_we','reale_marktkaeufe_mrd_we','nenner_reale_erzeugung_ohne_mrd_we',NUT}|(RATIO-{'unter_oertlicher_linie_je_1000'})

def require(ok, message):
    if not ok: raise ValueError(message)

def close(a,b,label):
    require(math.isclose(a,b,rel_tol=2e-10,abs_tol=1e-7),f'{label}: {a!r} != {b!r}')

def csv_rows(data):
    data=data.decode('utf-8-sig') if isinstance(data,bytes) else data
    reader=csv.DictReader(io.StringIO(data,newline=''))
    require(reader.fieldnames and len(set(reader.fieldnames))==len(reader.fieldnames),'Leeres/doppeltes CSV-Schema')
    return list(reader)

def numbers(row,definitions,label,world=False):
    require(set(row)==set(definitions)-({'land'} if world else {'laenderzahl'}),label+': Spaltenschema')
    require(all(row.get(k) not in ('',None) for k in REQUIRED),label+': Pflichtwert fehlt')
    out={}
    for k,v in row.items():
        if k in TEXT: continue
        try: out[k]=None if v in ('',None) else float(v)
        except (ValueError,TypeError): raise ValueError(label+': keine Zahl '+k) from None
        require(out[k] is None or math.isfinite(out[k]),label+': nicht endliche Zahl '+k)
    return out

def identity(row,n,run,label):
    start,end,role,ref=RUNS[run]
    require(row['lauf']==run and row['rolle']==role and row['vergleich_ohne']==ref,label+': Lauf/Rolle/Referenz')
    require(row['zeitraum']==('historisch' if start==2006 else 'zukunft'),label+': Zeitraum')
    require(n['jahr'].is_integer() and start<=n['jahr']<=end and n['nennerjahr']==start,label+': Jahr/Nennerjahr')
    require(n['bevoelkerung_mio']>0 and n['nenner_reale_erzeugung_ohne_mrd_we']>0,label+': Bevölkerung/Startproduktion')
    require(-1e-8<=n[NUT]<=n['bevoelkerung_mio']+1e-7,label+': Personen außerhalb Bevölkerung')
    close(n['output_index_ohne_start_100'],100*n['reale_erzeugung_mrd_we']/n['nenner_reale_erzeugung_ohne_mrd_we'],label+' Index')
    close(n['reale_marktkaeufe_we_pro_person'],1000*n['reale_marktkaeufe_mrd_we']/n['bevoelkerung_mio'],label+' Käufe/Person')
    if role!='OHNE' and 'stadtbetriebe_zufluss_ziel_mrd_we' in n:
        for key in ('dreipunkte_bemessungsgrundlage_mrd_we','stadt_3p_brutto_mrd_we','stadtbetriebe_zufluss_ziel_mrd_we','stadtbetriebe_anlagen_bezahlt_mrd_we','stadtbetriebe_rueckgabe_ziel_mrd_we','stadt_zweckvorrat_anfang_mrd_we','stadt_zweckvorrat_neu_mrd_we','stadt_zweckvorrat_infrastruktur_mrd_we','stadt_zweckvorrat_wohnen_mrd_we','stadt_zweckvorrat_anpassung_mrd_we','stadt_zweckvorrat_ende_mrd_we'):
            require(n.get(key) is not None,label+': kommunaler Kontrollwert fehlt '+key)
    if role!='OHNE' and n.get('unter_oertlicher_linie_je_1000') is not None:

        close(n['unter_oertlicher_linie_je_1000'],1000*n['personen_unter_oertlicher_sicherungslinie_mio']/n['bevoelkerung_mio'],label+' örtliche Quote')

def city(n,label):
    for total,paid,refund in [('stadtbetriebe_anlage_mrd_we','stadtbetriebe_bezahlt_mrd_we','stadtbetriebe_rueckgabe_mrd_we'),('stadtbetriebe_zufluss_ziel_mrd_we','stadtbetriebe_anlagen_bezahlt_mrd_we','stadtbetriebe_rueckgabe_ziel_mrd_we')]:
        if all(n.get(k) is not None for k in (total,paid,refund)):
            close(n[total],n[paid]+n[refund],label+' '+total)
            require(min(n[total],n[paid],n[refund])>=-1e-8,label+': negative Stadtanlage')
    if n.get('stadtbetriebe_anlagen_bezahlt_mrd_we') is not None:
        require(n['stadtbetriebe_anlagen_bezahlt_mrd_we']<=n['betriebsanlagen_insgesamt_bezahlt_mrd_we']+1e-7,label+': Stadtanlagen über Gesamtlieferung')
    if n.get('dreipunkte_bemessungsgrundlage_mrd_we') is not None:
        total=n['staat_3p_brutto_mrd_we']+n['rente_3p_brutto_mrd_we']+n['stadt_3p_brutto_mrd_we']
        close(total,.03*n['dreipunkte_bemessungsgrundlage_mrd_we'],label+' volle drei Punkte')
        close(n['buerger_erstverteilung_mrd_we'],.75*n['dreipunkte_bemessungsgrundlage_mrd_we']-total,label+' Erstverteilung')
    if n.get('stadt_zweckvorrat_anfang_mrd_we') is not None:
        rest=n['stadt_zweckvorrat_anfang_mrd_we']+n['stadt_zweckvorrat_neu_mrd_we']-n['stadt_zweckvorrat_infrastruktur_mrd_we']-n['stadt_zweckvorrat_wohnen_mrd_we']-n['stadt_3p_rueckgabe_mrd_we']-n['stadt_zweckvorrat_anpassung_mrd_we']
        close(n['stadt_zweckvorrat_ende_mrd_we'],rest,label+' Zweckvorrat')

def validate_tables(world,countries,definitions,evidence,panel,weights):
    require(set(countries)==set(RUNS),'Andere/fehlende Laufdateien')
    require(set(evidence['primaerlaeufe'])|set(evidence['referenzen'])==set(RUNS),'Andere Läufe im Nachweis')
    rule=evidence['regel']
    require(rule['nenner']==500 and float(rule['schwelle'])==.002 and rule['sperre_einschliesslich'] is True,'Regelangaben')
    wl={}
    for row in world:
        run=row.get('lauf');require(run in RUNS,'Unbekannter Weltlauf')
        n=numbers(row,definitions,'Welt '+run,True);identity(row,n,run,'Welt '+run)
        require(n['laenderzahl']==193,'Welt: Länderzahl');key=(run,int(n['jahr']))
        require(key not in wl,'Doppelter Weltjahresschlüssel');wl[key]=n
    require(set(wl)=={(r,y) for r,(a,b,_,_) in RUNS.items() for y in range(a,b+1)},'Welt: Jahresabdeckung')
    parsed={};total=0
    for run,rows in countries.items():
        keyed={};a,b,role,ref=RUNS[run]
        for row in rows:
            label=run+' '+str(row.get('land'))+' '+str(row.get('jahr'))
            n=numbers(row,definitions,label);identity(row,n,run,label)
            require(row['land'] in CODES,label+': fremder Ländercode');key=(row['land'],int(n['jahr']))
            require(key not in keyed,label+': doppeltes Länderjahr');keyed[key]=n;city(n,label)
        require(set(keyed)=={(c,y) for c in CODES for y in range(a,b+1)},run+': Länderjahresabdeckung')
        total+=len(rows)
        for y in range(a,b+1):
            w=wl[(run,y)];vs=[keyed[(c,y)] for c in sorted(CODES)]
            for col in set(w)-META:
                vals=[v[col] for v in vs]
                if all(v is None for v in vals): require(w[col] is None,run+f' {y}: unerwarteter Weltwert '+col)
                else:
                    require(all(v is not None for v in vals) and w[col] is not None,run+f' {y}: fehlender Summand '+col)
                    close(w[col],math.fsum(vals),run+f' {y} Summe '+col)
            if role!='OHNE':
                for code in CODES:
                    n=keyed[(code,y)];prev=keyed.get((code,y-1));blocked=prev is None or prev[NUT]/prev['bevoelkerung_mio']>=.002
                    require(n['s08_gesperrte_traeger']==int(blocked),run+f' {code} {y}: S-08-Sperre')
                    if blocked:
                        for k in ('s08_waren_brutto_mrd_we','s08_grund_brutto_mrd_we','s08_umbau_bestellungen_mrd_we','s08_stadt_bestellungen_mrd_we'):
                            require(abs(n[k])<=1e-7,run+f' {code} {y}: Sperrverstoß '+k)
        parsed[run]=keyed
    require(len(world)==evidence['weltjahre']==279 and total==evidence['laenderjahre']==53847,'Nachweis: Zeilenzahl')
    wm={}
    for row in weights:
        code=row['land'];require(code in CODES and code not in wm,'Panel: fremder/doppelter Code')
        v=float(row['gewicht_2006']);g=float(row['bip_2006_konstante_usd_2015'])
        require(math.isfinite(v) and math.isfinite(g) and v>0 and g>0,'Panel: Gewicht');wm[code]=(v,g)
    require(len(wm)==185,'Panel: Länderzahl');close(math.fsum(v for v,g in wm.values()),1.,'Panel: Gewichtssumme')
    gsum=math.fsum(g for v,g in wm.values())
    for code,(v,g) in wm.items(): close(v,g/gsum,'Panel: Gewichtsdefinition '+code)
    require(set(evidence['panel185']['ausgeschlossene_modelllaender'])==CODES-set(wm),'Panel: Ausschlüsse')
    years=set()
    for row in panel:
        value=float(row['jahr']);require(math.isfinite(value) and value.is_integer(),'Panel: Jahr');y=int(value)
        require(y in range(2006,2025) and y not in years and float(row['laender'])==185,'Panel: Jahresabdeckung');years.add(y)
        require(all(math.isfinite(float(v)) for v in row.values()),'Panel: nicht endliche Zahl')
        if y==2006:close(float(row['beobachtet_2006_100']),100.,'Panel: Beobachtungsbasis')
        for run,col in [('KR_ROHNE','ohne_pm'),(HIST,'pm_grund'),(HIST+'50','pm_erfassung50')]:
            def index(ref):return 100*math.fsum(v*parsed[run][(c,y)]['reale_erzeugung_mrd_we']/parsed[ref][(c,2006)]['reale_erzeugung_mrd_we'] for c,(v,g) in wm.items())
            close(float(row[col+'_mit_beobachteten_startgewichten']),index(run),f'Panel {y} {col}')
            if run!='KR_ROHNE':close(float(row[col+'_mit_beobachteten_startgewichten_auf_ohne_pm_2006']),index('KR_ROHNE'),f'Panel {y} {col} Ohne-Basis')
    require(years==set(range(2006,2025)),'Panel: fehlende Jahre')
    return {'weltjahre':len(world),'laenderjahre':total,'laender':193,'panel185_jahre':len(years)}

def check_package(folder):
    folder=Path(folder);evidence=json.loads((folder/'nachweis.json').read_bytes())
    members=evidence['mitglieder_sha256']
    actual={p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file() and p.relative_to(folder).as_posix()!='nachweis.json' and '__pycache__' not in p.parts}
    require(actual==set(members),'Manifest: fehlende oder unaufgeführte Dateien')
    for name,expected in members.items():
        p=folder/name;require(p.resolve().is_relative_to(folder.resolve()),'Unsicherer Manifestpfad')
        require(p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==expected,'Prüfsumme weicht ab: '+name)
    definitions=json.loads((folder/'felder.json').read_bytes())['felder'];world=csv_rows((folder/'welt.csv').read_bytes())
    countries={r:csv_rows(gzip.decompress((folder/'laender'/(r+'.csv.gz')).read_bytes())) for r in RUNS}
    result=validate_tables(world,countries,definitions,evidence,csv_rows((folder/'vergleich185.csv').read_bytes()),csv_rows((folder/'gewichte185.csv').read_bytes()))
    result['dateien']=len(members);return result
