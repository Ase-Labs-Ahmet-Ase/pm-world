"""Prüft das entpackte Paket vollständig mit Python 3.10+ Standardbibliothek."""
from pathlib import Path
from paketpruefung import check_package, validate_tables, csv_rows

if __name__ == '__main__':
    r=check_package(Path(__file__).resolve().parent)
    print('Paket in Ordnung: {dateien} Dateien, {weltjahre} Weltjahre, {laenderjahre} Länderjahre; Schema, Schlüssel, Summen, S-08 und 185er Panel geprüft.'.format(**r))
