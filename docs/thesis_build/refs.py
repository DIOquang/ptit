# -*- coding: utf-8 -*-
"""Tài liệu tham khảo: key -> (khóa sắp xếp theo tác giả, nội dung). Số thứ tự gán theo thứ tự chữ cái."""
REFS = {
 "cepeda": ("Cepeda", "Nicholas J. Cepeda et al. “Distributed practice in verbal recall tasks: A review and quantitative synthesis”. In: <i>Psychological Bulletin</i> 132.3 (2006), pp. 354–380."),
 "dennis": ("Dennis", "Alan Dennis, Barbara Haley Wixom, and David Tegarden. <i>Systems Analysis and Design: An Object-Oriented Approach with UML</i>. 5th ed. Wiley, 2015. ISBN: 978-1118804674."),
 "docker": ("Merkel", "Dirk Merkel. “Docker: lightweight Linux containers for consistent development and deployment”. In: <i>Linux Journal</i> 2014.239 (2014), p. 2."),
 "fastapi": ("Ramirez", "Sebastián Ramírez. <i>FastAPI documentation</i>. URL: https://fastapi.tiangolo.com."),
 "gonzalez": ("Gonzalez", "Rafael C. Gonzalez and Richard E. Woods. <i>Digital Image Processing</i>. 4th ed. Pearson, 2018."),
 "gpt4": ("OpenAI", "OpenAI. <i>GPT-4 Technical Report</i>. arXiv preprint arXiv:2303.08774. 2023. URL: https://arxiv.org/abs/2303.08774."),
 "openai_emb": ("OpenAI2", "OpenAI. <i>New embedding models and API updates</i>. 2024. URL: https://openai.com/index/new-embedding-models-and-api-updates/."),
 "hnsw": ("Malkov", "Yu. A. Malkov and D. A. Yashunin. “Efficient and robust approximate nearest neighbor search using Hierarchical Navigable Small World graphs”. In: <i>IEEE Transactions on Pattern Analysis and Machine Intelligence</i> 42.4 (2020), pp. 824–836."),
 "jwt": ("Jones", "Michael B. Jones, John Bradley, and Nat Sakimura. <i>JSON Web Token (JWT)</i>. RFC 7519. IETF, 2015. URL: https://www.rfc-editor.org/rfc/rfc7519."),
 "lewis": ("Lewis", "Patrick Lewis et al. “Retrieval-augmented generation for knowledge-intensive NLP tasks”. In: <i>Advances in Neural Information Processing Systems</i>. Vol. 33. 2020, pp. 9459–9474."),
 "wbds": ("Pham", "Phạm Minh Quang và Bùi Quang Huy. <i>WhiteBoard Dataset</i>. Bộ dữ liệu do nhóm tự thu thập và gán nhãn, 138 ảnh, 4 lớp (WhiteBoard, Text, Graph, Math). Roboflow Universe, 2026. URL: https://universe.roboflow.com/b22dcvt415phms-workspace/whiteboard-cjjba."),
 "mask": ("He", "Kaiming He et al. “Mask R-CNN”. In: <i>Proceedings of the IEEE International Conference on Computer Vision (ICCV)</i>. 2017, pp. 2961–2969."),
 "atlas": ("MongoDB", "MongoDB, Inc. <i>Atlas Vector Search documentation</i>. URL: https://www.mongodb.com/docs/atlas/atlas-vector-search/."),
 "nielsen": ("Nielsen", "Jakob Nielsen. <i>10 Usability Heuristics for User Interface Design</i>. Nielsen Norman Group, 1994. URL: https://www.nngroup.com/articles/ten-usability-heuristics/."),
 "bcrypt": ("Provos", "Niels Provos and David Mazières. “A future-adaptable password scheme”. In: <i>Proceedings of the USENIX Annual Technical Conference</i>. 1999, pp. 81–91."),
 "react_doc": ("React", "Meta Open Source. <i>React documentation</i>. URL: https://react.dev."),
 "yolo": ("Redmon", "Joseph Redmon et al. “You only look once: Unified, real-time object detection”. In: <i>Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition (CVPR)</i>. 2016, pp. 779–788."),
 "vaswani": ("Vaswani", "Ashish Vaswani et al. “Attention is all you need”. In: <i>Advances in Neural Information Processing Systems</i>. Vol. 30. 2017, pp. 5998–6008."),
 "mineru": ("Wang1", "Bin Wang et al. <i>MinerU: An open-source solution for precise document content extraction</i>. arXiv preprint arXiv:2409.18839. 2024. URL: https://arxiv.org/abs/2409.18839."),
 "unimernet": ("Wang2", "Bin Wang et al. <i>UniMERNet: A universal network for real-world mathematical expression recognition</i>. arXiv preprint arXiv:2404.15254. 2024. URL: https://arxiv.org/abs/2404.15254."),
 "react": ("Yao", "Shunyu Yao et al. <i>ReAct: Synergizing reasoning and acting in language models</i>. arXiv preprint arXiv:2210.03629. 2022. URL: https://arxiv.org/abs/2210.03629."),
 "yolov8": ("Jocher", "Glenn Jocher, Ayush Chaurasia, and Jing Qiu. <i>Ultralytics YOLOv8</i>. Software. 2023. URL: https://github.com/ultralytics/ultralytics."),
}


def numbering():
    keys = sorted(REFS, key=lambda k: REFS[k][0].lower())
    return {k: i + 1 for i, k in enumerate(keys)}, keys
