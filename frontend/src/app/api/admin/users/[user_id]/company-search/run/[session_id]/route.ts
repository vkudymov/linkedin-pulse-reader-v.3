import {
  forwardWorkerResponse,
  getWorkerAccessToken,
  getWorkerApiBaseUrl,
  unauthorizedResponse,
} from "@/app/api/post-search/_workerApi";

export async function GET(
  _request: Request,
  ctx: { params: Promise<{ user_id: string; session_id: string }> },
) {
  const accessToken = await getWorkerAccessToken();
  if (!accessToken) return unauthorizedResponse();
  const { user_id, session_id } = await ctx.params;
  const resp = await fetch(
    `${getWorkerApiBaseUrl()}/v1/admin/users/${encodeURIComponent(user_id)}/company-search/run/${encodeURIComponent(session_id)}`,
    { headers: { authorization: `Bearer ${accessToken}` } },
  );
  return forwardWorkerResponse(resp);
}
