import {
  forwardWorkerResponse,
  getWorkerAccessToken,
  getWorkerApiBaseUrl,
  unauthorizedResponse,
} from "@/app/api/post-search/_workerApi";

export async function POST(request: Request) {
  const accessToken = await getWorkerAccessToken();
  if (!accessToken) return unauthorizedResponse();
  let body: unknown = null;
  try {
    body = await request.json();
  } catch {
    body = null;
  }
  const resp = await fetch(`${getWorkerApiBaseUrl()}/v1/company-search/run`, {
    method: "POST",
    headers: { authorization: `Bearer ${accessToken}`, "content-type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  return forwardWorkerResponse(resp);
}
