"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

const links = [
  { href: "/", label: "Dashboard" },
  { href: "/employees", label: "Employees" },
  { href: "/projects", label: "Projects" },
  { href: "/seats", label: "Seats" },
  { href: "/allocations", label: "Allocations" },
  { href: "/ai", label: "AI Assistant" },
];

export default function Nav() {
  const pathname = usePathname();
  return (
    <nav className="bg-white border-b border-slate-200">
      <div className="max-w-7xl mx-auto px-6 py-3 flex items-center gap-6">
        <span className="font-bold text-brand text-lg">Ethara Seats</span>
        <div className="flex gap-4">
          {links.map((l) => {
            const active =
              l.href === "/" ? pathname === "/" : pathname?.startsWith(l.href);
            return (
              <Link
                key={l.href}
                href={l.href}
                className={
                  "text-sm px-2 py-1 rounded transition-colors " +
                  (active
                    ? "bg-brand text-white"
                    : "text-slate-600 hover:text-brand")
                }
              >
                {l.label}
              </Link>
            );
          })}
        </div>
      </div>
    </nav>
  );
}
