# WhiteBoard Dataset (Roboflow Universe)

138 ảnh bảng trắng, 4 lớp: WhiteBoard (0), Text (1), Graph (2), Math (3). Bộ dữ liệu do nhóm tự thu thập ảnh và tự gán nhãn.
Ảnh/nhãn (định dạng YOLO, chia train/valid 80/20, seed 42) nằm ở `whiteboard/` và không được commit.

Tải lại: `ROBOFLOW_API_KEY=<key> python3 -I scripts_download_roboflow.py` (chạy từ thư mục `smart-whiteboard-digitizer/`).
Project chưa có version nào được generate nên script lấy ảnh gốc + box qua REST API.

## Trích dẫn

```bibtex
@misc{ whiteboard-cjjba_dataset,
  title = { WhiteBoard Dataset },
  type = { Open Source Dataset },
  author = { B22DCVT415Phms Workspace },
  howpublished = { \url{ https://universe.roboflow.com/b22dcvt415phms-workspace/whiteboard-cjjba } },
  url = { https://universe.roboflow.com/b22dcvt415phms-workspace/whiteboard-cjjba },
  journal = { Roboflow Universe },
  publisher = { Roboflow },
  year = { 2026 },
  month = { may },
  note = { visited on 2026-12-15 },
}
```
