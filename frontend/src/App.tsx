import { useMemo, useState, type ComponentType } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  ArrowUpRight,
  BarChart3,
  CheckCircle2,
  Database,
  Download,
  ExternalLink,
  Filter,
  LayoutGrid,
  ListFilter,
  RefreshCw,
  Search,
  Table2,
  Target,
  X,
} from "lucide-react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip as ChartTooltip, XAxis, YAxis } from "recharts";
import {
  type Candidate,
  type CandidateFilters,
  getCandidates,
  getScans,
  getState,
  getStats,
  runScan,
} from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";

const chartColors = ["#27272a", "#4f46e5", "#0f766e", "#b45309", "#7c3aed", "#be123c"];
const emptyCandidates: Candidate[] = [];
const defaultFilters: CandidateFilters = {
  minScore: 55,
  q: "",
  country: "",
  stage: "",
  sector: "",
};

export default function App() {
  const queryClient = useQueryClient();
  const [filters, setFilters] = useState<CandidateFilters>(defaultFilters);

  const statsQuery = useQuery({ queryKey: ["stats"], queryFn: getStats });
  const stateQuery = useQuery({ queryKey: ["state"], queryFn: getState, refetchInterval: 5000 });
  const scansQuery = useQuery({ queryKey: ["scans"], queryFn: getScans });
  const candidatesQuery = useQuery({
    queryKey: ["candidates", filters],
    queryFn: () => getCandidates(filters),
  });

  const scanMutation = useMutation({
    mutationFn: runScan,
    onSuccess: () => {
      void queryClient.invalidateQueries();
    },
  });

  const candidates = candidatesQuery.data ?? emptyCandidates;
  const stats = statsQuery.data;
  const isScanning = Boolean(scanMutation.isPending || stateQuery.data?.scanning);
  const filterOptions = useMemo(() => buildFilterOptions(candidates), [candidates]);
  const stageData = useMemo(() => groupBy(candidates, "stage"), [candidates]);
  const countryData = useMemo(() => groupBy(candidates, "country").slice(0, 8), [candidates]);
  const avgScore = useMemo(() => {
    if (!candidates.length) return 0;
    return Math.round(candidates.reduce((total, candidate) => total + candidate.score, 0) / candidates.length);
  }, [candidates]);

  return (
    <TooltipProvider delayDuration={150}>
      <main className="min-h-screen bg-background">
        <section className="border-b border-border bg-card">
          <div className="mx-auto flex max-w-7xl flex-col gap-5 px-5 py-6 lg:px-8">
            <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
              <div className="max-w-3xl">
                <p className="mb-2 text-xs font-semibold uppercase tracking-[0.16em] text-muted-foreground">Latin Leap</p>
                <h1 className="text-3xl font-semibold tracking-normal text-foreground">Dealflow Radar</h1>
                <p className="mt-2 text-sm leading-6 text-muted-foreground">
                  A focused sourcing workspace for Spanish-speaking LATAM pre-seed and seed startups, tuned for quick
                  review and confident handoff.
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button variant="outline" asChild>
                  <a href="/api/export.csv">
                    <Download />
                    Export CSV
                  </a>
                </Button>
                <Button onClick={() => scanMutation.mutate()} disabled={isScanning}>
                  <RefreshCw className={isScanning ? "animate-spin" : ""} />
                  {isScanning ? "Scanning" : "Run scan"}
                </Button>
              </div>
            </div>

            <div className="flex flex-col gap-3 rounded-lg border border-border bg-muted/35 px-4 py-3 text-sm text-muted-foreground sm:flex-row sm:items-center sm:justify-between">
              <div className="flex min-w-0 items-center gap-2">
                <span className={`size-2 rounded-full ${isScanning ? "animate-pulse bg-indigo-500" : "bg-emerald-500"}`} />
                <span className="truncate">{stateQuery.data?.last_status ?? "Ready"}</span>
              </div>
              {stateQuery.data?.last_error ? <span className="text-destructive">{stateQuery.data.last_error}</span> : null}
            </div>
          </div>
        </section>

        <section className="mx-auto grid max-w-7xl gap-5 px-5 py-6 lg:px-8">
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard icon={Database} label="Total tracked" value={stats?.total ?? 0} note="Unique leads in storage" />
            <MetricCard icon={Target} label="Priority leads" value={stats?.priority ?? 0} note="Score of 75 or higher" tone="success" />
            <MetricCard icon={Activity} label="Qualified/watch" value={stats?.qualified ?? 0} note="Ready for associate review" tone="info" />
            <MetricCard icon={ArrowUpRight} label="Monthly lift target" value={stats?.monthly_lift_target ?? 6} note="Additional qualified deals" />
          </div>

          <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1fr)_360px]">
            <section className="flex min-w-0 flex-col gap-5">
              <Card>
                <CardHeader className="pb-3">
                  <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
                    <div>
                      <CardTitle>Pipeline</CardTitle>
                      <CardDescription>
                        {candidatesQuery.isLoading ? "Loading leads" : `${candidates.length} leads matching current filters`}
                      </CardDescription>
                    </div>
                    <div className="flex items-center gap-2 text-sm text-muted-foreground">
                      <Filter className="size-4" />
                      Investment fit
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <FilterBar filters={filters} setFilters={setFilters} options={filterOptions} />
                </CardContent>
              </Card>

              <Tabs defaultValue="cards">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div className="flex items-center gap-3">
                    <TabsList>
                      <TabsTrigger value="cards" className="gap-2">
                        <LayoutGrid className="size-4" />
                        Cards
                      </TabsTrigger>
                      <TabsTrigger value="table" className="gap-2">
                        <Table2 className="size-4" />
                        Table
                      </TabsTrigger>
                    </TabsList>
                  </div>
                  <p className="text-sm text-muted-foreground">
                    Average visible score <span className="font-medium text-foreground">{avgScore || "-"}</span>
                  </p>
                </div>

                <TabsContent value="cards">
                  {candidatesQuery.isLoading ? (
                    <CardGridSkeleton />
                  ) : candidates.length ? (
                    <div className="grid gap-4 lg:grid-cols-2">
                      {candidates.map((candidate) => (
                        <CandidateCard key={candidate.url} candidate={candidate} />
                      ))}
                    </div>
                  ) : (
                    <EmptyState />
                  )}
                </TabsContent>
                <TabsContent value="table">
                  {candidates.length ? <CandidateTable candidates={candidates} /> : <EmptyState />}
                </TabsContent>
              </Tabs>
            </section>

            <aside className="grid content-start gap-5">
              <DistributionCard title="By stage" data={stageData} />
              <DistributionCard title="Top countries" data={countryData} />
              <RecentScans scans={scansQuery.data ?? []} />
            </aside>
          </div>
        </section>
      </main>
    </TooltipProvider>
  );
}

