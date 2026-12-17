import { ContentBlock, DiagramRegion, Flashcard, GeminiAnalysis, MineruResult, QuizQuestion } from "../types";
import { authFetch } from "./http";

const FLASHCARD_MODELS = ["gpt-4o-mini", "gpt-4.1-mini"];
const OPENAI_API_URL = "/api/openai/v1/chat/completions";
const MINERU_API_URL = "/api/mineru/analyze";
const REQUEST_TIMEOUT_MS = 300000; // 5 minutes (MinerU may take longer for complex images or model loading)
const MAX_FLASHCARDS = 5;

// Khóa API chỉ nằm ở server; trình duyệt chỉ gửi JWT (authFetch gắn vào).
function getOpenAiHeaders(): Record<string, string> {
  return { "Content-Type": "application/json" };
}

function parseDataUrl(base64Image: string): { mimeType: string; data: string; dataUrl: string } {
  const matches = base64Image.match(/^data:(.+);base64,(.+)$/);
  if (!matches) {
    const dataUrl = `data:image/jpeg;base64,${base64Image}`;
    return {
      mimeType: "image/jpeg",
      data: base64Image,
      dataUrl,
    };
  }

  const mimeType = matches[1].toLowerCase();
  const data = matches[2];

  return {
    mimeType,
    data,
    dataUrl: `data:${mimeType};base64,${data}`,
  };
}

function extractJsonObject(rawText: string): string {
  const trimmed = rawText.trim();
  if (!trimmed) return "{}";

  if (trimmed.startsWith("{") || trimmed.startsWith("[")) {
    return trimmed;
  }

  const fenceMatch = trimmed.match(/```(?:json)?\s*([\s\S]*?)```/i);
  if (fenceMatch?.[1]) {
    return fenceMatch[1].trim();
  }

  const firstBrace = trimmed.indexOf("{");
  const lastBrace = trimmed.lastIndexOf("}");
  if (firstBrace >= 0 && lastBrace > firstBrace) {
    return trimmed.slice(firstBrace, lastBrace + 1);
  }

  return "{}";
}


// Yêu cầu chung cho mọi lời gọi sinh câu hỏi: công thức viết sẵn theo KaTeX.
const LATEX_RULE =
  'Write every formula, variable with index or exponent, and chemical formula as KaTeX-compatible LaTeX wrapped in $...$ ' +
  '(e.g. $I = \\frac{q}{t}$, $R_1$, $H_2SO_4$). Keep ordinary words outside the $ signs. ' +
  'Inside JSON strings every LaTeX backslash must be doubled ("$\\\\frac{q}{t}$"). ' +
  'The source may contain bare or OCR-damaged LaTeX: rewrite it cleanly, and skip formulas you cannot read.';

/** Model đôi khi quên nhân đôi "\": JSON sẽ đọc "\frac" thành ký tự điều khiển. */
export function escapeLatexBackslashes(json: string): string {
  return json.replace(/\\\\|\\(?=[a-zA-Z])/g, (match, offset: number) => {
    if (match.length === 2) return match;
    const next = json.slice(offset + 1, offset + 7);
    const isJsonEscape = /^n(?!u|abla|eq|ot)/.test(next) || /^u[0-9a-fA-F]{4}/.test(next);
    return isJsonEscape ? match : '\\\\';
  });
}

function normalizeFlashcards(raw: Array<Partial<Flashcard>>): Flashcard[] {
  const now = Date.now();
  return raw
    .map((item, index) => {
      const question = (item.question || "").trim();
      const answer = (item.answer || "").trim();
      return {
        id: item.id?.trim() || `flash-${now}-${index}`,
        question,
        answer,
      };
    })
    .filter((card) => card.question.length > 0 && card.answer.length > 0)
    .slice(0, MAX_FLASHCARDS);
}

// ── MinerU Integration ──────────────────────────────────────────────────

async function getMineruAnalysis(dataUrl: string, step: 'layout' | 'full' = 'full', regions?: any[]): Promise<MineruResult | null> {
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

    const res = await authFetch(MINERU_API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      signal: controller.signal,
      body: JSON.stringify({
        images: [dataUrl],
        lang: "en",
        step: step,
        regions: regions,
      }),
    });

    clearTimeout(timeoutId);

    if (!res.ok) {
      console.warn(`MinerU API returned ${res.status}`);
      return null;
    }

    return (await res.json()) as MineruResult;
  } catch (e) {
    console.warn("MinerU analysis failed, will fallback to GPT", e);
    return null;
  }
}

