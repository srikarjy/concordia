import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import path from "node:path";

const fixture = path.resolve(process.cwd(), "..", "..", "tests", "fixtures", "phase6_synthetic.csv");

async function authenticate(page: import("@playwright/test").Page): Promise<void> {
  await page.goto("/projects");
  await page.getByLabel("Local API token").fill("local-dev-token");
  await expect(page.getByRole("heading", { name: "Projects", exact: true })).toBeVisible();
}

async function scan(page: import("@playwright/test").Page, name: string): Promise<void> {
  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations, `${name}: ${JSON.stringify(results.violations)}`).toEqual([]);
}

test("completes the researcher workflow against FastAPI", async ({ page }) => {
  await authenticate(page);
  await page.getByRole("button", { name: "New project" }).focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toBeHidden();
  await scan(page, "projects");
  await page.getByRole("button", { name: "New project" }).click();
  await page.getByLabel("Project name").fill("CLL browser validation");
  await page.getByLabel("Observational question").fill("How does explicit missingness affect an observational multi-omics result?");
  await page.getByLabel("I confirm this uses permitted derived feature tables only.").check();
  await page.getByRole("button", { name: "Create project" }).click();
  await expect(page.getByRole("heading", { name: "Add a dataset" })).toBeVisible();
  await page.locator('input[type="file"]').setInputFiles(fixture);
  await page.getByRole("button", { name: /Validate and continue/ }).click();
  await expect(page.getByRole("heading", { name: "Inspect dataset quality" })).toBeVisible();
  await scan(page, "quality");
  await page.getByRole("button", { name: /Acknowledge and review plan/ }).click();
  await expect(page.getByRole("heading", { name: "Freeze an analysis plan" })).toBeVisible();
  await page.getByRole("button", { name: "Create plan preview" }).click();
  await expect(page.getByText("draft", { exact: true })).toBeVisible();
  await page.getByLabel(/I reviewed this exact plan/).check();
  await page.getByRole("button", { name: "Approve frozen plan" }).click();
  await expect(page.getByText("approved", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: /Continue to execution/ }).click();
  await expect(page.getByRole("heading", { name: "Start the approved run" })).toBeVisible();
  await page.getByRole("button", { name: "Start analysis" }).click();
  await expect(page.getByRole("heading", { name: "Run dashboard" })).toBeVisible();
  await expect(page.locator(".status-pill.published")).toHaveText("published", { timeout: 30_000 });
  await page.getByRole("button", { name: /Review results/ }).click();
  await expect(page.getByRole("heading", { name: "Results and credibility" })).toBeVisible();
  await scan(page, "results");
  await page.getByRole("button", { name: /Explore evidence/ }).click();
  await expect(page.getByRole("heading", { name: "Verified evidence package" })).toBeVisible();
  await scan(page, "evidence");
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download Markdown" }).click();
  await expect((await download).suggestedFilename()).toMatch(/report\.md$/);
});

test("rejects an invalid upload and keeps the error visible", async ({ page }) => {
  await authenticate(page);
  await page.getByRole("button", { name: "New project" }).click();
  await page.getByLabel("Project name").fill("Invalid upload check");
  await page.getByLabel("Observational question").fill("Check server validation");
  await page.getByLabel("I confirm this uses permitted derived feature tables only.").check();
  await page.getByRole("button", { name: "Create project" }).click();
  await expect(page.getByRole("heading", { name: "Add a dataset" })).toBeVisible();
  await page.locator('input[type="file"]').setInputFiles({ name: "bad.csv", mimeType: "text/csv", buffer: Buffer.from("not,a,valid\n1,2,3\n") });
  await page.getByRole("button", { name: /Validate and continue/ }).click();
  await expect(page.getByRole("alert")).toContainText("Request unavailable");
});
