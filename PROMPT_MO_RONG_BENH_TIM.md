# Prompt triển khai module dự đoán bệnh tim cho KB_RAG

Bạn là kỹ sư full-stack Flask, machine learning và RAG. Hãy đọc mã nguồn hiện tại, sau đó trực tiếp triển khai, chạy và kiểm thử module bệnh tim song song với module tiểu đường. Giữ nguyên các chức năng, hợp đồng API, mô hình và thang điểm ModAsian FINDRISC hiện có. Dùng tiếng Việt cho giao diện và tài liệu.

## 1. Phạm vi và dữ liệu

Kiểm tra heart.csv tại thư mục gốc. Bản hiện tại có 918 dòng dữ liệu duy nhất, 508 nhãn 1 và 410 nhãn 0. Mục tiêu là phân loại HeartDisease theo nhãn của bộ dữ liệu. Không diễn giải thành nguy cơ 10 năm, dự báo nhồi máu cơ tim, suy tim hay chẩn đoán lâm sàng. Không tự tạo thang điểm sàng lọc tim. Xác minh nguồn gốc, giấy phép, đơn vị và định nghĩa nhãn bằng tài liệu dataset trước khi công bố. Ghi rõ những gì chưa xác minh. WHO và các trang y tế là nguồn kiến thức, không phải nguồn huấn luyện hay đơn vị chứng nhận mô hình.

Dùng đúng 11 biến đầu vào, giữ nguyên tên trường trong JSON và CSV.

- Age, RestingBP, Cholesterol, MaxHR, Oldpeak là các trường số. Cho phép Oldpeak âm và số thập phân, dữ liệu có giá trị -2.6.
- Sex nhận M/F. ChestPainType nhận TA/ATA/NAP/ASY.
- FastingBS nhận 0/1. RestingECG nhận Normal/ST/LVH.
- ExerciseAngina nhận Y/N. ST_Slope nhận Up/Flat/Down.
- HeartDisease chỉ được dùng làm nhãn huấn luyện. Từ chối đưa nhãn vào yêu cầu dự đoán.

Kiểm tra schema, phân phối lớp, giá trị thiếu, trùng lặp, ngoại lệ và giá trị bất thường. CSV có 172 dòng Cholesterol bằng 0 và 1 dòng RestingBP bằng 0. Ghi rõ giả định xem hai trường hợp này là thiếu, kiểm tra ảnh hưởng đến kết quả. Giữ các số 0 hợp lệ ở trường khác. Không cho người dùng nhập 0 để thay cho số liệu không biết. Nếu cho phép thiếu, cần tùy chọn rõ ràng, giới hạn trường được phép và thông báo trường đã được mô hình điền. Không suy đoán kết quả ECG hay nghiệm pháp gắng sức từ mô tả của người dùng.

## 2. Huấn luyện và tích hợp