function MetricCard({
  icon: Icon,
  label,
  value,
  note,
  tone = "neutral",
}: {
  icon: ComponentType<{ className?: string }>;
  label: string;
  value: number;
  note: string;
  tone?: "neutral" | "success" | "info";
}) {
  const tones = {
    neutral: "bg-muted text-muted-foreground",
    success: "bg-emerald-50 text-emerald-700",
    info: "bg-indigo-50 text-indigo-700",
  };
  return (
    <Card>
      <CardContent className="flex items-center justify-between gap-4 p-4">
        <div className="min-w-0">
          <p className="text-sm text-muted-foreground">{label}</p>
          <p className="mt-1 text-2xl font-semibold tabular-nums">{formatNumber(value)}</p>
          <p className="mt-1 truncate text-xs text-muted-foreground">{note}</p>
        </div>
        <div className={`grid size-10 shrink-0 place-items-center rounded-md ${tones[tone]}`}>
          <Icon className="size-5" />
        </div>
      </CardContent>
    </Card>
  );
}

function FilterBar({
  filters,
  setFilters,
  options,
}: {
  filters: CandidateFilters;
  setFilters: (filters: CandidateFilters) => void;
  options: Record<"country" | "stage" | "sector", string[]>;
}) {
  const update = (patch: Partial<CandidateFilters>) => setFilters({ ...filters, ...patch });
  const activeFilterCount = [filters.q, filters.country, filters.stage, filters.sector, filters.minScore !== 55].filter(Boolean).length;

  return (
    <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-[minmax(220px,1fr)_repeat(2,minmax(130px,1fr))] 2xl:grid-cols-[minmax(220px,1.4fr)_repeat(4,minmax(130px,1fr))_auto]">
      <div className="relative">
        <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          className="pl-9"
          placeholder="Search startup, title, or summary"
          value={filters.q}
          onChange={(event) => update({ q: event.target.value })}
        />
      </div>
      <Select value={String(filters.minScore)} onValueChange={(value) => update({ minScore: Number(value) })}>
        <SelectTrigger>
          <SelectValue placeholder="Minimum score" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="0">All scores</SelectItem>
          <SelectItem value="55">55+ qualified</SelectItem>
          <SelectItem value="75">75+ priority</SelectItem>
        </SelectContent>
      </Select>
      <OptionSelect value={filters.country} placeholder="Country" options={options.country} onChange={(country) => update({ country })} />
      <OptionSelect value={filters.stage} placeholder="Stage" options={options.stage} onChange={(stage) => update({ stage })} />
      <OptionSelect value={filters.sector} placeholder="Sector" options={options.sector} onChange={(sector) => update({ sector })} />
      <Tooltip>
        <TooltipTrigger asChild>
          <Button variant="outline" size="icon" onClick={() => setFilters(defaultFilters)} disabled={!activeFilterCount}>
            <X />
            <span className="sr-only">Reset filters</span>
          </Button>
        </TooltipTrigger>
        <TooltipContent>Reset filters</TooltipContent>
      </Tooltip>
    </div>
  );
}

