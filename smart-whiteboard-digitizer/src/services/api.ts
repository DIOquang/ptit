import type {
  DigitizedBoard,
  Lecture,
  Assignment,
  LeaderboardEntry,
  StudentInfo,
  StudentDetail,
  ClassInfo,
  GradedSubmission,
} from "../types";
import { authFetch } from "../lib/http";

const API_BASE_URL = "/api";

// Simple in-memory cache
const cache: Record<string, { data: any; timestamp: number }> = {};
const CACHE_TTL = 5 * 60 * 1000; // 5 minutes

function getFromCache<T>(key: string): T | null {
  const item = cache[key];
  if (item && Date.now() - item.timestamp < CACHE_TTL) {
    return item.data as T;
  }
  return null;
}

function setCache(key: string, data: any) {
  cache[key] = { data, timestamp: Date.now() };
}

export const clearCache = (key?: string) => {
  if (key) delete cache[key];
  else Object.keys(cache).forEach(k => delete cache[k]);
};

// Token được authFetch gắn vào; ở đây chỉ khai báo kiểu nội dung.
function getAuthHeaders(): Record<string, string> {
  return { "Content-Type": "application/json" };
}

export const boardApi = {
  async getBoards(signal?: AbortSignal, forceRefresh = false): Promise<DigitizedBoard[]> {
    if (!forceRefresh) {
      const cached = getFromCache<DigitizedBoard[]>("boards");
      if (cached) return cached;
    }
    const response = await authFetch(`${API_BASE_URL}/boards`, { signal });
    if (!response.ok) throw new Error("Failed to fetch boards");
    const data = await response.json();
    setCache("boards", data);
    return data;
  },

  async getBoardSummary(boardId: string): Promise<DigitizedBoard> {
    const response = await authFetch(`${API_BASE_URL}/boards/${boardId}/summary`);
    if (!response.ok) throw new Error("Failed to fetch board summary");
    return response.json();
  },

  async getBoardDetail(boardId: string, forceRefresh = false): Promise<DigitizedBoard> {
    const cacheKey = `board_detail_${boardId}`;
    if (!forceRefresh) {
      const cached = getFromCache<DigitizedBoard>(cacheKey);
      if (cached) return cached;
    }
    const response = await authFetch(`${API_BASE_URL}/boards/${boardId}`);
    if (!response.ok) throw new Error("Failed to fetch board details");
    const data = await response.json();
    setCache(cacheKey, data);
    return data;
  },

  async saveBoard(board: DigitizedBoard): Promise<void> {
    const response = await authFetch(`${API_BASE_URL}/boards`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(board),
    });
    if (!response.ok) throw new Error("Failed to save board");
    clearCache(`board_detail_${board.id}`);
    clearCache("boards");
  },

  async deleteBoard(boardId: string): Promise<void> {
    const response = await authFetch(`${API_BASE_URL}/boards/${boardId}`, {
      method: "DELETE",
    });
    if (!response.ok) throw new Error("Failed to delete board");
  },

  async updateCategory(boardId: string, category: string): Promise<void> {
    const response = await authFetch(`${API_BASE_URL}/boards/${boardId}/category`, {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ category }),
    });
    if (!response.ok) throw new Error("Failed to update category");
  },
};

// ── Lecture API ──────────────────────────────────────────────────────────

export const lectureApi = {
  async list(): Promise<Lecture[]> {
    const res = await authFetch(`${API_BASE_URL}/lectures`, {
      headers: getAuthHeaders(),
    });
    if (!res.ok) throw new Error("Failed to fetch lectures");
    return res.json();
  },

  async get(id: string): Promise<Lecture> {
    const res = await authFetch(`${API_BASE_URL}/lectures/${id}`, {
      headers: getAuthHeaders(),
    });
    if (!res.ok) throw new Error("Failed to fetch lecture");
    return res.json();
  },

  async create(data: {
    title: string;
    description: string;
    board_ids: string[];
    video_url: string;
  }): Promise<{ id: string }> {
    const res = await authFetch(`${API_BASE_URL}/lectures`, {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(data),
    });
    if (!res.ok) throw new Error("Failed to create lecture");
    return res.json();
  },

  async update(
    id: string,
    data: Partial<{
      title: string;
      description: string;
      board_ids: string[];
      video_url: string;
    }>,
  ): Promise<void> {
    const res = await authFetch(`${API_BASE_URL}/lectures/${id}`, {
      method: "PUT",
      headers: getAuthHeaders(),
      body: JSON.stringify(data),
    });
    if (!res.ok) throw new Error("Failed to update lecture");
  },

  async delete(id: string): Promise<void> {
    const res = await authFetch(`${API_BASE_URL}/lectures/${id}`, {
      method: "DELETE",
      headers: getAuthHeaders(),
    });
    if (!res.ok) throw new Error("Failed to delete lecture");
  },
};

// ── Assignment API ──────────────────────────────────────────────────────

