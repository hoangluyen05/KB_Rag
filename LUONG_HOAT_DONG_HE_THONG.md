# Luồng hoạt động của Đường Sáng

Tài liệu mô tả phiên bản KB_RAG ngày 24/12/2026. Đọc mục 1 để nắm tổng thể, mục 2–5 để theo dõi một yêu cầu từ giao diện đến kết quả, mục 6–8 để vận hành và xử lý lỗi.

> **Ba loại kết quả có ý nghĩa khác nhau.** Chỉ chức năng sàng lọc trả mức nguy cơ tham khảo trong 10 năm. Hai mô hình phân loại trả điểm cho nhãn trong từng bộ dữ liệu. Chatbot giải thích kiến thức có nguồn. Không dùng các kết quả này để chẩn đoán hoặc quyết định điều trị.

## 1. Kiến trúc tổng thể

```mermaid
flowchart TD
    U["Người dùng"] --> UI["Trang chủ và các màn hình chức năng"]
    UI --> F["Flask · app.py"]
    F --> S["Sàng lọc ModAsian FINDRISC"]
    F --> O["MultiAgentOrchestrator"]
    F --> R["Thư viện, trạng thái, dữ liệu và đồ thị"]
    O --> D["PredictionAgent"]
    O --> H["HeartPredictionAgent"]
    O --> C["Hỏi đáp qua 5 tác tử"]
    D --> M1["diabetes_mlp.joblib"]
    H --> M2["heart_model.joblib"]
    H -->|Bổ sung tài liệu sau khi tính điểm| KB["KB cục bộ"]
    C --> KB
    C --> G["Neo4j"]
    C -->|Khi có ngữ cảnh| L["Ollama"]
    R --> G
    R --> KB
    R --> T["Danh mục nguồn và dữ liệu cục bộ"]
```

[app.py](app.py) tạo một đối tượng `Neo4jStore` và một [bộ điều phối](agents/orchestrator.py) khi Flask khởi động. Bộ điều phối có bảy tác tử. Mỗi yêu cầu chỉ gọi các tác tử cần cho chức năng đó. Sàng lọc gọi trực tiếp hàm tính điểm. Huấn luyện và nhập dữ liệu diễn ra riêng, trước khi phục vụ người dùng.

## 2. Từ trang chủ đến chức năng

1. Trình duyệt gọi `GET /`. Flask dựng [index.html](templates/index.html) bằng Jinja2, ghép [trang chủ](templates/home.html), [biểu mẫu tim](templates/heart.html) và các màn hình còn lại.
2. [app.js](static/app.js) đọc phần URL sau dấu `#`, hiện màn hình tương ứng, cập nhật tiêu đề và thanh điều hướng. Trang chủ ẩn sidebar. Các chức năng dùng chung sidebar.
3. Hai yêu cầu `GET /api/status` và `GET /api/sources` chạy khi tải trang. Trạng thái cung cấp số nguồn, số đoạn kiến thức, kết nối Neo4j, cấu hình Ollama và khả năng nạp mô hình tim. Danh mục nguồn phục vụ cả trang chủ và thư viện.
4. Đổi màn hình chỉ ẩn hoặc hiện các phần tử trên trang. Do đó dữ liệu đang nhập còn nguyên khi chuyển qua lại. Tải lại trang mở đúng địa chỉ hiện tại nhưng ứng dụng không chủ động khôi phục bản nháp hay lịch sử chat.

| Điểm vào | Hành động tiếp theo |
|---|---|
| `/`, `#home` | Hiện trang chủ. Nút bắt đầu cuộn tới `#tools`. |
| `#lookup` | Nhập câu hỏi hoặc chọn gợi ý. [home.js](static/home.js) mở `#chat`, bật tự nhận diện chủ đề và gửi qua biểu mẫu chat hiện có. |
| `#references`, `#about` | Cuộn tới nguồn tham khảo hoặc giới thiệu. |
| `#screening` | Tính điểm sàng lọc tiểu đường type 2. |
| `#dl-prediction`, `#heart-prediction` | Nhập chỉ số và chạy đúng mô hình đã huấn luyện. |
| `#chat` | Đặt câu hỏi, xem nguồn, sao chép câu trả lời hoặc mở chi tiết xử lý. |
| `#library` | Lọc theo bệnh, tìm không dấu theo tổ chức, tên hoặc chủ đề ngay trên trình duyệt. |
| `#knowledge-graph` | Xem trạng thái, danh sách tác tử và mở bảng quan hệ để tải dữ liệu Neo4j. |

## 3. Ba luồng đánh giá sức khỏe

