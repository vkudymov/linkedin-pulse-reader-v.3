import { NextResponse } from "next/server";

import { createSupabaseServerClient } from "@/lib/supabase/server";

export async function DELETE(_request: Request, ctx: { params: Promise<{ id: string }> }) {
  const { id } = await ctx.params;
  const supabase = await createSupabaseServerClient();
  const { data } = await supabase.auth.getUser();
  if (!data.user) return NextResponse.json({ ok: false, error: "unauthorized" }, { status: 401 });
  const resp = await supabase.from("companies").delete().eq("id", id).eq("user_id", data.user.id);
  if (resp.error) return NextResponse.json({ ok: false, error: resp.error.message }, { status: 400 });
  return NextResponse.json({ ok: true });
}
