import unittest
from decimal import Decimal as D

from bdtaxvat import calculate, payment_types


def calc(payment, amount="100000", **kw):
    args = dict(paid_on="2026-12-28", has_psr=True, bank_transfer=True)
    args.update(kw)
    return calculate(payment, amount, **args)


# TDS and VAT on Tk 100,000 before VAT, typed by hand rather than read from the data.
EXPECTED = {
    "audit_accounting": ("7500", "15000"), "legal": ("7500", "15000"),
    "consultancy": ("7500", "15000"), "cleaning": ("1000", "15000"),
    "security": ("1000", "15000"), "manpower": ("1000", "15000"),
    "event_management": ("2000", "15000"), "catering": ("2000", "15000"),
    "courier": ("2000", "15000"), "vehicle_rental": ("2000", "15000"),
    "goods_transport": ("2000", "15000"), "repair": ("2000", "15000"),
    "motor_garage": ("5000", "10000"), "construction": ("5000", "10000"),
    "goods_general": ("5000", "10000"), "industrial_materials": ("3000", "10000"),
    "rent": ("10000", "15000"),
}


class Rates(unittest.TestCase):
    def test_every_payment(self):
        self.assertEqual(set(EXPECTED), set(payment_types()))
        for key, (tds, vat) in EXPECTED.items():
            with self.subTest(key):
                r = calc(key, payee="other")
                self.assertEqual((r.tds, r.vat), (D(tds), D(vat)))
                self.assertEqual(r.net_payable, D(100000) - D(tds))

    def test_individual_rate(self):
        for key in ("audit_accounting", "legal", "consultancy"):
            self.assertEqual(calc(key, payee="individual").tds, D(15000))


class Rules(unittest.TestCase):
    def test_section_142_increase(self):
        self.assertEqual(calc("construction", has_psr=False).tds, D(7500))
        self.assertEqual(calc("construction", bank_transfer=False).tds, D(7500))
        self.assertEqual(calc("construction", has_psr=False, bank_transfer=False).tds, D(10000))

    def test_vat_inclusive(self):
        r = calc("legal", "115000", payee="other", vat_inclusive=True)
        self.assertEqual((r.base, r.vat, r.net_payable), (D(100000), D(15000), D(92500)))

    def test_vat_inclusive_rounding_adds_up(self):
        for paisa in range(1, 2000, 7):
            total = D(paisa) / 100
            r = calc("legal", total, payee="other", vat_inclusive=True)
            self.assertEqual(r.base + r.vat, total)
            self.assertEqual(r.net_payable + r.tds + r.vds, total)

    def test_higher_of_commission_or_bill(self):
        low = calc("security", commission="5000")
        self.assertEqual((low.tds, low.tds_basis), (D(1000), "bill"))
        high = calc("security", commission="20000")
        self.assertEqual((high.tds, high.tds_basis), (D(2000), "commission"))

    def test_rent_vat_is_on_top(self):
        r = calc("rent")
        self.assertEqual((r.vds, r.vat_paid_by_payer, r.net_payable), (D(0), D(15000), D(90000)))

    def test_goods_exempt_from_vds(self):
        r = calc("goods_general", vds_applies=False, vat_rate="15")
        self.assertEqual((r.vat, r.vds, r.net_payable), (D(15000), D(0), D(110000)))

    def test_half_paisa_rounds_up(self):
        self.assertEqual(calc("repair", "0.25").tds, D("0.01"))


class Errors(unittest.TestCase):
    def test_bad_input(self):
        cases = [
            ("unknown", {}), ("legal", {}), ("legal", {"payee": "firm"}),
            ("repair", {"paid_on": "2026-06-30"}), ("repair", {"paid_on": "2027-07-01"}),
            ("repair", {"amount": "-1"}), ("repair", {"amount": "NaN"}),
            ("repair", {"commission": "10"}), ("security", {"commission": "100001"}),
            ("goods_general", {"vat_rate": "15"}), ("rent", {"vat_inclusive": True}),
            ("rent", {"vds_applies": False}),
        ]
        for payment, kw in cases:
            with self.subTest(payment=payment, **kw), self.assertRaises(ValueError):
                calc(payment, **kw)
        with self.assertRaises(TypeError):
            calc("repair", 0.1)

    def test_year_boundaries_and_commas(self):
        self.assertEqual(calc("repair", "1,00,000", paid_on="2026-07-01").tds, D(2000))
        self.assertEqual(calc("repair", paid_on="2027-06-30").tds, D(2000))


if __name__ == "__main__":
    unittest.main()
