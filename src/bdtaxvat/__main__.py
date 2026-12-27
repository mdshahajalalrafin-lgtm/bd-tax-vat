import argparse

from . import calculate, payment_types


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="bdtaxvat", description="Bangladesh TDS and VDS, 2026-27")
    p.add_argument("payment", nargs="?")
    p.add_argument("amount", nargs="?")
    p.add_argument("--list", action="store_true", help="show payment types")
    p.add_argument("--date", help="payment date, YYYY-MM-DD")
    p.add_argument("--payee", choices=["individual", "other"])
    p.add_argument("--psr", choices=["yes", "no"], help="proof of submission of return shown")
    p.add_argument("--bank", choices=["yes", "no"], help="paid by bank transfer")
    p.add_argument("--commission")
    p.add_argument("--vat-inclusive", action="store_true")
    p.add_argument("--no-vds", action="store_true", help="exempt from VDS under rule 5")
    p.add_argument("--vat-rate")
    a = p.parse_args(argv)
    if a.list:
        for key, name in payment_types().items():
            print(f"{key:22}{name}")
        return 0
    if not all([a.payment, a.amount, a.date, a.psr, a.bank]):
        p.error("payment, amount, --date, --psr and --bank are required")
    try:
        r = calculate(
            a.payment, a.amount, paid_on=a.date, payee=a.payee,
            has_psr=a.psr == "yes", bank_transfer=a.bank == "yes",
            commission=a.commission, vat_inclusive=a.vat_inclusive,
            vds_applies=not a.no_vds, vat_rate=a.vat_rate,
        )
    except ValueError as error:
        p.error(str(error))
    print(f"Amount before VAT  {r.base:>16,}")
    print(f"VAT                {r.vat:>16,}")
    print(f"TDS                {r.tds:>16,}  ({r.tds_rate:f}% of {r.tds_basis})")
    print(f"VDS                {r.vds:>16,}")
    if r.vat_paid_by_payer:
        print(f"VAT you pay        {r.vat_paid_by_payer:>16,}  (by e-challan)")
    print(f"Net to payee       {r.net_payable:>16,}")
    print(f"TDS source: {r.tds_source}")
    print(f"VAT source: {r.vat_source}")
    if r.note:
        print(f"Note: {r.note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
