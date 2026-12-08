
import { Link } from "react-router";

export default function NotFoundPage() {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center">
      <h1 className="text-7xl font-bold text-white">404</h1>

      <p className="mt-4 text-slate-400">Page introuvable.</p>

      <Link
        to="/"
        className="mt-6 rounded-lg bg-blue-600 px-5 py-2 text-white hover:bg-blue-500"
      >
        Retour au tableau de bord
      </Link>
    </div>
  );
}
