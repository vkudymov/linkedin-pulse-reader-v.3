"use client";

import { useMemo, useState } from "react";
import { useTranslations } from "next-intl";

import { CompanyCard, type CompanyAnalysisRow } from "@/components/companies/CompanyCard";
import { LinkedInFilterInput, LinkedInFilterLink, LinkedInFilterRow, LinkedInFilterSelect } from "@/components/ui/linkedin-filter-chip";

type SortField = "score" | "name" | "size" | "location";

function matches(row: CompanyAnalysisRow, query: string) {
  if (!query) return true;
  const c = row.company;
  const blob = [c?.name, c?.industry, c?.headquarters, c?.about, c?.website, ...(c?.specialties || [])]
    .filter(Boolean)
    .join(" ")
    .toLowerCase();
  return blob.includes(query.toLowerCase());
}

export function CompaniesResults({
  rows,
  filter,
  counts,
  searchId,
}: {
  rows: CompanyAnalysisRow[];
  filter: "all" | "match" | "no_match";
  counts: { all: number; match: number; noMatch: number };
  searchId: string;
}) {
  const t = useTranslations("companies.page");
  const [q, setQ] = useState("");
  const [sort, setSort] = useState<SortField>("score");
  const visible = useMemo(() => {
    const filtered = rows.filter((row) => matches(row, q.trim()));
    return [...filtered].sort((a, b) => {
      if (sort === "name") return (a.company?.name || "").localeCompare(b.company?.name || "");
      if (sort === "location") return (a.company?.headquarters || "").localeCompare(b.company?.headquarters || "");
      if (sort === "size") {
        return (b.company?.employee_count_on_linkedin || 0) - (a.company?.employee_count_on_linkedin || 0);
      }
      return b.score - a.score;
    });
  }, [rows, q, sort]);

  return (
    <div className="space-y-4">
      <LinkedInFilterRow>
        <LinkedInFilterLink href={`/companies?search=${encodeURIComponent(searchId)}&filter=all`} active={filter === "all"}>
          {t("filters.all")} ({counts.all})
        </LinkedInFilterLink>
        <LinkedInFilterLink href={`/companies?search=${encodeURIComponent(searchId)}&filter=match`} active={filter === "match"}>
          {t("filters.match")} ({counts.match})
        </LinkedInFilterLink>
        <LinkedInFilterLink href={`/companies?search=${encodeURIComponent(searchId)}&filter=no_match`} active={filter === "no_match"}>
          {t("filters.noMatch")} ({counts.noMatch})
        </LinkedInFilterLink>
      </LinkedInFilterRow>
      <div className="flex flex-wrap gap-2">
        <LinkedInFilterInput value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("search.placeholder")} />
        <LinkedInFilterSelect aria-label={t("sort.label")} value={sort} onChange={(e) => setSort(e.target.value as SortField)}>
          <option value="score">{t("sort.score")}</option>
          <option value="name">{t("sort.name")}</option>
          <option value="size">{t("sort.size")}</option>
          <option value="location">{t("sort.location")}</option>
        </LinkedInFilterSelect>
      </div>
      {visible.length === 0 ? <div className="text-sm text-muted-foreground">{t("emptyResults")}</div> : null}
      <div className="space-y-3">
        {visible.map((row) => (
          <CompanyCard key={`${row.company?.id || row.analyzed_at}-${row.score}`} row={row} />
        ))}
      </div>
    </div>
  );
}
