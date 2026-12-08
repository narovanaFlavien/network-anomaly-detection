
interface PlaceholderPageProps {
  title: string;
}

export default function PlaceholderPage({ title }: PlaceholderPageProps) {
  return (
    <section>
      <h1 className="text-2xl font-bold text-white">{title}</h1>

      <p className="mt-2 text-slate-400">
        Cette fonctionnalité sera développée dans un prochain lot.
      </p>
    </section>
  );
}
