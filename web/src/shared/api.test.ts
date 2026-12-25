import { describe, expect, it } from "vitest";
import { fmtINR, pct, shortDate } from "./api";

describe("shared/api formatting helpers", () => {
  it("fmtINR formats exact Indian Rupee amounts without L/Cr truncation", () => {
    expect(fmtINR(0)).toBe("₹0");
    expect(fmtINR(25000)).toBe("₹25,000");
    expect(fmtINR(85000)).toBe("₹85,000");
    expect(fmtINR(125000)).toBe("₹1,25,000");
    expect(fmtINR(420000)).toBe("₹4,20,000");
    expect(fmtINR(12500000)).toBe("₹1,25,00,000");
  });

  it("fmtINR handles signs and null/NaN safely", () => {
    expect(fmtINR(-500)).toBe("-₹500");
    expect(fmtINR(500, true)).toBe("+₹500");
    expect(fmtINR(null)).toBe("–");
    expect(fmtINR(undefined)).toBe("–");
    expect(fmtINR(Number.NaN)).toBe("–");
  });

  it("pct formats percentages accurately", () => {
    expect(pct(0.94)).toBe("94%");
    expect(pct(0.1234, 1)).toBe("12.3%");
    expect(pct(null)).toBe("–");
  });

  it("shortDate handles ISO dates and missing values", () => {
    expect(shortDate(null)).toBe("–");
    expect(shortDate("2026-12-25")).toContain("Dec");
  });
});
