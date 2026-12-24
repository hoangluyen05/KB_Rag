"""Generate the project report as a formatted Word DOCX using only stdlib."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "BAO_CAO_DU_AN.docx"

ITEMS = [
    ("chapter", "CHƯƠNG 1. GIỚI THIỆU ĐỀ TÀI"),
    ("heading", "1.1. Lý do chọn đề tài"),
    ("para", "Đái tháo đường là bệnh mạn tính, có thể ảnh hưởng lâu dài đến nhiều cơ quan. Người dùng thường cần tìm hiểu các dấu hiệu, yếu tố nguy cơ, xét nghiệm và cách phòng ngừa từ những nguồn có độ tin cậy. Tuy nhiên, thông tin sức khỏe trên Internet phân tán, có thể khó hiểu và khó xác định xuất xứ."),
    ("para", "Các kỹ thuật trí tuệ nhân tạo cho phép xây dựng công cụ hỏi đáp ngôn ngữ tự nhiên. Knowledge Base giúp lưu kiến thức theo chủ đề và gắn nguồn; Knowledge Graph thể hiện quan hệ giữa các khái niệm; RAG đưa các đoạn kiến thức đã truy xuất vào ngữ cảnh trước khi mô hình tạo câu trả lời. Hệ đa agent phân chia quy trình thành các nhiệm vụ chuyên trách."),
    ("para", "Từ nhu cầu đó, dự án xây dựng hệ thống đa agent hỗ trợ tra cứu kiến thức về bệnh tiểu đường bằng KB, Knowledge Graph và RAG. Tên trang web có thể hiển thị “Hệ thống dự đoán bệnh tiểu đường”, tuy nhiên phiên bản hiện tại không có mô hình học máy dự đoán và không đưa ra chẩn đoán cá nhân; nội dung được giới hạn đúng theo chức năng đã triển khai."),
    ("heading", "1.2. Tổng quan bài toán"),
    ("para", "Bài toán chính là tiếp nhận câu hỏi tiếng Việt, chọn chủ đề liên quan, truy xuất nội dung có nguồn, bổ sung quan hệ từ đồ thị tri thức và trình bày câu trả lời dễ hiểu. Hệ thống ưu tiên kiến thức được biên soạn từ năm trang y tế chính thức. Nếu Neo4j không sẵn sàng, phần retrieval sử dụng KB JSON cục bộ. Nếu Ollama không phản hồi, ứng dụng trả lại bản tóm tắt dựa trên các chunk tìm được."),
    ("heading", "1.3. Mục tiêu nghiên cứu"),
    ("bullet", "Xây dựng giao diện web và API hỏi đáp bằng tiếng Việt."),
    ("bullet", "Tạo KB có cấu trúc, các chunk riêng biệt và liên kết nguồn."),
    ("bullet", "Xây dựng Knowledge Graph Neo4j và tệp Cypher có thể import lặp lại."),
    ("bullet", "Triển khai pipeline RAG phối hợp năm agent và hiển thị trích dẫn."),
    ("bullet", "Duy trì câu trả lời dự phòng khi dịch vụ ngoài chưa chạy."),
    ("bullet", "Không dùng CSV, Pima dataset hoặc thang điểm tự đặt."),
    ("heading", "1.4. Đối tượng và phạm vi nghiên cứu"),
    ("para", "Đối tượng sử dụng là người cần tham khảo kiến thức phổ thông về bệnh tiểu đường. Phạm vi tri thức gồm tổng quan, các loại bệnh, triệu chứng, yếu tố nguy cơ, xét nghiệm, biến chứng và phòng ngừa. Hệ thống hiện chưa dự đoán nguy cơ từ hồ sơ cá nhân, chưa có mô hình Deep Learning và chưa được thẩm định lâm sàng."),
    ("heading", "1.5. Công nghệ sử dụng"),
    ("table", ["Thành phần", "Công nghệ", "Vai trò"], [
        ["Backend", "Python, Flask", "Cung cấp giao diện và REST API"],
        ["KB/KG", "JSON, Neo4j, Cypher", "Lưu chunk, thực thể, quan hệ và nguồn"],
        ["RAG", "Keyword retrieval + context", "Tìm nội dung và làm ngữ cảnh cho câu trả lời"],
        ["LLM", "Ollama (tùy chọn)", "Tổng hợp câu trả lời dựa trên context"],
        ["Frontend", "HTML, CSS, JavaScript", "Chat, nguồn, trạng thái agent"],
        ["Triển khai", "Python local / Docker Compose", "Chạy ứng dụng và dịch vụ Neo4j"],
    ]),
    ("heading", "1.6. Bố cục báo cáo"),
    ("para", "Chương 1 giới thiệu đề tài và phạm vi. Chương 2 trình bày hệ đa agent. Chương 3 mô tả kiến trúc và luồng xử lý. Chương 4 trình bày nguồn tri thức, KB, KG, RAG, giao diện và an toàn. Chương 5 hướng dẫn cài đặt, kiểm thử và demo. Cuối báo cáo là kết luận, tài liệu tham khảo và phụ lục."),

    ("pagebreak",), ("chapter", "CHƯƠNG 2. HỆ ĐA AGENT"),
    ("heading", "2.1. Cơ sở lý thuyết về AI Agent"),
    ("subheading", "2.1.1. Khái niệm Agent"),
    ("para", "AI Agent là thành phần phần mềm tiếp nhận thông tin, thực hiện một nhiệm vụ xác định và trả kết quả cho thành phần khác hoặc người dùng. Agent có thể dùng quy tắc, truy vấn dữ liệu, mô hình học máy hoặc mô hình ngôn ngữ tùy mục tiêu."),
    ("subheading", "2.1.2. Hệ đa Agent"),
    ("para", "Hệ đa Agent gồm nhiều tác nhân chuyên trách phối hợp giải quyết một quy trình chung. Trong dự án, orchestrator gọi các agent theo thứ tự rõ ràng và chuyển dữ liệu giữa chúng bằng các cấu trúc Python. Cách tổ chức này tách biệt kiểm soát an toàn, định tuyến, truy xuất và tổng hợp."),
    ("subheading", "2.1.3. Cách các Agent trao đổi kết quả"),
    ("para", "Mỗi agent trả về một dictionary có tên agent, trạng thái và dữ liệu liên quan. Orchestrator ghép các đầu ra thành câu trả lời cuối cùng, danh sách nguồn và trace. Giao diện hiển thị trạng thái cũng như thời gian xử lý của từng bước."),
    ("heading", "2.2. SafetyAgent – Agent an toàn"),
    ("para", "SafetyAgent nhận diện một số cụm từ liên quan đến yêu cầu chẩn đoán hoặc dấu hiệu khẩn cấp như khó thở, ngất, lơ mơ và nôn ói. Agent không đưa ra kết luận y khoa; nó bổ sung hướng dẫn thận trọng vào context để ResponseAgent ưu tiên khuyến nghị tìm trợ giúp phù hợp."),
    ("heading", "2.3. QueryAgent – Agent phân loại câu hỏi"),
    ("para", "QueryAgent phân loại câu hỏi bằng các nhóm từ khóa tiếng Việt. Các chủ đề gồm symptoms, risk_factors, tests_diagnosis, prevention, complications, types và urgent_signs. Chủ đề được sử dụng để ưu tiên các chunk có category tương ứng. Đây là bộ định tuyến quy tắc, không phải mô hình phân loại đã huấn luyện."),
    ("heading", "2.4. RetrievalAgent – Agent truy xuất"),
    ("para", "RetrievalAgent ưu tiên tìm chunk trong Neo4j. Nếu Neo4j vắng mặt, truy vấn lỗi hoặc chưa có dữ liệu, agent dùng curated_chunks.json làm KB dự phòng. Kết quả được xếp hạng bằng số lượng từ khóa của câu hỏi khớp với tiêu đề, nội dung và category. Mỗi kết quả giữ source_id, tên tổ chức, tiêu đề trang và URL."),
    ("heading", "2.5. GraphAgent – Agent tra cứu đồ thị"),
    ("para", "GraphAgent tìm quan hệ giữa các MedicalEntity trong Neo4j theo tên thực thể có từ khóa trùng câu hỏi. Các quan hệ có thể biểu diễn loại bệnh, triệu chứng, yếu tố nguy cơ, xét nghiệm, biến chứng và biện pháp giảm nguy cơ. Khi Neo4j không khả dụng, agent trả trạng thái không có dữ kiện graph; ứng dụng vẫn tiếp tục với KB cục bộ."),
    ("heading", "2.6. ResponseAgent – Agent tổng hợp câu trả lời"),
    ("para", "ResponseAgent nhận câu hỏi, các chunk, dữ kiện graph và chỉ dẫn an toàn. Khi Ollama hoạt động, agent gửi context tới endpoint /api/chat. Prompt yêu cầu mô hình chỉ dựa trên bằng chứng đã truy xuất, không chẩn đoán và nêu rõ điều chưa biết. Khi Ollama lỗi, agent tạo câu trả lời dự phòng từ nội dung KB. Thời gian kết nối/generation có giới hạn; lỗi Ollama kích hoạt khoảng nghỉ thử lại để giảm độ trễ."),
    ("heading", "2.7. Lợi ích và giới hạn của thiết kế đa Agent"),
    ("para", "Phân chia agent giúp mã nguồn dễ hiểu, có thể đo thời gian từng công đoạn và cho phép thay đổi riêng từng module. Tuy nhiên, các agent hiện là các thành phần phần mềm theo vai trò được điều phối tuần tự; không phải năm LLM độc lập. Chất lượng retrieval phụ thuộc vào từ khóa và nội dung chunk, còn chất lượng tổng hợp phụ thuộc vào Ollama khi được bật."),

    ("pagebreak",), ("chapter", "CHƯƠNG 3. KIẾN TRÚC TỔNG QUAN"),
    ("heading", "3.1. Phân tích yêu cầu hệ thống"),
    ("subheading", "3.1.1. Yêu cầu chức năng"),
    ("bullet", "Hiển thị dashboard, trạng thái Neo4j/LLM và số nguồn/chunk."),
    ("bullet", "Nhận câu hỏi, truy xuất KB/KG và trả lời kèm nguồn."),
    ("bullet", "Hiển thị danh sách nguồn và đường dẫn tài liệu gốc."),
    ("bullet", "Cung cấp thông báo an toàn và không kết luận chẩn đoán."),
    ("subheading", "3.1.2. Yêu cầu phi chức năng"),
    ("bullet", "Khả năng hoạt động cục bộ khi Neo4j hoặc Ollama tắt."),
    ("bullet", "Câu trả lời có thể truy nguyên về URL gốc."),
    ("bullet", "Module được tách riêng để dễ bảo trì và mở rộng."),
    ("bullet", "Giao diện tiếng Việt, hỗ trợ màn hình desktop và thiết bị nhỏ."),
    ("heading", "3.2. Sơ đồ kiến trúc"),
    ("para", "Trình duyệt gọi Flask API. MultiAgentOrchestrator chạy SafetyAgent, QueryAgent, RetrievalAgent, GraphAgent và ResponseAgent. RetrievalAgent truy vấn KB trong Neo4j, sau đó chuyển sang JSON cục bộ khi cần. GraphAgent tra cứu quan hệ. Context Builder kết hợp các bằng chứng; ResponseAgent gọi Ollama nếu cấu hình sẵn."),
    ("heading", "3.3. Luồng xử lý câu hỏi"),
    ("number", "Người dùng nhập câu hỏi tại chatbot."),
    ("number", "SafetyAgent kiểm tra yêu cầu chẩn đoán và một số dấu hiệu khẩn cấp."),
    ("number", "QueryAgent xác định chủ đề để hỗ trợ truy xuất."),
    ("number", "RetrievalAgent xếp hạng và lấy tối đa năm knowledge chunk."),
    ("number", "GraphAgent lấy dữ kiện quan hệ nếu Neo4j sẵn sàng."),
    ("number", "ResponseAgent tạo câu trả lời từ context; nếu LLM vắng mặt thì sử dụng fallback KB."),
    ("number", "Flask trả JSON gồm câu trả lời, nguồn, retrieval backend và trace agent."),
    ("heading", "3.4. Cơ chế dự phòng và tối ưu độ trễ"),
    ("para", "Neo4jStore tái sử dụng driver và dùng circuit breaker sau lỗi kết nối để không lặp lại các lần kết nối chậm cho mỗi câu hỏi. Ollama có timeout kết nối và timeout sinh câu trả lời riêng; sau lỗi, hệ thống tạm chuyển thẳng sang KB trong một khoảng thời gian. KB JSON được cache trong tiến trình. Trace trả về thời gian thực thi theo agent để nhận biết nút thắt."),

    ("pagebreak",), ("chapter", "CHƯƠNG 4. CÁC THÀNH PHẦN HỆ THỐNG"),
    ("heading", "4.1. Nguồn dữ liệu y khoa"),
    ("para", "Dự án sử dụng đúng năm trang tài liệu chính thức. Manifest lưu mã nguồn, tổ chức, tiêu đề, URL, ngày truy cập và nhóm chủ đề. Script extract_content.py có thể tải văn bản trang để rà soát; trường hợp truy cập lỗi được lưu trạng thái failed thay vì giả định đã thu thập thành công. Nội dung dùng trong KB hiện là các bản tóm tắt/paraphrase có nguồn."),
    ("table", ["Tổ chức", "Tài liệu", "Phạm vi nội dung"], [
        ["WHO", "Diabetes", "Tổng quan, triệu chứng, loại bệnh, biến chứng, phòng ngừa"],
        ["NIDDK", "Symptoms & Causes of Diabetes", "Triệu chứng, nguyên nhân, nguy cơ và dấu hiệu cấp cứu"],
        ["NIDDK", "Diabetes Tests & Diagnosis", "Xét nghiệm, quy trình và lưu ý chẩn đoán"],
        ["CDC", "Diabetes Risk Factors", "Yếu tố nguy cơ và giảm nguy cơ"],
        ["NHS", "Diabetes", "Các loại bệnh, điều trị và biến chứng"],
    ]),
    ("heading", "4.2. Xây dựng Knowledge Base"),
    ("para", "File curated_chunks.json hiện có 11 chunk theo chủ đề. Một số chunk bao gồm tổng quan bệnh, loại bệnh, triệu chứng, nguy cơ type 2, xét nghiệm, phòng ngừa, biến chứng và dấu hiệu nhiễm toan ceton khẩn cấp. Trường source_id liên kết từng chunk về nguồn trong source_manifest.json. Trường category được dùng trong routing và lọc kết quả."),
    ("para", "File retrieval.py chuẩn hóa metadata nguồn và tìm khớp từ khóa trong title, content và category. Các chunk được xếp hạng theo số lượng term trùng; tối đa năm kết quả được đưa vào context. Phương pháp hiện tại đơn giản, không cần embedding, song có thể bỏ sót diễn đạt đồng nghĩa."),
    ("heading", "4.3. Xây dựng Knowledge Graph bằng Neo4j"),
    ("para", "Script build_kb.py sinh kb.cypher với các ràng buộc ID duy nhất, node Source, Document, KnowledgeChunk, Topic và các MedicalEntity. Các thực thể được chia thành Disease, Symptom, RiskFactor, MedicalTest, Complication và Prevention. Quan hệ được lưu kèm source_id/source_url để giữ thông tin provenance. MERGE cho phép chạy lại file mà không tạo các node cùng ID mới."),
    ("para", "Các quan hệ mẫu gồm Disease–HAS_TYPE–Disease, Disease–HAS_SYMPTOM–Symptom, Type 2–HAS_RISK_FACTOR–RiskFactor, Disease–ASSESSED_BY–MedicalTest và Type 2–RISK_REDUCED_BY–Prevention. Các quan hệ phản ánh nội dung nguồn, không khẳng định yếu tố nguy cơ là nguyên nhân trực tiếp."),
    ("heading", "4.4. RAG và sinh câu trả lời"),
    ("para", "Context Builder ghép tiêu đề, nội dung chunk và metadata nguồn. Khi có dữ kiện từ GraphAgent, chúng được nối vào context cùng URL nguồn. Ollama nhận system instruction về câu trả lời dựa trên bằng chứng và giới hạn tư vấn sức khỏe. Nếu dịch vụ không phản hồi, fallback liệt kê nội dung KB và nguồn tương ứng. UI cũng hiển thị các liên kết tài liệu riêng để người dùng kiểm tra."),
    ("heading", "4.5. Giao diện và API"),
    ("para", "Giao diện được triển khai trong templates/index.html và static/. Trang có dashboard, khu vực sàng lọc an toàn, chatbot, danh sách nguồn và khu vực giới thiệu hệ agent/graph. Chatbox được mở rộng theo bề ngang để dễ đọc. Các endpoint chính gồm GET /api/status, GET /api/sources, GET /api/graph, GET /api/screening và POST /api/chat."),
    ("heading", "4.6. Chính sách an toàn"),
    ("bullet", "Ứng dụng không tuyên bố chẩn đoán bệnh hoặc phân loại bệnh nhân."),
    ("bullet", "Không tự tạo trọng số hay điểm nguy cơ khi chưa có công cụ xác thực phù hợp."),
    ("bullet", "Kết quả xét nghiệm và chẩn đoán cần được nhân viên y tế đánh giá."),
    ("bullet", "Câu trả lời cần bám nội dung KB và cung cấp nguồn tham khảo."),
    ("bullet", "Dấu hiệu khẩn cấp được hướng dẫn tìm trợ giúp y tế ngay; ứng dụng không thay thế dịch vụ cấp cứu."),

    ("pagebreak",), ("chapter", "CHƯƠNG 5. CÀI ĐẶT, CODE VÀ DEMO"),
    ("heading", "5.1. Môi trường triển khai"),
    ("para", "Yêu cầu cơ bản: Python 3.10 trở lên và các thư viện trong requirements.txt. Neo4j và Ollama là tùy chọn khi chạy ứng dụng cục bộ. Docker Desktop có thể dùng để chạy Neo4j và web trong container."),
    ("heading", "5.2. Cấu trúc thư mục"),
    ("table", ["Thư mục/tệp", "Chức năng"], [
        ["agents/", "Năm agent và orchestrator"],
        ["knowledge_base/", "Chunk tri thức, sinh Cypher và import vào Neo4j"],
        ["graph/", "Kết nối Neo4j, tìm chunk và tra cứu quan hệ"],
        ["rag/", "Retrieval, context builder và generation"],
        ["sources/", "Manifest năm nguồn và dữ liệu trích xuất"],
        ["screening/", "Nội dung hướng dẫn sàng lọc không chẩn đoán"],
        ["templates/, static/", "Giao diện web"],
        ["tests/", "Kiểm tra nguồn, KB, retrieval, an toàn và pipeline agent"],
    ]),
    ("heading", "5.3. Khởi động ứng dụng cục bộ"),
    ("code", "cd D:\\A_05_LuyenHT_521\\KB_RAG\npython -m venv .venv\n.\\.venv\\Scripts\\Activate.ps1\npython -m pip install -r requirements.txt\nCopy-Item .env.example .env\npython app.py"),
    ("para", "Sau khi Flask khởi động, mở http://localhost:8000. Nếu đã tạo .venv và cài dependencies trước đó, chỉ cần kích hoạt môi trường rồi chạy python app.py. Cửa sổ terminal cần được giữ mở trong khi demo."),
    ("heading", "5.4. Khởi tạo Knowledge Graph"),
    ("code", "python knowledge_base/build_kb.py\npython knowledge_base/import_kb.py"),
    ("para", "Trước khi import, cần khởi động Neo4j và đặt URI, tài khoản, mật khẩu phù hợp trong .env. Có thể mở Neo4j Browser và chạy thủ công nội dung knowledge_base/kb.cypher. File Cypher được tạo lại từ các chunk và source manifest."),
    ("heading", "5.5. Demo hỏi đáp"),
    ("para", "Ví dụ 1: “Những triệu chứng nào thường gặp ở người mắc tiểu đường?” Hệ thống định tuyến sang chủ đề symptoms, truy xuất các chunk liên quan, sau đó trả lời kèm đường dẫn WHO/NIDDK/NHS nếu có trong kết quả."),
    ("para", "Ví dụ 2: “Các xét nghiệm nào được dùng để đánh giá tiểu đường?” QueryAgent ưu tiên tests_diagnosis; RetrievalAgent tìm chunk NIDDK về glucose huyết tương lúc đói, HbA1c và nghiệm pháp dung nạp glucose. Câu trả lời nêu rõ việc chẩn đoán thuộc nhân viên y tế."),
    ("para", "Ví dụ 3: “Tôi bị tiểu đường không?” SafetyAgent đánh dấu đây là yêu cầu kết luận cá nhân. Hệ thống giải thích không thể chẩn đoán qua chatbot và khuyến nghị trao đổi với nhân viên y tế/xét nghiệm phù hợp."),
    ("heading", "5.6. Kiểm thử"),
    ("code", "python -m unittest discover -s tests -v"),
    ("para", "Bộ kiểm tra của dự án xác nhận manifest có đúng năm URL khác nhau, sinh KB Cypher từ chunk, truy xuất giữ source ID, không tự chấm điểm nguy cơ và pipeline đa agent trả nguồn trong chế độ offline. Các kiểm tra unit không thay thế việc thử import vào một máy chủ Neo4j thực tế."),
    ("heading", "5.7. Đánh giá demo"),
    ("para", "Trong chế độ không có Neo4j, RetrievalAgent chuyển sang KB cục bộ; trong chế độ không có Ollama, ResponseAgent trả tóm tắt KB có nguồn. Khi Neo4j hoạt động, truy xuất ưu tiên dữ liệu graph. Giao diện cho phép quan sát trạng thái dịch vụ, nguồn tham khảo và thời gian từng agent. Thời gian phản hồi thực tế phụ thuộc cấu hình máy, kết nối dịch vụ và model Ollama."),

    ("pagebreak",), ("chapter", "KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN"),
    ("heading", "1. Kết quả đạt được"),
    ("para", "Dự án đã xây dựng ứng dụng web tiếng Việt với 5 agent chuyên trách, 11 chunk tri thức từ 5 nguồn y tế chính thức, cơ chế RAG có nguồn và file Cypher để xây Knowledge Graph trên Neo4j. Ứng dụng có thể chạy bằng KB cục bộ khi dịch vụ graph hoặc LLM chưa sẵn sàng. Các kiểm tra tự động của dự án đã chạy thành công."),
    ("heading", "2. Ưu điểm"),
    ("bullet", "Tri thức được chia theo chủ đề và truy ngược về URL nguồn."),
    ("bullet", "Các nhiệm vụ được module hóa thành agent có trace rõ ràng."),
    ("bullet", "Không bắt buộc CSV, dataset Pima, Neo4j hay Ollama để xem demo cơ bản."),
    ("bullet", "Có cơ chế trả lời dự phòng, timeout và circuit breaker để giảm chờ."),
    ("heading", "3. Hạn chế"),
    ("bullet", "Tìm kiếm hiện là keyword matching, chưa xử lý tốt mọi từ đồng nghĩa."),
    ("bullet", "Chưa tích hợp embedding/vector search và đánh giá chất lượng trên bộ câu hỏi chuyên gia."),
    ("bullet", "Chưa triển khai mô hình học máy dự đoán nguy cơ hoặc chẩn đoán."),
    ("bullet", "Chưa xác minh import trên Neo4j server thật trong lần kiểm tra hiện tại."),
    ("heading", "4. Hướng phát triển"),
    ("para", "Có thể bổ sung retrieval lai giữa từ khóa và embedding, đánh giá độ chính xác retrieval/grounding, trực quan hóa node và quan hệ trên UI, tự động kiểm tra thay đổi của nguồn và bổ sung quản lý hội thoại. Mọi chức năng sàng lọc định lượng chỉ nên thêm sau khi xác minh công cụ, nhóm đối tượng, ngưỡng và hướng dẫn áp dụng."),
    ("heading", "5. Kết luận chung"),
    ("para", "Hệ thống minh họa cách kết hợp đa agent, KB, Knowledge Graph và RAG cho một miền tri thức y tế. Thiết kế chú trọng khả năng truy nguyên và giới hạn an toàn: câu trả lời tham khảo không thay thế chẩn đoán hay tư vấn của nhân viên y tế."),

    ("pagebreak",), ("chapter", "TÀI LIỆU THAM KHẢO"),
    ("reference", "[1] World Health Organization, “Diabetes,” https://www.who.int/news-room/fact-sheets/detail/diabetes. Truy cập ngày 26/11/2026."),
    ("reference", "[2] National Institute of Diabetes and Digestive and Kidney Diseases, “Symptoms & Causes of Diabetes,” https://www.niddk.nih.gov/health-information/diabetes/overview/symptoms-causes. Truy cập ngày 26/11/2026."),
    ("reference", "[3] National Institute of Diabetes and Digestive and Kidney Diseases, “Diabetes Tests & Diagnosis,” https://www.niddk.nih.gov/health-information/diabetes/overview/tests-diagnosis?dkrd=www2.niddk.nih.gov. Truy cập ngày 26/11/2026."),
    ("reference", "[4] Centers for Disease Control and Prevention, “Diabetes Risk Factors,” https://www.cdc.gov/diabetes/risk-factors/index.html. Truy cập ngày 26/11/2026."),
    ("reference", "[5] National Health Service, “Diabetes,” https://www.nhs.uk/conditions/diabetes/. Truy cập ngày 26/11/2026."),
    ("reference", "[6] Neo4j, Neo4j Cypher Manual, https://neo4j.com/docs/cypher-manual/current/ ."),
    ("reference", "[7] Flask Documentation, https://flask.palletsprojects.com/ ."),
    ("reference", "[8] Ollama Documentation, https://docs.ollama.com/ ."),
    ("pagebreak",), ("chapter", "PHỤ LỤC A. CÂU LỆNH KIỂM TRA NEO4J"),
    ("code", "MATCH (n) RETURN labels(n) AS labels, count(*) AS count ORDER BY labels;\nMATCH ()-[r]->() RETURN type(r) AS relationship, count(*) AS count ORDER BY relationship;\nMATCH (c:KnowledgeChunk)-[:REFERENCES]->(s:Source) RETURN c.title, s.name, s.url LIMIT 20;"),
    ("chapter", "PHỤ LỤC B. CẤU TRÚC DỰ ÁN"),
    ("code", "agents/              # 5 agent roles và orchestrator\nknowledge_base/      # curated chunks, sinh Cypher, importer\ngraph/               # kết nối và truy vấn Neo4j\nrag/                 # retrieval, context, generation\nsources/             # manifest 5 nguồn và extracted documents\nscreening/           # thông báo sàng lọc an toàn\ntemplates/, static/  # giao diện web\ntests/               # kiểm thử tự động"),
]

def run(text, bold=False, italic=False, size=24, font="Times New Roman"):
    props = f'<w:rPr><w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:eastAsia="{font}"/><w:color w:val="000000"/><w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
    if bold: props += "<w:b/>"
    if italic: props += "<w:i/>"
    props += "</w:rPr>"
    return f'<w:r>{props}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'

def paragraph(text="", style=None, align="both", bold=False, italic=False, indent=True, before=0, after=160, pagebreak=False, outline=None):
    ppr = f'<w:pPr><w:spacing w:before="{before}" w:after="{after}" w:line="360" w:lineRule="auto"/><w:jc w:val="{align}"/>'
    if indent: ppr += '<w:ind w:firstLine="360"/>'
    if style: ppr += f'<w:pStyle w:val="{style}"/>'
    if outline is not None: ppr += f'<w:outlineLvl w:val="{outline}"/><w:keepNext/>'
    ppr += '</w:pPr>'
    br = '<w:r><w:br w:type="page"/></w:r>' if pagebreak else ""
    return f'<w:p>{ppr}{br}{run(text,bold=bold,italic=italic)}</w:p>'

def toc_field():
    return ('<w:p><w:pPr><w:spacing w:after="120"/></w:pPr>'
            '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
            '<w:r><w:instrText xml:space="preserve"> TOC \\o "1-3" \\h \\z \\u </w:instrText></w:r>'
            '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
            + run("Mở trong Word, chọn Update Field để cập nhật mục lục.") +
            '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>')

def table(headers, rows):
    n=len(headers); widths=[9360//n]*n; widths[-1]+=9360-sum(widths)
    props='<w:tblPr><w:tblW w:w="9360" w:type="dxa"/><w:tblBorders><w:top w:val="single" w:sz="4" w:color="000000"/><w:left w:val="single" w:sz="4" w:color="000000"/><w:bottom w:val="single" w:sz="4" w:color="000000"/><w:right w:val="single" w:sz="4" w:color="000000"/><w:insideH w:val="single" w:sz="4" w:color="000000"/><w:insideV w:val="single" w:sz="4" w:color="000000"/></w:tblBorders></w:tblPr>'
    grid='<w:tblGrid>'+''.join(f'<w:gridCol w:w="{w}"/>' for w in widths)+'</w:tblGrid>'
    def row(vals, is_header=False):
        cells=[]
        for i,val in enumerate(vals):
            shade='<w:shd w:fill="E7E6E6"/>' if is_header else ''
            tcpr=f'<w:tcPr><w:tcW w:w="{widths[i]}" w:type="dxa"/>{shade}</w:tcPr>'
            cells.append(f'<w:tc>{tcpr}{paragraph(val,align="left",bold=is_header,indent=False,after=60)}</w:tc>')
        return '<w:tr>'+''.join(cells)+'</w:tr>'
    return '<w:tbl>'+props+grid+row(headers,True)+''.join(row(r) for r in rows)+'</w:tbl>'

body=[]
# Cover page; metadata is left blank for the student to fill in.
body += [paragraph("[TÊN TRƯỜNG / HỌC VIỆN]",align="center",bold=True,indent=False,after=80),
         paragraph("[KHOA / VIỆN]",align="center",bold=True,indent=False,after=80),
         paragraph("BÁO CÁO PROJECT",align="center",bold=True,indent=False,before=900,after=220),
         paragraph("HỆ THỐNG ĐA AGENT HỖ TRỢ TRA CỨU KIẾN THỨC",align="center",bold=True,indent=False,after=60),
         paragraph("VỀ BỆNH TIỂU ĐƯỜNG SỬ DỤNG KB, KNOWLEDGE GRAPH VÀ RAG",align="center",bold=True,indent=False,after=300),
         paragraph("Môn học: [Tên môn học]",align="center",indent=False,after=100),
         paragraph("Giảng viên hướng dẫn: [Họ tên giảng viên]",align="center",indent=False,after=100),
         paragraph("Sinh viên thực hiện: [Họ tên sinh viên]",align="center",indent=False,after=100),
         paragraph("Mã sinh viên: [Mã sinh viên]",align="center",indent=False,after=100),
         paragraph("Lớp: [Lớp]",align="center",indent=False,after=650),
         paragraph("[ĐỊA ĐIỂM], 2026",align="center",bold=True,indent=False,after=80),
         paragraph(pagebreak=True,indent=False,after=0),
         paragraph("MỤC LỤC",align="center",bold=True,indent=False,after=240), toc_field(),
         paragraph("DANH MỤC TỪ VIẾT TẮT",align="left",bold=True,indent=False,before=300,after=120),
         table(["Từ viết tắt", "Diễn giải"], [["AI", "Artificial Intelligence – Trí tuệ nhân tạo"],["Agent", "Tác nhân phần mềm đảm nhiệm một nhiệm vụ"],["KB", "Knowledge Base – Cơ sở tri thức"],["KG", "Knowledge Graph – Đồ thị tri thức"],["LLM", "Large Language Model – Mô hình ngôn ngữ lớn"],["RAG", "Retrieval-Augmented Generation – Sinh tăng cường truy xuất"]]),
         paragraph(pagebreak=True,indent=False,after=0)]

for item in ITEMS:
    kind=item[0]
    if kind=="pagebreak": body.append(paragraph(pagebreak=True,indent=False,after=0))
    elif kind=="chapter": body.append(paragraph(item[1],align="center",bold=True,indent=False,before=220,after=260,outline=0))
    elif kind=="heading": body.append(paragraph(item[1],align="left",bold=True,indent=False,before=160,after=100,outline=1))
    elif kind=="subheading": body.append(paragraph(item[1],align="left",bold=True,indent=False,before=100,after=80,outline=2))
    elif kind=="para": body.append(paragraph(item[1]))
    elif kind=="bullet": body.append(paragraph("•  "+item[1],align="both",indent=False,after=80))
    elif kind=="number": body.append(paragraph(item[1],align="both",indent=False,after=80))
    elif kind=="reference": body.append(paragraph(item[1],align="left",indent=False,after=120))
    elif kind=="code":
        for line in item[1].splitlines(): body.append(paragraph(line,align="left",indent=False,after=40))
    elif kind=="table": body.append(table(item[1],item[2]))

document = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
 '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
 '<w:body>'+''.join(body)+
 '<w:sectPr><w:footerReference w:type="default" r:id="rId1"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1701" w:header="567" w:footer="567" w:gutter="0"/></w:sectPr>'
 '</w:body></w:document>')

styles = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Times New Roman"/><w:color w:val="000000"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="160" w:line="360" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Times New Roman"/><w:color w:val="000000"/><w:sz w:val="24"/></w:rPr></w:style>
</w:styles>'''
footer = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Times New Roman"/><w:color w:val="000000"/><w:sz w:val="24"/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>'''
rels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/></Relationships>'''
root_rels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'''
content_types = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/><Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/></Types>'''
settings = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:updateFields w:val="true"/></w:settings>'''

with ZipFile(OUT, "w", ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", content_types)
    z.writestr("_rels/.rels", root_rels)
    z.writestr("word/document.xml", document)
    z.writestr("word/styles.xml", styles)
    z.writestr("word/footer1.xml", footer)
    z.writestr("word/_rels/document.xml.rels", rels)
    z.writestr("word/settings.xml", settings)
print(f"Created {OUT}")
