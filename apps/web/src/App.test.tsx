import "@testing-library/jest-dom";
import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, it, expect, beforeEach } from "vitest";
import App from "./App";

beforeEach(() => localStorage.clear());
describe("SmartSpend application shell", () => {
  it("renders the sign-in experience for unauthenticated users", async () => {
    render(<App />);
    expect(
      await screen.findByRole("heading", { name: "Sign in to your space" }),
    ).toBeTruthy();
    expect(
      screen.getByRole("button", { name: /sign in/i }),
    ).toBeTruthy();
  });
  it("allows switching to account registration", async () => {
    render(<App />);
    (await screen.findByRole("button", { name: "Create an account" })).click();
    expect(
      await screen.findByRole("heading", { name: "Create your account" }),
    ).toBeTruthy();
  });
});
