import "@testing-library/jest-dom";
import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, it, expect, beforeEach } from "vitest";
import App, { ProfileAvatar } from "./App";
import type { User } from "./api/client";

beforeEach(() => localStorage.clear());

describe("SmartSpend profile avatar", () => {
  const user: User = {
    id: "profile-user-1",
    email: "richard@example.com",
    full_name: "Richard",
    avatar_url: "https://example.com/avatars/richard.png",
  };

  it("renders the persisted Supabase profile photo", () => {
    render(<ProfileAvatar user={user} className="avatar" />);
    expect(screen.getByRole("img", { name: "Richard profile photo" }).getAttribute("src"))
      .toBe(user.avatar_url);
  });

  it("keeps a legacy device photo visible until it is migrated", () => {
    const legacyPhoto = "data:image/png;base64,cGxhY2Vob2xkZXI=";
    localStorage.setItem("smartspend_profile_avatar_profile-user-1", legacyPhoto);
    render(<ProfileAvatar user={{ ...user, avatar_url: null }} className="avatar" />);
    expect(screen.getByRole("img", { name: "Richard profile photo" }).getAttribute("src"))
      .toBe(legacyPhoto);
  });

  it("shows the account initial when an image cannot be loaded", () => {
    const { container } = render(<ProfileAvatar user={user} className="avatar" />);
    fireEvent.error(screen.getByRole("img", { name: "Richard profile photo" }));
    expect(screen.queryByRole("img")).toBeNull();
    expect(container.querySelector(".avatar")?.textContent).toContain("R");
  });
});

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
    fireEvent.click(await screen.findByRole("button", { name: "Create an account" }));
    expect(
      await screen.findByRole("heading", { name: "Create your account" }),
    ).toBeTruthy();
  });
});
