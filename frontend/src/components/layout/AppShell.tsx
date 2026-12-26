import { NavLink, Outlet } from "react-router";
import { useJobs } from "@/api/hooks";
import { Progress } from "@/components/ui";
import { cn } from "@/lib/cn";
import { ThemeToggle } from "./ThemeToggle";

const NAV = [
  { to: "/", label: "Catalog", end: true },
  { to: "/search", label: "Search" },
  { to: "/chat", label: "Chat" },
  { to: "/index", label: "Index" },
];

function RunningJob() {
  const { data } = useJobs();
  const job = data?.find((j) => j.status === "running");
  if (!job) return null;
  return (
    <div className="border-t border-line p-3 text-xs">
      <div className="mb-1.5 flex justify-between gap-2">
        <span className="font-medium capitalize">{job.kind}</span>
        <span className="tabular-nums text-muted">
          {job.done}/{job.total}
        </span>
      </div>
      <Progress value={job.done} max={job.total} />
      {job.detail && <p className="mt-1.5 truncate text-muted">{job.detail}</p>}
    </div>
  );
}

export function AppShell() {
  return (
    <div className="flex h-full">
      <aside className="flex w-48 shrink-0 flex-col border-r border-line bg-surface">
        <div className="px-4 py-4">
          <div className="font-serif text-lg leading-none">Math Book</div>
          <div className="mt-1 text-[11px] uppercase tracking-widest text-muted">Reader</div>
        </div>
        <nav className="flex flex-1 flex-col gap-0.5 px-2">
          {NAV.map(({ to, label, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                cn(
                  "rounded-md px-3 py-1.5 text-sm transition-colors",
                  isActive ? "bg-sunken font-medium text-ink" : "text-muted hover:text-ink",
                )
              }
            >
              {label}
            </NavLink>
          ))}
        </nav>
        <RunningJob />
        <div className="border-t border-line p-3">
          <ThemeToggle />
        </div>
      </aside>
      <main className="min-w-0 flex-1 overflow-auto">
        <Outlet />
      </main>
    </div>
  );
}
