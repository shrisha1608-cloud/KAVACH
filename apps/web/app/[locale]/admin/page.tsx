import { Card } from "@/components/ui/Card";
import { LOCALES } from "@/i18n/locales";

const TIMESERIES = [
  { day: "W1 Mon", STOP: 6, PAUSE: 5, CHECK: 2, NONE: 4 },
  { day: "W1 Thu", STOP: 8, PAUSE: 6, CHECK: 1, NONE: 5 },
  { day: "W2 Mon", STOP: 9, PAUSE: 7, CHECK: 3, NONE: 6 },
  { day: "W2 Thu", STOP: 11, PAUSE: 8, CHECK: 2, NONE: 7 },
  { day: "W3 Mon", STOP: 10, PAUSE: 9, CHECK: 3, NONE: 6 },
  { day: "W4 Mon", STOP: 13, PAUSE: 10, CHECK: 4, NONE: 8 },
];

const REGISTRIES = [
  { name: "SEBI Check", access: "deep_link_only", verified: "Unknown", url: "https://siportal.sebi.gov.in/intermediary/sebi-check" },
  { name: "SEBI @valid UPI Rule", access: "official_list", verified: "Verified (local rule)", url: "https://www.sebi.gov.in/" },
  { name: "URL Threat Check (Web Risk)", access: "api", verified: "Config-dependent", url: "https://safebrowsing.googleapis.com/" },
  { name: "Domain Age (RDAP)", access: "api", verified: "Adapter", url: "https://rdap.org/" },
  { name: "DoT Chakshu", access: "deep_link_only", verified: "Verified", url: "https://sancharsaathi.gov.in/sfc/" },
  { name: "NCRP / 1930", access: "deep_link_only", verified: "Verified", url: "https://cybercrime.gov.in/" },
];

export default async function AdminDashboardPage() {
  const kpis = [
    { label: "Checks Logged (Synthetic)", value: "139" },
    { label: "Payments Paused / Stopped", value: "102" },
    { label: "Decided by Rules Alone", value: "100%" },
    { label: '"Safe" Impressions (Target 0)', value: "0" },
  ];

  return (
    <div className="space-y-8">
      <div className="space-y-1">
        <span
          className="text-xs font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full inline-block"
          style={{ backgroundColor: "var(--brand-tint)", color: "var(--brand)" }}
        >
          Admin Dashboard · Synthetic Demo Data
        </span>
        <h1 className="text-3xl font-semibold">Pilot Metrics, Eval &amp; Registry Access</h1>
        <p className="text-sm" style={{ color: "var(--ink-muted)" }}>
          All pilot trend charts below use explicitly labelled synthetic demo data until live household pilots run.
        </p>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {kpis.map((k) => (
          <Card key={k.label} className="space-y-1 p-5">
            <p className="text-xs font-semibold" style={{ color: "var(--ink-muted)" }}>
              {k.label}
            </p>
            <p className="text-3xl font-semibold" style={{ color: "var(--ink)" }}>
              {k.value}
            </p>
          </Card>
        ))}
      </div>

      {/* Stacked Verdict Chart (Synthetic Demo Data) */}
      <Card className="space-y-4">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <div>
            <h2 className="text-xl font-semibold">STOP &amp; PAUSE catch most risky forwards</h2>
            <p className="text-xs" style={{ color: "var(--ink-muted)" }}>
              Checks per period by verdict · 4-week synthetic demo series (n=139)
            </p>
          </div>
          <div className="flex flex-wrap gap-3 text-xs font-semibold">
            <span style={{ color: "var(--verdict-stop)" }}>■ STOP</span>
            <span style={{ color: "var(--verdict-pause)" }}>■ PAUSE</span>
            <span style={{ color: "var(--verdict-check)" }}>■ CHECK</span>
            <span style={{ color: "var(--verdict-none)" }}>■ NONE</span>
          </div>
        </div>

        <div className="space-y-3">
          {TIMESERIES.map((row) => {
            const total = row.STOP + row.PAUSE + row.CHECK + row.NONE;
            return (
              <div key={row.day} className="space-y-1">
                <div className="flex justify-between text-xs font-semibold">
                  <span>{row.day}</span>
                  <span style={{ color: "var(--ink-muted)" }}>{total} checks</span>
                </div>
                <div className="h-5 w-full rounded-lg overflow-hidden flex border" style={{ borderColor: "var(--border)" }}>
                  <div style={{ width: `${(row.STOP / total) * 100}%`, backgroundColor: "var(--verdict-stop)" }} title={`STOP: ${row.STOP}`} />
                  <div style={{ width: `${(row.PAUSE / total) * 100}%`, backgroundColor: "var(--verdict-pause-border)" }} title={`PAUSE: ${row.PAUSE}`} />
                  <div style={{ width: `${(row.CHECK / total) * 100}%`, backgroundColor: "var(--verdict-check)" }} title={`CHECK: ${row.CHECK}`} />
                  <div style={{ width: `${(row.NONE / total) * 100}%`, backgroundColor: "var(--verdict-none)" }} title={`NONE: ${row.NONE}`} />
                </div>
              </div>
            );
          })}
        </div>
      </Card>

      {/* Registry Access Table */}
      <Card className="space-y-4 overflow-x-auto">
        <div>
          <h2 className="text-xl font-semibold">Registry Access Matrix (No Scraping)</h2>
          <p className="text-xs" style={{ color: "var(--ink-muted)" }}>
            Source: apps/api/rules/registry_access.yaml
          </p>
        </div>
        <table className="w-full text-left text-sm border-collapse">
          <thead>
            <tr className="border-b" style={{ borderColor: "var(--border)" }}>
              <th className="py-2 pr-4 font-semibold">Source</th>
              <th className="py-2 pr-4 font-semibold">Access Type</th>
              <th className="py-2 pr-4 font-semibold">Status</th>
            </tr>
          </thead>
          <tbody>
            {REGISTRIES.map((r) => (
              <tr key={r.name} className="border-b" style={{ borderColor: "var(--border)" }}>
                <td className="py-2.5 pr-4 font-semibold">{r.name}</td>
                <td className="py-2.5 pr-4 font-mono text-xs">{r.access}</td>
                <td className="py-2.5 pr-4 text-xs" style={{ color: "var(--ink-muted)" }}>
                  {r.verified}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      {/* Translation Native-Review Status */}
      <Card className="space-y-3">
        <h2 className="text-xl font-semibold">Translation Native-Review Status (5 Locales)</h2>
        <div className="grid grid-cols-1 sm:grid-cols-5 gap-3">
          {LOCALES.map((loc) => (
            <div
              key={loc.code}
              className="rounded-xl border p-3 text-sm space-y-1"
              style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-subtle)" }}
            >
              <p className="font-semibold">{loc.nativeName}</p>
              <p className="text-xs font-mono" style={{ color: "var(--ink-muted)" }}>
                {loc.code === "en" ? "Source locale" : "needs_native_review"}
              </p>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
