"""Aktualisiert Hashliste und tatsächliche Abdeckung eines fertigen Rechenpakets.

Optional --eingaben übernimmt die vom Exporter wirklich erzeugten Rohquellen.
Optional --pruefbeleg übernimmt ausdrücklich einen neu ausgeführten Prüfbeleg.
Ohne diesen Beleg bleiben historische Prüfungen als solche erhalten; das Werkzeug
erfindet weder eine wiederholte Vollrechnung noch eine unabhängige Gegenprüfung.
"""
import argparse, csv, gzip, hashlib, io, json
from pathlib import Path

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def refresh(folder, inputs=None, proof=None, version=None, date=None):
    folder=Path(folder)
    target=folder/'nachweis.json'
    meta=json.loads(target.read_bytes())
    if inputs:
        source=json.loads(Path(inputs).read_bytes())
        for key in ('rohquellen','panel185','weltjahre','laenderjahre'):
            if key in source:meta[key]=source[key]
    if proof:
        if 'pruefung' in meta and 'vorherige_pruefung' not in meta:
            meta['vorherige_pruefung']={'stand':meta.get('datum'),'pruefung':meta['pruefung']}
        meta['pruefung']=json.loads(Path(proof).read_bytes())
    elif version and meta.get('version')!=version:
        if 'pruefung' in meta and 'vorherige_pruefung' not in meta:
            meta['vorherige_pruefung']={'stand':meta.get('datum'),'pruefung':meta['pruefung']}
        meta['pruefung']={'status':'Neue Code-/Datenfassung. Ausgeführte aktuelle Prüfungen werden gesondert mit --pruefbeleg eingetragen. Historische Nachweise sind keine Freigabe dieser Fassung.'}
    if version:meta['version']=version
    if date:meta['datum']=date
    with (folder/'welt.csv').open(encoding='utf-8-sig',newline='') as f:world=list(csv.DictReader(f))
    meta['weltjahre']=len(world)
    count=0;codes=None
    for path in sorted((folder/'laender').glob('*.csv.gz')):
        rows=list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode('utf-8-sig'),newline='')))
        count+=len(rows)
        current=sorted({r['land'] for r in rows})
        if codes is not None and current!=codes:raise ValueError('Abweichender Länderkreis: '+path.name)
        codes=current
    meta['laenderjahre']=count
    meta['laender_je_jahr']=len(codes or [])
    meta['laendercodes']=codes
    meta['mitglieder_sha256']={p.relative_to(folder).as_posix():sha(p) for p in sorted(folder.rglob('*'))
                               if p.is_file() and p.relative_to(folder).as_posix()!='nachweis.json' and '__pycache__' not in p.parts}
    meta['hashkonvention']='SHA-256 der ausgelieferten Bytes; Git bewahrt diese durch .gitattributes (* -text). Roharchive zusätzlich mit SHA-256 der entpackten JSON-Bytes. Neue Instrumentarchive verwenden Gzip-Zeitstempel 0 und keinen Dateinamen.'
    target.write_text(json.dumps(meta,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8',newline='\n')
    return {'dateien':len(meta['mitglieder_sha256']),'weltjahre':meta['weltjahre'],'laenderjahre':count,'version':meta.get('version')}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--paket',type=Path,default=Path(__file__).resolve().parent)
    p.add_argument('--eingaben',type=Path)
    p.add_argument('--pruefbeleg',type=Path)
    p.add_argument('--version')
    p.add_argument('--datum')
    a=p.parse_args()
    print(json.dumps(refresh(a.paket,a.eingaben,a.pruefbeleg,a.version,a.datum),ensure_ascii=False))
