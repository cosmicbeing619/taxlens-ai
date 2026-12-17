"""The tax engine: golden cases, boundaries and reconciliation (BR2.1-BR2.5)."""

from __future__ import annotations

import ast
import time
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import ValidationError

from u1_extraction.models import FilingStatus
from u2_api.engine import (
    NegativeIncomeError,
    ReconciliationError,
    as_decimal,
    calculate_tax,
    from_boundary,
    round_display,
    yoy_diff,
)

from .helpers import make_slab_set, mockup_prior_set, mockup_slab_set

SINGLE = FilingStatus.SINGLE


def test_mockup_golden_case() -> None:
    """The mockup's default state: $120,000 -> $17,760, 14.8%, marginal 22%."""
    result = calculate_tax(120000, SINGLE, 2025, mockup_slab_set(), calc_id="calc-1")
    assert result.tax == Decimal("17760")
    assert result.effective_rate == Decimal("14.8")
    assert result.marginal_rate == Decimal("22")
    assert result.taxable_income == Decimal("105000")
    assert result.deduction == Decimal("15000")


def test_income_exactly_on_a_cap_falls_in_the_higher_bracket() -> None:
    slabs = make_slab_set()  # deduction 10000, 10% to 20000, then 20%
    result = calculate_tax(30000, SINGLE, 2025, slabs)
    assert result.taxable_income == Decimal("20000")
    assert result.buckets[0].in_bucket == Decimal("20000")
    assert result.buckets[1].in_bucket == Decimal("0")
    assert result.marginal_rate == Decimal("20")


def test_income_below_the_deduction_is_all_zero() -> None:
    result = calculate_tax(5000, SINGLE, 2025, make_slab_set())
    assert (result.taxable_income, result.tax, result.marginal_rate, result.effective_rate) == (
        Decimal("0"),
        Decimal("0"),
        Decimal("0"),
        Decimal("0"),
    )


def test_zero_income_has_zero_effective_rate() -> None:
    result = calculate_tax(0, SINGLE, 2025, make_slab_set())
    assert result.tax == Decimal("0")
    assert result.effective_rate == Decimal("0")


def test_negative_income_is_rejected() -> None:
    with pytest.raises(NegativeIncomeError):
        calculate_tax(-1, SINGLE, 2025, make_slab_set())


def test_no_brackets_is_invalid() -> None:
    slabs = make_slab_set(brackets=[])
    with pytest.raises(ValueError, match="no brackets"):
        calculate_tax(1000, SINGLE, 2025, slabs)


def test_a_gap_between_brackets_fails_reconciliation() -> None:
    slabs = make_slab_set(brackets=[(10.0, 0.0, 10000.0), (20.0, 20000.0, None)])
    with pytest.raises(ReconciliationError, match="taxable income"):
        calculate_tax(25000, SINGLE, 2025, slabs)


def test_buckets_tile_the_taxable_income_exactly() -> None:
    result = calculate_tax(120000, SINGLE, 2025, mockup_slab_set())
    assert sum(bucket.in_bucket for bucket in result.buckets) == result.taxable_income
    assert sum(bucket.owed for bucket in result.buckets) == result.tax
    assert all(bucket.calc_id == result.calc_id for bucket in result.buckets)


def test_marginal_rate_in_the_top_bracket() -> None:
    result = calculate_tax(400000, SINGLE, 2025, mockup_slab_set())
    assert result.marginal_rate == Decimal("37")


def test_yoy_diff_pairs_brackets_by_rate() -> None:
    diff = yoy_diff(mockup_prior_set(), mockup_slab_set(), SINGLE, diff_id="diff-1")
    assert diff.deduction_delta == Decimal("400")
    by_rate = {bracket.rate_pct: bracket.threshold_delta for bracket in diff.brackets}
    assert by_rate[Decimal("10")] == Decimal("325")
    assert by_rate[Decimal("22")] == Decimal("3100")
    assert by_rate[Decimal("37")] == Decimal("0")


def test_yoy_diff_treats_a_missing_rate_side_as_zero() -> None:
    prior = make_slab_set(
        tax_year=2024,
        brackets=[(10.0, 0.0, 10000.0), (12.0, 10000.0, 20000.0)],
        slab_set_id="prior",
    )
    uploaded = make_slab_set(
        tax_year=2025,
        brackets=[(10.0, 0.0, 12000.0), (22.0, 12000.0, 30000.0)],
        slab_set_id="uploaded",
    )
    diff = yoy_diff(prior, uploaded, SINGLE)
    by_rate = {bracket.rate_pct: bracket.threshold_delta for bracket in diff.brackets}
    assert by_rate[Decimal("10")] == Decimal("2000")
    assert by_rate[Decimal("12")] == Decimal("-20000")
    assert by_rate[Decimal("22")] == Decimal("30000")


def test_yoy_diff_refuses_the_same_year_twice() -> None:
    slabs = make_slab_set(tax_year=2025)
    with pytest.raises(ValidationError):
        yoy_diff(slabs, slabs, SINGLE)


def test_round_display_is_half_up_to_cents() -> None:
    assert round_display(Decimal("1.005")) == Decimal("1.01")
    assert round_display(Decimal("17760")) == Decimal("17760.00")
    assert round_display(Decimal("14.8")) == Decimal("14.80")


def test_from_boundary_does_not_carry_binary_fraction_noise() -> None:
    assert from_boundary(0.1) == Decimal("0.1")
    assert from_boundary(14600.0) == Decimal("14600.0")


def test_as_decimal_refuses_floats() -> None:
    with pytest.raises(TypeError):
        as_decimal(1.5)
    assert as_decimal(5) == Decimal("5")
    assert as_decimal("5.25") == Decimal("5.25")


def test_engine_imports_no_io_module() -> None:
    """NFR1.5: the engine is pure - no httpx, no sqlite3."""
    source = Path(__file__).resolve().parents[1] / "u2_api" / "engine.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert "httpx" not in imported
    assert "sqlite3" not in imported


@pytest.mark.benchmark
def test_calculation_stays_within_the_100ms_p95_budget() -> None:
    """NFR1.1: 100 calls, p95 under the 100 ms budget."""
    slabs = mockup_slab_set()
    durations: list[float] = []
    for _ in range(100):
        started = time.perf_counter()
        calculate_tax(120000, SINGLE, 2025, slabs)
        durations.append(time.perf_counter() - started)
    p95 = sorted(durations)[94]
    assert p95 < 0.1
