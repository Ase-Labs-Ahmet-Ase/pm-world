import math
import numpy as np

OPTIONS = {"ziel": (1, False), "reichweite90": (.9, False),
           "reichweite80": (.8, False), "nur_registrierte": (1, True)}

def phi(x):
    return (1 + math.erf(x / math.sqrt(2))) / 2

def scalar(values, year, rates, widths):
    """Elementweise Referenz ohne NumPy-Operationen in den Gruppenformeln."""
    def get(name, y=year):
        return values[name][str(y)]
    purchases, people, aids = get("gruppe_real"), get("gruppe_menschen"), get("hilfe_gruppe")
    prices, pop, reg = get("price"), get("pop"), get("erfasst")
    basket_year = year - 1 if str(year - 1) in values["linie_korb"] else year
    wedge = get("sach_keil")
    fallback = np.allclose(wedge, 1)
    shop = np.any(get("sach_linie_laden"))
    has_aid = np.any(aids)
    result = {key: [] for key in OPTIONS}
    for c, population in enumerate(pop):
        count = math.fsum(people[c])
        assert abs(count - population) < 1e-7 and len(people[c]) == 7
        amounts = dict.fromkeys(OPTIONS, 0.)
        z, sigma = math.exp(rates[c]), widths[c]
        for g, n in enumerate(people[c]):
            if n == 0:
                continue
            x = purchases[c][g] / n
            def below(bound, mean):
                return phi((math.log(max(bound, 1e-12)) - math.log(max(mean, 1e-12)) + sigma**2 / 2) / sigma)
            after = below(z, x)
            if has_aid:
                k = (min(2, max(.8, get("h_paid")[c] / max(math.fsum(purchases[c])*prices[c], 1e-12)))
                     if fallback else wedge[c][g])
                line = (get("linie_korb",basket_year)[c]+get("linie_wohnen",basket_year)[c])/max(get("price",basket_year)[c],1e-12)
                if shop:
                    line /= k
                aid = aids[c][g] / max(prices[c], 1e-12) / k / n
                before = max(x - aid, 1e-6)
                dist = (math.log(max(line,1e-12)) - math.log(before) + sigma**2/2) / sigma
                gap = n * max(0, line*phi(dist) - before*phi(dist-sigma))
                cover = min(1, max(0, aid*n/max(gap,1e-12)))
            for key,(reach,registered) in OPTIONS.items():
                share = after
                if has_aid and z <= line:
                    share = below(z,before)*(1-cover*reach*(reg[c] if registered else 1))
                amounts[key] += n*share
        for key in OPTIONS:
            result[key].append(amounts[key]*population/max(count,1e-12))
    return result