| Đặc điểm | Sàng lọc tiểu đường | Dự đoán tiểu đường | Dự đoán bệnh tim |
|---|---|---|---|
| Phương pháp | Quy tắc ModAsian FINDRISC | MLPClassifier | LogisticRegression trong bản đã lưu |
| Dữ liệu đầu vào | Thông tin cá nhân, thói quen, tiền sử | 8 biến của bộ Pima | 11 biến của heart.csv |
| Đầu ra chính | Điểm 0–26 và nhóm nguy cơ | Điểm `Outcome=1` theo phần trăm | Điểm `HeartDisease=1` từ 0 đến 1 và lớp 0/1 |
| Vai trò của KB | Liên kết nghiên cứu cố định | Không truy xuất KB | Bổ sung tài liệu sau khi có điểm |

### 3.1. Sàng lọc tiểu đường

Trình duyệt tính trước BMI khi thay đổi chiều cao hoặc cân nặng. Khi người dùng gửi biểu mẫu, trình duyệt chuyển bốn ô đánh dấu thành giá trị đúng/sai và gọi `POST /api/screening/assess`.

[assess_modasian()](screening/risk_assessment.py) kiểm tra tình trạng chẩn đoán, giới tính và giới hạn các số đo. Nếu người dùng khai đã được chẩn đoán, API trả HTTP 400 kèm giải thích. Với dữ liệu hợp lệ, máy chủ tự tính lại BMI từ kg và mét, rồi cộng điểm tuổi, BMI, vòng eo theo giới tính, vận động, ăn rau quả, dùng thuốc huyết áp, tiền sử đường huyết cao và tiền sử gia đình.

| Tổng điểm trong mã | Nhóm hiển thị |
|---|---|
| 0–6 | Rất thấp |
| 7–11 | Hơi tăng |
| 12–14 | Trung bình |
| 15–20 | Cao |
| 21–26 | Rất cao |

Máy chủ trả BMI, điểm, mức nguy cơ, ước tính tham khảo trong 10 năm, giới hạn, bước tiếp theo và liên kết nghiên cứu. Giao diện nhấn mạnh hai nhóm cao nhất.

### 3.2. Phân loại tiểu đường

`POST /api/predict` → `run_prediction()` → [PredictionAgent.run()](agents/prediction_agent.py).

1. Kiểm tra file mô hình và đọc đúng thứ tự `Pregnancies`, `Glucose`, `BloodPressure`, `SkinThickness`, `Insulin`, `BMI`, `DiabetesPedigreeFunction`, `Age`.
2. Kiểm tra kiểu số, tính hữu hạn và khoảng cho phép. Giá trị 0 ở glucose, huyết áp, nếp gấp da, insulin hoặc BMI được coi là thiếu.
3. Nạp pipeline từ `models/diabetes_mlp.joblib`. Pipeline điền trung vị đã học, chuẩn hóa và gọi `predict_proba`.
4. Đổi điểm lớp 1 sang phần trăm. Từ 50% trở lên, nhãn hiển thị là `Outcome=1`. Giao diện kèm lưu ý và số liệu kiểm thử nội bộ trong phần chi tiết.

### 3.3. Phân loại bệnh tim

`POST /api/predict/heart` → `run_heart_prediction()` → `HeartPredictionAgent.run()`.

```mermaid
sequenceDiagram
    participant UI as Biểu mẫu tim
    participant API as Flask
    participant O as Bộ điều phối
    participant H as HeartPredictionAgent
    participant KB as KB cục bộ
    UI->>API: POST /api/predict/heart
    API->>O: run_heart_prediction(payload)
    O->>H: Kiểm tra 11 trường
    alt Dữ liệu sai
        H-->>API: InvalidFields qua bộ điều phối
        API-->>UI: HTTP 400 và lỗi theo trường
    else Không nạp được mô hình
        H-->>API: Lỗi mô hình qua bộ điều phối
        API-->>UI: HTTP 503
    else Hợp lệ
        H-->>O: Điểm lớp 1, nhãn và chỉ số kiểm thử
        O->>KB: Tra cứu ECG và yếu tố nguy cơ
        KB-->>O: Nội dung và nguồn nếu có
        O-->>API: Kết quả kèm tài liệu
        API-->>UI: JSON
    end
```

[heart.js](static/heart.js) gửi các trường sau tới [HeartPredictionAgent](agents/heart_prediction_agent.py).

