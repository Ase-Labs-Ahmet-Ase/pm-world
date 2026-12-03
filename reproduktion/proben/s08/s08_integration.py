"""Portable integration bridge. Current production default: staged service restart.

Call configure() before generation of the patched Economy class; append returned
raw fields to the measurement list. The host runner must persist mode and reach
in its settings. This module does not start a simulation or choose a rule.
"""
from variant_patch import MODES, patch, install_reach


def configure(mode="wiederanlauf", reach=1.0):
    if mode not in MODES or not 0 <= reach <= 1:
        raise ValueError((mode, reach))
    import regel
    import messung_s08
    if not hasattr(regel, "_variant_original_s08"):
        regel._variant_original_s08 = getattr(messung_s08,"patch_s08_basis",regel.patch_s08)
    if not hasattr(messung_s08, "_variant_original_nutrition"):
        messung_s08._variant_original_nutrition = messung_s08.ernaehrungsquote
    messung_s08.ernaehrungsquote = messung_s08._variant_original_nutrition
    install_reach(messung_s08, reach)
    original = regel._variant_original_s08
    regel.patch_s08 = lambda source: patch(original(source), mode, reach)
    return ["s08_service_faktor", "s08_gate_signal", "s08_reichweite"]

