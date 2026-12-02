from decimal import Decimal as D
from vollzug import custody_account, institution
from pathlib import Path
import json

def verify():
    count=0
    for w in map(D,['0','0.01','10','37.21']):
        protected = (D(0),) if w == 0 else (w/2, w)
        for p in protected:
            for b in map(D,['0','0.01','10','37.21']):
                for c in map(D,['0','0.01','10','37.21','100']):
                    r=custody_account(w,b,c,p)
                    assert r['anstaltseingang']==min(c,w-p+b)
                    assert r['anstaltsrest']+r['anstaltseingang']==c
                    assert r['lohnrest']+r['buergerrest']+r['anstaltseingang']==w+b
                    assert r['lohnrest']>=p and r['personenschuld']==0
                    count+=1
    for case in [(25,12,40,0),(25,12,40,26),(0,0,0,-1)]:
        try: custody_account(*case)
        except ValueError: pass
        else: raise AssertionError(case)
    data=json.loads((Path(__file__).resolve().parent/'vollzug_beispiel.json').read_text(encoding='utf8'))
    result=institution(data)
    assert result['haftkosten']['anstaltseingang']==42
    assert result['gesamtanstalt']['kassenfehlbetrag_vor_zuschuss']==68
    assert result['werkstatt']['kassensaldo']==-10
    assert result['oeffentliche_gegenbuchung']['konsolidierter_zufluss_aus_dieser_internen_zahlung']==0
    print(count,'gültige Kontofälle, drei Eingabegrenzen und der Beispieletat geprüft.')

if __name__=='__main__': verify()

