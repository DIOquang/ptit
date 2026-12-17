# -*- coding: utf-8 -*-
"""Chương 2: Phân tích và thiết kế hệ thống."""
from figs import F


def ch2(b):
    b.chapter("Phân tích và thiết kế hệ thống", "Phân tích và thiết kế hệ thống")

    # ------------------------------------------------------------ 2.1
    b.sec("Định nghĩa yêu cầu")
    b.sub("Tổng quan")
    b.p("Hệ thống phục vụ hai nhóm người dùng với vai trò tách biệt. **Giáo viên** là người số hóa nội dung bảng, rà soát kết quả, tạo bài giảng, giao bài tập, theo dõi kết quả và quản lý học sinh, có trợ lý giảng dạy dạng chatbot hỗ trợ. **Học sinh** là người sử dụng học liệu: xem bài học của bài tập được giao, ôn tập flashcard, làm bài trắc nghiệm và xem nhận xét của AI. Ngoài ra, các **dịch vụ AI bên ngoài** (OpenAI, Gemini) và các **mô hình chạy trong backend** (YOLOv8-seg, MinerU) được xem là tác nhân phụ tham gia vào một số ca sử dụng.")
    b.p("Vai trò được xác định khi đăng ký và được mã hóa trong token JWT. Vai trò giáo viên chỉ được tạo khi người đăng ký có **mã mời** do quản trị cấp. Mọi endpoint nghiệp vụ, gồm quản lý bảng, xử lý video, OCR, xuất PDF, chatbot, proxy OpenAI và phân hệ LMS, đều kiểm tra token và vai trò ở **backend**; việc ẩn chức năng trên giao diện không được coi là biện pháp bảo vệ. Ngoài vai trò, backend còn kiểm tra quyền trên từng tài nguyên theo {tab:access}.")
    b.table("access", "Quyền truy cập học liệu theo vai trò", ["Tài nguyên", "Giáo viên", "Học sinh"],
            [["Bảng số hóa", "Chỉ bảng do chính giáo viên tạo (owner_id): xem, sửa, xóa.", "Không gọi trực tiếp; nhận nội dung qua bài giảng, bài tập, đã bỏ câu hỏi và đáp án."],
             ["Bài giảng", "Chỉ bài giảng do chính giáo viên tạo.", "API cho phép xem mọi bài giảng đã tạo (được coi là công bố); giao diện chưa có màn hình xem."],
             ["Bài tập", "Chỉ bài tập do chính giáo viên tạo, kể cả danh sách bài nộp và xếp hạng.", "Chỉ bài được giao; không thấy đáp án trước khi nộp."],
             ["Trợ lý giảng dạy", "Chỉ bảng, bài tập, bài nộp của mình; thao tác ghi cần xác nhận.", "Không được dùng (403); không hiện nút chat."],
             ["Lớp học", "Chỉ lớp do chính giáo viên tạo: xem mã lớp, xóa lớp, xóa thành viên.", "Vào lớp bằng mã; chỉ thấy tên lớp và tên giáo viên của lớp đã tham gia."],
             ["Danh sách, hồ sơ học sinh", "Chỉ học sinh trong lớp của mình (ngoài lớp: 404); giao bài cho học sinh ngoài lớp bị từ chối (403); hồ sơ chỉ gồm bài do mình giao.", "Không được dùng (403)."],
             ["Video, OCR, PDF, proxy LLM", "Được dùng, có giới hạn tần suất.", "Không được dùng (403)."]],
            widths=[1.8, 2.8, 3.6])
    b.sub("Yêu cầu chức năng")
    b.p("{tab:fr_teacher}, {tab:fr_student} và {tab:fr_system} liệt kê các yêu cầu chức năng cho giáo viên, học sinh và hệ thống.")
    b.table("fr_teacher", "Yêu cầu chức năng cho Giáo viên", ["Mã", "Chức năng", "Mô tả"],
            [["GV01", "Đăng ký, đăng nhập", "Tạo tài khoản giáo viên bằng mã mời, đăng nhập bằng email và mật khẩu (tối thiểu 8 ký tự)."],
             ["GV02", "Xử lý video bảng", "Tải video bài giảng, theo dõi tiến độ, nhận các khung hình bảng đã loại bỏ người giảng."],
             ["GV03", "Tải ảnh bảng", "Tải một ảnh bảng trắng hoặc dùng khung hình sạch từ video."],
             ["GV04", "Phân tích bố cục", "Hệ thống phát hiện các vùng chữ, công thức, bảng, hình và hiển thị hộp bao trên ảnh."],
             ["GV05", "Rà soát, chỉnh sửa", "Đổi nhãn vùng (TEXT, FORMULA, TABLE, IMAGE) hoặc xóa vùng nhận diện sai."],
             ["GV06", "Trích xuất nội dung", "Chạy OCR chữ, nhận dạng công thức sang LaTeX, bảng sang HTML trên các vùng đã xác nhận."],
             ["GV07", "Xuất PDF", "Tạo và xem trước tệp PDF giữ bố cục của bảng gốc."],
             ["GV08", "Sinh học liệu", "Sinh flashcard và câu hỏi trắc nghiệm từ nội dung bảng bằng LLM."],
             ["GV09", "Quản lý bảng", "Lưu, xem, phân loại theo môn học và xóa bảng đã số hóa."],
             ["GV10", "Quản lý bài giảng", "Tạo bài giảng gồm nhiều bảng và liên kết video; sửa, xóa hiện mới có ở API, chưa có trên giao diện."],
             ["GV11", "Giao bài tập", "Chọn bảng, soạn hoặc sinh câu hỏi, chọn học sinh trong các lớp của mình, đặt hạn nộp."],
             ["GV12", "Theo dõi kết quả", "Xem danh sách bài tập, số bài nộp, bảng xếp hạng và xóa bài tập."],
             ["GV13", "Quản lý lớp và học sinh", "Tạo lớp, gửi mã lớp, xóa thành viên hoặc lớp; xem học sinh theo lớp, tìm theo tên, mở hồ sơ gồm kết quả các bài do mình giao."],
             ["GV14", "Hỏi trợ lý giảng dạy", "Tìm bảng, so sánh hai bảng, hỏi thống kê và thông tin học sinh bằng tiếng Việt."],
             ["GV15", "Soạn đề qua hội thoại", "Soạn 1 đến 20 câu từ một bảng, góp ý để sửa, lưu vào Quiz và Flashcard của bảng."],
             ["GV16", "Giao bài qua hội thoại", "Trợ lý chuẩn bị bản nháp; bài tập chỉ được tạo khi giáo viên bấm duyệt."],
             ["GV17", "Đánh giá chất lượng đề", "Chấm câu hỏi theo bộ tiêu chí và theo bài nộp thực tế."],
             ["GV18", "Lịch sử trò chuyện", "Tạo phiên mới, mở lại và xóa phiên đã lưu."]],
            widths=[0.9, 2.2, 5.0])
    b.table("fr_student", "Yêu cầu chức năng cho Học sinh", ["Mã", "Chức năng", "Mô tả"],
            [["HS01", "Đăng ký, đăng nhập", "Tạo tài khoản với vai trò học sinh."],
             ["HS09", "Vào lớp", "Nhập mã lớp do giáo viên cấp; một học sinh có thể ở nhiều lớp."],
             ["HS02", "Xem bài học", "Xem nội dung bảng gắn với bài tập được giao."],
             ["HS03", "Xem bài tập được giao", "Thấy bài tập chưa làm và đã hoàn thành, kèm hạn nộp."],
             ["HS04", "Ôn tập flashcard", "Lật thẻ, đánh dấu “đã thuộc” hoặc “cần ôn lại”."],
             ["HS05", "Làm bài trắc nghiệm", "Chọn đáp án từng câu, không hiện đúng/sai; máy chủ ghi mốc bắt đầu để tính thời gian."],
             ["HS06", "Nộp bài và xem kết quả", "Nộp bài một lần; máy chủ chấm, sau đó mới hiển thị điểm và đáp án đúng."],
             ["HS07", "Xem nhận xét AI", "Nhận phân tích điểm mạnh và điểm cần cải thiện."],
             ["HS08", "Xem bảng xếp hạng", "Xem thứ hạng theo điểm, cùng điểm thì theo thời gian làm bài."]],
            widths=[0.9, 2.2, 5.0])
    b.table("fr_system", "Yêu cầu chức năng cho hệ thống", ["Mã", "Chức năng", "Mô tả"],
            [["HT01", "Xác thực, phân quyền", "Cấp JWT; kiểm tra vai trò và quyền sở hữu ở mọi endpoint nghiệp vụ, trả mã 401, 403 hoặc 404."],
             ["HT02", "Truyền kết quả theo luồng", "Đẩy tiến độ và khung hình của video về trình duyệt bằng SSE."],
             ["HT03", "Xác nhận trước khi ghi", "Trợ lý chỉ tạo bài tập hoặc lưu đề vào bảng sau khi giáo viên duyệt."],
             ["HT04", "Dự phòng OCR", "Xoay vòng các khóa OpenAI/Gemini; vùng nào lỗi thì chạy OCR cục bộ của MinerU."],
             ["HT05", "Ràng buộc nộp bài", "Chỉ học sinh được giao mới nộp được; máy chủ chấm điểm; chỉ mục duy nhất bảo đảm nộp một lần (409)."],
             ["HT06", "Xóa dây chuyền", "Xóa bài tập sẽ xóa các bài nộp liên quan."],
             ["HT08", "Giới hạn tần suất", "Giới hạn số lần đăng nhập, đăng ký và gọi dịch vụ AI theo người dùng hoặc IP (429)."],
             ["HT07", "Phục vụ ứng dụng", "Phục vụ bản build React và trả về index.html cho mọi route của SPA."],
             ["HT09", "Guardrail trợ lý", "Chặn tin nhắn chèn lời nhắc, kiểm tra tham số công cụ, đối chiếu số liệu trong câu trả lời."]],
            widths=[0.9, 2.2, 5.0])
    b.sub("Yêu cầu phi chức năng")
    b.table("nfr", "Yêu cầu phi chức năng của hệ thống", ["Nhóm", "Yêu cầu"],
            [["Hiệu năng", "Phản hồi của các API thông thường nhanh; tác vụ nặng (video, OCR) chạy bất đồng bộ hoặc theo luồng; OCR nhiều vùng được song song hóa (tối đa 4 luồng). Theo nhật ký công việc của nhóm, thời gian xử lý OCR một bảng giảm từ hơn 5 phút xuống khoảng 1 phút sau khi song song hóa."],
             ["Bảo mật", "Mật khẩu băm bcrypt có salt; JWT HS256 hết hạn sau 24 giờ, không có khóa ký mặc định; phân quyền theo vai trò và quyền sở hữu ở backend; khóa API chỉ ở máy chủ; giới hạn tần suất gọi AI; đáp án không gửi cho học sinh trước khi nộp."],
             ["Độ tin cậy", "Chuỗi dự phòng OCR nhiều tầng; kiểm tra cấu hình ngay khi khởi động (fail-fast); health check /api/health; tự khởi động lại khi lỗi."],
             ["Khả năng mở rộng", "Xác thực không trạng thái bằng JWT; backend bất đồng bộ; cơ sở dữ liệu đám mây. Một số trạng thái còn nằm trong RAM (điểm dừng chờ xác nhận, hạn mức, cache) nên cần chuyển sang kho dùng chung nếu chạy nhiều instance."],
             ["Tính dùng được", "Giao diện đáp ứng nhiều kích thước màn hình; phản hồi trực quan (hoạt ảnh, đồng hồ, thanh tiến độ); hiển thị đúng tiếng Việt có dấu và công thức toán."],
             ["Khả năng bảo trì", "Dùng TypeScript với hợp đồng dữ liệu tập trung (types.ts); tách module theo chức năng; cấu hình qua biến môi trường."],
             ["Tương thích", "Chạy trên trình duyệt hiện đại; backend chạy được trong container Linux chỉ với CPU."]],
            widths=[1.5, 6.6])

    # ------------------------------------------------------------ 2.2
    b.sec("Mô hình chức năng")
    b.sub("Biểu đồ use case")
    b.p("{fig:uc_overview} mô tả các ca sử dụng mức tổng quan của hệ thống cho hai tác nhân là Giáo viên và Học sinh. Cả hai đều phải đăng ký hoặc đăng nhập trước khi sử dụng các chức năng còn lại.")
    b.fig("uc_overview", "Sơ đồ Use Case tổng quan", F("uc_overview", 400))
    b.run("a) Xử lý video bảng trắng")
    b.p("Ca sử dụng này cho phép giáo viên tải video bài giảng lên để hệ thống loại bỏ người giảng và trả về các khung hình bảng sạch. Việc xử lý được thực hiện theo luồng nên giáo viên theo dõi được tiến độ và xem trước từng khung hình.")
    b.fig("uc_video", "Sơ đồ Use Case: Xử lý video bảng trắng", F("uc_video", 400))
    b.spec("spec_video", "Đặc tả Usecase: Xử lý video bảng trắng", [
        ("Tên Usecase", "Xử lý video bảng trắng"),
        ("Actor", "Giáo viên; mô hình YOLOv8-seg (tác nhân phụ)"),
        ("Tiền điều kiện", "Giáo viên đã đăng nhập (kiểm tra ở backend); video có camera cố định hướng vào bảng."),
        ("Hậu điều kiện", "Các khung hình bảng sạch được hiển thị kèm mốc thời gian; giáo viên có thể chọn để chuyển sang bước số hóa."),
        ("Kịch bản chính", [
            "1. Giáo viên chọn **Upload Video** và chọn tệp video.",
            "2. Hệ thống gửi video lên backend (POST /api/video/process).",
            "3. Backend lấy một khung hình sau mỗi 2 giây và chỉ dự đoán mặt nạ người bằng YOLOv8-seg trên khung đó.",
            "4. Hệ thống gửi từng khung hình xem trước kèm phần trăm tiến độ qua SSE.",
            "5. Khi đủ một cửa sổ 30 mẫu (60 giây), backend tính median có mặt nạ trên cả 30 mẫu và gửi khung hình bảng sạch.",
            "6. Giao diện hiển thị các khung hình sạch cùng mốc thời gian.",
            "7. Giáo viên tích chọn các khung hình mong muốn và chuyển sang số hóa; phiên bản hiện tại số hóa khung cuối cùng trong số đã chọn."]),
        ("Ngoại lệ", [
            "2a. **Tệp không mở được:** backend gửi sự kiện lỗi; giao diện hiện chưa hiển thị thông báo cho sự kiện này (hạn chế cần khắc phục).",
            "4a. **Mất kết nối giữa chừng:** giao diện dừng nhận luồng, giữ lại các khung đã nhận.",
            "5a. **Không phát hiện người:** mặt nạ rỗng, median được tính trên toàn bộ các mẫu."])])
    b.run("b) Số hóa ảnh bảng trắng")
    b.p("Đây là ca sử dụng trung tâm của hệ thống. Giáo viên tải ảnh, hệ thống phân tích bố cục, giáo viên rà soát và chỉnh sửa, sau đó hệ thống trích xuất nội dung đầy đủ để tạo học liệu.")
    b.fig("uc_digitize", "Sơ đồ Use Case: Số hóa ảnh bảng trắng", F("uc_digitize", 400))
    b.spec("spec_digitize", "Đặc tả Usecase: Số hóa ảnh bảng trắng", [
        ("Tên Usecase", "Số hóa ảnh bảng trắng"),
        ("Actor", "Giáo viên; dịch vụ AI (MinerU, GPT-4o, Gemini)"),
        ("Tiền điều kiện", "Giáo viên đã đăng nhập và có ảnh bảng hoặc đã chọn khung hình sạch từ video."),
        ("Hậu điều kiện", "Bảng được lưu với trạng thái completed, có contentBlocks, có thể xuất PDF và sinh flashcard, quiz."),
        ("Kịch bản chính", [
            "1. Giáo viên chọn **Upload Image** và tải ảnh.",
            "2. Hệ thống gọi POST /api/mineru/analyze với step = layout.",
            "3. Hệ thống hiển thị các hộp bao và nhãn vùng trên ảnh (trạng thái review_layout).",
            "4. Giáo viên đổi nhãn hoặc xóa các vùng sai.",
            "5. Giáo viên xác nhận; hệ thống gọi analyze với step = full và danh sách vùng đã chỉnh.",
            "6. Backend OCR chữ, nhận dạng công thức, chuyển bảng sang HTML, dựng contentBlocks.",
            "7. Hệ thống hiển thị kết quả, cho phép xuất PDF. Bảng được lưu tự động từ khi tải ảnh và sau mỗi lần cập nhật."]),
        ("Ngoại lệ", [
            "2a. **MinerU phân tích bố cục lỗi:** giao diện thử phân tích dự phòng bằng GPT-4o-mini; nếu cũng lỗi thì đặt trạng thái error.",
            "6a. **Lời gọi OCR của một vùng lỗi:** vùng đó được nhận dạng lại bằng OCR cục bộ của MinerU.",
            "7a. **Lưu thất bại:** kết quả vẫn giữ trên màn hình; giao diện mới chỉ ghi lỗi vào console, chưa thông báo."])])
    b.run("c) Tạo bài giảng và giao bài tập")
    b.p("Giáo viên gom các bảng đã số hóa thành bài giảng và giao bài tập trắc nghiệm gắn với một bảng cho danh sách học sinh được chọn. Câu hỏi có thể sinh tự động từ nội dung bảng rồi chỉnh sửa.")
    b.fig("uc_assign", "Sơ đồ Use Case: Tạo bài giảng và giao bài tập", F("uc_assign", 400))
    b.spec("spec_assign", "Đặc tả Usecase: Giao bài tập", [
        ("Tên Usecase", "Giao bài tập"),
        ("Actor", "Giáo viên; dịch vụ AI (OpenAI)"),
        ("Tiền điều kiện", "Giáo viên đã đăng nhập và có ít nhất một bảng đã số hóa."),
        ("Hậu điều kiện", "Bài tập được lưu và xuất hiện ở danh sách của các học sinh được giao."),
        ("Kịch bản chính", [
            "1. Giáo viên chọn **Create New Assignment**.",
            "2. Giáo viên nhập tiêu đề và chọn bảng nội dung.",
            "3. Hệ thống sinh câu hỏi trắc nghiệm và flashcard từ nội dung bảng.",
            "4. Giáo viên xem lại, chỉnh sửa câu hỏi.",
            "5. Giáo viên chọn học sinh trong các lớp của mình và hạn nộp.",
            "6. Giáo viên xác nhận; hệ thống gọi POST /api/assignments.",
            "7. Hệ thống thông báo thành công và chuyển về danh sách bài tập."]),
        ("Ngoại lệ", [
            "3a. **LLM trả về dữ liệu không đúng lược đồ:** hệ thống báo lỗi và cho phép sinh lại hoặc nhập thủ công.",
            "6a. **Người dùng không phải giáo viên:** backend trả HTTP 403.",
            "6b. **Lỗi cơ sở dữ liệu:** backend trả HTTP 500 kèm thông báo; giao diện giữ nguyên dữ liệu đã nhập."])])
    b.run("d) Làm bài trắc nghiệm")
    b.p("Học sinh mở bài tập được giao, có thể ôn lại bài và flashcard trước khi làm. Trình duyệt chỉ gửi lựa chọn; **backend** chấm điểm, lưu kết quả rồi nhờ AI nhận xét. Đáp án đúng chỉ được gửi sau khi nộp; mỗi học sinh chỉ được nộp một lần.")
    b.fig("uc_quiz", "Sơ đồ Use Case: Học sinh làm bài trắc nghiệm", F("uc_quiz", 400))
    b.spec("spec_quiz", "Đặc tả Usecase: Làm bài trắc nghiệm", [
        ("Tên Usecase", "Làm bài trắc nghiệm"),
        ("Actor", "Học sinh; dịch vụ AI (OpenAI)"),
        ("Tiền điều kiện", "Học sinh đã đăng nhập, được giao bài tập và chưa nộp bài."),
        ("Hậu điều kiện", "Bài nộp được lưu cùng điểm, thời gian làm bài và nhận xét; học sinh xuất hiện trên bảng xếp hạng."),
        ("Kịch bản chính", [
            "1. Học sinh chọn một bài tập trong danh sách **Pending Assignments**.",
            "2. Hệ thống hiển thị ba tab: Lesson, Flashcards, Quiz.",
            "3. Học sinh có thể xem Lesson và ôn Flashcards (tùy chọn).",
            "4. Học sinh chuyển sang Quiz; backend ghi mốc bắt đầu (POST /api/assignments/{id}/start).",
            "5. Học sinh chọn đáp án từng câu; giao diện không hiển thị đúng hay sai.",
            "6. Sau câu cuối, học sinh bấm Submit; giao diện gửi POST /api/submissions chỉ gồm lựa chọn.",
            "7. Backend kiểm tra quyền, chấm điểm, tính thời gian, lưu bài nộp và gọi mô hình ngôn ngữ để nhận xét.",
            "8. Backend trả điểm, đáp án đúng và nhận xét; giao diện hiển thị kết quả."]),
        ("Ngoại lệ", [
            "6a. **Chưa ghi mốc bắt đầu hoặc câu trả lời không thuộc đề:** backend trả HTTP 400.",
            "7a. **Dịch vụ AI không phản hồi:** bài vẫn được lưu và chấm, phần nhận xét để trống.",
            "7b. **Đã nộp trước đó, kể cả hai yêu cầu đồng thời:** backend trả HTTP 409.",
            "7c. **Không được giao bài:** backend trả HTTP 403."])])
    b.run("e) Sử dụng trợ lý giảng dạy")
    b.p("Giáo viên nhắn yêu cầu bằng tiếng Việt. Trợ lý xác định kỹ năng cần dùng, gọi công cụ trên dữ liệu của chính giáo viên và trả lời; thao tác ghi dữ liệu được dừng lại chờ giáo viên duyệt.")
    b.fig("uc_chat", "Sơ đồ Use Case: Trợ lý giảng dạy", F("uc_chat", 400))
    b.spec("spec_chat", "Đặc tả Usecase: Giao bài qua trợ lý giảng dạy", [
        ("Tên Usecase", "Giao bài qua trợ lý giảng dạy"),
        ("Actor", "Giáo viên; dịch vụ AI (GPT-4o)"),
        ("Tiền điều kiện", "Giáo viên đã đăng nhập và có ít nhất một bảng có nội dung."),
        ("Hậu điều kiện", "Bài tập được tạo cho học sinh đã chọn và đề được lưu vào Quiz, Flashcard của bảng; lượt trò chuyện được lưu."),
        ("Kịch bản chính", [
            "1. Giáo viên mở khung chat và yêu cầu giao bài từ một bảng, nêu người nhận và hạn nộp.",
            "2. Giao diện gửi POST /api/agent/chat kèm session_id.",
            "3. Trợ lý kiểm tra đầu vào và định tuyến tới kỹ năng create_assignment.",
            "4. Tác tử tìm bảng, lấy danh sách học sinh và soạn bản nháp đề.",
            "5. Công cụ kiểm tra bản nháp, người nhận, hạn nộp rồi dừng để chờ xác nhận.",
            "6. Giao diện hiện thẻ gồm tiêu đề, số câu, số học sinh, hạn nộp, câu hỏi và đáp án.",
            "7. Giáo viên bấm **Duyệt và tạo**; giao diện gửi resume với action = approve.",
            "8. Backend tạo bài tập, lưu đề vào bảng và trả lời kết quả."]),
        ("Ngoại lệ", [
            "1a. **Thiếu bảng, người nhận hoặc hạn nộp chưa rõ:** trợ lý hỏi lại.",
            "3a. **Tin nhắn bị guardrail chặn:** trợ lý từ chối, không gọi mô hình.",
            "7a. **Giáo viên bấm Hủy:** không tạo bài tập.",
            "7b. **Thẻ đã hết hạn** (backend khởi động lại hoặc đã nhắn tiếp): không ghi gì, giáo viên yêu cầu lại.",
            "2a. **Không phải giáo viên hoặc vượt hạn mức:** backend trả HTTP 403 hoặc 429."])])
    b.sub("Biểu đồ hoạt động")
    b.p("Các biểu đồ hoạt động dưới đây mô tả chi tiết luồng điều khiển của ba quy trình quan trọng, có phân làn theo tác nhân tham gia.")
    b.fig("act_video", "Biểu đồ hoạt động: Xử lý video bảng trắng", F("act_video", 400))
    b.fig("act_digitize", "Biểu đồ hoạt động: Số hóa ảnh bảng trắng", F("act_digitize", 400))
    b.fig("act_quiz", "Biểu đồ hoạt động: Làm bài trắc nghiệm", F("act_quiz", 400))

    # ------------------------------------------------------------ 2.3
    b.sec("Mô hình hóa cấu trúc")
    b.sub("Xác định lớp, thuộc tính và hoạt động")
    b.p("Theo phương pháp phân tích hướng đối tượng với UML {cite:dennis}, từ các yêu cầu và ca sử dụng nhóm xác định các lớp thực thể chính. Hợp đồng dữ liệu của hệ thống được định nghĩa tập trung ở frontend (tệp types.ts) và được phản chiếu bằng các mô hình Pydantic ở backend, bảo đảm hai phía thống nhất về cấu trúc.")
    b.table("cls_user", "Thuộc tính lớp User", ["Thuộc tính", "Kiểu", "Mô tả"],
            [["id", "string", "Định danh người dùng (ObjectId của MongoDB)."],
             ["email", "string", "Email đăng nhập, viết thường, duy nhất."],
             ["full_name", "string", "Họ tên hiển thị."],
             ["role", "Role", "Vai trò: teacher hoặc student."],
             ["avatar_color", "string", "Màu ảnh đại diện được chọn ngẫu nhiên khi đăng ký."],
             ["password_hash", "string", "Chuỗi băm bcrypt của mật khẩu (không bao giờ trả về client)."]],
            widths=[1.8, 1.4, 5.0])
    b.table("cls_class", "Thuộc tính lớp Classroom", ["Thuộc tính", "Kiểu", "Mô tả"],
            [["id, teacher_id", "string", "Định danh lớp và giáo viên sở hữu."],
             ["name", "string", "Tên lớp, không trùng trong các lớp của cùng giáo viên."],
             ["code", "string", "Mã lớp 8 ký tự sinh ngẫu nhiên, duy nhất; bỏ các ký tự dễ đọc nhầm."],
             ["student_ids", "string[]", "Học sinh đã vào lớp; quan hệ này quyết định giáo viên được xem và giao bài cho ai."],
             ["created_at", "datetime", "Thời điểm tạo."]],
            widths=[1.8, 1.4, 5.0])
    b.table("cls_board", "Thuộc tính lớp DigitizedBoard", ["Thuộc tính", "Kiểu", "Mô tả"],
            [["id, timestamp", "string, number", "Định danh và thời điểm tạo."],
             ["owner_id", "string", "Giáo viên sở hữu bảng; do máy chủ gán, client không ghi được."],
             ["originalImage", "base64", "Ảnh bảng gốc."],
             ["title, summary, text", "string", "Tiêu đề, tóm tắt và toàn bộ văn bản trích xuất."],
             ["math", "string[]", "Danh sách công thức LaTeX."],
             ["contentBlocks", "ContentBlock[]", "Các khối nội dung theo thứ tự đọc."],
             ["status", "BoardStatus", "processing, review_layout, extracting_content, completed hoặc error."],
             ["category, aspectRatio", "string, number", "Môn học và tỉ lệ khung hình của ảnh."],
             ["layoutText", "string", "Bản đồ bố cục dạng lưới ký tự phục vụ ngữ cảnh cho LLM."],
             ["pdfData", "base64", "Tệp PDF đã xuất."],
             ["flashcards, quiz_questions", "Flashcard[], QuizQuestion[]", "Học liệu sinh từ nội dung bảng; được bổ sung khi giáo viên duyệt đề do trợ lý soạn."]],
            widths=[2.0, 1.8, 4.4])
    b.table("cls_block", "Thuộc tính lớp ContentBlock và NormalizedBBox", ["Lớp", "Thuộc tính", "Mô tả"],
            [["ContentBlock", "type", "Loại khối: text, formula, table hoặc diagram."],
             ["", "content", "Văn bản, mã LaTeX, HTML của bảng hoặc mô tả hình."],
             ["", "imageContent", "Ảnh cắt dạng base64 dùng khi dựng PDF."],
             ["", "bbox", "Hộp bao của khối (NormalizedBBox)."],
             ["NormalizedBBox", "x, y, width, height", "Tọa độ chuẩn hóa trong [0, 1], độc lập với độ phân giải ảnh."]],
            widths=[1.8, 1.8, 4.6])
    b.table("cls_assign", "Thuộc tính lớp Assignment", ["Thuộc tính", "Kiểu", "Mô tả"],
            [["id, teacher_id", "string", "Định danh bài tập và giáo viên tạo."],
             ["board_id", "string", "Bảng nội dung mà bài tập gắn với."],
             ["title", "string", "Tiêu đề bài tập."],
             ["quiz_questions", "QuizQuestion[]", "Danh sách câu hỏi trắc nghiệm (4 đáp án a, b, c, d)."],
             ["flashcards", "Flashcard[]", "Danh sách thẻ ghi nhớ."],
             ["assigned_to", "string[]", "Danh sách mã học sinh được giao."],
             ["due_date, created_at", "datetime", "Hạn nộp và thời điểm tạo."]],
            widths=[1.8, 1.8, 4.6])
    b.table("cls_sub", "Thuộc tính lớp Submission", ["Thuộc tính", "Kiểu", "Mô tả"],
            [["assignment_id, student_id", "string", "Bài tập và học sinh nộp."],
             ["answers", "QuizAnswer[]", "Đáp án đã chọn và đúng/sai từng câu."],
             ["score, total_questions", "float, int", "Điểm phần trăm và tổng số câu."],
             ["time_spent_sec", "int", "Thời gian làm bài do máy chủ tính từ mốc bắt đầu, dùng để xếp hạng khi cùng điểm."],
             ["strengths, improvements", "string", "Nhận xét điểm mạnh và điểm cần cải thiện do AI sinh."],
             ["submitted_at", "datetime", "Thời điểm nộp."]],
            widths=[2.1, 1.7, 4.4])
    b.p("Ngoài ra, lớp **Lecture** (bài giảng) gồm tiêu đề, mô tả, danh sách mã bảng board_ids và đường dẫn video; lớp **Flashcard** gồm câu hỏi và đáp án; lớp **QuizQuestion** gồm nội dung câu hỏi, bốn lựa chọn và đáp án đúng. Hai kiểu liệt kê **Role** và **BoardStatus** ràng buộc các giá trị hợp lệ của vai trò và trạng thái bảng.")
    b.table("cls_agent", "Thuộc tính phiên trò chuyện và bản nháp đề của trợ lý", ["Lớp", "Thuộc tính", "Mô tả"],
            [["AgentSession", "user_id, session_id", "Giáo viên sở hữu và mã phiên (cặp duy nhất)."],
             ["", "title, messages", "Tiêu đề và tối đa 200 tin nhắn, kèm thẻ xác nhận và biểu đồ nếu có."],
             ["", "last_intent, updated_at", "Kỹ năng gần nhất và thời điểm cập nhật."],
             ["AgentDraft", "teacher_id, board_id", "Người soạn và bảng nguồn."],
             ["", "questions, difficulty", "Đề đã soạn và mức độ."],
             ["", "status, assignment_id", "draft, ready hoặc committed; mã bài tập đã tạo."]],
            widths=[1.8, 2.2, 4.2])
    b.sub("Sơ đồ lớp")
    b.p("{fig:class_all} thể hiện quan hệ giữa các lớp. Một giáo viên có thể tạo nhiều bài giảng và bài tập; bài giảng liên kết nhiều–nhiều với bảng; bài tập gắn với đúng một bảng và có nhiều bài nộp; mỗi học sinh có nhiều bài nộp. Giáo viên sở hữu nhiều lớp (Classroom), và lớp liên kết nhiều–nhiều với học sinh. Bảng được cấu thành từ nhiều khối nội dung, mỗi khối có một hộp bao chuẩn hóa. Bài tập chứa các thẻ và câu hỏi của riêng nó (sao chép từ bảng tại thời điểm giao) nên việc chỉnh sửa bảng sau đó không làm thay đổi bài đã giao. Trợ lý giảng dạy dùng thêm hai lớp AgentSession (phiên trò chuyện) và AgentDraft (bản nháp đề).")
    b.fig("class_all", "Sơ đồ lớp hệ thống – pha phân tích", F("class_all", 410))

    # ------------------------------------------------------------ 2.4
    b.sec("Mô hình hóa hành vi")
    b.sub("Biểu đồ tuần tự")
    b.p("Các biểu đồ tuần tự dưới đây mô tả tương tác giữa người dùng, giao diện, backend, mô hình AI và cơ sở dữ liệu trong năm kịch bản chính.")
    b.fig("seq_login", "Biểu đồ tuần tự: Đăng nhập", F("seq_login", 400))
    b.fig("seq_video", "Biểu đồ tuần tự: Xử lý video bảng trắng (SSE)", F("seq_video", 400))
    b.fig("seq_ocr", "Biểu đồ tuần tự: Số hóa ảnh theo hai bước", F("seq_ocr", 400))
    b.fig("seq_quiz", "Biểu đồ tuần tự: Nộp bài và nhận xét AI", F("seq_quiz", 400))
    b.fig("seq_chat", "Biểu đồ tuần tự: Giao bài qua trợ lý giảng dạy", F("seq_chat", 400))
    b.sub("Biểu đồ trạng thái")
    b.p("Trạng thái của một bảng số hóa được điều phối bởi máy trạng thái trong giao diện chính: processing, review_layout, extracting_content và completed; trạng thái error được đặt khi một bước thất bại. Bước review_layout cho phép lặp lại thao tác chỉnh sửa vùng nhiều lần trước khi xác nhận.")
    b.fig("state_board", "Biểu đồ trạng thái: Bảng số hóa", F("state_board", 400))
    b.p("Đối với học sinh, một bài tập đi qua ba trạng thái: được giao, đang làm bài (tính từ lúc mở tab Quiz) và đã nộp. Khi đã nộp, mọi yêu cầu nộp lại đều bị từ chối với mã 409, được bảo đảm bằng chỉ mục duy nhất trong cơ sở dữ liệu.")
    b.fig("state_assign", "Biểu đồ trạng thái: Bài tập của học sinh", F("state_assign", 400))

    # ------------------------------------------------------------ 2.5
    b.sec("Kiến trúc tổng thể")
    b.sub("Lựa chọn kiến trúc")
    b.p("Hệ thống áp dụng kiến trúc **máy khách – máy chủ** với giao diện là ứng dụng một trang (SPA) giao tiếp với backend qua REST và SSE. Backend được tổ chức theo hướng **monolith module hóa**: một ứng dụng FastAPI duy nhất, chia thành các router và các dịch vụ AI độc lập về trách nhiệm.")
    b.p("Nhóm không chọn kiến trúc microservice vì quy mô đề tài nhỏ, nhóm phát triển ít người và các mô hình AI cần chia sẻ tài nguyên bộ nhớ trong cùng một tiến trình; việc tách dịch vụ sẽ làm tăng độ phức tạp vận hành mà chưa mang lại lợi ích tương xứng. Ranh giới giữa các module vẫn được giữ rõ ràng để có thể tách riêng dịch vụ AI nặng khi cần mở rộng.")
    b.sub("Phân tầng hệ thống")
    b.p("{fig:arch_layers} trình bày năm tầng của hệ thống. Tầng giao diện chỉ phụ thuộc tầng dịch vụ phía khách; tầng này gọi tầng API qua HTTP. Tầng API không chứa logic AI nặng mà ủy quyền cho các dịch vụ chuyên biệt, và các dịch vụ này truy cập dữ liệu hoặc dịch vụ bên ngoài ở tầng cuối.")
    b.fig("arch_layers", "Kiến trúc phân tầng của hệ thống", F("arch_layers", 410))
    b.sub("Tổ chức Package")
    b.p("{fig:pkg_frontend} và {fig:pkg_backend} thể hiện tổ chức mã nguồn phía giao diện và phía máy chủ.")
    b.fig("pkg_frontend", "Sơ đồ package phía Frontend", F("pkg_frontend", 410))
    b.fig("pkg_backend", "Sơ đồ package phía Backend", F("pkg_backend", 410))
    b.code("tree", "Cấu trúc thư mục chính của dự án", """smart-whiteboard-digitizer/
├── src/                      # Frontend (React + TypeScript)
│   ├── pages/                # 10 trang: Login, Dashboard, Students...
│   ├── components/           # Layout, ChatBot, VideoUploader, ui/
│   ├── contexts/             # AuthContext, BoardContext
│   ├── services/api.ts       # Client API tập trung (cache 5 phút)
│   ├── lib/                  # gemini.ts, mathText, chatMarkdown...
│   ├── types.ts              # Hợp đồng dữ liệu
│   ├── App.tsx               # Workspace số hóa
│   └── main.tsx              # Router + Provider
├── backend/                  # Backend (FastAPI)
│   ├── main.py               # App, Board CRUD, video, OCR, PDF, proxy
│   ├── auth.py               # bcrypt, JWT, RBAC
│   ├── security.py           # Quyền trên tài nguyên, hạn mức
│   ├── grading.py            # Chấm điểm phía máy chủ
│   ├── db_setup.py           # Chỉ mục duy nhất
│   ├── temporal.py           # Masked Median theo thời gian
│   ├── routes/               # auth, lecture, assignment, submission, agent
│   ├── agent/                # graph, tools, guardrails, rubric, sessions
│   ├── assignment_service.py # Tạo bài tập (dùng chung API và chatbot)
│   ├── student_service.py    # Hồ sơ học sinh
│   ├── video_service.py      # YOLOv8-seg + median
│   ├── mineru_service.py     # Layout, OCR, LaTeX, IoU
│   ├── pdf_generator.py      # ReportLab
│   └── tests/, scripts/, seed_users.py, download_models.py
├── Dockerfile                # Build nhiều giai đoạn
└── railway.json              # Cấu hình triển khai""")
    b.sub("Tích hợp các module AI")
    b.p("Mỗi module AI được đóng gói thành một dịch vụ có giao diện hẹp để dễ thay thế. **temporal** gộp các khung theo thời gian và kiểm thử được độc lập với YOLO. **VideoProcessor** nhận đường dẫn video và trả về luồng sự kiện SSE. **analyze_image** nhận ảnh, bước (layout hoặc full) và danh sách vùng, trả về cấu trúc nội dung. **generate_pdf_from_analysis** nhận contentBlocks và trả về PDF dạng base64. **chat_with_agent** nhận tin nhắn (hoặc lệnh duyệt, hủy) và mã phiên, trả về câu trả lời, thẻ chờ xác nhận và biểu đồ. Các mô hình nặng (YOLOv8, MinerU) được nạp một lần theo mẫu Singleton hoặc nạp theo yêu cầu để tiết kiệm bộ nhớ.")

    # ------------------------------------------------------------ 2.6
    b.sec("Thiết kế lớp và phương thức")
    b.sub("Xác định ràng buộc và hợp đồng")
    b.p("Hợp đồng giao tiếp giữa frontend và backend được thể hiện bằng các endpoint REST. {tab:api} liệt kê các endpoint chính, vai trò được phép gọi (theo kiểm tra thực tế ở backend) và mô tả. Mã lỗi theo quy ước HTTP: 400 dữ liệu không hợp lệ, 401 chưa xác thực hoặc token hết hạn, 403 sai vai trò hoặc không có quyền, 404 không tìm thấy, 409 xung đột, 413 tệp quá lớn, 415 sai định dạng tệp, 429 vượt giới hạn tần suất.")
    b.table("api", "Các endpoint chính của hệ thống", ["Endpoint", "Vai trò", "Chức năng"],
            [("span", "Xác thực"),
             ["POST /api/auth/register", "Công khai; giáo viên cần mã mời", "Đăng ký, trả token; 409 nếu email trùng."],
             ["POST /api/auth/login", "Công khai", "Đăng nhập, trả token JWT."],
             ["GET /api/auth/me", "Đã đăng nhập", "Xác thực token, trả thông tin người dùng."],
             ("span", "Bảng, video, OCR, PDF"),
             ["GET/POST/DELETE /api/boards[/{id}]", "Giáo viên sở hữu", "Liệt kê, xem, lưu, xóa bảng của mình."],
             ["GET /api/boards/{id}/summary, PATCH .../category", "Giáo viên sở hữu", "Xem bản không kèm ảnh; đổi môn học."],
             ["POST /api/video/process", "Giáo viên", "Xử lý video, trả luồng SSE progress / result."],
             ["POST /api/mineru/analyze", "Giáo viên", "Phân tích ảnh: step = layout hoặc full."],
             ["POST /api/generate-pdf", "Giáo viên", "Dựng PDF từ contentBlocks."],
             ("span", "LMS"),
             ["POST/GET/PUT/DELETE /api/lectures", "Ghi: giáo viên sở hữu", "Quản lý bài giảng; học sinh được xem (đã bỏ đáp án)."],
             ["POST/GET/DELETE /api/assignments", "Ghi: giáo viên sở hữu", "Tạo, xem, xóa bài tập; học sinh chỉ xem bài được giao."],
             ["POST /api/assignments/{id}/start", "Học sinh được giao", "Ghi mốc bắt đầu làm bài."],
             ["POST /api/submissions", "Học sinh được giao", "Nhận lựa chọn, chấm điểm; 409 nếu đã nộp."],
             ["GET /api/assignments/{id}/leaderboard", "Giáo viên sở hữu, học sinh được giao", "Bảng xếp hạng theo điểm, rồi thời gian."],
             ["GET /api/students[/{id}], GET .../submissions", "Giáo viên (học sinh trong lớp; bài nộp: sở hữu)", "Danh sách, hồ sơ học sinh; bài nộp của một bài tập."],
             ["GET/POST /api/classes", "Đã đăng nhập; tạo: giáo viên", "Liệt kê lớp của mình; tạo lớp và sinh mã."],
             ["POST /api/classes/join", "Học sinh", "Vào lớp bằng mã; giới hạn 10 lần/phút, 50 lần/ngày."],
             ["DELETE /api/classes/{id}[/students/{sid}]", "Giáo viên sở hữu", "Xóa lớp hoặc một thành viên; bài tập và bài nộp cũ được giữ."],
             ("span", "Chatbot và hạ tầng"),
             ["POST /api/agent/chat", "Giáo viên", "Gửi tin nhắn, hoặc resume để duyệt, hủy thao tác chờ."],
             ["GET /api/agent/sessions[/{id}]", "Giáo viên sở hữu", "Danh sách phiên và tin nhắn của một phiên."],
             ["POST /api/agent/clear, GET /api/agent/status", "Giáo viên", "Xóa một phiên; kiểm tra trạng thái tác tử."],
             ["POST /api/openai/v1/chat/completions", "Giáo viên", "Proxy giới hạn mô hình, kích thước, max_tokens."],
             ["GET /api/health", "Công khai", "Kiểm tra sức khỏe phục vụ triển khai."]],
            widths=[3.2, 1.8, 3.5], fs=9, keep=False)
    b.p("Luồng làm bài thay đổi hợp đồng API so với phiên bản đầu: client chỉ gửi lựa chọn, còn điểm, số câu đúng và thời gian do máy chủ tính; đáp án đúng chỉ xuất hiện trong phản hồi sau khi nộp ({code:api_submit}). Trước đó, GET /api/assignments/{id} trả cho học sinh đề đã bỏ correctKey.")
    b.code("api_submit", "Yêu cầu và phản hồi của luồng nộp bài (giá trị minh họa)", """POST /api/assignments/{id}/start          (Bearer token của học sinh)

POST /api/submissions
{ "assignment_id": "...",
  "answers": [ {"questionId": "q1", "selectedKey": "b"} ] }

200 OK
{ "id": "...", "status": "success",
  "score": 100, "correct_count": 1, "total_questions": 1,
  "answers":   [ {"questionId": "q1", "selectedKey": "b", "isCorrect": true} ],
  "questions": [ {"id": "q1", "question": "...", "options": [...], "correctKey": "b"} ],
  "time_spent_sec": 42, "strengths": "...", "improvements": "..." }

400 chưa bắt đầu / câu trả lời không khớp đề   403 không được giao   409 đã nộp""")
    b.sub("Đặc tả phương thức")
    b.table("method", "Đặc tả các phương thức xử lý chính", ["Phương thức", "Đầu vào", "Đầu ra và xử lý"],
            [["process_video_stream(video_path)", "Đường dẫn video", "Generator sinh các chuỗi “data: {...}”; cứ mỗi 2 giây lấy một mẫu và dự đoán mặt nạ, mỗi 30 mẫu (60 giây) cho một kết quả kèm samples và framesUsed."],
             ["_get_person_mask(frame)", "Khung hình BGR", "Mặt nạ boolean của lớp person (conf 0,4; IoU 0,6), giãn nở bằng nhân kích thước tỉ lệ với cạnh ngắn."],
             ["combine_frames(frames, masks, max_frames, tail)", "Danh sách khung và mặt nạ", "Tính trung vị trên các khung của cửa sổ (tối đa MEDIAN_MAX_FRAMES, mặc định 30 = mọi mẫu), loại điểm ảnh bị che; điểm luôn bị che điền trắng."],
             ["analyze_image(image, step, regions, lang)", "Ảnh, bước, vùng", "Kết quả gồm regions, contentBlocks, văn bản, công thức, bảng; khử trùng IoU lớn hơn 0,8."],
             ["_calculate_iou(bbox1, bbox2)", "Hai hộp [x0, y0, x1, y1]", "Giá trị IoU trong [0, 1]."],
             ["generate_pdf_from_analysis(...)", "contentBlocks, ảnh gốc, tỉ lệ", "PDF base64; ánh xạ tọa độ chuẩn hóa sang trang A4 và đảo trục Y."],
             ["chat_with_agent(message, session_id, resume)", "Tin nhắn hoặc lệnh duyệt", "Chạy đồ thị; trả response, pending, charts."],
             ["check_input(text)", "Tin nhắn", "Mã lý do nếu phải chặn (rỗng, quá dài, chèn lời nhắc)."],
             ["review_quiz(questions)", "Danh sách câu hỏi", "Cờ theo câu, cờ toàn đề, phân bố đáp án đúng."],
             ["create_assignment_doc(db, teacher_id, ...)", "Nội dung bài tập", "Kiểm tra quyền, đề, học sinh rồi ghi; dùng chung cho API và trợ lý."],
             ["submit_quiz(submission)", "Bài nộp, người dùng", "Kiểm tra quyền, chưa nộp; chấm điểm, tính thời gian, lưu; trả điểm, đáp án, nhận xét."],
             ["grade(questions, answers)", "Đề, lựa chọn", "Bài đã chấm, số câu đúng, điểm phần trăm; từ chối câu lạ hoặc trả lời trùng."],
             ["require_role(role)", "Vai trò yêu cầu", "Dependency trả về người dùng hoặc ném HTTP 403."]],
            widths=[3.0, 2.0, 4.0], fs=9)

    # ------------------------------------------------------------ 2.7
    b.sec("Thiết kế cơ sở dữ liệu")
    b.sub("Lược đồ cơ sở dữ liệu")
    b.p("Cơ sở dữ liệu MongoDB gồm chín collection (xem {fig:erd}): users, classes, boards, lectures, assignments, attempts, submissions, agent_sessions và agent_drafts. Các liên kết giữa collection được thể hiện bằng trường chứa mã tài liệu (tham chiếu), không dùng khóa ngoại cưỡng chế như cơ sở dữ liệu quan hệ; tính toàn vẹn được bảo đảm ở tầng ứng dụng.")
    b.fig("erd", "Lược đồ các collection của cơ sở dữ liệu", F("erd", 410))
    b.p("**users** lưu tài khoản; email được chuẩn hóa chữ thường và có chỉ mục duy nhất. **classes** lưu lớp học, mã lớp và danh sách học sinh; dữ liệu cũ dùng trường users.classroom được chuyển sang bằng scripts/migrate_classes.py. **boards** lưu bảng số hóa gồm ảnh gốc, các khối nội dung và học liệu. **lectures** lưu bài giảng và danh sách board_ids. **assignments** lưu bài tập cùng bản sao câu hỏi và flashcard. **attempts** lưu mốc bắt đầu làm bài. **submissions** lưu bài nộp, điểm, thời gian và nhận xét. **agent_sessions** lưu lịch sử trò chuyện của giáo viên với trợ lý; **agent_drafts** lưu bản nháp đề chờ giao.")
    b.sub("Tối ưu hóa hiệu suất lưu trữ")
    b.bullets([
        "**Chỉ mục:** tạo khi khởi động: timestamp và owner_id (boards), email duy nhất (users), (assignment_id, student_id) **duy nhất** (submissions, attempts), teacher_id và assigned_to (assignments), teacher_id (lectures), code duy nhất, (teacher_id, name) duy nhất và student_ids (classes), (user_id, session_id) duy nhất và (user_id, updated_at) (agent_sessions). Nếu dữ liệu cũ có bài nộp trùng, ứng dụng từ chối khởi động và yêu cầu chạy migrate_security.py.",
        "**Projection:** API liệt kê bảng loại bỏ ảnh gốc; công cụ của trợ lý chỉ lấy các trường cần dùng; API liệt kê bài tập loại bỏ flashcard và câu hỏi; chỉ khi mở chi tiết mới tải đầy đủ.",
        "**Truy vấn gộp:** dùng toán tử $in để lấy tiêu đề bảng cho cả danh sách bài tập trong một truy vấn và lấy thông tin học sinh của bảng xếp hạng trong một truy vấn, tránh vấn đề N+1.",
        "**Giới hạn kích thước phiên:** mỗi phiên trò chuyện chỉ giữ 200 tin nhắn gần nhất.",
        "**Xóa dây chuyền:** xóa bài tập kéo theo xóa các bài nộp của nó để không còn dữ liệu mồ côi.",
    ])

    # ------------------------------------------------------------ 2.8
    b.sec("Thiết kế giao diện")
    b.sub("Phân tích đối tượng người dùng")
    b.p("Giáo viên cần thao tác nhanh, hiển thị rõ ràng kết quả AI để dễ kiểm tra và sửa; họ thường dùng máy tính. Học sinh cần giao diện thân thiện, ít thao tác để vào học và làm bài, có thể dùng cả điện thoại. Cả hai nhóm đều cần giao diện tiếng Việt có dấu và hiển thị đúng công thức toán.")
    b.sub("Cơ sở thiết kế")
    b.p("Thiết kế giao diện dựa trên các nguyên tắc về khả năng sử dụng của Nielsen, đặc biệt là hiển thị trạng thái hệ thống, nhất quán, ngăn ngừa lỗi và hỗ trợ người dùng nhận biết thay vì ghi nhớ {cite:nielsen}.")
    b.sub("Nguyên tắc thiết kế")
    b.bullets([
        "**Phản hồi trạng thái:** thanh tiến độ khi xử lý video, trạng thái từng bước số hóa, đồng hồ khi làm bài.",
        "**Kiểm soát của người dùng:** giáo viên luôn có thể sửa nhãn hoặc xóa vùng trước khi AI trích xuất nội dung.",
        "**Phân quyền hiển thị:** thanh điều hướng và các trang khác nhau cho giáo viên và học sinh; ProtectedRoute chuyển hướng người dùng sai vai trò.",
        "**Nhất quán:** dùng chung bộ thành phần giao diện, màu chủ đạo và biểu tượng.",
        "**Đáp ứng:** bố cục co giãn theo kích thước màn hình bằng lưới và tiện ích của Tailwind CSS.",
    ])
    b.sub("Thiết kế giao diện")
    b.table("screens", "Danh sách màn hình chính và vai trò sử dụng", ["Màn hình", "Đường dẫn", "Vai trò", "Nội dung chính"],
            [["Đăng nhập, Đăng ký", "/login, /register", "Công khai", "Biểu mẫu xác thực; đăng ký giáo viên cần mã mời."],
             ["Trang chủ giáo viên", "/teacher", "Giáo viên", "Tải ảnh/video, môn học, kho bảng đã số hóa, workspace số hóa."],
             ["Bài tập đã giao", "/teacher/assignments/list", "Giáo viên", "Tổng quan, bài tập gần đây, quản lý bài tập."],
             ["Tạo bài giảng, bài tập", "/teacher/lectures/new, /teacher/assignments/new", "Giáo viên", "Quy trình nhiều bước chọn bảng, soạn câu hỏi, chọn học sinh."],
             ["Bảng xếp hạng", "/teacher/assignments/{id}/leaderboard", "Giáo viên", "Bục vinh danh và bảng điểm, thời gian."],
             ["Học sinh", "/teacher/students", "Giáo viên", "Tạo lớp, mã lớp, danh sách theo lớp, tìm kiếm, hồ sơ và kết quả."],
             ["Trang chủ học sinh", "/student", "Học sinh", "Lớp đã tham gia và ô nhập mã lớp; bài tập chờ làm, đã hoàn thành, điểm trung bình."],
             ["Làm bài tập", "/student/assignments/{id}", "Học sinh", "Ba tab Lesson, Flashcards, Quiz; kết quả và nhận xét AI."],
             ["Trợ lý giảng dạy", "Khung nổi ở mọi trang", "Giáo viên", "Chat, thẻ xác nhận, biểu đồ, lịch sử, Markdown và KaTeX."]],
            widths=[1.9, 2.5, 1.1, 3.4], fs=9)

    # ------------------------------------------------------------ 2.9
    b.sec("Kiến trúc vật lý")
    b.sub("Sơ đồ triển khai")
    b.p("{fig:deploy} thể hiện sơ đồ triển khai. Trình duyệt của người dùng tải ứng dụng React và giao tiếp với một container duy nhất trên Railway (theo thiết kế triển khai; chưa kiểm chứng lại sau các chỉnh sửa cuối, xem mục 4.1). Container chứa FastAPI, bản build giao diện và các mô hình chạy bằng CPU. Dữ liệu nằm ở MongoDB Atlas; các lời gọi AI đi tới OpenAI và Gemini; nếu được cấu hình, trace của trợ lý được gửi tới máy chủ Langfuse tự host. Trọng số MinerU được tải từ Hugging Face khi cần, còn trọng số YOLOv8-seg được tải sẵn lúc build image.")
    b.fig("deploy", "Sơ đồ triển khai hệ thống", F("deploy", 410))
    b.sub("Luồng giao tiếp giữa các thành phần")
    b.table("comm", "Luồng giao tiếp giữa các thành phần", ["Từ", "Đến", "Giao thức", "Nội dung"],
            [["Trình duyệt", "FastAPI", "HTTPS (REST)", "Gọi API kèm Bearer token."],
             ["Trình duyệt", "FastAPI", "HTTPS (SSE)", "Nhận tiến độ và khung hình video theo luồng."],
             ["Trình duyệt (giáo viên)", "FastAPI /api/openai", "HTTPS", "Gọi mô hình ngôn ngữ qua proxy có xác thực; khóa API thêm ở máy chủ."],
             ["FastAPI", "MongoDB Atlas", "TLS (Motor)", "Đọc, ghi dữ liệu, lịch sử trò chuyện."],
             ["FastAPI", "OpenAI API", "HTTPS", "GPT-4o (trợ lý giảng dạy), gpt-4o-mini (OCR, nhận xét) và gpt-4.1-mini (sinh câu hỏi)."],
             ["FastAPI", "Gemini API", "HTTPS", "OCR chữ, xoay vòng nhiều khóa."],
             ["FastAPI", "Hugging Face Hub", "HTTPS", "Tải trọng số MinerU khi cần."]],
            widths=[1.5, 1.9, 1.5, 3.6], fs=9)
    b.sec("Kết luận")
    b.p("Chương này đã trình bày quá trình phân tích và thiết kế hệ thống: yêu cầu chức năng và phi chức năng, các mô hình UML, kiến trúc phân tầng, tổ chức package, hợp đồng API, thiết kế cơ sở dữ liệu, giao diện và kiến trúc vật lý. Các kỹ thuật AI đóng vai trò lõi được trình bày chi tiết ở chương tiếp theo.")
