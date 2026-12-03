"""Illustrative withdrawal test: no new bank credit after reform starts.

This uses the kernel's existing bank_neu_gesperrt switch. It is not a funded
banking implementation and must not be presented as the effect of such a system.
"""
import argparse
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paket", required=True, type=Path)
    parser.add_argument("--ausgabe", required=True, type=Path)
    parser.add_argument("--instrument", type=Path, default=Path(__file__).resolve().parents[1] / "instrument")
    parser.add_argument("--historisch", action="store_true")
    args = parser.parse_args()
    args.ausgabe.mkdir(parents=True, exist_ok=True)
    instrument = args.instrument.resolve()
    sys.path.insert(0, str(instrument))
    import prueflauf as pf
    original_verify = pf.verify_kernel

    def verified(root):
        original_verify(root)
        sys.path.insert(0, str(root))
        import rechnen_197  # Establish the verified kernel's documented module paths.
        import werkbank as bench
        original_run = bench.lauf

        def credit_stopped(name, **settings):
            settings["bank_neu_gesperrt"] = True
            return original_run(name, **settings)

        bench.lauf = credit_stopped

    pf.verify_kernel = verified
    pf.HERE = args.ausgabe.resolve()
    pf.source = lambda name, project_path: instrument / "hilfen" / name
    name = ("H_" if args.historisch else "") + "PLUS_UMBAU_NAHRUNG_Q500_Z05STOP_REGEL"
    sys.argv = [str(instrument / "prueflauf.py"), "--paket", str(args.paket.resolve()), "--je", "500", name]
    pf.main()


if __name__ == "__main__":
    main()