function OptionSelect({
  value,
  placeholder,
  options,
  onChange,
}: {
  value: string;
  placeholder: string;
  options: string[];
  onChange: (value: string) => void;
}) {
  return (
    <Select value={value || "all"} onValueChange={(next) => onChange(next === "all" ? "" : next)}>
      <SelectTrigger>
        <SelectValue placeholder={placeholder} />
      </SelectTrigger>
      <SelectContent>
        <SelectItem value="all">All {placeholder.toLowerCase()}</SelectItem>
        {options.map((option) => (
          <SelectItem key={option} value={option}>
            {option}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}

function CandidateCard({ candidate }: { candidate: Candidate }) {
  const score = getScoreMeta(candidate.score);
  const reasons = candidate.reasons.split("\n").filter(Boolean).slice(0, 3);

  return (
    <Card className="min-h-[300px] transition-colors hover:border-foreground/20">
      <CardHeader>
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0">
            <CardTitle className="leading-snug">
              <a className="underline-offset-4 hover:underline" href={candidate.url} target="_blank" rel="noreferrer">
                {candidate.name}
              </a>
            </CardTitle>
            <CardDescription className="mt-1 leading-5">{candidate.title}</CardDescription>
          </div>
          <div className="shrink-0 text-right">
            <div className="text-2xl font-semibold tabular-nums">{candidate.score}</div>
            <Badge variant={score.variant}>{score.label}</Badge>
          </div>
        </div>
      </CardHeader>
      <CardContent className="grid gap-4">
        <Progress value={candidate.score} className={score.progressClass} />
        <div className="flex flex-wrap gap-2">
          <Badge variant="muted">{candidate.country || "Unknown country"}</Badge>
          <Badge variant="signal">{candidate.stage || "Unknown stage"}</Badge>
          <Badge variant="outline">{candidate.sector || "Unknown sector"}</Badge>
        </div>
        <p className="text-sm leading-6 text-foreground">{truncate(candidate.summary || candidate.title, 210)}</p>
        {reasons.length ? (
          <ul className="grid gap-1.5 text-sm text-muted-foreground">
            {reasons.map((reason) => (
              <li key={reason} className="flex gap-2">
                <CheckCircle2 className="mt-0.5 size-3.5 shrink-0 text-emerald-600" />
                <span>{reason}</span>
              </li>
            ))}
          </ul>
        ) : null}
        <div className="mt-auto flex items-center justify-between gap-3 border-t border-border pt-3 text-sm">
          <span className="min-w-0 truncate font-medium">{candidate.action}</span>
          <a
            className="inline-flex shrink-0 items-center gap-1 text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
            href={candidate.source_url}
            target="_blank"
            rel="noreferrer"
          >
            {candidate.source_name}
            <ExternalLink className="size-3.5" />
          </a>
        </div>
      </CardContent>
    </Card>
  );
}

function CandidateTable({ candidates }: { candidates: Candidate[] }) {
  return (
    <Card className="overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full min-w-[920px] border-collapse text-sm">
          <thead className="border-b border-border bg-muted/70 text-left text-muted-foreground">
            <tr>
              <th className="px-4 py-3 font-medium">Score</th>
              <th className="px-4 py-3 font-medium">Startup</th>
              <th className="px-4 py-3 font-medium">Country</th>
              <th className="px-4 py-3 font-medium">Stage</th>
              <th className="px-4 py-3 font-medium">Sector</th>
              <th className="px-4 py-3 font-medium">Action</th>
              <th className="px-4 py-3 font-medium">Source</th>
            </tr>
          </thead>
          <tbody>
            {candidates.map((candidate) => {
              const score = getScoreMeta(candidate.score);
              return (
                <tr key={candidate.url} className="border-b border-border bg-card transition-colors last:border-b-0 hover:bg-muted/30">
                  <td className="w-32 px-4 py-3">
                    <div className="flex items-center gap-3">
                      <span className="w-7 font-semibold tabular-nums">{candidate.score}</span>
                      <Progress value={candidate.score} className={`h-1.5 ${score.progressClass}`} />
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <a className="font-medium underline-offset-4 hover:underline" href={candidate.url} target="_blank" rel="noreferrer">
                      {candidate.name}
                    </a>
                    <p className="mt-1 max-w-lg text-muted-foreground">{truncate(candidate.title, 105)}</p>
                  </td>
                  <td className="px-4 py-3">{candidate.country || "-"}</td>
                  <td className="px-4 py-3">{candidate.stage || "-"}</td>
                  <td className="px-4 py-3">{candidate.sector || "-"}</td>
                  <td className="px-4 py-3">{candidate.action}</td>
                  <td className="px-4 py-3">
                    <a className="underline-offset-4 hover:underline" href={candidate.source_url} target="_blank" rel="noreferrer">
                      {candidate.source_name}
                    </a>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

function DistributionCard({ title, data }: { title: string; data: { name: string; value: number }[] }) {
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between gap-3">
          <div>
            <CardTitle>{title}</CardTitle>
            <CardDescription>Current filtered pipeline</CardDescription>
          </div>
          <BarChart3 className="size-5 text-muted-foreground" />
        </div>
      </CardHeader>
      <CardContent>
        {data.length ? (
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data} layout="vertical" margin={{ left: 10, right: 10, top: 4, bottom: 4 }}>
                <CartesianGrid stroke="var(--color-border)" strokeDasharray="3 3" horizontal={false} />
                <XAxis type="number" allowDecimals={false} tick={{ fontSize: 12, fill: "var(--color-muted-foreground)" }} axisLine={false} tickLine={false} />
                <YAxis
                  type="category"
                  dataKey="name"
                  width={96}
                  tick={{ fontSize: 12, fill: "var(--color-muted-foreground)" }}
                  axisLine={false}
                  tickLine={false}
                />
                <ChartTooltip cursor={{ fill: "rgba(39,39,42,0.05)" }} />
                <Bar dataKey="value" radius={[0, 5, 5, 0]} barSize={16} isAnimationActive={false}>
                  {data.map((entry, index) => (
                    <Cell key={entry.name} fill={chartColors[index % chartColors.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="grid h-40 place-items-center rounded-md border border-dashed border-border text-sm text-muted-foreground">
            No distribution yet
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function RecentScans({ scans }: { scans: { id: number; scanned_at: string; candidates: number; raw_items: number; sources_scanned: number; errors: string }[] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Recent scans</CardTitle>
        <CardDescription>Source coverage and raw volume</CardDescription>
      </CardHeader>
      <CardContent className="grid gap-3">
        {scans.length ? (
          scans.map((scan) => (
            <div key={scan.id} className="rounded-md border border-border bg-background p-3">
              <div className="flex items-center justify-between gap-3">
                <p className="text-sm font-medium">{formatDate(scan.scanned_at)}</p>
                <Badge variant={scan.errors ? "warning" : "success"}>{scan.errors ? "Review" : "Clean"}</Badge>
              </div>
              <p className="mt-1 text-sm leading-5 text-muted-foreground">
                {scan.candidates} candidates from {scan.raw_items} raw items across {scan.sources_scanned} sources
              </p>
            </div>
          ))
        ) : (
          <div className="rounded-md border border-dashed border-border p-4 text-sm text-muted-foreground">No scans recorded yet</div>
        )}
      </CardContent>
    </Card>
  );
}

function EmptyState() {
  return (
    <Card>
      <CardContent className="grid min-h-56 place-items-center p-8 text-center">
        <div>
          <ListFilter className="mx-auto size-8 text-muted-foreground" />
          <h2 className="mt-3 text-base font-semibold">No leads match these filters</h2>
          <p className="mt-1 max-w-sm text-sm leading-6 text-muted-foreground">Reset the filters or lower the score threshold to widen the pipeline.</p>
        </div>
      </CardContent>
    </Card>
  );
}

function CardGridSkeleton() {
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      {Array.from({ length: 4 }).map((_, index) => (
        <Card key={index} className="min-h-[300px]">
          <CardContent className="grid gap-4 p-5">
            <div className="h-5 w-1/2 rounded-md bg-muted" />
            <div className="h-4 w-3/4 rounded-md bg-muted" />
            <div className="h-2 rounded-full bg-muted" />
            <div className="h-24 rounded-md bg-muted" />
          </CardContent>
        </Card>
      ))}
    </div>
  );
}

function buildFilterOptions(candidates: Candidate[]) {
  return {
    country: unique(candidates.map((candidate) => candidate.country)),
    stage: unique(candidates.map((candidate) => candidate.stage)),
    sector: unique(candidates.map((candidate) => candidate.sector)),
  };
}

function groupBy(candidates: Candidate[], key: "country" | "stage") {
  const grouped = new Map<string, number>();
  for (const candidate of candidates) {
    if (!candidate[key]) continue;
    grouped.set(candidate[key], (grouped.get(candidate[key]) ?? 0) + 1);
  }
  return [...grouped.entries()]
    .map(([name, value]) => ({ name, value }))
    .sort((a, b) => b.value - a.value);
}

function getScoreMeta(score: number): {
  label: string;
  variant: "success" | "signal" | "warning";
  progressClass: string;
} {
  if (score >= 75) {
    return { label: "Priority", variant: "success", progressClass: "[&>div]:bg-emerald-600" };
  }
  if (score >= 55) {
    return { label: "Qualified", variant: "signal", progressClass: "[&>div]:bg-indigo-600" };
  }
  return { label: "Review", variant: "warning", progressClass: "[&>div]:bg-amber-600" };
}

function unique(values: string[]) {
  return [...new Set(values.filter(Boolean))].sort((a, b) => a.localeCompare(b));
}

function truncate(value: string, max: number) {
  return value.length > max ? `${value.slice(0, max - 3)}...` : value;
}

function formatDate(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value.slice(0, 19).replace("T", " ");
  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function formatNumber(value: number) {
  return new Intl.NumberFormat().format(value);
}
