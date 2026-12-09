import { getMessages } from "@/lib/messages";

export default async function PrivacyPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const t = getMessages(locale);

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-slate-950">{t.privacy.title}</h1>
      <section className="bg-white rounded-xl border border-slate-200 p-6">
        <ul className="list-disc pl-6 space-y-3 text-slate-800">
          {t.privacy.items.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>
    </div>
  );
}