async function getGptAnalysis(dataUrl: string): Promise<(GeminiAnalysis & { regions?: any[] }) | null> {
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 60000); // 1 min for GPT

    const response = await authFetch(OPENAI_API_URL, {
      method: "POST",
      headers: getOpenAiHeaders(),
      signal: controller.signal,
      body: JSON.stringify({
        model: "gpt-4o-mini",
        messages: [
          {
            role: "user",
            content: [
              { type: "text", text: "Digitize this whiteboard image. Extract all text and math formulas. Return a JSON object with 'title', 'summary', 'text', 'math' (array of strings), and 'contentBlocks' (array of {type: 'text'|'formula', content: string, bbox: {x, y, width, height}} where bbox values are 0-1 normalized coordinates)." },
              { type: "image_url", image_url: { url: dataUrl } }
            ],
          },
        ],
        response_format: { type: "json_object" }
      }),
    });

    clearTimeout(timeoutId);

    if (!response.ok) return null;
    const payload = await response.json();
    const content = payload.choices?.[0]?.message?.content;
    if (!content) return null;
    
    const parsed = JSON.parse(content);
    const blocks = (parsed.contentBlocks || []).map((cb: any) => ({
      type: cb.type === 'formula' ? 'formula' : 'text',
      content: cb.content || '',
      bbox: cb.bbox || { x: 0, y: 0, width: 1, height: 0.1 }
    }));
    
    return {
      title: parsed.title || "Digitized Board",
      summary: parsed.summary || "",
      text: parsed.text || "",
      math: parsed.math || [],
      diagramRegions: [],
      contentBlocks: blocks,
      regions: blocks.map((cb: any) => ({
        label: cb.type === 'formula' ? 'display_formula' : 'text',
        bbox: cb.bbox,
        text: cb.content
      }))
    };
  } catch (e) {
    console.error("GPT fallback analysis failed", e);
    return null;
  }
}

// ── Main Analysis Function ──────────────────────────────────────────────

export async function analyzeWhiteboard(base64Images: string[], step: 'layout' | 'full' = 'full', regions?: any[]): Promise<GeminiAnalysis & { regions?: any[]; pdfData?: string }> {
  const images = base64Images.map(parseDataUrl);
  const lastImage = images[images.length - 1];

  // Calculate image aspect ratio
  const aspectRatio = await new Promise<number>((resolve) => {
    const img = new Image();
    img.onload = () => resolve(img.width / img.height);
    img.onerror = () => resolve(1);
    img.src = lastImage.dataUrl;
  });

  // MinerU hybrid pipeline (PPDocLayoutV2 layout + GPT text OCR)
  let mineruResult = await getMineruAnalysis(lastImage.dataUrl, step, regions);

  if (step === 'layout' && mineruResult) {
    return {
      title: "Layout Draft",
      summary: "",
      text: "",
      math: [],
      diagramRegions: [],
      contentBlocks: [],
      regions: mineruResult.regions || [],
      aspectRatio,
    };
  }

  if (!mineruResult) {
    console.warn("MinerU failed, trying GPT fallback...");
    const gptResult = await getGptAnalysis(lastImage.dataUrl);
    if (gptResult) {
      return {
        ...gptResult,
        aspectRatio,
        regions: (gptResult as any).regions || [],
        layoutText: generateLayoutText(gptResult.contentBlocks, aspectRatio)
      };
    }
    throw new Error("All analysis services (MinerU & GPT) failed.");
  }

  // Build GeminiAnalysis from MinerU output
  const DIAGRAM_LABELS = new Set(["figure", "image", "chart", "algorithm", "seal"]);
  const diagramRegions: DiagramRegion[] = (mineruResult.regions || [])
    .filter((r) => DIAGRAM_LABELS.has(r.label))
    .map((r, i) => ({
      description: `Diagram ${i + 1}`,
      bbox: r.bbox,
    }));

  // Generate summary via GPT if text is long enough
  let summary = "";
  if (mineruResult.text.trim().length > 50) {
    try {
      summary = await generateSummary(mineruResult.text, mineruResult.math);
    } catch {
      summary = "";
    }
  }

  // Build contentBlocks from MinerU's native reading order
  const contentBlocks: ContentBlock[] = (mineruResult.contentBlocks || []).map((cb) => ({
    type: cb.type,
    content: cb.content || '',
    imageContent: (cb as any).imageContent || '',
    bbox: cb.bbox || { x: 0, y: 0, width: 1, height: 0.1 },
  }));
  const layoutText = generateLayoutText(contentBlocks, aspectRatio);

  return {
    title: mineruResult.title || "Untitled Board",
    summary,
    text: mineruResult.text,
    math: mineruResult.math || [],
    diagramRegions,
    contentBlocks,
    regions: mineruResult.regions || [],
    pdfData: (mineruResult as any).pdfBase64 || undefined,
    layoutText,
    aspectRatio,
  };
}