| Nhóm | Trường |
|---|---|
| Cá nhân | `Age`, `Sex` |
| Triệu chứng và lúc nghỉ | `ChestPainType`, `RestingBP`, `Cholesterol`, `FastingBS`, `RestingECG` |
| Gắng sức | `MaxHR`, `ExerciseAngina`, `Oldpeak`, `ST_Slope` |

API yêu cầu đủ trường, từ chối trường thừa kể cả nhãn `HeartDisease`. `Oldpeak` có thể âm và `FastingBS=0` hợp lệ. Không nhập 0 thay cho huyết áp hoặc cholesterol chưa biết. Đơn vị cholesterol trong tài liệu gốc chưa rõ nên giao diện yêu cầu dùng số gốc của CSV.

Tác tử nạp pipeline có bộ nhớ đệm theo đường dẫn và thời gian sửa file. Nó tìm vị trí lớp 1 trong `classes_`, lấy điểm và so với ngưỡng lưu trong mô hình, hiện là 0,5. Hai truy vấn KB dùng chủ đề cố định. Tài liệu giải thích kiến thức chung, không xác định nguyên nhân cho từng người. Nếu thiếu tài liệu, kết quả vẫn có thể hiển thị.

Sửa trường hoặc chọn **Nhập lại** sẽ xóa kết quả cũ. Nút **Hỏi về chỉ số này** mở chat theo chủ đề tim và gợi ý câu hỏi chung nếu ô chat trống. Người dùng tự quyết định gửi. Các số đo không tự đính kèm.

## 4. Luồng hỏi đáp có truy xuất kiến thức

```mermaid
flowchart TD
    A["POST /api/chat"] --> V{"Câu hỏi và chủ đề hợp lệ?"}
    V -->|Không| E["HTTP 400"]
    V -->|Có| S["SafetyAgent"]
    S -->|Phát hiện dấu hiệu khẩn cấp| U["Trả cảnh báo ngay"]
    S -->|Tiếp tục| Q["QueryAgent phân loại bệnh và chủ đề"]
    Q --> R["RetrievalAgent chọn đoạn kiến thức"]
    R --> G["GraphAgent bổ sung quan hệ cùng nguồn"]
    G --> P["ResponseAgent"]
    P --> K{"Có đoạn kiến thức?"}
    K -->|Không| N["Báo thiếu dữ liệu, nguồn rỗng"]
    K -->|Có| L{"Ollama trả lời được?"}
    L -->|Có| T["Câu trả lời tổng hợp"]
    L -->|Không| B["Trích nội dung KB kèm liên kết"]
    T --> UI["Hiển thị câu trả lời, nguồn và chi tiết xử lý"]
    B --> UI
```

Trang chủ và màn hình hỏi đáp cùng gửi `POST /api/chat`. Dưới đây là ví dụ khi người dùng chọn tự nhận diện chủ đề.

```json
{
  "question": "Tiểu đường ảnh hưởng đến tim mạch như thế nào?",
  "disease": null
}
```

1. [SafetyAgent](agents/safety_agent.py) chuẩn hóa tiếng Việt, dò dấu hiệu khẩn cấp và xét một số mẫu phủ định hoặc giả định. Nếu kích hoạt, bộ điều phối trả `urgent=true`, không chờ KB, Neo4j hoặc Ollama. Quy tắc từ khóa vẫn có thể nhận nhầm hoặc bỏ sót.
2. [QueryAgent](agents/query_agent.py) nhận ra cả hai bệnh trong ví dụ và chọn `both`. Nếu câu hỏi mới không chỉ rõ bệnh, tác tử dùng chủ đề gửi từ giao diện, mặc định là `diabetes`. Trình duyệt gửi câu hiện tại và chủ đề, không gửi toàn bộ lịch sử.
3. [RetrievalAgent](agents/retrieval_agent.py) tìm tối đa hai đoạn cho một bệnh hoặc một đoạn mỗi bệnh với `both`. Trong ví dụ, truy vấn tim được bổ sung cụm “nguy cơ bệnh tim”, truy vấn tiểu đường được bổ sung “biến chứng tim”. Mỗi nhánh ưu tiên Neo4j, sau đó dùng [KB cục bộ](rag/retrieval.py) nếu không có kết quả. Câu hỏi về dataset đi thẳng tới dữ liệu cục bộ. Việc xếp hạng dựa trên từ khóa và chủ đề.
4. [GraphAgent](agents/graph_agent.py) tìm quan hệ giữa các thực thể. Bộ điều phối chỉ giữ quan hệ có URL nguồn trùng với nguồn của đoạn đã truy xuất.
5. [ResponseAgent](agents/response_agent.py) gọi [generate()](rag/generation.py). Khi có tài liệu, hệ thống ghép câu hỏi, đoạn KB, quan hệ và chỉ dẫn an toàn làm ngữ cảnh cho Ollama. Khi thiếu tài liệu, API trả thông báo cùng danh sách nguồn rỗng.
6. Bộ điều phối loại URL nguồn trùng nhau. Phản hồi thông thường gồm `answer`, `sources`, `disease`, `llm_used`, `retrieval_backend`, `chunk_count` và `agent_trace`. Giao diện dùng Marked và DOMPurify để hiển thị Markdown đã lọc. Mở **Chi tiết xử lý** để xem trạng thái và thời gian từng tác tử.

