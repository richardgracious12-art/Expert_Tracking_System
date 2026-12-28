import { describe, expect, it } from "vitest";
import { formatDate, formatMoney } from "./formatters";

describe("shared formatters", () => {
  it("formats money using the requested currency and Indian locale", () => {
    expect(formatMoney(1234.5)).toContain("1,234.5");
    expect(formatMoney(0)).toContain("0");
    expect(formatMoney(1234, "USD")).toContain("1,234");
  });

  it("formats dates with a stable day-month-year presentation", () => {
    expect(formatDate("2026-12-27T00:00:00")).toMatch(/27.*Dec.*2026/);
  });
});