export function generateLayoutText(blocks: ContentBlock[], aspectRatio: number = 4/3): string {
  const WIDTH = 100;
  const HEIGHT = Math.round(WIDTH / aspectRatio);
  
  const grid: string[][] = Array.from({ length: HEIGHT }, () => Array(WIDTH).fill(' '));
  
  for (const block of blocks) {
    const startX = Math.max(0, Math.floor(block.bbox.x * WIDTH));
    const startY = Math.max(0, Math.floor(block.bbox.y * HEIGHT));
    const width = Math.max(1, Math.floor(block.bbox.width * WIDTH));
    // Provide a small minimum width for words to fit if width is extremely small
    const safeWidth = Math.max(width, 20); 
    
    let text = block.content;
    if (block.type === 'formula') {
      text = `$$ ${text} $$`;
    } else if (block.type === 'diagram') {
      text = `[Diagram/Image]`;
    } else if (block.type === 'table') {
      text = `[Table]`;
    }
    
    // Split text by newlines first
    const lines = text.split('\n');
    let cursorY = startY;
    
    for (const line of lines) {
        const words = line.split(' ');
        let cursorX = startX;
        
        for (const word of words) {
          if (cursorX + word.length > startX + safeWidth && cursorX > startX) {
            cursorX = startX;
            cursorY++;
          }
          if (cursorY >= HEIGHT) break; // out of bounds
          
          for (let i = 0; i < word.length; i++) {
            if (cursorX + i < WIDTH) {
              grid[cursorY][cursorX + i] = word[i];
            }
          }
          cursorX += word.length + 1; // +1 for space
        }
        cursorY++;
        if (cursorY >= HEIGHT) break;
    }
  }
  
  return grid.map(row => row.join('').trimEnd()).join('\n').replace(/\n+$/, '');
}

// ── Summary Generation ──────────────────────────────────────────────────

async function generateSummary(text: string, math: string[]): Promise<string> {
  const mathBlock = math.length > 0 ? `\nFormulas:\n${math.join("\n")}` : "";

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 15000);

  try {
    const response = await authFetch(OPENAI_API_URL, {
      method: "POST",
      headers: getOpenAiHeaders(),
      signal: controller.signal,
      body: JSON.stringify({
        model: "gpt-4o-mini",
        temperature: 0.3,
        max_tokens: 200,
        messages: [
          {
            role: "user",
            content: `Summarize the following content briefly in the exact same language as the provided content (2-3 sentences):\n\n${text}${mathBlock}`,
          },
        ],
      }),
    });

    clearTimeout(timeoutId);

    if (!response.ok) return "";
    const payload = await response.json();
    return payload.choices?.[0]?.message?.content?.trim() || "";
  } catch {
    return "";
  }
}


// ── Flashcard Generation (max 10) ───────────────────────────────────────

