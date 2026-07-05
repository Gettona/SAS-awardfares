import {
  Bell,
  CalendarDays,
  Gauge,
  Home,
  ListChecks,
  Map,
  Plane,
  PlusCircle,
  Route,
  Search,
  Settings
} from "lucide-react";
import Link from "next/link";

const links = [
  { href: "/", label: "Dashboard", icon: Home },
  { href: "/search", label: "Search", icon: Search },
  { href: "/results", label: "Results", icon: Plane },
  { href: "/calendar", label: "Calendar", icon: CalendarDays },
  { href: "/saved-searches", label: "Saved", icon: ListChecks },
  { href: "/alerts", label: "Alerts", icon: Bell },
  { href: "/manual-import", label: "Import", icon: PlusCircle },
  { href: "/routes", label: "Routes", icon: Route },
  { href: "/settings", label: "Settings", icon: Settings },
  { href: "/admin", label: "Admin", icon: Gauge }
];

export function Nav() {
  return (
    <header className="app-header">
      <Link className="brand" href="/">
        <Map size={22} aria-hidden />
        <span>EuroBonus Tropical Finder</span>
      </Link>
      <nav className="nav-links" aria-label="Primary">
        {links.map((link) => {
          const Icon = link.icon;
          return (
            <Link key={link.href} href={link.href}>
              <Icon size={16} aria-hidden />
              <span>{link.label}</span>
            </Link>
          );
        })}
      </nav>
    </header>
  );
}