- Tham khảo scripts/train_dl_model.py và agents/prediction_agent.py. Tạo scripts/train_heart_model.py, agents/heart_prediction_agent.py và dùng chung định nghĩa trường giữa huấn luyện và suy luận.
- Dùng scikit-learn Pipeline và ColumnTransformer. Điền trung vị và chuẩn hóa biến số, OneHotEncoder cho biến phân loại. Kiểm tra mã hợp lệ tại API. Tách train/test phân tầng 80/20 với random_state=42 trước khi học bất kỳ tham số tiền xử lý nào.
- So sánh LogisticRegression và MLPClassifier bằng cross-validation phân tầng trên tập train. Chọn mô hình theo tiêu chí ROC-AUC đã định trước, ghi rõ quy tắc chọn ngưỡng. Chỉ đánh giá cuối trên test sau khi chốt mô hình. Báo cáo ROC-AUC, balanced accuracy, precision, recall, specificity, F1 và confusion matrix. Ghi rõ đánh giá nội bộ và hạn chế về tính đại diện. Không bịa kết quả hoặc gọi mô hình tuyến tính là DL.
- Lưu pipeline đã đánh giá vào models/heart_model.joblib và metadata vào models/heart_metrics.json, gồm thứ tự trường, nhãn dương, ngưỡng, phiên bản thư viện, thông tin dữ liệu và chỉ số. Chỉ nạp artifact tin cậy của dự án. Không huấn luyện trong request.
- Thêm HeartPredictionAgent và run_heart_prediction() trong agents/orchestrator.py, tái sử dụng cơ chế đo thời gian. Bổ sung vào /api/status, phân biệt đã đăng ký và sẵn sàng.
- Trong app.py thêm POST /api/predict/heart và GET /api/dataset/heart. Giữ POST /api/predict và GET /api/dataset cho tiểu đường. Trả JSON có agent, status, model, predicted_class, score_class_1, threshold, metrics, dataset_rows, elapsed_ms, notice, sources. Quy ước điểm và ngưỡng từ 0 đến 1. Tra cứu lớp 1 qua classes_. Trả 400 với lỗi theo trường cho dữ liệu không hợp lệ, kể cả NaN, Infinity, mã lạ hoặc thiếu trường bắt buộc. Trả 503 rõ ràng nếu thiếu mô hình. Không lộ stack trace, không ghi log dữ liệu sức khỏe.
- Tính điểm bằng pipeline độc lập với LLM. Chỉ dùng KB để giải thích khái niệm, giới hạn và cung cấp tài liệu liên quan. Không để LLM sửa điểm hoặc suy ra nguyên nhân cá nhân. Khi Neo4j hoặc Ollama ngoại tuyến, dự đoán vẫn chạy và dùng KB cục bộ. Nếu thiếu bằng chứng, giữ kết quả mô hình và báo thiếu tài liệu.

## 3. KB, Knowledge Graph và RAG

Đọc các trang chính thức sau, kiểm tra nội dung thực tế và URL cuối sau chuyển hướng trước khi nhập.

- WHO, tổng quan bệnh tim mạch, yếu tố nguy cơ và phòng ngừa — https://www.who.int/news-room/fact-sheets/detail/cardiovascular-diseases-(cvds)
- CDC, các loại bệnh tim và yếu tố nguy cơ — https://www.cdc.gov/heart-disease/about/index.html
- NHLBI/NIH, chẩn đoán bệnh mạch vành và xét nghiệm — https://www.nhlbi.nih.gov/health/coronary-heart-disease/diagnosis
- NHS, dấu hiệu cảnh báo nhồi máu cơ tim và xử trí khẩn cấp — https://www.nhs.uk/conditions/heart-attack/

Tóm tắt bằng tiếng Việt theo từng chủ đề, không sao chép nguyên trang, không tạo trích dẫn giả. Ghi source_id, tổ chức, tên bài, URL, ngày truy cập thật, mục gốc, chủ đề và disease cho từng đoạn. Nếu không đọc được nguồn, báo rõ và bỏ qua nội dung chưa xác minh. Tách tài liệu mô tả dataset khỏi bằng chứng y khoa.

Mở rộng sources/source_manifest.json, knowledge_base/curated_chunks.json, build_kb.py, quy trình import và truy vấn Neo4j. Dùng ID riêng cho từng bệnh, giữ dữ liệu cũ, hỗ trợ chạy lại không nhân đôi hay xóa graph. Gắn nguồn cho từng quan hệ. Kiểm tra nhãn, chủ đề và câu lệnh hệ thống đang cố định cho tiểu đường trong agents/, rag/ và graph/.

Hỗ trợ disease = diabetes, heart hoặc both trong định tuyến và truy xuất. Lọc trước khi lấy top-k ở cả KB cục bộ và Neo4j. Cho phép câu hỏi liên bệnh và câu hỏi tiếp nối theo ngữ cảnh màn hình. Không mặc định mọi câu hỏi về đường huyết là tiểu đường nếu đang giải thích FastingBS trong biểu mẫu tim. Chỉ hiển thị nguồn thực sự hỗ trợ câu trả lời, có liên kết mở được. Không dùng kết quả mô hình làm nguồn y khoa.

