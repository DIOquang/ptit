import React from 'react';

/** Tên bảng kèm ID để phân biệt các bảng trùng tên. Hiện đầy đủ, không bị cắt. */
export function BoardName({ title, id }: { title?: string; id?: string }) {
  return (
    // Không cắt bằng "…": tên dài tự xuống dòng, ID nằm ở dòng riêng bên dưới.
    <span className="block min-w-0">
      <span className="block break-words">{title || 'N/A'}</span>
      {id && <span className="block break-all font-mono text-[11px] font-normal text-[#9CA3AF] select-all">#{id}</span>}
    </span>
  );
}
