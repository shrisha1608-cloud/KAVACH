import { getMessages } from "@/lib/messages";

export default async function ConsentPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const t = getMessages(locale);

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-slate-950">{t.consent.title}</h1>
      <section className="bg-white rounded-xl border border-slate-200 p-6 space-y-2">
        <h2 className="text-xl font-semibold text-slate-950">{t.consent.protectedTitle}</h2>
        <p className="text-slate-800 leading-relaxed">{t.consent.protectedBody}</p>
      </section>
      <section className="bg-white rounded-xl border border-slate-200 p-6 space-y-2">
        <h2 className="text-xl font-semibold text-slate-950">{t.consent.guardianTitle}</h2>
        <p className="text-slate-800 leading-relaxed">{t.consent.guardianBody}</p>
      </section>
    </div>
  );
}