async function requestFlashcards(
  sourceText: string,
  math: string[],
  model: string,
): Promise<Flashcard[]> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  const mathBlock = math.length > 0 ? math.join("\n") : "";
  const prompt = `Create flashcards from the provided whiteboard content.
NOTE: The source text was OCR-extracted from HANDWRITTEN VIETNAMESE text on a whiteboard. Treat it accordingly — some words may be misspelled or lack diacritics; use context to interpret meaning correctly.

MANDATORY RULES:
1. Create a maximum of ${MAX_FLASHCARDS} cards, each with a question and answer.
2. Questions should be concise and easy to learn.
3. Responses must be accurate, concise, and in VIETNAMESE (same language as the content).
4. Output MUST be valid JSON only.
5. Use both text and formulas (if available).
6. Use ONLY what is explicitly written in the content. Never add definitions, formulas, values or explanations from your own knowledge, even if they are true. A title or heading alone is not a fact: if the content has only titles and no facts, return fewer cards or an empty list.
7. ${LATEX_RULE}

OCR CONTENT (handwritten Vietnamese):
${sourceText}

FORMULAS (if any):
${mathBlock}

Return valid JSON with this schema:
{
  "cards": [
    { "question": "string", "answer": "string" }
  ]
}`;

  let response: Response;
  try {
    response = await authFetch(OPENAI_API_URL, {
      method: "POST",
      headers: getOpenAiHeaders(),
      signal: controller.signal,
      body: JSON.stringify({
        model,
        temperature: 0.2,
        messages: [
          {
            role: "user",
            content: prompt,
          },
        ],
        response_format: {
          type: "json_schema",
          json_schema: {
            name: "flashcard_generation",
            strict: true,
            schema: {
              type: "object",
              properties: {
                cards: {
                  type: "array",
                  items: {
                    type: "object",
                    properties: {
                      question: { type: "string" },
                      answer: { type: "string" },
                    },
                    required: ["question", "answer"],
                    additionalProperties: false,
                  },
                },
              },
              required: ["cards"],
              additionalProperties: false,
            },
          },
        },
      }),
    });
  } catch (error) {
    if (error instanceof Error && error.name === "AbortError") {
      throw new Error(`OpenAI request timeout after ${REQUEST_TIMEOUT_MS}ms`);
    }
    throw error;
  } finally {
    clearTimeout(timeoutId);
  }

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`OpenAI request failed (${response.status}): ${errorText}`);
  }

  const payload = (await response.json()) as {
    choices?: Array<{ message?: { content?: string } }>;
  };

  const content = payload.choices?.[0]?.message?.content || "{}";
  const jsonText = extractJsonObject(content);
  const parsed = JSON.parse(escapeLatexBackslashes(jsonText)) as { cards?: Array<Partial<Flashcard>> };
  return normalizeFlashcards(parsed.cards ?? []);
}

export async function generateFlashcards(
  sourceText: string,
  math: string[],
): Promise<Flashcard[]> {
  const trimmedText = sourceText.trim();
  if (!trimmedText && math.length === 0) {
    return [];
  }

  try {
    for (const model of FLASHCARD_MODELS) {
      const cards = await requestFlashcards(trimmedText, math, model);
      if (cards.length > 0) {
        return cards;
      }
    }

    return await requestFlashcards(trimmedText, math, FLASHCARD_MODELS[0]);
  } catch (e) {
    console.error("Failed to generate flashcards", e);
    throw new Error("Invalid response from AI");
  }
}

// ── Quiz Generation from Flashcards ─────────────────────────────────────
//
// Quy trình "sinh dư rồi kiểm": (1) mô hình sinh nhiều câu ứng viên chỉ dựa trên nội dung bảng,
// (2) một lượt kiểm riêng, với vai trò người chấm khó tính, loại các câu không bám bảng, có nhiều
// hơn một đáp án đúng hoặc đánh dấu sai khóa; (3) xáo trộn đáp án và giữ tối đa MAX_QUIZ_QUESTIONS câu.
// Nếu lượt kiểm lỗi (mạng, định dạng) thì dùng các câu ứng viên chưa kiểm để không chặn người dùng.

const QUIZ_MODEL = "gpt-4.1-mini"; // có trong danh sách PROXY_MODELS của backend
const MAX_QUIZ_QUESTIONS = 5;
const QUIZ_CANDIDATES = 9;

export interface QuizSource {
  text: string;
  math: string[];
}

const QUIZ_QUESTION_SCHEMA = {
  type: "object",
  properties: {
    questions: {
      type: "array",
      items: {
        type: "object",
        properties: {
          id: { type: "string" },
          question: { type: "string" },
          options: {
            type: "array",
            items: {
              type: "object",
              properties: { key: { type: "string" }, text: { type: "string" } },
              required: ["key", "text"],
              additionalProperties: false,
            },
          },
          correctKey: { type: "string" },
        },
        required: ["id", "question", "options", "correctKey"],
        additionalProperties: false,
      },
    },
  },
  required: ["questions"],
  additionalProperties: false,
};

const QUIZ_VERDICT_SCHEMA = {
  type: "object",
  properties: {
    verdicts: {
      type: "array",
      items: {
        type: "object",
        properties: {
          id: { type: "string" },
          grounded: { type: "boolean" },
          exactlyOneCorrect: { type: "boolean" },
          keyCorrect: { type: "boolean" },
          reason: { type: "string" },
        },
        required: ["id", "grounded", "exactlyOneCorrect", "keyCorrect", "reason"],
        additionalProperties: false,
      },
    },
  },
  required: ["verdicts"],
  additionalProperties: false,
};

