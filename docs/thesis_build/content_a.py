# -*- coding: utf-8 -*-
"""Mở đầu và Chương 1."""


def intro(b):
    b.uchapter("Mở đầu", "Mở đầu")
    b.sec("Bối cảnh xã hội")
    b.p("Trong những năm gần đây, chuyển đổi số trong giáo dục đã trở thành xu hướng tất yếu. Các nền tảng quản lý học tập (Learning Management System – LMS) như Moodle, Google Classroom hay Microsoft Teams for Education được sử dụng rộng rãi để giao bài, thu bài và theo dõi tiến độ của người học. Song song với đó, sự phát triển nhanh của trí tuệ nhân tạo, đặc biệt là các mô hình thị giác máy tính và mô hình ngôn ngữ lớn, đang mở ra khả năng tự động hóa nhiều khâu vốn tốn nhiều công sức của giáo viên và học sinh {cite:gpt4}.")
    b.p("Tuy nhiên, ở nhiều lớp học, bảng trắng hoặc bảng đen vẫn là công cụ giảng dạy chính. Giáo viên viết công thức, vẽ đồ thị và phác thảo sơ đồ ngay trên bảng; học sinh chép lại bằng tay hoặc chụp ảnh bằng điện thoại. Nội dung trên bảng vì vậy thường tồn tại dưới dạng ảnh chụp rời rạc, khó tìm kiếm, khó chỉnh sửa và khó tái sử dụng. Khi bài giảng được quay thành video, người giảng thường đứng che một phần bảng, khiến ảnh chụp từ video không đọc được đầy đủ nội dung.")
    b.p("Mặt khác, các LMS truyền thống chủ yếu đóng vai trò kho lưu trữ và công cụ giao bài; việc soạn câu hỏi trắc nghiệm, thẻ ghi nhớ (flashcard) hay tài liệu ôn tập vẫn do giáo viên thực hiện thủ công. Giáo viên cũng mất công tra lại bảng cũ, tổng hợp kết quả bài làm và theo dõi từng học sinh qua nhiều màn hình. Khoảng trống giữa nội dung giảng dạy thực tế trên bảng và hệ sinh thái học tập số chính là bối cảnh để nhóm thực hiện đề tài này.")
    b.sec("Lý do chọn đề tài")
    b.p("Từ góc độ người dạy: giáo viên mất nhiều thời gian để chuyển nội dung đã viết trên bảng thành tài liệu số, soạn bài tập và theo dõi kết quả của từng học sinh. Một hệ thống có khả năng tự động số hóa nội dung bảng, sinh học liệu ôn tập và chấm điểm sẽ giúp giảm đáng kể khối lượng công việc lặp lại.")
    b.p("Từ góc độ người học: học sinh cần một nơi tập trung để xem lại bài giảng, ôn tập bằng flashcard, làm bài trắc nghiệm và nhận phản hồi cá nhân hóa. Phản hồi ngay sau khi nộp bài, kèm nhận xét điểm mạnh và điểm cần cải thiện, giúp học sinh biết nội dung cần ôn lại.")
    b.p("Từ góc độ kỹ thuật: bài toán số hóa bảng trắng đặt ra nhiều thách thức thú vị như phân vùng và loại bỏ người giảng khỏi video, nhận diện bố cục gồm chữ viết tay, công thức toán và bảng biểu, nhận dạng chữ viết tay tiếng Việt có dấu, và xây dựng trợ lý hội thoại thao tác an toàn trên dữ liệu lớp học. Đây là cơ hội để tích hợp nhiều mô hình học sâu hiện đại vào một sản phẩm hoàn chỉnh, có người dùng thực tế.")
    b.p("Xuất phát từ những lý do trên, nhóm quyết định lựa chọn đề tài **“Phát triển hệ thống số hóa bảng trắng và quản lý học tập thông minh ứng dụng trí tuệ nhân tạo”** (mã dự án Smart Whiteboard Digitizer, giao diện hiển thị với tên BoardVision) để nghiên cứu và triển khai.")
    b.sec("Mục tiêu nghiên cứu")
    b.p("Mục tiêu chính của đề tài là xây dựng một hệ thống web cho phép số hóa tự động nội dung bảng trắng từ ảnh và video bài giảng, chuyển thành tài liệu học tập (PDF, flashcard, trắc nghiệm) và tích hợp vào một nền tảng quản lý học tập có trợ lý AI cho giáo viên.")
    b.p("Cụ thể, đề tài hướng tới: (i) loại bỏ người giảng khỏi video để khôi phục ảnh bảng sạch; (ii) nhận diện bố cục và trích xuất nội dung đa thể thức gồm chữ viết tay tiếng Việt, công thức LaTeX và bảng biểu, đồng thời cho phép giáo viên rà soát và hiệu chỉnh kết quả; (iii) tự động sinh flashcard, câu hỏi trắc nghiệm và nhận xét cá nhân hóa; (iv) xây dựng LMS hỗ trợ hai vai trò giáo viên và học sinh; (v) xây dựng trợ lý giảng dạy dạng chatbot giúp giáo viên tra cứu bảng, soạn đề, giao bài, thống kê và quản lý học sinh, chỉ ghi dữ liệu khi giáo viên xác nhận; (vi) bảo mật phía backend và chuẩn bị cấu hình để có thể triển khai trên môi trường đám mây.")
    b.sec("Phạm vi nghiên cứu")
    b.run("Phạm vi chức năng")
    b.p("Phát triển nền tảng web với các chức năng cho hai vai trò chính: giáo viên (tải ảnh/video, số hóa, rà soát, xuất PDF, tạo bài giảng, giao bài tập, xem bảng xếp hạng, quản lý học sinh, dùng trợ lý giảng dạy) và học sinh (xem bài giảng, ôn tập flashcard, làm bài trắc nghiệm, xem nhận xét AI).")
    b.run("Phạm vi kỹ thuật")
    b.p("Sử dụng các mô hình học sâu có sẵn (YOLOv8-seg, MinerU, GPT-4o) và phát triển các kỹ thuật xử lý bổ sung: lọc median có mặt nạ để khôi phục bảng, khử trùng lặp vùng bằng IoU, song song hóa OCR với cơ chế dự phòng, tác tử gọi công cụ trên đồ thị LangGraph kèm guardrail và bước xác nhận của người dùng. Xây dựng kiến trúc máy khách – máy chủ gồm giao diện React, dịch vụ FastAPI và cơ sở dữ liệu MongoDB.")
    b.run("Giới hạn")
    b.p("Đề tài tập trung vào nội dung bảng trắng tĩnh (ảnh) và video quay bằng camera cố định; chưa xử lý trường hợp camera di chuyển hoặc nhiều người cùng che bảng. Đánh giá định lượng thành phần khôi phục bảng là phép đo trên 3 video bài giảng thật với ảnh tham chiếu đã được nhóm kiểm tra; OCR, công thức và sinh câu hỏi chỉ được đo trên một tập nhỏ (Chương 3); chưa có bộ dữ liệu bảng trắng tiếng Việt được gán nhãn quy mô lớn để đo độ chính xác OCR, và trợ lý giảng dạy mới được chạy thử vài ca với mô hình thật, chưa được đánh giá đầy đủ. Hệ thống là mô hình thử nghiệm, chưa được triển khai thương mại.")
    b.sec("Nội dung nghiên cứu")
    b.p("Dựa trên mục tiêu và phạm vi, đồ án tập trung vào các nội dung chính sau:")
    b.bullets([
        "**Khảo sát các giải pháp hiện có:** nghiên cứu các ứng dụng quét tài liệu, công cụ nhận dạng công thức, ứng dụng ghi chú và các hệ thống LMS phổ biến; phân tích ưu điểm, hạn chế và khoảng trống mà đề tài có thể lấp đầy.",
        "**Phân tích yêu cầu và thiết kế hệ thống:** xác định yêu cầu chức năng, phi chức năng; xây dựng các mô hình UML (ca sử dụng, hoạt động, lớp, tuần tự, trạng thái); thiết kế kiến trúc, cơ sở dữ liệu và giao diện.",
        "**Nghiên cứu và tích hợp các kỹ thuật AI:** phân vùng người bằng YOLOv8-seg, khôi phục bảng bằng median có mặt nạ, phân tích bố cục và OCR đa thể thức, sinh học liệu bằng mô hình ngôn ngữ lớn, trợ lý giảng dạy dạng tác tử với LangGraph.",
        "**Cài đặt, triển khai và đánh giá:** hiện thực hệ thống, đóng gói bằng Docker, build và chạy thử tự động trên GitHub Actions, chuẩn bị cấu hình triển khai trên Railway (chưa triển khai lại sau các chỉnh sửa cuối); thực nghiệm đánh giá thành phần khôi phục bảng và phân tích hạn chế.",
    ])
    b.sec("Đóng góp chính của đồ án")
    b.p("Đồ án không huấn luyện mô hình mới; đóng góp nằm ở việc thiết kế, tích hợp và kiểm chứng một quy trình hoàn chỉnh:")
    b.numbered([
        "**Khôi phục bảng từ video:** kết hợp phân vùng người bằng YOLOv8-seg với median có mặt nạ theo cửa sổ; đánh giá trên video bài giảng thật (so sánh với một khung đơn và median không mặt nạ, nhịp lấy mẫu 1 và 2 giây) và kiểm thử hành vi khi nội dung được viết thêm trong cửa sổ.",
        "**Số hóa có giáo viên rà soát:** quy trình hai bước gồm phân tích bố cục rồi nhận dạng chữ, công thức, bảng theo từng vùng, xuất PDF giữ bố cục.",
        "**Liên thông số hóa với quản lý học tập:** từ bảng đã số hóa sinh flashcard, câu hỏi trắc nghiệm, giao bài, chấm điểm ở phía máy chủ, xếp hạng; giáo viên có thể làm các việc này qua trợ lý hội thoại, trên đúng dữ liệu mình sở hữu.",
        "**Bảo mật và tính đúng đắn:** xác thực, phân quyền theo quyền sở hữu, không lộ đáp án trước khi nộp, chống nộp trùng, giới hạn tần suất gọi AI, kèm bộ kiểm thử tự động.",
    ])
    b.sec("Cấu trúc báo cáo")
    b.p("**Chương 1:** Tổng quan về các hệ thống số hóa bảng trắng và quản lý học tập, kỹ thuật và công nghệ.", indent=False)
    b.p("**Chương 2:** Phân tích và thiết kế hệ thống.", indent=False)
    b.p("**Chương 3:** Các kỹ thuật và công nghệ trí tuệ nhân tạo cho số hóa bảng trắng, sinh học liệu và trợ lý giảng dạy.", indent=False)
    b.p("**Chương 4:** Cài đặt hệ thống và giao diện.", indent=False)
    b.p("Phần **Kết luận và hướng phát triển** tổng kết kết quả đạt được, các hạn chế và định hướng tiếp theo.", indent=False)
    b.p("Các **Phụ lục A–D** đặt sau tài liệu tham khảo gồm chi tiết thực nghiệm, kiểm thử, cài đặt và mã nguồn tiêu biểu, và ảnh giao diện; hình, bảng, đoạn mã ở đó đánh số theo chữ cái.", indent=False)
    b.demo("Video trình diễn toàn bộ chức năng của hệ thống:")