Rà soát SafetyAgent và đường đi của /api/chat. Khi người dùng mô tả dấu hiệu cấp cứu tim đang xảy ra, ưu tiên hướng dẫn liên hệ cấp cứu địa phương ngay, không yêu cầu hoàn thành biểu mẫu hay chờ mô hình. Đường xử lý này phải hoạt động ngay cả khi KB không có kết quả hoặc LLM không khả dụng. Phân biệt câu hỏi kiến thức chung, câu phủ định và triệu chứng hiện tại. Không chẩn đoán, kê thuốc hoặc trấn an dựa vào điểm thấp.

## 4. Giao diện

Chỉnh templates/index.html, static/app.js và static/style.css theo thiết kế Đường Sáng hiện có. Mở rộng tiêu đề, breadcrumb và lời chào để bao quát cả hai bệnh. Giữ các liên kết cũ. Đổi nhãn dự đoán hiện tại thành “Dự đoán tiểu đường”, thêm “Dự đoán bệnh tim” tại #heart-prediction. Giữ sàng lọc FINDRISC riêng cho tiểu đường. Điều chỉnh thanh điều hướng di động để đủ chỗ cho 6 chức năng.

Chia biểu mẫu tim thành thông tin cơ bản, chỉ số lúc nghỉ và kết quả gắng sức. Hiển thị nhãn tiếng Việt, đơn vị đã xác minh và giải thích viết tắt. Dropdown phải có mục “Chọn”, không tự điền kết quả xét nghiệm. Hỗ trợ bàn phím, focus, lỗi tại trường, trạng thái đang xử lý, chống gửi lặp và nút nhập lại. Xóa hoặc đánh dấu kết quả cũ khi dữ liệu thay đổi.

Kết quả gồm điểm mô hình cho HeartDisease=1, nhãn dự đoán theo dataset, giới hạn sử dụng và phần thu gọn chi tiết mô hình. Không ghi “Bạn mắc bệnh”, “Bạn khỏe mạnh”, “độ tin cậy” hoặc “xác suất mắc bệnh cá nhân”. Thêm tài liệu có nguồn và nút “Hỏi về chỉ số này” dẫn đến chat theo chủ đề tim. Không tự chuyển số liệu sức khỏe cá nhân vào chat, URL hay localStorage. Thêm bộ lọc bệnh trong thư viện, giữ tìm kiếm không dấu và hỗ trợ trạng thái không có dữ liệu.

## 5. Kiểm thử và bàn giao

- Chạy bộ kiểm thử trước và sau. Xác minh hai kiểm thử cũ đang giả định chỉ có 5 nguồn và sàng lọc bị tắt. Nếu đã lỗi thời, thay bằng kiểm thử hợp đồng thực tế có giải thích, giữ kiểm tra tính duy nhất, nguồn bắt buộc và cảnh báo an toàn.
- Test API với mẫu hợp lệ, Oldpeak âm, FastingBS=0, trường thiếu, số không hữu hạn, mã sai, nhãn bị gửi kèm và thiếu artifact. So sánh điểm API với pipeline thật. Test truy xuất riêng từng bệnh, câu hỏi liên bệnh, cấp cứu, offline và trích dẫn. Chạy hồi quy toàn bộ luồng tiểu đường.
- Kiểm tra trình duyệt tại 1920, 1440, 1366, 768 và 390px. Chụp ảnh biểu mẫu, kết quả và chat có nguồn. Phân biệt rõ kiểm thử thật với mô phỏng.
- Cập nhật README, requirements nếu cần, hướng dẫn huấn luyện, xây KB, nhập Neo4j, chạy Flask và ví dụ JSON. Báo cáo file đã thay đổi, chỉ số đo thực tế, lỗi còn tồn tại và giới hạn. Không tuyên bố sẵn sàng sử dụng lâm sàng.
- Trực tiếp thực hiện các bước trên khi nhận prompt này. Không dừng ở đề xuất kiến trúc.