import fs from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

const WEB_ROOT = path.resolve(__dirname, "..");

describe("Item 16: Guardian, Operator, and Admin pages use real API + OTP login", () => {
  it("guardian page calls live /guardian/alerts API and removes hard-coded demo household", () => {
    const src = fs.readFileSync(path.join(WEB_ROOT, "app/[locale]/guardian/page.tsx"), "utf-8");
    expect(src).toContain("/guardian/alerts");
    expect(src).toContain("OtpLoginCard");
    expect(src).not.toContain("Priya&apos;s Family Protection");
    expect(src).not.toContain("contentSharedDemo");
  });

  it("operator page calls live /operator/queue and /operator/checks API and removes INITIAL_QUEUE", () => {
    const src = fs.readFileSync(path.join(WEB_ROOT, "app/[locale]/operator/page.tsx"), "utf-8");
    expect(src).toContain("/operator/queue");
    expect(src).toContain("/operator/checks/");
    expect(src).toContain("OtpLoginCard");
    expect(src).not.toContain("INITIAL_QUEUE");
  });

  it("admin page calls live /admin/metrics and /admin/registry-access API and removes hard-coded 139/102", () => {
    const src = fs.readFileSync(path.join(WEB_ROOT, "app/[locale]/admin/page.tsx"), "utf-8");
    expect(src).toContain("/admin/metrics");
    expect(src).toContain("/admin/registry-access");
    expect(src).toContain("OtpLoginCard");
    expect(src).not.toContain('"139"');
    expect(src).not.toContain('"102"');
  });
});
