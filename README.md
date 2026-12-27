# bd-tax-vat

Calculates tax deducted at source (TDS) and VAT deducted at source (VDS) on common payments in Bangladesh, for income year **2026-27** (1 July 2026 to 30 June 2027).

> **Early version.** Rates await review by a qualified professional. This is a calculation aid, not tax advice. Check the current law before you deduct.

## Install

```
pip install git+https://github.com/mdshahajalalrafin-lgtm/bd-tax-vat
```

Needs Python 3.11 or later. No other packages.

## Use

```python
from bdtaxvat import calculate

r = calculate("audit_accounting", "100000", paid_on="2026-12-28",
              payee="other", has_psr=True, bank_transfer=True)
print(r.tds, r.vds, r.net_payable)   # 7500.00 15000.00 92500.00
```

From the command line:

```
bdtaxvat audit_accounting 100000 --date 2026-12-28 --payee other --psr yes --bank yes
bdtaxvat --list
```

## Payments covered

| Key | Section | TDS | VAT code | VDS |
|---|---|---|---|---|
| `audit_accounting` | 90 | individual 15%, others 7.5% | S034.00 | 15% |
| `legal` | 90 | individual 15%, others 7.5% | S045.00 | 15% |
| `consultancy` | 90 | individual 15%, others 7.5% | S032.00 | 15% |
| `cleaning` | 90 | bill 1%, commission 10% | S065.00 | 15% |
| `security` | 90 | bill 1%, commission 10% | S040.00 | 15% |
| `manpower` | 90 | bill 1%, commission 10% | S072.00 | 15% |
| `event_management` | 90 | 2% | S071.00 | 15% |
| `catering` | 90 | 2% | S002.00 | 15% |
| `courier` | 90 | 2% | S028.00 | 15% |
| `vehicle_rental` | 90 | 2% | S049.00 | 15% |
| `goods_transport` | 90 | 2% | S048.00 | 15% |
| `repair` | 90 | 2% | S031.00 | 15% |
| `motor_garage` | 90 | 5% | S003.10 | 10% |
| `construction` | 89 | 5% | S004.00 | 10% |
| `goods_general` | 89 | 5% | S037.00 | 10% |
| `industrial_materials` | 89 | 3% | S037.00 | 10% |
| `rent` | 109 | 10% | paid by tenant | 15% |

## How it calculates

- TDS is worked out on the amount before VAT. Use `vat_inclusive=True` if the bill includes VAT.
- Without proof of submission of return (PSR), the TDS rate goes up by 50%. The same applies if payment is not by bank transfer. If both apply, the rate doubles. If the payee is not required to file a return, use `has_psr=True`.
- Where a rate exists for both commission and total bill, give the `commission` and the higher tax is used.
- `vds_applies=False` covers cases exempt from VDS under rule 5, such as some goods supplied with a valid Mushak 6.3. Add `vat_rate` if the invoice has a different VAT rate.
- Rent VAT is shown as `vat_paid_by_payer`, on top of the rent.
- Amounts are rounded to the nearest paisa. This is a choice made by the library, not a rule taken from the law.

## Not covered

Who counts as a withholding entity, payments to non-residents, salaries, exemption certificates, tax borne by the payer, tax already paid at import, and special rules for banks and insurers.

See [SOURCES.md](SOURCES.md) for the law behind the rates and the points still to be confirmed, and [CONTRIBUTING.md](CONTRIBUTING.md) to help.
