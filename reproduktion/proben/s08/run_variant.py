"""Run one isolated S-08 variant against a frozen corrected instrument copy."""
import argparse
import gzip
import hashlib
import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
sys.dont_write_bytecode = True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instrument", type=Path, required=True)
    ap.add_argument("--paket", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--mode", choices=("basis", "mittel2", "hysterese", "dienstegrad", "wiederanlauf"), required=True)
    ap.add_argument("--reach", type=float, default=1.)
    ap.add_argument("--historisch", action="store_true")
    ap.add_argument("--bis", type=int)
    args = ap.parse_args()
    if not 0 <= args.reach <= 1:
        ap.error("reach must be 0..1")
    if args.out.exists() and any(args.out.glob("*.json.gz")):
        raise FileExistsError("Existing run cannot be overwritten: " + str(args.out))
    args.out.mkdir(parents=True, exist_ok=True)
    instrument = args.instrument.resolve()
    sys.path.insert(0, str(instrument))
    from variant_patch import patch as variant_patch, install_reach, DESCRIPTIONS
    import regel
    import messung_s08
    import prueflauf as pf
    # Frozen copy is proven via hashes and kept separate from output root.
    hashes = {str(p.relative_to(instrument)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in instrument.rglob("*.py")}
    reach_source = install_reach(messung_s08, args.reach)
    if reach_source:
        (args.out / "reach_function.txt").write_text(reach_source, "utf8")
    shutil.copy2(HERE / "variant_patch.py", args.out / "variant_patch_source.py")
    original_s08 = getattr(messung_s08, "patch_s08_basis", regel.patch_s08)
    regel.patch_s08 = lambda source: variant_patch(original_s08(source), args.mode, args.reach)
    original_model_patch = pf.patch
    def captured_patch(source):
        result = original_model_patch(source)
        (args.out / "patched_model.py").write_text(result, "utf8")
        return result
    pf.patch = captured_patch
    pf.HERE = args.out.resolve()
    pf.source = lambda name, project_path: instrument / "hilfen" / name
    # Raw observables are explicitly persisted, never inferred from export labels.
    pf.verify_kernel(args.paket.resolve()) if hasattr(pf, "verify_kernel") else None
    sys.path.insert(0, str(args.paket.resolve()))
    import rechnen_197  # Establish the kernel module path exactly as pf.main does.
    import werkbank as bench
    bench.FELDER = list(dict.fromkeys(list(bench.FELDER) + ["s08_service_faktor", "s08_gate_signal", "s08_reichweite"]))
    original_run = bench.lauf
    def run_with_metadata(name, **kwargs):
        kwargs.update(s08_variante=args.mode, s08_reichweite=args.reach)
        return original_run(name, **kwargs)
    bench.lauf = run_with_metadata
    name = ("H_" if args.historisch else "") + "PLUS_UMBAU_NAHRUNG_Q500_" + args.mode.upper() + "_REGEL"
    until = args.bis or (2024 if args.historisch else 2100)
    provenance = {"mode": args.mode, "description": DESCRIPTIONS[args.mode], "reach": args.reach,
                  "historisch": args.historisch, "until": until, "name": name,
                  "instrument_layout": "../../instrument", "instrument_sha256": hashes,
                  "variant_patch_sha256": hashlib.sha256((HERE / "variant_patch.py").read_bytes()).hexdigest(),
                  "declared_reach_model": "Within-group targeting sensitivity with full S08 feedback; no individual household microsimulation"}
    (args.out / "provenance.json").write_text(json.dumps(provenance, ensure_ascii=False, indent=2), "utf8")
    sys.argv = [str(instrument / "prueflauf.py"), "--paket", str(args.paket), "--bis", str(until), "--je", "500", name]
    pf.main()
    from summarize import summarize
    archive = args.out / (name + str(until) + ".json.gz")
    summary = summarize(archive)
    # Independent scalar reference, displayed as post-hoc measurement only.
    # Unlike a second --reach run, this does not change subsequent gate choices.
    helper_spec = importlib.util.spec_from_file_location("reach_scalar", instrument / "hilfen/ernaehrung.py")
    helper = importlib.util.module_from_spec(helper_spec)
    helper_spec.loader.exec_module(helper)
    with gzip.open(archive, "rt", encoding="utf8") as f:
        raw = json.load(f)
    calibration = json.loads((args.paket / "Rechnung/Kern_1-9-6_2026-11-24/daten/grundbedarf_land.json").read_text("utf8"))
    mu = calibration["rueck" if args.historisch else "voraus"]["mu"]
    sigma = calibration["sigma_land"]
    summary["posthoc_reach_bands"] = {}
    for row in summary["annual"]:
        yr = row["jahr"]
        result = helper.scalar(raw["werte"], yr, mu, sigma)
        band = {key: float(sum(result[key])) for key in ("ziel", "reichweite90", "reichweite80")}
        actual_key = {1.: "ziel", .9: "reichweite90", .8: "reichweite80"}.get(args.reach)
        if actual_key and not abs(band[actual_key] - row["hunger_mio"]) < 1e-6:
            raise ValueError(("Independent reach measurement mismatch", yr, args.reach, band[actual_key], row["hunger_mio"]))
        summary["posthoc_reach_bands"][str(yr)] = band
    summary["reach_note"] = "posthoc_reach_bands keep this run's budgets and macro path fixed; independent --reach runs feed the modified quote into subsequent S08 decisions"
    summary["archive"] = archive.name
    summary["provenance"] = provenance
    (args.out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False), "utf8")
    print(json.dumps({"finished": str(args.out), "metric": summary["aggregate"]}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()

