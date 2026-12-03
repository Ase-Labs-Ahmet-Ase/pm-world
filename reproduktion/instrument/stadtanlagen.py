"""Zweckgebundene Finanzierung städtischer Anlagen im bestehenden Terminmarkt.

Die gewöhnliche Betriebskasse bezahlt Inputs und den eigenen Anlagenanteil.
Kommunale Einlagen stehen ausschließlich für die zusätzliche Anlagenbestellung
zur Verfügung. Rückgaben und Eigentum beziehen sich auf dieselbe tatsächliche
Zahlung. Ohne kommunale Einlage bleibt der ursprüngliche Terminpfad unverändert.
"""
import numpy as np


def resttermine_stadt(erst, kasse, budgets, mixes, kapazitaet, bedarf, anlage,
                     markt, direkt, verbrauchsteuer, einlage):
    from handel import FIXED
    from haushalte import norm
    from zahltermine import addieren, resttermine

    if not np.any(einlage):
        return resttermine(erst, kasse, budgets, mixes, kapazitaet, bedarf,
                          anlage, markt, direkt, verbrauchsteuer), np.zeros_like(einlage)

    inputs = slice(18, 21)
    anlagen = slice(15, 18)
    escrow = np.asarray(einlage, dtype=float).copy()
    konto = np.asarray(kasse, dtype=float).copy() - escrow
    if np.any(konto < -1e-8) or np.any(escrow < 0):
        raise ArithmeticError("Stadtanlage ist nicht aus vorhandener Einlage gedeckt")
    konto = np.maximum(0., konto)
    eigene_anlage = np.maximum(0., anlage - escrow)
    stadt_bezahlt = np.zeros_like(escrow)
    verblieben = np.maximum(0., kapazitaet - erst.produced)
    hh_alt = erst.purchase_cost[:, :7, :]
    hh_rest = np.maximum(0., budgets[:, :7, None] * mixes[:, :7, :] - hh_alt)
    frei = np.maximum(0., budgets[:, :7] - hh_alt.sum(2))
    q = np.divide(frei, hh_rest.sum(2), out=np.zeros_like(frei), where=hh_rest.sum(2) > 0)
    hh_rest *= np.minimum(1., q)[:, :, None]
    hh_soll = hh_alt + hh_rest
    budgets[:, :7] = hh_soll.sum(2)
    mixes[:, :7, :] = norm(hh_soll)
    bedarf = np.maximum(0., bedarf - erst.purchase_cost[:, inputs, :])
    antraege_input = erst.purchase_cost[:, inputs, :].copy()
    antraege_anlage = np.zeros_like(anlage)
    gesamt = None
    for termin in range(3):
        rest = 3 - termin
        b = budgets / 3.
        m = mixes.copy()
        b[:, :7] = hh_rest.sum(2) / 3.
        m[:, :7] = norm(hh_rest)
        ein = np.minimum(np.maximum(0., konto), bedarf.sum(2) / rest)
        inv_eigen = np.minimum(np.maximum(0., konto - ein), eigene_anlage / rest)
        inv_stadt = escrow / rest
        inv = inv_eigen + inv_stadt
        b[:, inputs] = ein
        b[:, anlagen] = inv
        m[:, inputs] = norm(bedarf)
        m[:, anlagen] = FIXED
        result = markt(b, m, verblieben / rest, direkt, verbrauchsteuer)
        cap_paid = result.charged[:, anlagen]
        stadt_quote = np.divide(inv_stadt, inv, out=np.zeros_like(inv), where=inv > 0)
        city_paid = cap_paid * stadt_quote
        own_paid = cap_paid - city_paid
        own_out = result.charged[:, inputs] + own_paid
        if np.any(own_out > konto + 1e-7) or np.any(city_paid > escrow + 1e-7):
            raise ArithmeticError("Ungedeckter betrieblicher oder städtischer Zahlungstermin")
        konto = konto - own_out + result.sellers
        escrow -= city_paid
        stadt_bezahlt += city_paid
        verblieben = np.maximum(0., verblieben - result.produced)
        antraege_input += ein[:, :, None] * m[:, inputs]
        antraege_anlage += inv
        bedarf = np.maximum(0., bedarf - result.purchase_cost[:, inputs, :])
        eigene_anlage = np.maximum(0., eigene_anlage - own_paid)
        if gesamt is None:
            gesamt = result
        else:
            addieren(gesamt, result)
    addieren(gesamt, erst)
    budgets[:, inputs] = antraege_input.sum(2)
    mixes[:, inputs] = norm(antraege_input)
    budgets[:, anlagen] = antraege_anlage
    saldo = (kasse + gesamt.sellers - erst.sellers
             - (gesamt.charged[:, inputs] - erst.charged[:, inputs])
             - gesamt.charged[:, anlagen])
    np.testing.assert_allclose(konto + escrow, saldo, atol=1e-7, rtol=1e-10)
    return gesamt, stadt_bezahlt