export function buildQuizPrompt(cardsJson: string, sourceBlock: string, count: number): string {
  return `You write multiple-choice questions for students from the CONTENT OF ONE WHITEBOARD.

HARD RULES (a question that breaks any rule is useless):
1. Use ONLY facts, definitions and formulas that are explicitly written in the BOARD CONTENT. A title or heading alone is not a fact. Never add outside knowledge, even if it is true. If the board has too few explicit facts, write fewer questions (an empty list is allowed) instead of inventing content.
2. Exactly ONE option is correct. Each wrong option must be clearly false according to the board (a wrong value, a swapped quantity, a different formula that does NOT compute the asked quantity). Never use "all of the above" or "none of the above".
3. If the board gives two or more valid ways to get the same quantity (for example two formulas that both give the current), do not ask for "the" formula; instead ask for one specific fact that has a single answer, or state the condition in the question.
4. Quote units, symbols and numbers exactly as on the board. Do not rename quantities (do not call an electromotive force a "voltage").
5. Each question must be self-contained and testable without seeing the board. Do not ask about a title, a heading or an unreadable word.
6. Write 4 options with keys a, b, c, d and set correctKey to the key of the correct one. Options must be similar in length and style.
7. Write everything in the SAME LANGUAGE as the board content (Vietnamese).
8. Do not write negative questions ("which is NOT correct", "không đúng", "không phải"); ask for the one correct fact instead.
9. Every option must be clean, readable text or LaTeX; no garbled symbols.
10. Create up to ${count} different questions that cover different parts of the board.
11. ${LATEX_RULE}

BOARD CONTENT:
${sourceBlock}

FLASHCARDS (derived from the board):
${cardsJson}

Return valid JSON: {"questions":[{"id":"q1","question":"...","options":[{"key":"a","text":"..."},{"key":"b","text":"..."},{"key":"c","text":"..."},{"key":"d","text":"..."}],"correctKey":"a"}]}`;
}

export function buildVerifyPrompt(questionsJson: string, sourceBlock: string): string {
  return `You are a strict examiner checking multiple-choice questions against ONE WHITEBOARD.
Judge each question ONLY from the BOARD CONTENT, never from outside knowledge.

For each question return:
- grounded: true only if the question AND its marked correct answer are explicitly stated on the board or follow from it by one direct step. A title or heading alone does not support a fact. An answer that is true only from general knowledge is NOT grounded.
- exactlyOneCorrect: true only if exactly one of the four options is correct according to the board. If another option is also true or defensible (for example a second formula that also gives the same quantity), answer false.
- keyCorrect: true only if correctKey points to the option that is correct according to the board.
- reason: one short sentence.
Be strict: when in doubt, answer false.

BOARD CONTENT:
${sourceBlock}

QUESTIONS:
${questionsJson}`;
}

async function postQuizJson<T>(
  prompt: string,
  schemaName: string,
  schema: unknown,
  temperature: number,
): Promise<T> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    const response = await authFetch(OPENAI_API_URL, {
      method: "POST",
      headers: getOpenAiHeaders(),
      signal: controller.signal,
      body: JSON.stringify({
        model: QUIZ_MODEL,
        temperature,
        messages: [{ role: "user", content: prompt }],
        response_format: { type: "json_schema", json_schema: { name: schemaName, strict: true, schema } },
      }),
    });
    if (!response.ok) throw new Error(`Quiz request failed (${response.status})`);
    const payload = await response.json();
    const content = payload.choices?.[0]?.message?.content || "{}";
    return JSON.parse(escapeLatexBackslashes(extractJsonObject(content))) as T;
  } finally {
    clearTimeout(timeoutId);
  }
}

function isWellFormed(q: QuizQuestion): boolean {
  const keys = (q.options || []).map(o => o.key).sort().join("");
  const texts = new Set((q.options || []).map(o => o.text.trim().toLowerCase()));
  return (
    !!q.question?.trim() &&
    keys === "abcd" &&
    texts.size === 4 &&
    ["a", "b", "c", "d"].includes(q.correctKey)
  );
}

