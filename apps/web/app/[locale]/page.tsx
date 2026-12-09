import { getMessages } from "@/lib/messages";

export default async function LandingPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const t = getMessages(locale);

  return (
    <div className="space-y-8">
      <section className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
        <h1 className="text-3xl font-bold text-slate-950">{t.tagline}</h1>
        <p className="text-slate-700">{t.subtitle}</p>
        <div>
          <a
            href="https://wa.me/910000000000?text=HELP"
            className="inline-block bg-emerald-800 text-white font-semibold px-5 py-3 rounded-lg hover:bg-emerald-900"
          >
            {t.ctaWhatsapp}
          </a>
        </div>
      </section>

      <section className="bg-white rounded-xl border border-slate-200 p-6 space-y-3">
        <h2 className="text-xl font-semibold text-slate-950">{t.howItWorksTitle}</h2>
        <ul className="space-y-2 text-slate-800">
          {t.steps.map((s) => (
            <li key={s}>{s}</li>
          ))}
        </ul>
      </section>

      <section className="bg-amber-50 rounded-xl border border-amber-300 p-6 space-y-3">
        <h2 className="text-xl font-semibold text-amber-950">{t.notTitle}</h2>
        <ul className="list-disc pl-6 space-y-2 text-amber-950">
          {t.notItems.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>
    </div>
  );
}
