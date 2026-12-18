import React from 'react';
import katex from 'katex';

// Hiển thị chữ lẫn công thức của quiz, flashcard và nội dung bảng.
// Dữ liệu số hóa thường là LaTeX trần (không có $…$) nên phải tự nhận ra.

const DELIMITED = /(\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|\$[^$\n]+?\$)/;
const LOOKS_LIKE_LATEX = /\\[a-zA-Z]+|[_^]\{|\b[A-Za-z][_^]\d\b/;
// Một lệnh kèm các nhóm {…} của nó, để tách công thức ra khỏi câu tiếng Việt.
const COMMAND = /(\\[a-zA-Z]+(?:\s*\{(?:[^{}]|\{[^{}]*\})*\})*)/;
const VIETNAMESE = /[À-ỹ]/;

/** Sửa lệnh LaTeX bị hỏng khi JSON đọc "\f", "\t", "\b" thành ký tự điều khiển. */
function repair(text: string): string {
  return text
    .replace(/\x1ef(?=\s*\{)/g, '\\frac')
    .replace(/\x0c(?=rac)/g, '\\f')
    .replace(/\t(?=imes|heta|ext|an\b|au\b)/g, '\\t')
    .replace(/\x08(?=eta|ar\b|egin)/g, '\\b');
}

function Formula({ tex, block }: { tex: string; block?: boolean; key?: React.Key }) {
  const html = katex.renderToString(tex.trim(), { displayMode: block, throwOnError: false });
  return block
    ? <span className="block max-w-full overflow-x-auto overflow-y-hidden" dangerouslySetInnerHTML={{ __html: html }} />
    : <span className="inline-block max-w-full overflow-x-auto overflow-y-hidden align-middle" dangerouslySetInnerHTML={{ __html: html }} />;
}

function renderPlain(line: string): React.ReactNode {
  if (!LOOKS_LIKE_LATEX.test(line)) return line;
  if (!VIETNAMESE.test(line)) return <Formula tex={line} />; // cả dòng là công thức
  return line.split(COMMAND).map((part, i) => (i % 2 ? <Formula key={i} tex={part} /> : part));
}

export function MathText({ text, className }: { text: string; className?: string }) {
  if (!text) return null;
  const parts = repair(String(text)).split(DELIMITED);
  return (
    <span className={className}>
      {parts.map((part, i) => {
        if (i % 2) {
          const block = part.startsWith('$$') || part.startsWith('\\[');
          const size = part.startsWith('$') && !part.startsWith('$$') ? 1 : 2;
          return <Formula key={i} tex={part.slice(size, -size)} block={block} />;
        }
        return part.split('\n').map((line, j) => (
          <React.Fragment key={`${i}-${j}`}>{j > 0 && <br />}{renderPlain(line)}</React.Fragment>
        ));
      })}
    </span>
  );
}