## 5. Thư viện, trạng thái và đồ thị

| API đọc dữ liệu | Nội dung và thời điểm sử dụng |
|---|---|
| `GET /api/status` | Trạng thái hệ thống khi trang tải. `llm.configured` cho biết đã có cấu hình, chưa xác nhận Ollama phản hồi. `heart_prediction.ready` kiểm tra nạp mô hình tim. |
| `GET /api/sources` | Danh mục nguồn. Trang chủ gộp theo tổ chức, thư viện giữ từng tài liệu và hai bộ dữ liệu. |
| `GET /api/dataset` | Đọc phần tổng quan ở đầu `dataset_chunks.json`. Trả 404 nếu chưa tạo file. |
| `GET /api/dataset/heart` | Đọc và kiểm tra `heart.csv`, trả số dòng, cột, phân bố nhãn, số giá trị 0, nguồn và mã kiểm tra file. |
| `GET /api/screening` | Thông tin về thang điểm, phạm vi và nguồn nghiên cứu. |
| `GET /api/graph` | Khi mở bảng quan hệ, đọc tối đa 150 cạnh từ Neo4j. Giao diện phân trang 10 dòng. Đây là bản xem trước, không phải tổng số quan hệ. |

## 6. Chuẩn bị dữ liệu, KB và mô hình

```mermaid
flowchart LR
    A["Nguồn y khoa"] --> B["Trích xuất và rà soát thủ công"]
    B --> C["curated_chunks.json"]
    D["diabetes_practice.csv"] --> E["import_dataset.py"]
    E --> F["dataset_chunks.json"]
    S["source_manifest.json"] --> K["KB cục bộ"]
    C --> K
    F --> K
    K --> Y["build_kb.py tạo kb.cypher"]
    Y --> N["import_kb.py nhập Neo4j"]
    D --> T["train_dl_model.py"]
    T --> M["diabetes_mlp.joblib"]
    H["heart.csv"] --> U["train_heart_model.py"]
    U --> V["heart_model.joblib"]
```

### Kho kiến thức

- [Danh mục nguồn](sources/source_manifest.json) gắn mã nguồn với tổ chức, URL, ngày truy cập và bệnh. [Công cụ trích xuất](data_collection/extract_content.py) lưu văn bản để rà soát. Người biên soạn cập nhật [các đoạn kiến thức](knowledge_base/curated_chunks.json) sau khi kiểm tra nguồn.
- [import_dataset.py](knowledge_base/import_dataset.py) tạo một bản tổng quan và 768 đoạn theo bản ghi tiểu đường. Với tim, KB chứa ba đoạn mô tả dataset. API thống kê và script huấn luyện đọc trực tiếp 918 dòng từ CSV.
- Bản hiện tại có 11 mục nguồn và 789 đoạn, gồm 17 đoạn y khoa, 3 đoạn mô tả dữ liệu tim và 769 đoạn dữ liệu tiểu đường. Số này có thể thay đổi sau khi cập nhật.
- [build_kb.py](knowledge_base/build_kb.py) sinh ràng buộc duy nhất và các lệnh `MERGE` cho nguồn, tài liệu, đoạn, chủ đề, thực thể và quan hệ y khoa. [import_kb.py](knowledge_base/import_kb.py) dựng lại file Cypher, kiểm tra kết nối rồi nhập vào Neo4j. Chạy lại cùng dữ liệu tái sử dụng ID. Xóa một mục khỏi JSON không tự xóa nút cũ trong Neo4j.
- [Neo4jStore](graph/neo4j_connection.py) lọc theo bệnh trước khi xếp hạng. KB cục bộ được lưu trong bộ nhớ của tiến trình Flask. Sau khi đổi JSON, khởi động lại Flask và nhập lại graph nếu dùng Neo4j.

### Huấn luyện

