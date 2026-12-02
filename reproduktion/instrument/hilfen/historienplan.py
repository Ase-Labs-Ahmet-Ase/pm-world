import hashlib, json, os, sys
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
os.environ['CUDA_VISIBLE_DEVICES']='-1'
sys.dont_write_bytecode=True

KERNEL = Path('Rechnung/Kern_1-9-6_2026-11-24')

HASHES = {
    'rechnen_197.py': 'ef919c1910ec9afe5bb5cc37122cd17899512caf36a102529dcb1678d04536cd',
    KERNEL / 'kern/Modell/modell.py': '9e630ba3f2edb997e21ea19fb1961574644020cb9fa3a953d182053fc615a0f0',
    KERNEL / 'laeufe/KR_OHNE2100.bezug': '501197c7706b35a2f619fb6aeb7d8a5c54de6dbb4ef865270d29577126794932',
    KERNEL / 'laeufe/KR_ROHNE.bezug': '2fd505fc6ab8f902c5b3dc31cb11fcb87c9cce244758d54104cc53e2901ead26',
    KERNEL / 'laeufe/startabgleich.json': 'cf36f8107832e801a3a127412b10ac37aacddc4eb42b8ff2307307ced9fe9122',
}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def historical_plan(launcher, bench, historical, out):
    """Port only the optional C197 package to the KR_R196 historical baseline."""
    plan = launcher.entwicklungsvariante(historical, aufbau='mittel', netz=True)
    pm = plan['pm197']
    # werkbank.lauf starts in 2006 by default; KR_R196 omits that default.
    shift = historical.get('start', 2006) - 2027
    assert shift == -21 and plan['erfassung']['beginn'] == 2006
    pm['kontinent']['kredit']['ab'] += shift
    program = pm['aufbau']
    for schedule in ('digital', 'land'):
        program[schedule] = tuple(y + shift for y in program[schedule])
    # Equal project size relative to the country's starting GDP. These are
    # scenario costs, not observations of digital equipment prices in 2006.
    def input_gdp(year):
        countries = bench.startdaten(year)[0]['countries']
        return {c['iso']: float(c['gdp']) for c in countries}
    then, now = input_gdp(2006), input_gdp(2027)
    assert then.keys() == now.keys() and len(then) == 193
    factors = {}
    for iso, costs in program['laender'].items():
        if min(then[iso], now[iso]) <= 0:
            raise ValueError('Missing initial GDP: ' + iso)
        factors[iso] = then[iso] / now[iso]
        for category in costs:
            costs[category] *= factors[iso]
    (out / 'historischer_aufbau.json').write_text(json.dumps({
        'einheit': 'Anteil des jeweiligen Ausgangs-BIP, gleiche relative Versuchskosten',
        'digital': program['digital'], 'land': program['land'],
        'kontinent_kredit_ab': pm['kontinent']['kredit']['ab'], 'preisaufwand_faktor': factors,
    }, indent=2, ensure_ascii=False) + '\n', encoding='utf8')
    return plan