def ch1(b):
    b.chapter("Tổng quan về các hệ thống số hóa bảng trắng và quản lý học tập, kỹ thuật và công nghệ",
              "Tổng quan về các hệ thống số hóa bảng trắng, kỹ thuật và công nghệ")
    b.sec("Tổng quan về hệ thống số hóa bảng trắng và quản lý học tập")
    b.p("Hệ thống số hóa bảng trắng là nhóm giải pháp chuyển nội dung viết hoặc vẽ trên bảng (qua ảnh chụp hoặc video) thành dữ liệu số có thể lưu trữ, tìm kiếm, chỉnh sửa và chia sẻ. Một hệ thống hoàn chỉnh thường gồm các khâu: thu nhận hình ảnh, cải thiện chất lượng ảnh, phân tích bố cục, nhận dạng nội dung (chữ, công thức, bảng, hình) và xuất bản dưới dạng tài liệu.")
    b.p("Hệ thống quản lý học tập (LMS) là nền tảng phần mềm hỗ trợ tổ chức, phân phối và theo dõi hoạt động học tập trực tuyến. Với giáo viên, LMS cho phép tạo bài giảng, giao bài tập, chấm điểm và theo dõi tiến độ. Với học sinh, LMS cung cấp nơi truy cập học liệu, nộp bài và xem kết quả. Các LMS hiện đại ngày càng tích hợp các tính năng thông minh như gợi ý nội dung, phân tích học tập và trợ lý ảo.")
    b.p("Việc kết hợp hai nhóm giải pháp trên mang lại một dây chuyền khép kín: nội dung giảng dạy thực tế trên bảng được số hóa, biến thành học liệu có cấu trúc, được giao cho học sinh qua LMS và được trợ lý AI hỗ trợ truy vấn. Đây chính là hướng tiếp cận của đề tài.")
    b.sec("Khảo sát các giải pháp hiện có")
    b.p("Để xác định khoảng trống của các giải pháp hiện tại, nhóm khảo sát bốn nhóm công cụ phổ biến. Việc khảo sát dựa trên thông tin công bố công khai của các nhà cung cấp và trải nghiệm sử dụng của nhóm; tính năng của các sản phẩm có thể thay đổi theo thời gian.")
    b.sub("Phân tích các nhóm giải pháp chính")
    b.bullets([
        "**Ứng dụng quét và chụp tài liệu** (Google Lens, Microsoft Lens, Adobe Scan): làm phẳng và tăng cường ảnh chụp, nhận dạng văn bản. Đây là công cụ tiện lợi để lưu lại một tấm bảng, nhưng kết quả chủ yếu là ảnh hoặc văn bản phẳng, không giữ cấu trúc bố cục và không tích hợp quản lý học tập.",
        "**Công cụ nhận dạng công thức và tài liệu khoa học** (Mathpix và các công cụ tương tự): chuyển ảnh công thức sang LaTeX với độ chính xác cao. Nhóm này mạnh ở công thức nhưng không giải quyết bài toán video có người che, không sinh học liệu ôn tập và không có LMS.",
        "**Ứng dụng ghi chú viết tay** (Notability, GoodNotes): cho phép viết trực tiếp trên máy tính bảng, tìm kiếm trong chữ viết tay. Chúng phục vụ ghi chú cá nhân hơn là số hóa nội dung bảng của cả lớp.",
        "**Hệ thống quản lý học tập** (Moodle, Google Classroom, Microsoft Teams for Education): mạnh về tổ chức lớp, giao bài, thu bài. Việc tạo câu hỏi và học liệu phần lớn vẫn thủ công, không có bước số hóa nội dung bảng.",
    ])
    b.sub("So sánh chức năng chính")
    b.p("{tab:cmp} so sánh các nhóm giải pháp trên với hệ thống đề xuất theo những tiêu chí gắn với bài toán của đề tài.")
    b.table("cmp", "So sánh chức năng của các nhóm giải pháp và hệ thống đề xuất",
            ["Tiêu chí", "Ứng dụng quét tài liệu", "Công cụ OCR công thức", "Ứng dụng ghi chú", "LMS phổ biến", "Hệ thống đề xuất"],
            [["Làm rõ ảnh chụp bảng", "Có", "Một phần", "Không", "Không", "Có (qua video)"],
             ["Loại bỏ người giảng khỏi video", "Không", "Không", "Không", "Không", "Có"],
             ["Nhận diện bố cục (chữ, công thức, bảng, hình)", "Một phần", "Một phần", "Không", "Không", "Có"],
             ["Công thức sang LaTeX", "Không", "Có", "Không", "Không", "Có"],
             ["OCR chữ viết tay tiếng Việt", "Một phần", "Một phần", "Một phần", "Không", "Có"],
             ["Cho người dùng rà soát, sửa kết quả", "Một phần", "Có", "Có", "Không", "Có"],
             ["Xuất PDF giữ bố cục", "Một phần", "Một phần", "Có", "Không", "Có"],
             ["Sinh flashcard / trắc nghiệm tự động", "Không", "Không", "Không", "Soạn thủ công", "Có"],
             ["Giao bài, chấm điểm, xếp hạng", "Không", "Không", "Không", "Có", "Có"],
             ["Trợ lý hội thoại cho giáo viên trên dữ liệu lớp", "Không", "Không", "Không", "Không", "Có"]],
            widths=[2.6, 1.5, 1.5, 1.4, 1.4, 1.5], fs=9)
    b.sub("Phân tích khả năng ứng dụng trí tuệ nhân tạo")
    b.p("Các công cụ nêu trên đã ứng dụng AI ở những mức độ khác nhau: nhận dạng văn bản và công thức ở nhóm quét tài liệu và OCR, nhận dạng chữ viết tay ở nhóm ghi chú, còn LMS chủ yếu mới tích hợp trợ lý ảo ở dạng bổ sung. Điểm chung là AI được dùng cho từng tác vụ riêng lẻ chứ chưa xâu chuỗi thành một quy trình từ nội dung bảng đến học liệu, bài kiểm tra và theo dõi kết quả.")
    b.p("Trong khi đó, các tiến bộ gần đây cho phép xâu chuỗi các khâu này: mô hình phân vùng thể hiện (instance segmentation) như YOLOv8 xác định người giảng trong từng khung hình {cite:yolov8,mask}; các hệ thống phân tích tài liệu như MinerU và UniMERNet nhận diện bố cục và công thức {cite:mineru,unimernet}; mô hình ngôn ngữ lớn thực hiện OCR chữ viết tay, sinh câu hỏi và trả lời {cite:gpt4}; khung tác tử như LangGraph cho phép mô hình gọi công cụ trên dữ liệu riêng trong một luồng có kiểm soát {cite:langgraph}.")
    b.sub("Cơ hội phát triển")
    b.p("Từ khảo sát, nhóm xác định các khoảng trống chính mà đề tài hướng tới:")
    b.bullets([
        "Chưa có giải pháp phổ biến xử lý **video bài giảng có người che bảng** để khôi phục ảnh bảng sạch.",
        "Việc **nhận dạng chữ viết tay tiếng Việt có dấu** trong ngữ cảnh bảng trắng còn nhiều hạn chế ở các công cụ phổ thông.",
        "Thiếu **liên thông** giữa số hóa nội dung và quản lý học tập: nội dung số hóa chưa tự động trở thành flashcard, bài trắc nghiệm, bài giao cho học sinh.",
        "Thiếu **trợ lý cho giáo viên làm việc trên dữ liệu của chính lớp học** (bảng giảng, bài tập, kết quả), thay vì kiến thức chung chung.",
    ])
    b.sec("Kiến thức nền tảng")
    b.sub("Phân vùng đối tượng trong ảnh và họ mô hình YOLO")
    b.p("Phát hiện đối tượng (object detection) là bài toán xác định vị trí và lớp của các đối tượng trong ảnh. Họ mô hình YOLO (You Only Look Once) xử lý ảnh trong một lượt truyền xuôi duy nhất nên đạt tốc độ cao {cite:yolo}. Phân vùng thể hiện (instance segmentation) mở rộng bài toán bằng cách dự đoán thêm mặt nạ điểm ảnh cho từng đối tượng, như hướng tiếp cận của Mask R-CNN {cite:mask}.")
    b.p("YOLOv8 do Ultralytics phát triển cung cấp các biến thể phân vùng (hậu tố -seg) huấn luyện sẵn trên tập COCO, trong đó lớp số 0 là “person” {cite:yolov8}. Đề tài sử dụng biến thể nhỏ yolov8n-seg để cân bằng giữa độ chính xác và tốc độ khi chạy trên CPU. Mặt nạ của lớp “person” chính là thông tin cho biết điểm ảnh nào không thuộc nội dung bảng.")
    b.sub("Xử lý ảnh theo chuỗi thời gian và bộ lọc median")
    b.p("Khi camera cố định, mỗi vị trí điểm ảnh trên bảng sẽ có giá trị gần như không đổi theo thời gian, trừ khi bị vật thể di chuyển che khuất hoặc người giảng viết thêm nội dung. Bộ lọc median theo thời gian lấy trung vị của chuỗi giá trị tại mỗi vị trí, nhờ đó loại bỏ các giá trị ngoại lai (outlier) xuất hiện ngắn hạn {cite:gonzalez}. Đây là kỹ thuật kinh điển để ước lượng nền (background) từ chuỗi khung hình.")
    b.p("Điểm hạn chế của median thuần túy là nếu vật che chiếm quá nửa số khung hình tại một vị trí thì trung vị sẽ là giá trị của vật che. Giải pháp là kết hợp với mặt nạ do mô hình phân vùng cung cấp: các điểm ảnh thuộc người bị loại khỏi chuỗi trước khi lấy trung vị. Cách làm này được trình bày chi tiết ở Chương 3.")
    b.sub("Phân tích bố cục tài liệu và nhận dạng ký tự quang học")
    b.p("Phân tích bố cục tài liệu (document layout analysis) xác định các vùng nội dung như tiêu đề, đoạn văn, công thức, bảng, hình cùng thứ tự đọc. MinerU là bộ công cụ mã nguồn mở trích xuất nội dung tài liệu, sử dụng mô hình bố cục PP-DocLayoutV2 để phát hiện vùng và UniMERNet để nhận dạng công thức toán học sang LaTeX {cite:mineru,unimernet}.")
    b.p("Nhận dạng ký tự quang học (OCR) truyền thống hoạt động tốt với chữ in nhưng hạn chế với chữ viết tay, đặc biệt là tiếng Việt có dấu thanh và dấu phụ. Các mô hình ngôn ngữ đa phương thức như GPT-4o có khả năng đọc ảnh và trả về văn bản, cho kết quả tốt hơn trong nhiều trường hợp chữ viết tay, đổi lại chi phí và độ trễ cao hơn {cite:gpt4}. Vì vậy hệ thống kết hợp cả hai hướng: MinerU cho bố cục và công thức, mô hình đa phương thức cho chữ viết tay, kèm cơ chế dự phòng.")
    b.sub("Mô hình ngôn ngữ lớn và tác tử gọi công cụ")
    b.p("Mô hình ngôn ngữ lớn (LLM) dựa trên kiến trúc Transformer {cite:vaswani} có khả năng sinh văn bản, tuân theo chỉ dẫn và trả về dữ liệu có cấu trúc (JSON) khi được ràng buộc bằng lược đồ. Đề tài tận dụng khả năng này để sinh flashcard, câu hỏi trắc nghiệm và nhận xét học tập.")
    b.p("Mô hình ngôn ngữ không có sẵn dữ liệu riêng của người dùng. **Tác tử** (agent) kiểu ReAct cho phép mô hình xen kẽ suy luận và gọi công cụ để lấy dữ liệu trước khi trả lời {cite:react}. LangGraph mô tả luồng xử lý của tác tử thành đồ thị trạng thái, hỗ trợ dừng chờ con người xác nhận trước khi thực hiện một thao tác {cite:langgraph}. Đề tài dùng cách này cho trợ lý giảng dạy.")
    b.sub("Vai trò của học tập chủ động trong thiết kế học liệu")
    b.p("Nghiên cứu về trí nhớ cho thấy việc ôn tập lặp lại có giãn cách và việc tự kiểm tra giúp ghi nhớ lâu hơn so với đọc lại thụ động {cite:cepeda}. Đây là cơ sở để hệ thống tạo ra flashcard với thao tác “đã thuộc” và “cần ôn lại”, cũng như bài trắc nghiệm có phản hồi ngay, thay vì chỉ cung cấp bản ghi lại nội dung bảng.")
    b.sec("Công nghệ và nền tảng triển khai")
    b.sub("Lựa chọn công nghệ Frontend")
    b.p("Giao diện được xây dựng bằng React 19 kết hợp TypeScript để có kiểm tra kiểu tĩnh cho toàn bộ dữ liệu trao đổi {cite:react_doc}. Vite đóng vai trò công cụ build và máy chủ phát triển với thời gian khởi động nhanh. Tailwind CSS cùng bộ thành phần Shadcn UI giúp xây dựng giao diện nhất quán, còn thư viện motion hỗ trợ hiệu ứng vuốt thẻ flashcard. Công thức toán được hiển thị bằng KaTeX, dữ liệu bảng được lưu tạm phía trình duyệt bằng IndexedDB.")
    b.sub("Lựa chọn công nghệ Backend")
    b.p("Backend sử dụng FastAPI, một framework Python bất đồng bộ với kiểm tra dữ liệu bằng Pydantic, hệ thống Dependency Injection thuận tiện cho xác thực và phân quyền, và hỗ trợ trả dữ liệu dạng stream {cite:fastapi}. Python cũng là môi trường tự nhiên của các thư viện AI như PyTorch, Ultralytics, OpenCV, MinerU, LangChain và LangGraph. Mật khẩu được băm bằng bcrypt {cite:bcrypt}, phiên đăng nhập sử dụng JSON Web Token {cite:jwt}.")
    b.sub("Lựa chọn hệ quản trị cơ sở dữ liệu")
    b.p("MongoDB Atlas được chọn vì mô hình tài liệu phù hợp với dữ liệu bảng số hóa có cấu trúc lồng nhau (danh sách khối nội dung, flashcard, câu hỏi, tin nhắn trò chuyện) và có bản dịch vụ đám mây Atlas, truy cập bất đồng bộ từ Python bằng Motor.")
    b.sub("Nền tảng triển khai")
    b.p("Ứng dụng được đóng gói thành một container Docker nhiều giai đoạn {cite:docker}: giai đoạn đầu build bản React tĩnh bằng Node, giai đoạn sau chạy FastAPI trên Python và phục vụ luôn bản build này. Cấu hình triển khai trên Railway dùng kiểm tra sức khỏe qua đường dẫn /api/health (chưa được build và triển khai lại sau các chỉnh sửa cuối, xem mục 4.1). {tab:tech} tổng hợp các công nghệ sử dụng.")
    b.table("tech", "Tổng hợp công nghệ sử dụng trong hệ thống",
            ["Thành phần", "Công nghệ", "Vai trò"],
            [["Giao diện", "React 19, Vite 6, TypeScript, Tailwind CSS 4", "SPA cho giáo viên và học sinh"],
             ["Hiển thị nội dung", "KaTeX, motion, idb-keyval", "Công thức, hiệu ứng thẻ, lưu cục bộ"],
             ["API", "FastAPI, Uvicorn, Pydantic", "REST, SSE, xác thực, phân quyền"],
             ["Xác thực", "bcrypt, PyJWT (HS256)", "Băm mật khẩu, token 24 giờ"],
             ["Thị giác máy tính", "Ultralytics YOLOv8-seg, OpenCV, NumPy", "Phân vùng người, lọc median"],
             ["Phân tích tài liệu", "MinerU (PP-DocLayoutV2, UniMERNet)", "Bố cục, công thức, bảng"],
             ["Mô hình ngôn ngữ", "OpenAI gpt-4o (tác tử), gpt-4o-mini (OCR, học liệu, nhận xét), Google Gemini", "Trợ lý giảng dạy, OCR chữ viết tay, flashcard, quiz, nhận xét"],
             ["Trợ lý giảng dạy", "LangGraph, LangChain, langchain-openai", "Đồ thị xử lý, tác tử con, công cụ, xác nhận"],
             ["Xuất tài liệu", "ReportLab, Matplotlib", "PDF giữ bố cục, công thức dạng ảnh"],
             ["Cơ sở dữ liệu", "MongoDB Atlas, Motor", "Lưu trữ dữ liệu và phiên trò chuyện"],
             ["Triển khai", "Docker, Railway", "Đóng gói, vận hành đám mây"]],
            widths=[1.6, 3.2, 3.0])
    b.sec("Kết luận")
    b.p("Chương này đã trình bày tổng quan về số hóa bảng trắng và quản lý học tập, khảo sát các nhóm giải pháp hiện có và chỉ ra khoảng trống về xử lý video có người che bảng, nhận dạng chữ viết tay tiếng Việt, liên thông giữa số hóa và LMS, cùng trợ lý cho giáo viên trên dữ liệu lớp học. Chương cũng giới thiệu kiến thức nền tảng và lý do lựa chọn bộ công nghệ. Chương tiếp theo trình bày phân tích và thiết kế hệ thống.")
