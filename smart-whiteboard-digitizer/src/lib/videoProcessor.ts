import { authFetch } from "./http";

export interface Keyframe {
  time: number;
  dataUrl: string;
}

export interface ProcessingEvent {
  type: "progress" | "result" | "done" | "error";
  percent?: number;
  frame?: string;
  time?: number;
  dataUrl?: string;
  error?: string;
}

export interface ProcessingOptions {
  onEvent?: (event: ProcessingEvent) => void;
  onProgress?: (percent: number) => void;
}

export class VideoProcessor {
  /**
   * Processes a video file by uploading it to the backend and handling a streaming response.
   */
  public async process(file: File, options: ProcessingOptions = {}): Promise<Keyframe[]> {
    const { onEvent, onProgress } = options;

    const formData = new FormData();
    formData.append("file", file);

    const API_URL = import.meta.env.VITE_API_URL || "";
    
    const response = await authFetch(`${API_URL}/api/video/process`, {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || "Failed to process video on backend");
    }

    const reader = response.body?.getReader();
    if (!reader) throw new Error("Response body is empty");

    const decoder = new TextDecoder();
    let buffer = "";
    const keyframes: Keyframe[] = [];

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      
      const lines = buffer.split("\n");
      buffer = lines.pop() || ""; // Keep the last partial line

      for (const line of lines) {
        if (line.startsWith("data: ")) {
          try {
            const data: ProcessingEvent = JSON.parse(line.slice(6));
            
            if (data.type === "progress") {
              if (onProgress && data.percent !== undefined) onProgress(data.percent);
              if (onEvent) onEvent(data);
            } else if (data.type === "result") {
              if (data.time !== undefined && data.dataUrl) {
                keyframes.push({ time: data.time, dataUrl: data.dataUrl });
              }
              if (onEvent) onEvent(data);
            } else if (data.type === "done") {
              if (onProgress) onProgress(100);
              if (onEvent) onEvent(data);
            } else if (data.type === "error") {
              throw new Error(data.error || "Unknown backend error");
            }
          } catch (e) {
            console.error("Failed to parse SSE event:", e);
          }
        }
      }
    }

    return keyframes;
  }
}
