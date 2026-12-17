import { describe, expect, it } from "vitest";
import {
  formatCompactCurrency,
  formatCurrency,
  formatPercent,
  formatSignedCurrency,
} from "./format";

describe("formatCurrency", () => {
  it("groups whole dollars without cents", () => {
    expect(formatCurrency(120000)).toBe("$120,000");
    expect(formatCurrency(0)).toBe("$0");
  });

  it("keeps two decimals when the amount has cents", () => {
    expect(formatCurrency(17760.5)).toBe("$17,760.50");
    expect(formatCurrency(0.01)).toBe("$0.01");
  });

  it("puts the sign before the dollar symbol", () => {
    expect(formatCurrency(-325)).toBe("-$325");
  });

  it("treats null and NaN as zero", () => {
    expect(formatCurrency(null)).toBe("$0");
    expect(formatCurrency(Number.NaN)).toBe("$0");
  });
});

describe("formatPercent", () => {
  it("renders one decimal by default", () => {
    expect(formatPercent(14.8)).toBe("14.8%");
    expect(formatPercent(22)).toBe("22.0%");
  });

  it("honours a custom precision and falls back to zero", () => {
    expect(formatPercent(14.806, 2)).toBe("14.81%");
    expect(formatPercent(undefined)).toBe("0.0%");
  });
});

describe("formatSignedCurrency", () => {
  it("shows a plus for gains and a minus for losses", () => {
    expect(formatSignedCurrency(325)).toBe("+$325");
    expect(formatSignedCurrency(-325)).toBe("-$325");
    expect(formatSignedCurrency(0)).toBe("+$0");
  });
});

describe("formatCompactCurrency", () => {
  it("compacts thousands and keeps small amounts exact", () => {
    expect(formatCompactCurrency(125000)).toBe("$125k");
    expect(formatCompactCurrency(500)).toBe("$500");
    expect(formatCompactCurrency(-500000)).toBe("-$500k");
  });
});