export async function generateQuiz(
  flashcards: Flashcard[],
  source?: QuizSource,
): Promise<QuizQuestion[]> {
  if (flashcards.length === 0) return [];

  const cardsJson = flashcards.map((c, i) => `${i + 1}. Q: ${c.question}\n   A: ${c.answer}`).join("\n");
  const sourceBlock = source && (source.text.trim() || source.math.length > 0)
    ? `${source.text.trim()}${source.math.length > 0 ? "\nFormulas:\n" + source.math.join("\n") : ""}`
    : "(Not provided separately: use the flashcards as the board content.)";

  try {
    const generated = await postQuizJson<{ questions?: QuizQuestion[] }>(
      buildQuizPrompt(cardsJson, sourceBlock, QUIZ_CANDIDATES),
      "quiz_generation",
      QUIZ_QUESTION_SCHEMA,
      0.3,
    );
    const candidates = (generated.questions ?? [])
      .filter(isWellFormed)
      .map((q, i) => ({ ...q, id: `q${i + 1}` }));
    if (candidates.length === 0) return [];

    let accepted = candidates;
    try {
      const review = await postQuizJson<{
        verdicts?: Array<{ id: string; grounded: boolean; exactlyOneCorrect: boolean; keyCorrect: boolean }>;
      }>(buildVerifyPrompt(JSON.stringify(candidates), sourceBlock), "quiz_review", QUIZ_VERDICT_SCHEMA, 0);
      const pass = new Set(
        (review.verdicts ?? [])
          .filter(v => v.grounded && v.exactlyOneCorrect && v.keyCorrect)
          .map(v => v.id),
      );
      accepted = candidates.filter(q => pass.has(q.id));
    } catch (e) {
      console.warn("Quiz review step failed; using unreviewed candidates", e);
    }

    // Xáo trộn phía client để vị trí đáp án đúng không cố định, rồi gán lại khóa a-d.
    const keys = ["a", "b", "c", "d"] as const;
    return accepted.slice(0, MAX_QUIZ_QUESTIONS).map((q, i) => {
      const correctText = q.options.find(o => o.key === q.correctKey)?.text || "";
      const shuffled = [...q.options].sort(() => Math.random() - 0.5);
      const options = shuffled.map((o, idx) => ({ key: keys[idx], text: o.text }));
      const correctKey = options.find(o => o.text === correctText)?.key || "a";
      return { ...q, id: `q${i + 1}`, options, correctKey } as QuizQuestion;
    });
  } catch (e) {
    console.error("Failed to generate quiz", e);
    throw new Error("Quiz generation failed");
  }
}

// ── Quiz Analysis (strengths/improvements) ──────────────────────────────

export async function analyzeQuizResults(
  questions: QuizQuestion[],
  answers: { questionId: string; selectedKey: string; isCorrect: boolean }[],
): Promise<{ strengths: string; improvements: string }> {
  const correctQs = answers.filter(a => a.isCorrect).map(a => {
    const q = questions.find(q => q.id === a.questionId);
    return q?.question || "";
  }).filter(Boolean);

  const incorrectQs = answers.filter(a => !a.isCorrect).map(a => {
    const q = questions.find(q => q.id === a.questionId);
    const correctOption = q?.options.find(o => o.key === q.correctKey);
    const selectedOption = q?.options.find(o => o.key === a.selectedKey);
    return `Question: ${q?.question}\n  Incorrect Answer: ${selectedOption?.text}\n  Correct Answer: ${correctOption?.text}`;
  }).filter(Boolean);

  const prompt = `Analyze the following quiz results:

Total: ${answers.length} questions
Correct: ${correctQs.length}
Incorrect: ${incorrectQs.length}

Correct Answers:
${correctQs.join("\n") || "None"}

Incorrect Answers:
${incorrectQs.join("\n") || "None"}

Provide:
1. "strengths": Strengths - topics/concepts the learner has mastered (2-3 sentences, in the same language as the quiz content)
2. "improvements": Areas for improvement - topics/concepts that need more review and suggestions on how to study (2-3 sentences, in the same language as the quiz content)
3. Return JSON: {"strengths": "...", "improvements": "..."}`;

  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 15000);

    const response = await authFetch(OPENAI_API_URL, {
      method: "POST",
      headers: getOpenAiHeaders(),
      signal: controller.signal,
      body: JSON.stringify({
        model: "gpt-4o-mini",
        temperature: 0.3,
        messages: [{ role: "user", content: prompt }],
        response_format: {
          type: "json_schema",
          json_schema: {
            name: "quiz_analysis",
            strict: true,
            schema: {
              type: "object",
              properties: {
                strengths: { type: "string" },
                improvements: { type: "string" },
              },
              required: ["strengths", "improvements"],
              additionalProperties: false,
            },
          },
        },
      }),
    });

    clearTimeout(timeoutId);

    if (!response.ok) return { strengths: "", improvements: "" };
    const payload = await response.json();
    const content = payload.choices?.[0]?.message?.content || "{}";
    return JSON.parse(extractJsonObject(content));
  } catch {
    return { strengths: "", improvements: "" };
  }
}
