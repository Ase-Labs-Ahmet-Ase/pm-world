from regel_b2 import patch as patch_b2, HASH, FIELDS
from messung_s08 import patch_s08
import stufe2
import stufe3


def patch(source):
    # Stufe 2 (01.12.2026): vor() vor den übrigen Patches (neue Zustände im Schnappschuss von regel_b2), nach() danach.
    return stufe2.nach(patch_b2(patch_s08(stufe3.vor(stufe2.vor(source)))))   # Stufe 3 (01.12.2026): nach stufe2.vor
