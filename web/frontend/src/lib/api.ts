export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) { super(message); this.status=status; }
}
export async function api<T>(path: string, body?: unknown, method?: string): Promise<T> {
  const response=await fetch(path, { method: method || (body === undefined ? 'GET' : 'POST'),
    headers: body === undefined ? undefined : {'Content-Type':'application/json'},
    body: body === undefined ? undefined : JSON.stringify(body) });
  if(!response.ok) {
    const error=await response.json().catch(()=>null);
    const detail=error?.detail;
    throw new ApiError(typeof detail === 'string' ? detail : Array.isArray(detail) ? detail.map((d: {msg: string})=>d.msg).join('. ') : 'We could not connect. Please try again.',response.status);
  }
  return response.json();
}
const key='kisan-farm-session';
export const sessionId = {
  get() { try { return localStorage.getItem(key); } catch { return null; } },
  set(id: string | null) { try { if(id)localStorage.setItem(key,id);else localStorage.removeItem(key); } catch { /* Local storage is optional. */ } },
};
export function safeSourceUrl(value?: string) {
  if(!value)return null;
  try { const url=new URL(value);return ['https:','http:'].includes(url.protocol) ? url.href : null; } catch { return null; }
}
