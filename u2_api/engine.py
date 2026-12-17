"""The deterministic tax engine (BR2.1-BR2.5).

Pure Python with no I/O: it imports neither ``httpx`` nor ``sqlite3``
(NFR1.5). Every money value is a :class:`~decimal.Decimal`; a float is only
ever unwrapped once, at the boundary where U1's float-based ``SlabSet`` is
read, through ``Decimal(str(value))`` so no binary fraction enters the math.
Rounding to cents happens at display only (``round_display``).
"""

from __future__ import annotations

import uuid
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation, localcontext

from u1_extraction.models import FilingStatus, SlabSet, TaxBracket

from .models import BracketDelta, CalculationResult, TaxBucket, YoYDiff

#: The cent, the only quantum ever applied to a displayed figure.
CENT = Decimal("0.01")
#: Percent denominator.
HUNDRED = Decimal(100)


class NegativeIncomeError(ValueError):
    """Income below zero is invalid input (BR2.2)."""


class ReconciliationError(RuntimeError):
    """Buckets did not tile the taxable income or the tax (BR2.4)."""


def as_decimal(value: Decimal | int | str) -> Decimal:
    """Domain input to Decimal; a float is refused (BR2.1)."""
    if isinstance(value, float):
        raise TypeError("a float is not a money value; pass Decimal, int or str")
    try:
        return value if isinstance(value, Decimal) else Decimal(value)
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"not a decimal value: {value!r}") from exc


def from_boundary(value: float | int | str) -> Decimal:
    """Unwrap U1's float field once, without binary-fraction drift."""
    return Decimal(str(value))


def round_display(value: Decimal) -> Decimal:
    """Round half-up to cents, for display only (BR2.1)."""
    with localcontext() as context:
        context.prec = max(28, len(value.as_tuple().digits) + 6)
        return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _bracket_rate(bracket: TaxBracket) -> Decimal:
    return from_boundary(bracket.rate_pct)


def _bracket_lower(bracket: TaxBracket) -> Decimal:
    return from_boundary(bracket.min_income)


def _bracket_upper(bracket: TaxBracket) -> Decimal | None:
    return None if bracket.max_income is None else from_boundary(bracket.max_income)


def marginal_rate_for(taxable: Decimal, brackets: list[TaxBracket]) -> Decimal:
    """The rate the next dollar would enter (BR2.3)."""
    for bracket in sorted(brackets, key=_bracket_lower):
        upper = _bracket_upper(bracket)
        if upper is None or taxable < upper:
            return _bracket_rate(bracket)
    return _bracket_rate(brackets[-1]) if brackets else Decimal(0)


def calculate_tax(
    income: Decimal | int | str,
    filing_status: FilingStatus,
    tax_year: int,
    slabs: SlabSet,
    calc_id: str | None = None,
) -> CalculationResult:
    """Compute one tax result from a persisted slab set (BR2.2-BR2.4).

    Brackets are min-inclusive and max-exclusive; income exactly on a cap
    falls in the higher bracket. Income at or below the deduction yields zero
    tax, marginal rate and effective rate.
    """
    gross = as_decimal(income)
    if gross < 0:
        raise NegativeIncomeError("income must not be negative")
    if not slabs.brackets:
        raise ValueError("the slab set has no brackets")

    deduction = from_boundary(slabs.standard_deduction)
    taxable = max(Decimal(0), gross - deduction)
    result_id = calc_id or uuid.uuid4().hex

    buckets: list[TaxBucket] = []
    total_in_bucket = Decimal(0)
    total_owed = Decimal(0)
    for bracket in sorted(slabs.brackets, key=_bracket_lower):
        lower = _bracket_lower(bracket)
        upper = _bracket_upper(bracket)
        rate = _bracket_rate(bracket)
        reachable = taxable if upper is None else min(taxable, upper)
        in_bucket = max(Decimal(0), reachable - lower)
        owed = in_bucket * rate / HUNDRED
        total_in_bucket += in_bucket
        total_owed += owed
        buckets.append(
            TaxBucket(
                calc_id=result_id,
                rate_pct=rate,
                lower=lower,
                upper=upper,
                in_bucket=in_bucket,
                owed=owed,
            )
        )

    # BR2.4: never show a figure that does not reconcile.
    if total_in_bucket != taxable:
        raise ReconciliationError(f"buckets cover {total_in_bucket} of taxable income {taxable}")
    if sum((bucket.owed for bucket in buckets), Decimal(0)) != total_owed:
        raise ReconciliationError("bucket taxes do not sum to the total tax")

    marginal = Decimal(0) if gross <= deduction else marginal_rate_for(taxable, slabs.brackets)
    effective = (total_owed / gross * HUNDRED) if gross > 0 else Decimal(0)

    return CalculationResult(
        calc_id=result_id,
        income=gross,
        filing_status=filing_status,
        tax_year=tax_year,
        deduction=deduction,
        taxable_income=taxable,
        tax=total_owed,
        effective_rate=effective,
        marginal_rate=marginal,
        buckets=buckets,
    )


def _caps(slabs: SlabSet) -> dict[Decimal, Decimal]:
    """Rate -> upper threshold; the unbounded bracket contributes 0 (BR2.5)."""
    caps: dict[Decimal, Decimal] = {}
    for bracket in slabs.brackets:
        upper = _bracket_upper(bracket)
        caps[_bracket_rate(bracket)] = upper if upper is not None else Decimal(0)
    return caps


def yoy_diff(
    prior: SlabSet,
    uploaded: SlabSet,
    filing_status: FilingStatus,
    diff_id: str | None = None,
) -> YoYDiff:
    """Compare exactly two years for one filing status, pairing by rate (BR2.5)."""
    prior_caps = _caps(prior)
    uploaded_caps = _caps(uploaded)
    rates = sorted(set(prior_caps) | set(uploaded_caps))
    result_id = diff_id or uuid.uuid4().hex
    brackets = [
        BracketDelta(
            diff_id=result_id,
            rate_pct=rate,
            threshold_delta=uploaded_caps.get(rate, Decimal(0)) - prior_caps.get(rate, Decimal(0)),
        )
        for rate in rates
    ]
    return YoYDiff(
        diff_id=result_id,
        prior_year=prior.tax_year,
        uploaded_year=uploaded.tax_year,
        filing_status=filing_status,
        deduction_delta=from_boundary(uploaded.standard_deduction)
        - from_boundary(prior.standard_deduction),
        brackets=brackets,
    )


__all__ = [
    "CENT",
    "HUNDRED",
    "NegativeIncomeError",
    "ReconciliationError",
    "as_decimal",
    "calculate_tax",
    "from_boundary",
    "marginal_rate_for",
    "round_display",
    "yoy_diff",
]
