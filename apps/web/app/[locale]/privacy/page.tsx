import { Lock } from "lucide-react";
import { Card } from "@/components/ui/Card";
import { getMessages } from "@/lib/messages";

export default async function PrivacyPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const t = getMessages(locale);
  const pn = t.privacyNotice;

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="flex items-center gap-2.5">
        <Lock size={26} className="text-brand" aria-hidden="true" />
        <h1 className="text-3xl font-bold text-ink">{t.privacy.title}</h1>
      </div>

      {locale !== "en" ? (
        <p className="text-xs font-medium text-ink-muted" data-testid="translation-status">
          {pn.translationStatus}
        </p>
      ) : null}

      <p className="text-base text-ink-muted">{pn.intro}</p>

      <Card className="p-6 space-y-5">
        <section className="space-y-2">
          <h2 className="text-xl font-bold text-ink">{pn.s1Title}</h2>
          <p className="text-base text-ink">{pn.s1Body}</p>
        </section>

        <section className="space-y-2">
          <h2 className="text-xl font-bold text-ink">{pn.s2Title}</h2>
          <ul className="list-disc pl-6 space-y-2 text-base text-ink">
            <li>{pn.s2Checks}</li>
            <li>{pn.s2Media}</li>
            <li>{pn.s2Phones}</li>
            <li>{pn.s2Logs}</li>
            <li>{pn.s2Font}</li>
          </ul>
        </section>

        <section className="space-y-2">
          <h2 className="text-xl font-bold text-ink">{pn.s3Title}</h2>
          <p className="text-base text-ink">{pn.s3Body}</p>
        </section>

        <section className="space-y-2">
          <h2 className="text-xl font-bold text-ink">{pn.s4Title}</h2>
          <ul className="list-disc pl-6 space-y-2 text-base text-ink">
            <li>{pn.s4Default}</li>
            <li>{pn.s4Network}</li>
            <li>{pn.s4Voice}</li>
          </ul>
        </section>

        <section className="space-y-2">
          <h2 className="text-xl font-bold text-ink">{pn.s5Title}</h2>
          <ul className="list-disc pl-6 space-y-2 text-base text-ink-muted">
            {t.privacy.items.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </section>
      </Card>
    </div>
  );
}
