"""Independent rule examples against the actual public patch literals and market helper."""
import ast
from dataclasses import fields
import json
from pathlib import Path
import sys
import textwrap
import unittest
from unittest.mock import patch
import numpy as np

HERE = Path(__file__).resolve().parent
INSTR = HERE.parent / 'instrument'
import hashlib, tempfile, zipfile
_ARCHIVE = HERE.parents[1] / 'kern/PM_World_1-9-7_reproduzierbar.zip'
if hashlib.sha256(_ARCHIVE.read_bytes()).hexdigest() != '92c20fd3e69e1718474276ada60eec72eb5f848f6baf92e71acf8f0e69557657':
    raise ValueError('Original kernel archive differs')
_TEMP = tempfile.TemporaryDirectory(prefix='pm-core-tests-')
KERNEL = Path(_TEMP.name).resolve()
_PREFIX = 'PM_World_1-9-7/Rechnung/Kern_1-9-6_2026-11-24/kern/Modell/'
with zipfile.ZipFile(_ARCHIVE) as _zip:
    for _name in _zip.namelist():
        if _name.startswith(_PREFIX) and _name.endswith('.py'):
            _path = (KERNEL / _name[len(_PREFIX):]).resolve()
            if not _path.is_relative_to(KERNEL):
                raise ValueError('Unsafe kernel member')
            _path.parent.mkdir(parents=True, exist_ok=True)
            _path.write_bytes(_zip.read(_name))
sys.path[:0] = [str(INSTR), str(KERNEL)]
from stadtanlagen import resttermine_stadt
from handel import Market


def literal(filename, marker):
    tree = ast.parse((INSTR / filename).read_text('utf8'))
    strings = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)
               and isinstance(n.value, str) and marker in n.value]
    return max(strings, key=len)


def fragment(value, start, end):
    lines = value.splitlines()
    a = next(i for i, line in enumerate(lines) if start in line)
    b = next(i for i, line in enumerate(lines[a:], a) if end in line)
    return textwrap.dedent('\n'.join(lines[a:b + 1]))


def ratio(a, b):
    a = np.asarray(a, dtype=float)
    return np.divide(a, b, out=np.zeros_like(a), where=np.asarray(b) != 0)


def empty_market():
    kwargs = {}
    for f in fields(Market):
        if f.name == 'direct':
            kwargs[f.name] = {}
        elif f.name in ['amount', 'revenue_by_use', 'purchase_cost']:
            kwargs[f.name] = np.zeros((1, 21, 3))
        elif f.name == 'charged':
            kwargs[f.name] = np.zeros((1, 21))
        elif f.name in ['bilateral', 'bilateral_real']:
            kwargs[f.name] = np.zeros((1, 1, 3))
        elif f.name in ['sellers', 'produced', 'demand', 'final_volume_by_seller']:
            kwargs[f.name] = np.zeros((1, 3))
        else:
            kwargs[f.name] = np.zeros(1)
    return Market(**kwargs)


def controlled_market(maximum):
    remaining = np.full((1, 3), maximum, dtype=float)

    def clear(budget, mix, capacity, direct, tax):
        nonlocal remaining
        result = empty_market()
        # A controlled seller can deliver at most `maximum` of each branch's
        # capital order over the three terms; ordinary inputs are fully delivered.
        result.charged[:, 15:18] = np.minimum(budget[:, 15:18], remaining)
        remaining -= result.charged[:, 15:18]
        result.charged[:, 18:21] = budget[:, 18:21]
        result.purchase_cost = result.charged[:, :, None] * mix
        result.amount = result.purchase_cost.copy()
        return result
    return clear


def market_case(city=10., own=0., supply=100., input_need=0.):
    initial = empty_market()
    budget = np.zeros((1, 21))
    mix = np.zeros((1, 21, 3))
    injection = np.full((1, 3), city)
    accounts = injection + own
    market, city_paid = resttermine_stadt(
        initial, accounts, budget, mix, np.full((1, 3), 100.),
        np.full((1, 3, 3), input_need), np.full((1, 3), city + own),
        controlled_market(supply), [], None, injection)
    return market, city_paid, injection - city_paid