export const assignmentApi = {
  async list(forceRefresh = false): Promise<Assignment[]> {
    if (!forceRefresh) {
      const cached = getFromCache<Assignment[]>("assignments");
      if (cached) return cached;
    }
    const res = await authFetch(`${API_BASE_URL}/assignments`, {
      headers: getAuthHeaders(),
    });
    if (!res.ok) throw new Error("Failed to fetch assignments");
    const data = await res.json();
    setCache("assignments", data);
    return data;
  },

  async get(id: string, forceRefresh = false): Promise<Assignment> {
    if (!forceRefresh) {
      const cached = getFromCache<Assignment>(`assignment_${id}`);
      if (cached) return cached;
    }
    const res = await authFetch(`${API_BASE_URL}/assignments/${id}`, {
      headers: getAuthHeaders(),
    });
    if (!res.ok) throw new Error("Failed to fetch assignment");
    const data = await res.json();
    setCache(`assignment_${id}`, data);
    return data;
  },

  async create(data: {
    title: string;
    board_id: string;
    quiz_questions: any[];
    flashcards: any[];
    assigned_to: string[];
    due_date?: string;
  }): Promise<{ id: string }> {
    const res = await authFetch(`${API_BASE_URL}/assignments`, {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(data),
    });
    if (!res.ok) {
      const errorData = await res.json().catch(() => ({ detail: "Failed to create assignment" }));
      let message = "Failed to create assignment";
      if (typeof errorData.detail === 'string') {
        message = errorData.detail;
      } else if (Array.isArray(errorData.detail)) {
        message = errorData.detail.map((e: any) => `${e.loc.join('.')}: ${e.msg}`).join(', ');
      } else if (typeof errorData.detail === 'object') {
        message = JSON.stringify(errorData.detail);
      }
      throw new Error(message);
    }
    clearCache("assignments");
    return res.json();
  },

  async delete(id: string): Promise<void> {
    const res = await authFetch(`${API_BASE_URL}/assignments/${id}`, {
      method: "DELETE",
      headers: getAuthHeaders(),
    });
    if (!res.ok) throw new Error("Failed to delete assignment");
    clearCache("assignments");
  },
};

// ── Submission API ──────────────────────────────────────────────────────

export const submissionApi = {
  async start(assignmentId: string): Promise<void> {
    const res = await authFetch(`${API_BASE_URL}/assignments/${assignmentId}/start`, {
      method: "POST",
    });
    if (!res.ok) throw new Error("Failed to start the quiz");
  },

  // Chỉ gửi lựa chọn; điểm và thời gian do server tính.
  async submit(data: {
    assignment_id: string;
    answers: { questionId: string; selectedKey: string }[];
  }): Promise<GradedSubmission> {
    const res = await authFetch(`${API_BASE_URL}/submissions`, {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(data),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "Failed to submit");
    }
    clearCache("assignments");
    clearCache(`assignment_${data.assignment_id}`);
    clearCache(`leaderboard_${data.assignment_id}`);
    return res.json();
  },

  async getLeaderboard(assignmentId: string, forceRefresh = false): Promise<LeaderboardEntry[]> {
    if (!forceRefresh) {
      const cached = getFromCache<LeaderboardEntry[]>(`leaderboard_${assignmentId}`);
      if (cached) return cached;
    }
    const res = await authFetch(
      `${API_BASE_URL}/assignments/${assignmentId}/leaderboard`,
      { headers: getAuthHeaders() },
    );
    if (!res.ok) throw new Error("Failed to fetch leaderboard");
    const data = await res.json();
    setCache(`leaderboard_${assignmentId}`, data);
    return data;
  },

  async getSubmissions(assignmentId: string): Promise<any[]> {
    const res = await authFetch(
      `${API_BASE_URL}/assignments/${assignmentId}/submissions`,
      { headers: getAuthHeaders() },
    );
    if (!res.ok) throw new Error("Failed to fetch submissions");
    return res.json();
  },
};

// ── Students API ────────────────────────────────────────────────────────

export const studentApi = {
  async list(forceRefresh = false): Promise<StudentInfo[]> {
    if (!forceRefresh) {
      const cached = getFromCache<StudentInfo[]>("students");
      if (cached) return cached;
    }
    const res = await authFetch(`${API_BASE_URL}/students`, {
      headers: getAuthHeaders(),
    });
    if (!res.ok) throw new Error("Failed to fetch students");
    const data = await res.json();
    setCache("students", data);
    return data;
  },

  async detail(id: string): Promise<StudentDetail> {
    const res = await authFetch(`${API_BASE_URL}/students/${encodeURIComponent(id)}`, {
      headers: getAuthHeaders(),
    });
    if (!res.ok) throw new Error("Failed to fetch student");
    return res.json();
  },
};

// ── Classes API ─────────────────────────────────────────────────────────

async function classRequest<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const res = await authFetch(`${API_BASE_URL}/classes${path}`, {
    method,
    headers: getAuthHeaders(),
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(typeof err.detail === "string" ? err.detail : "Request failed");
  }
  if (method !== "GET") clearCache("students"); // thành viên lớp đổi
  return res.json();
}

export const classApi = {
  list: () => classRequest<ClassInfo[]>(""),
  create: (name: string) => classRequest<ClassInfo>("", "POST", { name }),
  join: (code: string) => classRequest<ClassInfo>("/join", "POST", { code }),
  remove: (classId: string) => classRequest(`/${classId}`, "DELETE"),
  removeStudent: (classId: string, studentId: string) =>
    classRequest(`/${classId}/students/${studentId}`, "DELETE"),
};

/** Địa chỉ Langfuse; null khi người dùng không phải quản trị viên hoặc chưa bật observability. */
export async function getObservabilityUrl(): Promise<string | null> {
  const response = await authFetch(`${API_BASE_URL}/agent/observability`);
  if (!response.ok) return null;
  return (await response.json()).url ?? null;
}
