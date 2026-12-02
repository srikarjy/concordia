import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App, { api } from "./main";

describe("scientist workbench boundary", () => {
  it("shows an explicit local authentication state without persisting credentials", () => {
    window.history.pushState({}, "", "/projects");
    render(<App />);
    expect(screen.getByRole("heading", { name: "Projects" })).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent("Local authentication required");
    expect(screen.getByLabelText("Local API token")).toHaveValue("");
  });

  it("surfaces the documented API error envelope", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ error: { message: "blocked dataset", code: "WORKFLOW_ERROR" } }), { status: 422, headers: { "content-type": "application/json" } })));
    await expect(api("/datasets/example/quality", "local-dev-token")).rejects.toThrow("blocked dataset");
  });
});
