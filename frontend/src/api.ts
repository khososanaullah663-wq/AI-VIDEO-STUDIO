export type Project = { id: number; title: string; topic: string; format: string; aspect_ratio: string };
export type Scene = { id: number; project_id: number; position: number; title: string; narration: string; visual_description: string; camera_direction: string; duration: number; overlay: string; transition: string; media_path: string | null };
export type MediaAsset = { id: number; filename: string; type: string; size_bytes: number; url: string };
async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init);
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${response.status})`);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}
const json = (method: string, data?: unknown): RequestInit => ({ method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
export const api = {
  projects: () => request<Project[]>('/api/projects'),
  createProject: (data: Partial<Project>) => request<Project>('/api/projects', json('POST', data)),
  scenes: (id: number) => request<Scene[]>(`/api/projects/${id}/scenes`),
  createScene: (id: number, data: Partial<Scene>) => request<Scene>(`/api/projects/${id}/scenes`, json('POST', data)),
  updateScene: (id: number, data: Partial<Scene>) => request<Scene>(`/api/scenes/${id}`, json('PATCH', data)),
  deleteScene: (id: number) => request<void>(`/api/scenes/${id}`, { method: 'DELETE' }),
  upload: (file: File) => { const data = new FormData(); data.append('file', file); return request<MediaAsset>('/api/media', { method: 'POST', body: data }); },
  media: () => request<MediaAsset[]>('/api/media'),
  script: (id: number, topic: string) => request<{id:number;content:string;provider:string}>(`/api/projects/${id}/scripts/generate`, json('POST', { topic, style: 'cinematic', length_minutes: 1 })),
  render: (id: number, aspect_ratio: string) => request<{id:number;status:string;progress:number;download_url:string}>(`/api/projects/${id}/render`, json('POST', { aspect_ratio })),
  providers: () => request<Record<string,{available:boolean;provider:string|null;message:string}>>('/api/settings/providers')
};