| Bước | [Tiểu đường](scripts/train_dl_model.py) | [Bệnh tim](scripts/train_heart_model.py) |
|---|---|---|
| Chuẩn bị | Điền trung vị và chuẩn hóa 8 biến | Điền trung vị, chuẩn hóa biến số, mã hóa one-hot các trường phân loại |
| Chia dữ liệu | 614 dòng huấn luyện, 154 dòng kiểm thử | 734 dòng huấn luyện, 184 dòng kiểm thử |
| Chọn mô hình | Mạng MLP hai lớp ẩn 12 và 6 nút | So sánh LogisticRegression với MLPClassifier bằng ROC-AUC trung bình 5 phần trên tập huấn luyện |
| Lưu mô hình | Sau đánh giá, huấn luyện lại trên toàn bộ 768 dòng | Lưu chính pipeline đã đánh giá, không huấn luyện lại trên tập kiểm thử |
| Tệp kết quả | [diabetes_mlp_metrics.json](models/diabetes_mlp_metrics.json) | [heart_metrics.json](models/heart_metrics.json) |

Khi huấn luyện mô hình tim, script xem 172 giá trị cholesterol bằng 0 và một giá trị huyết áp lúc nghỉ bằng 0 là thiếu. Việc điền trung vị diễn ra trong từng phần huấn luyện. Các chỉ số kiểm thử nội bộ không xác nhận hiệu quả lâm sàng.

## 7. Khi có lỗi hoặc thiếu dịch vụ

| Tình huống | Hành vi cần quan sát |
|---|---|
| Dữ liệu nhập sai | HTTP 400 cho lỗi kiểm tra đầu vào. API tim trả thêm `errors` theo tên trường. |
| Thiếu file mô hình | API dự đoán tương ứng trả 503. Kiểm tra thư viện và chạy đúng script huấn luyện. |
| Neo4j ngoại tuyến | Hỏi đáp có thể dùng KB cục bộ. Bảng đồ thị báo chưa kết nối. Điểm mô hình vẫn tính được. |
| Ollama lỗi hoặc quá thời gian | Trả trích đoạn KB với `llm_used=false`. Tạm ngừng gọi lại trong 30 giây sau lỗi. |
| Không có đoạn phù hợp | Trả thông báo thiếu dữ liệu và `sources=[]`. Nhánh cấp cứu được ưu tiên trước bước này. |
| Không đọc được tài liệu bổ sung cho dự đoán tim | Với các lỗi đọc KB đã được xử lý, giữ nguyên điểm và hiển thị trạng thái thiếu tài liệu. |

**Phạm vi dữ liệu.** Biểu mẫu gửi chỉ số đến Flask qua JSON. Các tuyến dự đoán hiện không có bước lưu hồ sơ người dùng. Nếu người dùng tự nhập thông tin cá nhân trong chat, phần văn bản đó có thể được chuyển đến máy chủ Ollama đã cấu hình. Cần kiểm tra cấu hình dịch vụ và nhật ký khi triển khai.

## 8. Chạy và kiểm tra

Từ thư mục gốc trong môi trường Python đã kích hoạt, dùng các lệnh sau theo nhu cầu. Chỉ chạy lại bước huấn luyện khi cần tạo hoặc thay thế mô hình. Xem [README](README.md) để cài đặt và cấu hình môi trường.

```powershell
# Chuẩn bị dữ liệu và mô hình khi cần
python knowledge_base/import_dataset.py
python scripts/train_dl_model.py
python scripts/train_heart_model.py

# Tạo Cypher cục bộ
python knowledge_base/build_kb.py

# Chỉ thực hiện khi đã cấu hình đúng Neo4j đích
python knowledge_base/import_kb.py

# Kiểm thử và chạy ứng dụng
python -m unittest discover -s tests -v
python app.py
```

Mặc định `python app.py` phục vụ tại `http://localhost:8000`. Cổng có thể khác khi chạy bằng Flask CLI. Các biến cấu hình chính nằm trong [config.py](config.py). Không đưa mật khẩu trong `.env` vào tài liệu hoặc ảnh chụp.

**Kiểm tra nhanh trên giao diện**

1. Mở trang chủ, chọn một câu hỏi liên bệnh và xem nguồn trong chat.
2. Vào sàng lọc, kiểm tra BMI xem trước và kết quả sau khi gửi.
3. Mở từng mô hình với dữ liệu thực hành và đối chiếu tên nhãn, thang điểm, phần chi tiết.
4. Tại kết quả tim, chọn **Hỏi về chỉ số này** và xác nhận khung chat không kèm số đo.
5. Lọc thư viện theo từng bệnh, mở một liên kết nguồn rồi kiểm tra trạng thái Neo4j trong màn hình đồ thị.
