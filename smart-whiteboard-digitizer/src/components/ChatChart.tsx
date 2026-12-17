import React from 'react';

export interface ChartSpec {
  kind: 'column' | 'bar';
  title: string;
  subtitle?: string;
  unit: string;
  max: number;
  items: { label: string; value: number; detail?: string }[];
}

// Một chuỗi dữ liệu nên chỉ dùng một màu, không cần chú giải; giá trị ghi trực tiếp.
const BAR = 'bg-[#2a78d6] group-hover:bg-[#1f5fae]';

export function ChatChart({ chart }: { chart: ChartSpec; key?: React.Key }) {
  const max = chart.max || Math.max(1, ...chart.items.map(i => i.value));
  const tip = (i: ChartSpec['items'][number]) => `${i.label}: ${i.value}${chart.unit}${i.detail ? `\n${i.detail}` : ''}`;
  return (
    <figure className="mt-3 rounded-xl border border-[#E5E7EB] bg-white p-3">
      <figcaption>
        <div className="text-[12px] font-semibold text-[#111827] break-words">{chart.title}</div>
        {chart.subtitle && <div className="text-[11px] text-[#6B7280]">{chart.subtitle}</div>}
      </figcaption>
      {chart.kind === 'column' ? (
        <div className="mt-3 flex items-end gap-2 border-b border-[#E5E7EB]">
          {chart.items.map(i => (
            <div key={i.label} title={tip(i)} className="group flex-1 flex flex-col items-center justify-end h-28">
              <span className="text-[11px] text-[#374151]">{i.value}{chart.unit}</span>
              <div className={`w-6 rounded-t ${BAR}`} style={{ height: `${(i.value / max) * 80}%` }} />
            </div>
          ))}
        </div>
      ) : (
        <div className="mt-2 space-y-1.5">
          {chart.items.map(i => (
            <div key={i.label} title={tip(i)} className="group flex items-center gap-2 text-[11px]">
              <span className="w-11 shrink-0 text-[#6B7280]">{i.label}</span>
              <div className="flex-1 h-3 border-l border-[#E5E7EB]">
                <div className={`h-full rounded-r ${BAR}`} style={{ width: `${(i.value / max) * 100}%` }} />
              </div>
              <span className="w-9 shrink-0 text-right text-[#374151]">{i.value}{chart.unit}</span>
            </div>
          ))}
        </div>
      )}
      {chart.kind === 'column' && (
        <div className="mt-1 flex gap-2">
          {chart.items.map(i => <span key={i.label} className="flex-1 text-center text-[10px] text-[#6B7280]">{i.label}</span>)}
        </div>
      )}
    </figure>
  );
}
