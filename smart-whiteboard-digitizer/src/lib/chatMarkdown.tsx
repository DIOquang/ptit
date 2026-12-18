import React from 'react';
import katex from 'katex';

// Markdown rút gọn cho khung chat, công thức LaTeX hiển thị bằng KaTeX.

export function Formula({ tex, block }: { tex: string; block?: boolean; key?: React.Key }) {
  // throwOnError=false: công thức sai cú pháp chỉ hiện đỏ, không làm hỏng khung chat.
  const html = katex.renderToString(tex.trim(), { displayMode: block, throwOnError: false });
  return block
    ? <div className="my-1 max-w-full overflow-x-auto overflow-y-hidden" dangerouslySetInnerHTML={{ __html: html }} />
    : <span dangerouslySetInnerHTML={{ __html: html }} />;
}

// $$…$$ hoặc \[…\], có thể trải trên nhiều dòng.
const BLOCK_MATH = /(\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\])/;

// Thứ tự nhóm: \(…\), $$…$$, $…$, **đậm**, `mã`, *nghiêng*.
// $…$ không được có khoảng trắng sát dấu $ để "5$ và 10$" không bị hiểu là công thức.
const INLINE = /\\\((.+?)\\\)|\$\$(.+?)\$\$|\$(?![\s$])([^$\n]*?[^\s$\\])\$|\*\*(.+?)\*\*|`([^`]+)`|(?<!\*)\*(?!\*)(.+?)\*(?!\*)/;

export function renderInline(text: string): React.ReactElement {
  const parts: React.ReactNode[] = [];
  let rest = text;
  let key = 0;

  for (let m = rest.match(INLINE); m; m = rest.match(INLINE)) {
    const [all, paren, double, single, bold, code, italic] = m;
    if (m.index) parts.push(rest.slice(0, m.index));
    const tex = paren ?? double ?? single;
    if (tex !== undefined) {
      parts.push(<Formula key={key++} tex={tex} />);
    } else if (bold !== undefined) {
      parts.push(<strong key={key++} className="font-semibold text-[#111827]">{renderInline(bold)}</strong>);
    } else if (code !== undefined) {
      parts.push(<code key={key++} className="bg-[#F3F4F6] text-[#D946EF] px-1.5 py-0.5 rounded text-xs font-mono">{code}</code>);
    } else {
      parts.push(<em key={key++} className="italic text-[#6B7280]">{renderInline(italic)}</em>);
    }
    rest = rest.slice(m.index! + all.length);
  }
  if (rest) parts.push(rest);

  return <>{parts}</>;
}

function renderLine(line: string, key: string): React.ReactElement {
  if (line.startsWith('## ')) {
    return <h3 key={key} className="font-bold text-[15px] text-[#111827] mt-3 mb-1">{renderInline(line.slice(3))}</h3>;
  }
  const numbered = line.match(/^(\d+)\.\s+(.+)/);
  if (numbered) {
    return (
      <div key={key} className="flex gap-2 ml-1 my-0.5">
        <span className="text-[#0068FF] font-bold text-xs mt-0.5 shrink-0">{numbered[1]}.</span>
        <span className="text-[13px] min-w-0">{renderInline(numbered[2])}</span>
      </div>
    );
  }
  if (/^\s*[-•]\s+/.test(line)) {
    return (
      <div key={key} className="flex gap-2 ml-1 my-0.5">
        <span className="text-[#0068FF] mt-1 shrink-0">•</span>
        <span className="text-[13px] min-w-0">{renderInline(line.replace(/^\s*[-•]\s+/, ''))}</span>
      </div>
    );
  }
  if (line.trim() === '') return <div key={key} className="h-1.5" />;
  return <p key={key} className="text-[13px] leading-relaxed">{renderInline(line)}</p>;
}

export function renderMarkdown(text: string): React.ReactElement[] {
  // split với nhóm bắt: phần tử lẻ là công thức khối.
  return text.split(BLOCK_MATH).flatMap((chunk, i) => {
    if (i % 2 === 1) return [<Formula key={`m${i}`} tex={chunk.slice(2, -2)} block />];
    const trimmed = chunk.replace(/^\n|\n$/g, '');
    return trimmed ? trimmed.split('\n').map((line, j) => renderLine(line, `${i}-${j}`)) : [];
  });
}
