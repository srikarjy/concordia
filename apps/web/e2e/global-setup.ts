import fs from "node:fs";
import path from "node:path";
import type { FullConfig } from "@playwright/test";

export default function globalSetup(_config: FullConfig): void {
  const dataRoot = path.resolve(process.cwd(), "..", ".playwright-data");
  fs.rmSync(dataRoot, { recursive: true, force: true });
}
