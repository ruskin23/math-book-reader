import { useEmbed, useExperiments, useJobs, usePromote } from "@/api/hooks";
import type { Job } from "@/api/types";
import { Badge, Button, Card, EmptyState, PageHeader, Spinner } from "@/components/ui";

function JobRow({ job }: { job: Job }) {
  const tone = job.status === "done" ? "ok" : job.status === "failed" ? "bad" : "info";
  return (
    <li className="flex items-center gap-3 px-4 py-2 text-sm">
      <Badge tone={tone}>{job.status}</Badge>
      <span className="font-medium capitalize">{job.kind}</span>
      <span className="min-w-0 flex-1 truncate text-muted">{job.error ?? job.detail}</span>
      <span className="text-xs tabular-nums text-muted">
        {new Date(job.created_at).toLocaleTimeString()}
      </span>
    </li>
  );
}

export function IndexPage() {
  const experiments = useExperiments();
  const jobs = useJobs();
  const embed = useEmbed();
  const promote = usePromote();

  return (
    <>
      <PageHeader
        title="Index"
        subtitle="Experiments define how text is embedded. Only the live one serves search and chat."
      />
      <div className="space-y-6 p-6">
        <Card className="overflow-hidden">
          {experiments.isLoading ? (
            <div className="flex justify-center py-12">
              <Spinner />
            </div>
          ) : (experiments.data ?? []).length === 0 ? (
            <EmptyState title="No experiments" hint="Add a TOML file to backend/experiments." />
          ) : (
            <table className="w-full text-sm">
              <thead className="border-b border-line bg-sunken/50 text-left text-[11px] uppercase tracking-wider text-muted">
                <tr>
                  <th className="px-4 py-2 font-medium">Experiment</th>
                  <th className="px-4 py-2 font-medium">Embedder</th>
                  <th className="px-4 py-2 font-medium">Chunker</th>
                  <th className="px-4 py-2 font-medium">Store</th>
                  <th className="px-4 py-2 font-medium">Books</th>
                  <th className="px-4 py-2" />
                </tr>
              </thead>
              <tbody>
                {experiments.data?.map((e) => (
                  <tr key={e.name} className="border-b border-line last:border-0">
                    <td className="px-4 py-2.5 font-medium">
                      {e.name} {e.live && <Badge tone="ok">live</Badge>}
                    </td>
                    <td className="px-4 py-2.5 text-muted">{e.embedder}</td>
                    <td className="px-4 py-2.5 text-muted">{e.chunker}</td>
                    <td className="px-4 py-2.5 text-muted">{e.store}</td>
                    <td className="px-4 py-2.5 tabular-nums text-muted">
                      {Object.entries(e.runs)
                        .map(([status, n]) => `${n} ${status}`)
                        .join(", ") || "none"}
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <div className="flex justify-end gap-2">
                        <Button
                          size="sm"
                          onClick={() => embed.mutate(e.name)}
                          disabled={embed.isPending}
                        >
                          Embed pending
                        </Button>
                        <Button
                          size="sm"
                          variant="primary"
                          onClick={() => promote.mutate(e.name)}
                          disabled={e.live || promote.isPending}
                        >
                          Make live
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>

        {(embed.error || promote.error) && (
          <p className="text-sm text-bad">{(embed.error ?? promote.error)?.message}</p>
        )}

        <section>
          <h2 className="mb-2 font-serif text-lg">Recent jobs</h2>
          <Card>
            {(jobs.data ?? []).length === 0 ? (
              <EmptyState title="No jobs yet" />
            ) : (
              <ul className="divide-y divide-line">
                {jobs.data?.map((j) => (
                  <JobRow key={j.id} job={j} />
                ))}
              </ul>
            )}
          </Card>
        </section>
      </div>
    </>
  );
}
