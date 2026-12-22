import React, { Suspense } from "react";
import { describe, expect, it } from "vitest";
import { act, render } from "@testing-library/react";
import { axe } from "jest-axe";
import LandingPage from "@/app/[locale]/page";
import FraudCheckWorkspacePage from "@/app/[locale]/check/page";

const LOCALES = ["en", "ta", "te", "ml", "hi"] as const;

function resolvedParams(locale: string): Promise<{ locale: string }> {
  const p = Promise.resolve({ locale }) as Promise<{ locale: string }> & {
    status: string;
    value: { locale: string };
  };
  p.status = "fulfilled";
  p.value = { locale };
  return p;
}

describe("Round A Follow-up 2 (Item 1): jest-axe accessibility audit across 5 locales", () => {
  for (const locale of LOCALES) {
    it(`home (/${locale}) has zero serious or critical axe violations`, async () => {
      const ui = await LandingPage({ params: Promise.resolve({ locale }) });
      const { container } = render(<main>{ui}</main>);
      const results = await axe(container);
      const seriousOrCritical = results.violations.filter(
        (v) => v.impact === "serious" || v.impact === "critical"
      );
      expect(
        seriousOrCritical.map((v) => `${v.id} (${v.impact}): ${v.help}`),
        `axe violations on /${locale}`
      ).toEqual([]);
    }, 15000);

    it(`check (/${locale}/check) has zero serious or critical axe violations`, async () => {
      let container!: HTMLElement;
      await act(async () => {
        const rendered = render(
          <main>
            <Suspense fallback={<div>Loading</div>}>
              <FraudCheckWorkspacePage params={resolvedParams(locale)} />
            </Suspense>
          </main>
        );
        container = rendered.container;
      });
      const results = await axe(container);
      const seriousOrCritical = results.violations.filter(
        (v) => v.impact === "serious" || v.impact === "critical"
      );
      expect(
        seriousOrCritical.map((v) => `${v.id} (${v.impact}): ${v.help}`),
        `axe violations on /${locale}/check`
      ).toEqual([]);
    }, 15000);
  }
});
