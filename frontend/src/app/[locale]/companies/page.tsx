import { redirect } from "next/navigation";
import { getTranslations } from "next-intl/server";

import { Link } from "@/i18n/navigation";
import { AppHeader } from "@/components/AppHeader";
import { CompaniesResults } from "@/components/companies/CompaniesResults";
import { type CompanyAnalysisRow, type CompanyRow } from "@/components/companies/CompanyCard";
import { LinkedInFilterLink, LinkedInFilterRow } from "@/components/ui/linkedin-filter-chip";
import { requireNotBlocked } from "@/lib/auth/blocked";
import { attachSearchTariff, loadSearchTariffs } from "@/lib/searchTariffs";
import { getSearchTypeId } from "@/lib/searchTypes";
import { createSupabaseServerClient } from "@/lib/supabase/server";

type Filter = "all" | "match" | "no_match";

function normalizeFilter(raw: unknown): Filter {
  if (raw === "match" || raw === "no_match" || raw === "all") return raw;
  return "all";
}

function asCompany(value: unknown): CompanyRow | null {
  const row = (Array.isArray(value) ? value[0] : value) as CompanyRow | null;
  if (!row || typeof row !== "object") return null;
  return {
    ...row,
    specialties: Array.isArray(row.specialties)
      ? row.specialties.filter((x): x is string => typeof x === "string")
      : [],
  };
}

export default async function CompaniesPage({
  params,
  searchParams,
}: {
  params: Promise<{ locale: string }>;
  searchParams: Promise<{ search?: string; filter?: string }>;
}) {
  const { locale } = await params;
  const t = await getTranslations("companies.page");
  const { search: rawSearchId, filter: rawFilter } = await searchParams;
  const filter = normalizeFilter(rawFilter);
  const supabase = await createSupabaseServerClient();
  const { data } = await supabase.auth.getUser();
  if (!data.user) redirect(`/${locale}/login`);
  const isAdmin = await requireNotBlocked(supabase, data.user.id);
  const typeId = await getSearchTypeId(supabase, "companies");
  const loaded = await supabase
    .from("searches")
    .select("id,title,search_tariff_id,created_at")
    .eq("user_id", data.user.id)
    .eq("search_type_id", typeId)
    .order("created_at", { ascending: true });
  const tariffs = await loadSearchTariffs(supabase);
  const searches = (loaded.data || []).map((row) => attachSearchTariff(row as Record<string, unknown>, tariffs));
  const selectedId =
    typeof rawSearchId === "string" && rawSearchId ? rawSearchId : (searches[0]?.id as string | undefined);

  let rows: CompanyAnalysisRow[] = [];
  const counts = { all: 0, match: 0, noMatch: 0 };
  if (selectedId) {
    const resp = await supabase
      .from("company_analyses")
      .select(
        "match,score,reason,matched_requirements,missing_requirements,red_flags,error,analyzed_at,company:companies(id,company_url,name,logo_url,about,website,industry,company_size,headquarters,specialties,follower_count,employee_count_on_linkedin,has_jobs,is_verified,fetched_at)",
      )
      .eq("search_id", selectedId)
      .order("analyzed_at", { ascending: false })
      .limit(100);
    const allRows = (Array.isArray(resp.data) ? resp.data : []).map((r) => ({
      ...(r as unknown as CompanyAnalysisRow),
      company: asCompany((r as { company?: unknown }).company),
    }));
    counts.all = allRows.length;
    counts.match = allRows.filter((r) => r.match).length;
    counts.noMatch = allRows.filter((r) => !r.match).length;
    rows =
      filter === "match" ? allRows.filter((r) => r.match) : filter === "no_match" ? allRows.filter((r) => !r.match) : allRows;
  }

  return (
    <div className="min-h-screen bg-background text-foreground">
      <AppHeader title={t("title")} subtitle={data.user.email ?? null} active="companies" isAdmin={isAdmin} />
      <main className="mx-auto max-w-3xl px-6 py-6">
        {searches.length === 0 ? (
          <div className="rounded-2xl border border-border/80 bg-muted/40 px-6 py-5 text-sm text-muted-foreground">
            {t("emptySearches")}{" "}
            <Link className="underline-offset-4 hover:underline" href={{ pathname: "/searches", query: { type: "companies" } }}>
              {t("goToSearches")}
            </Link>
          </div>
        ) : (
          <>
            <LinkedInFilterRow className="mb-6">
              {searches.map((s) => (
                <LinkedInFilterLink
                  key={String(s.id)}
                  href={`/companies?search=${encodeURIComponent(String(s.id))}&filter=${filter}`}
                  active={String(s.id) === selectedId}
                >
                  {String(s.title)}
                </LinkedInFilterLink>
              ))}
            </LinkedInFilterRow>
            <CompaniesResults rows={rows} searchId={selectedId as string} filter={filter} counts={counts} />
          </>
        )}
      </main>
    </div>
  );
}