class CoreRules(unittest.TestCase):
    def test_unavailable_capital_goods_return_full_city_deposit(self):
        market, paid, refund = market_case(supply=0.)
        np.testing.assert_array_equal(paid, np.zeros((1, 3)))
        np.testing.assert_array_equal(refund, np.full((1, 3), 10.))
        np.testing.assert_array_equal(market.charged[:, 15:18], paid)

    def test_partial_delivery_allocates_only_paid_capital(self):
        market, paid, refund = market_case(supply=2.)
        np.testing.assert_allclose(paid, np.full((1, 3), 2.))
        np.testing.assert_allclose(refund, np.full((1, 3), 8.))
        np.testing.assert_allclose(paid + refund, 10.)
        np.testing.assert_allclose(paid, market.charged[:, 15:18])

    def test_city_escrow_cannot_finance_inputs(self):
        market, paid, refund = market_case(supply=0., input_need=100.)
        np.testing.assert_array_equal(market.charged[:, 18:21], np.zeros((1, 3)))
        np.testing.assert_allclose(refund, 10.)

    def test_two_funding_sources_share_actual_capital_proportionally(self):
        market, paid, refund = market_case(city=10., own=10., supply=2.)
        np.testing.assert_allclose(paid, 1.)
        np.testing.assert_allclose(refund, 9.)
        np.testing.assert_allclose(market.charged[:, 15:18], 2.)

    def test_zero_city_funding_delegates_to_exact_original_path(self):
        expected = object()
        args = [object() for _ in range(10)]
        with patch('zahltermine.resttermine', return_value=expected) as original:
            actual, paid = resttermine_stadt(*args, np.zeros((1, 3)))
        self.assertIs(actual, expected)
        original.assert_called_once_with(*args)
        np.testing.assert_array_equal(paid, np.zeros((1, 3)))

    def test_equal_capital_claims_receive_gross_dividend_share(self):
        value = literal('stufe3.py', '_st3_et=_st3_E.sum(0)')
        code = fragment(value, '_st3_et=', 'M+=_st3_div')
        env = dict(np=np, ratio=ratio, dividends=np.array([[0., 100., 0.]]),
                   dividenden_dom=np.array([[0., 70., 0.]]),
                   _st3_E=np.array([[[0., 20., 0.]]]), K=np.full((1, 3), 100.),
                   _st3_max=.33, M=np.zeros(1))
        exec(code, env)
        self.assertEqual(env['_st3_div'][0], 20.)
        self.assertEqual(env['dividenden_dom'][0, 1], 50.)

    def test_infrastructure_earmark_precedes_housing(self):
        value = literal('stufe2.py', '_st2_vorrat_anpassung=np.maximum')
        code = fragment(value, '_st2_vorrat_anpassung=', 'budgets[:,P_INVEST]+=_st2_bau_budget')
        env = dict(np=np, M=np.array([100.]), G=np.zeros(1), _st2_vorrat=np.array([10.]),
                   local_target=np.zeros(1), bildung_gemeinde_ausgabe=np.zeros(1),
                   _st2_stadt_soll=np.array([8.]), P_INVEST=0, budgets=np.zeros((1, 1)),
                   _st2_dauer=1., _st2_wziel=.45, nominal=np.array([1000.]),
                   _st2_wohnungen=np.zeros(1), price=np.ones(1))
        exec(code, env)
        self.assertEqual(env['_st2_vorrat_infra_budget'][0], 8.)
        self.assertEqual(env['_st2_bau_budget'][0], 2.)

    def test_cross_border_refund_preserves_source_and_destination(self):
        value = literal('stufe3.py', '_st3_X=_st3_auf.sum(2)')
        code = fragment(value, '_st3_X=', 'national_money_error=national_money_error-_st3_grenz')
        orders = np.zeros((2, 2, 3)); orders[0, 1, 1] = 10.
        weights = np.zeros_like(orders); weights[0, 1, 1] = 1.
        refund = np.zeros((2, 3)); refund[1, 1] = 8.
        env = dict(np=np, _st3_auf=orders, _st3_w=weights, _st3_rf=refund,
                   _st3_divm=np.zeros((2, 2)), clearing_flow=np.zeros(2),
                   national_money_error=np.zeros(2))
        exec(code, env)
        np.testing.assert_array_equal(env['_st3_grenz'], [-2., 2.])
        self.assertEqual(env['_st3_grenz'].sum(), 0.)

    def test_b04_restores_all_three_recipients(self):
        from regel import patch as patch_source
        source = patch_source((KERNEL / 'modell.py').read_text('utf8'))
        tree = ast.parse(source)
        assignment = next(n for n in ast.walk(tree) if isinstance(n, ast.Assign)
                          and any(isinstance(t, ast.Name) and t.id == '_b04B' for t in n.targets))
        code = compile(ast.Expression(assignment.value), '<b04>', 'eval')
        result = eval(code, dict(B=90., _sr=2., _ss=3., _st2_3p_stadt=5.))
        self.assertEqual(result, 100.)


if __name__ == '__main__':
    unittest.main(verbosity=2)
