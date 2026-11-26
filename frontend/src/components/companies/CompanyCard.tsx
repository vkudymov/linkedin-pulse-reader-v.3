"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Building2, ChevronDown, ExternalLink, MapPin, Trash2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import { MatchInsightGrid } from "@/components/MatchInsightGrid";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { cn } from "@/lib/utils";

export type CompanyRow = {
  id: string;
  company_url: string;
  name: string | null;
  logo_url: string | null;
  about: string | null;
  website: string | null;
  industry: string | null;
  company_size: string | null;
  headquarters: string | null;
  specialties: string[] | null;
  follower_count: number | null;
  employee_count_on_linkedin: number | null;
  has_jobs: boolean | null;
  is_verified: boolean | null;
  fetched_at: string | null;
};

export type CompanyAnalysisRow = {
  match: boolean;
  score: number;
  reason: string;
  matched_requirements: unknown;
  missing_requirements: unknown;
  red_flags: unknown;
  error: string | null;
  analyzed_at: string;
  company: CompanyRow | null;
};

function dash(value: string | number | null | undefined) {
  if (value === null || value === undefined || value === "") return "—";
  return String(value);
}

export function CompanyCard({ row }: { row: CompanyAnalysisRow }) {
  const t = useTranslations("companies.page");
  const locale = useLocale() === "en" ? "en" : "ru";
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const company = row.company;
  const name = company?.name || t("unnamed");

  async function remove() {
    if (!company?.id || !window.confirm(t("delete.confirm"))) return;
    const resp = await fetch(`/api/companies/${encodeURIComponent(company.id)}`, { method: "DELETE" });
    if (!resp.ok) {
      window.alert(t("delete.failed"));
      return;
    }
    router.refresh();
  }

  return (
    <Card>
      <CardHeader className="flex flex-row items-start gap-3 space-y-0">
        <Avatar className="size-12 rounded-md">
          {company?.logo_url ? <AvatarImage src={company.logo_url} alt="" /> : null}
          <AvatarFallback className="rounded-md">
            <Building2 className="size-5" />
          </AvatarFallback>
        </Avatar>
        <div className="min-w-0 flex-1">
          <CardTitle className="text-base">{name}</CardTitle>
          <div className="mt-1 flex flex-wrap gap-2 text-xs text-muted-foreground">
            <span>{dash(company?.industry)}</span>
            <span>{dash(company?.company_size)}</span>
            <span className="inline-flex items-center gap-1">
              <MapPin className="size-3" />
              {dash(company?.headquarters)}
            </span>
          </div>
        </div>
        <Badge variant={row.match ? "default" : "secondary"}>
          {row.match ? t("status.accepted") : t("status.rejected")} · {row.score}
        </Badge>
      </CardHeader>
      <CardContent className="space-y-3">
        <p className="text-sm text-muted-foreground">{company?.about || t("contentUnavailable")}</p>
        <div className="flex flex-wrap gap-2">
          {company?.company_url ? (
            <a className={buttonVariants({ variant: "outline", size: "sm" })} href={company.company_url} target="_blank" rel="noreferrer">
              <ExternalLink className="size-4" />
              {t("actions.openLinkedIn")}
            </a>
          ) : null}
          {company?.website ? (
            <a className={buttonVariants({ variant: "outline", size: "sm" })} href={company.website} target="_blank" rel="noreferrer">
              {t("actions.website")}
            </a>
          ) : null}
          <button type="button" className={buttonVariants({ variant: "ghost", size: "sm" })} onClick={() => void remove()}>
            <Trash2 className="size-4" />
            {t("actions.delete")}
          </button>
        </div>
        <Collapsible open={open} onOpenChange={setOpen}>
          <CollapsibleTrigger className={cn(buttonVariants({ variant: "outline", size: "sm" }))}>
            <ChevronDown className={cn("size-4", open && "rotate-180")} />
            {open ? t("actions.collapse") : t("actions.details")}
          </CollapsibleTrigger>
          <CollapsibleContent className="mt-3 space-y-2 text-sm">
            <div>{t("meta.verified")}: {company?.is_verified ? t("meta.yes") : "—"}</div>
            <div>{t("meta.jobs")}: {company?.has_jobs == null ? "—" : company.has_jobs ? t("meta.yes") : t("meta.no")}</div>
            <div>{t("meta.followers")}: {dash(company?.follower_count)}</div>
            <div>{t("meta.employees")}: {dash(company?.employee_count_on_linkedin)}</div>
            <div>{t("meta.specialties")}: {(company?.specialties || []).join(", ") || "—"}</div>
            <div>{t("reason")}: {row.reason || "—"}</div>
            <MatchInsightGrid
              matchedTitle={t("matched")}
              missingTitle={t("missing")}
              redFlagsTitle={t("redFlags")}
              matched={row.matched_requirements}
              missing={row.missing_requirements}
              redFlags={row.red_flags}
            />
            <div className="text-xs text-muted-foreground">
              {t("meta.analyzed")}: {new Date(row.analyzed_at).toLocaleString(locale === "en" ? "en-US" : "ru-RU")}
            </div>
            {row.error ? <div className="text-xs text-destructive">{row.error}</div> : null}
          </CollapsibleContent>
        </Collapsible>
      </CardContent>
    </Card>
  );
}
