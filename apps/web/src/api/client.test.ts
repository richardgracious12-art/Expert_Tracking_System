import { describe, it, expect, vi, beforeEach } from "vitest";
import { api, buildRequestHeaders, formatApiErrorMessage, getToken, setToken } from "./client";

describe("API client", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });
  it("stores and clears the access token", () => {
    setToken("sample-token");
    expect(getToken()).toBe("sample-token");
    setToken(null);
    expect(getToken()).toBeNull();
  });
  it("calls the health endpoint and parses the response", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue({
          ok: true,
          json: async () => ({ status: "healthy", version: "1.0.0" }),
        }),
    );
    await expect(api.health()).resolves.toEqual({
      status: "healthy",
      version: "1.0.0",
    });
  });
  it("attaches bearer authentication to protected requests", async () => {
    setToken("test-token");
    const fetchMock = vi
      .fn()
      .mockResolvedValue({ ok: true, json: async () => ({ accounts: [] }) });
    vi.stubGlobal("fetch", fetchMock);
    await api.accounts();
    expect(new Headers(fetchMock.mock.calls[0][1].headers).get("Authorization")).toBe(
      "Bearer test-token",
    );
  });

  it("normalizes Headers, tuple arrays, and plain objects without losing values", () => {
    const fromHeaders = buildRequestHeaders(new Headers([["X-Trace-Id", "trace-123"]]), null);
    expect(fromHeaders.get("X-Trace-Id")).toBe("trace-123");
    expect(fromHeaders.get("Content-Type")).toBe("application/json");

    const fromTuples = buildRequestHeaders([["X-Client", "web"]], "access-token");
    expect(fromTuples.get("X-Client")).toBe("web");
    expect(fromTuples.get("Authorization")).toBe("Bearer access-token");

    const fromObject = buildRequestHeaders({ "X-Request-Mode": "test" }, null);
    expect(fromObject.get("X-Request-Mode")).toBe("test");
    expect(fromObject.has("Authorization")).toBe(false);
  });


  it("formats FastAPI validation errors with their field locations", () => {
    expect(formatApiErrorMessage({
      detail: [
        { loc: ["body", "amount"], msg: "Input should be greater than 0" },
        { loc: ["body", "date"], msg: "Invalid date" },
      ],
    }, 422)).toBe("body → amount: Input should be greater than 0; body → date: Invalid date");
  });

  it("falls back safely for malformed and empty error payloads", () => {
    expect(formatApiErrorMessage("  Gateway unavailable  ", 502)).toBe("Gateway unavailable");
    expect(formatApiErrorMessage({}, 503)).toBe("Request failed (503)");
    expect(formatApiErrorMessage(null, 500)).toBe("Request failed (500)");
  });

  it("preserves plain-text HTTP error responses", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: false,
      status: 502,
      text: async () => "Upstream service unavailable",
    }));
    await expect(api.health()).rejects.toThrow("Upstream service unavailable");
  });

  it("surfaces API error details", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue({
          ok: false,
          status: 400,
          json: async () => ({ detail: "Invalid amount" }),
        }),
    );
    await expect(api.health()).rejects.toThrow("Invalid amount");
  });
});
