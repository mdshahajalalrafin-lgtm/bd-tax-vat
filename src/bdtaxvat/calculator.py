import json
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Optional, Union

Number = Union[str, int, Decimal]
_DATA = json.loads(
    (Path(__file__).parent / "rates_2026_27.json").read_text(encoding="utf-8")
)
_HUNDRED = Decimal(100)


@dataclass(frozen=True)
class Result:
    payment: str
    base: Decimal  # amount before VAT
    vat: Decimal
    tds_rate: Decimal  # percent, after any increase
    tds_basis: str  # "bill" or "commission"
    tds: Decimal
    vds: Decimal  # VAT withheld from the payee
    vat_paid_by_payer: Decimal  # rent only: paid on top by the tenant
    net_payable: Decimal  # amount to pay the payee
    tds_source: str
    vat_source: str
    note: str


def payment_types() -> dict:
    """Return each payment key with its description."""
    return {key: p["name"] for key, p in _DATA["payments"].items()}


def _number(value: Number, name: str) -> Decimal:
    if isinstance(value, (float, bool)):
        raise TypeError(f"{name} must be a string, int or Decimal, not {type(value).__name__}")
    try:
        number = Decimal(str(value).replace(",", ""))
    except InvalidOperation:
        raise ValueError(f"{name} is not a number: {value!r}") from None
    if not number.is_finite() or number < 0:
        raise ValueError(f"{name} must be zero or more")
    return number


def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate(
    payment: str,
    amount: Number,
    *,
    paid_on: Union[str, date],
    has_psr: bool,
    bank_transfer: bool,
    payee: Optional[str] = None,
    commission: Optional[Number] = None,
    vat_inclusive: bool = False,
    vds_applies: bool = True,
    vat_rate: Optional[Number] = None,
) -> Result:
    """Calculate TDS, VDS and the net amount for one payment.

    payee is "individual" or "other"; it is needed only where the rate differs.
    commission is the commission before VAT included in the bill.
    vat_rate may differ from the VDS rate only when vds_applies is False.
    """
    try:
        rule = _DATA["payments"][payment]
    except KeyError:
        raise ValueError(
            f"unknown payment {payment!r}; choose from {', '.join(payment_types())}"
        ) from None

    day = date.fromisoformat(paid_on) if isinstance(paid_on, str) else paid_on
    if not (
        date.fromisoformat(_DATA["effective_from"])
        <= day
        <= date.fromisoformat(_DATA["effective_to"])
    ):
        raise ValueError(f"only payments in {_DATA['income_year']} are supported")

    total = _number(amount, "amount")
    by_tenant = rule["vat_method"] == "paid_by_tenant"
    listed_vat = Decimal(rule["vat_rate"])
    vat_percent = listed_vat if vat_rate is None else _number(vat_rate, "vat_rate")
    if vat_percent != listed_vat and (vds_applies or by_tenant):
        raise ValueError(
            f"VAT for {payment} is {listed_vat}%; set vds_applies=False for a different vat_rate"
        )
    if by_tenant and vat_inclusive:
        raise ValueError("enter rent before VAT; the tenant pays the VAT separately")
    if by_tenant and not vds_applies:
        raise ValueError("vds_applies does not apply to rent; the tenant pays the VAT")

    if vat_inclusive:
        base = _money(total * _HUNDRED / (_HUNDRED + vat_percent))
        vat = _money(total) - base
    else:
        base = _money(total)
        vat = _money(base * vat_percent / _HUNDRED)

    # Each missing condition adds 50% of the normal rate (section 142).
    factor = Decimal(1)
    if not has_psr:
        factor += Decimal("0.5")
    if not bank_transfer:
        factor += Decimal("0.5")

    rates, basis = rule["tds"], "bill"
    if commission is not None and "commission" not in rates:
        raise ValueError(f"commission is not used for {payment}")
    if "individual" in rates:
        if payee not in ("individual", "other"):
            raise ValueError('payee must be "individual" or "other" for this payment')
        rate = Decimal(rates[payee]) * factor
    else:
        rate = Decimal(rates.get("flat", rates.get("bill"))) * factor
    tds = _money(base * rate / _HUNDRED)

    if commission is not None:
        fee = _number(commission, "commission")
        if fee > base:
            raise ValueError("commission cannot be more than the bill before VAT")
        fee_rate = Decimal(rates["commission"]) * factor
        fee_tds = _money(fee * fee_rate / _HUNDRED)
        if fee_tds > tds:
            rate, basis, tds = fee_rate, "commission", fee_tds

    vds = vat if vds_applies and not by_tenant else Decimal("0.00")
    net = base - tds if by_tenant else base + vat - tds - vds
    return Result(
        payment=payment,
        base=base,
        vat=vat,
        tds_rate=rate.normalize(),
        tds_basis=basis,
        tds=tds,
        vds=vds,
        vat_paid_by_payer=vat if by_tenant else Decimal("0.00"),
        net_payable=net,
        tds_source=rule["tds_source"],
        vat_source=rule["vat_source"],
        note=rule["note"],
    )
