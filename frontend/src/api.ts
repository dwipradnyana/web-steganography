export type Field = "photo" | "message" | "password" | "quality" | null;
export type Quality = 50 | 80;

export class ApiError extends Error {
  constructor(
    message: string,
    public field: Field = null,
    public status = 0,
  ) {
    super(message);
  }
}

interface Difference {
  mse: number;
  psnr: number | null; // null: the images are identical
}

export interface Measurements {
  methods: { name: string; message_only: Difference; original: Difference }[];
  before: string;
  changes: string;
  gain: number;
}

export interface Hidden {
  photo: string;
  filename: string;
  quality: Quality;
  used: number;
  capacity: number;
  measurements: Measurements;
}

export interface Progress {
  step: number; // 1 to 4
  done: number; // 0 to 1
}

async function post(path: string, fields: Record<string, string | File>, signal?: AbortSignal) {
  const body = new FormData();
  for (const [name, value] of Object.entries(fields)) body.append(name, value);
  let response: Response;
  try {
    response = await fetch(path, { method: "POST", body, signal });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new ApiError("The server could not be reached. Please try again.");
  }
  if (response.ok) return response;
  const problem = await response.json().catch(() => null);
  throw new ApiError(
    problem?.error ?? "Something went wrong. Please try again.",
    problem?.field ?? null,
    response.status,
  );
}

export async function getCapacity(photo: File, quality: Quality, signal: AbortSignal) {
  const response = await post("/api/capacity", { photo, quality: String(quality) }, signal);
  return (await response.json()).capacity as number;
}

/** The server answers with one JSON object per line: progress, then a result or an error. */
export async function hideMessage(
  fields: { photo: File; message: string; password: string; quality: Quality },
  onProgress: (progress: Progress) => void,
  signal: AbortSignal,
): Promise<Hidden> {
  const response = await post(
    "/api/hide",
    { ...fields, quality: String(fields.quality) },
    signal,
  );
  const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader();
  let text = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) throw new ApiError("The connection was lost. Please try again.");
    text += value;
    const lines = text.split("\n");
    text = lines.pop()!;
    for (const line of lines) {
      const event = JSON.parse(line);
      if (event.error) throw new ApiError(event.error, event.field);
      if (event.result) return event.result;
      onProgress(event);
    }
  }
}

export async function readMessage(photo: File, password: string) {
  const response = await post("/api/read", { photo, password });
  return (await response.json()).message as string;
}
