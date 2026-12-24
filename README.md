# Đường Sáng · Tiểu đường và bệnh tim

Ứng dụng Flask có 5 tác tử hỏi đáp và 2 tác tử dự đoán độc lập. Dùng cho học tập, chưa được xác nhận lâm sàng hoặc đánh giá đại diện cho người Việt Nam.

## Các agent

1. `SafetyAgent`: nhận diện yêu cầu chẩn đoán và dấu hiệu cần trợ giúp khẩn cấp.
2. `QueryAgent`: phân loại chủ đề câu hỏi để điều hướng retrieval.
3. `RetrievalAgent`: tìm chunk từ Neo4j; dùng KB cục bộ nếu Neo4j chưa chạy.
4. `GraphAgent`: bổ sung quan hệ y khoa từ Knowledge Graph khi Neo4j sẵn sàng.
5. `ResponseAgent`: tổng hợp ngữ cảnh có nguồn bằng Ollama; nếu LLM vắng mặt, trả tóm tắt từ KB và nguồn.

Luồng: câu hỏi → safety/router → retrieval từ KB → graph lookup → tổng hợp grounded answer và citations. UI hiển thị trace của từng agent trong từng lượt.

Để giảm độ trễ, KB cục bộ được nạp cache; Neo4j dùng một driver dùng lại và circuit breaker 30 giây khi kết nối lỗi; Ollama có timeout kết nối riêng và tạm ngưng thử lại sau lỗi. Mặc định Ollama chờ tối đa 20 giây cho phần sinh câu trả lời (`OLLAMA_TIMEOUT_SECONDS` trong `.env`), sau đó dùng KB dự phòng. Trace từng agent hiển thị thời gian chạy để dễ tìm nút thắt.

## Chạy không cần Docker/Neo4j

Windows PowerShell:

```powershell
cd D:\A_05_LuyenHT_521\KB_RAG
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
python app.py
```

Mở `http://localhost:8000`. KB cục bộ có 17 đoạn y khoa, 3 đoạn mô tả heart.csv và 769 đoạn về dữ liệu tiểu đường. Để bật LLM, cài Ollama, chạy `ollama pull llama3.2`, giữ Ollama chạy ở `http://localhost:11434`. Nếu không bật Ollama, chatbot dùng câu trả lời trích xuất trực tiếp từ KB. Neo4j cũng là tùy chọn cho chế độ local KB.



## Phân loại bệnh tim

Sau khi cài thư viện, chạy các lệnh sau ở thư mục gốc trong môi trường ảo. Chỉ nạp các file joblib do chính dự án tạo. Nếu thay đổi phiên bản thư viện, hãy huấn luyện lại và khởi động lại Flask.

```powershell
python scripts/train_heart_model.py
python knowledge_base/build_kb.py
# Khi đã có Neo4j và cấu hình .env
python knowledge_base/import_kb.py
python app.py
```

Mở [biểu mẫu tim](http://localhost:8000/#heart-prediction). Xem thông tin CSV ở `GET /api/dataset/heart` và trạng thái tại `GET /api/status` trong `heart_prediction`. Ví dụ `POST /api/predict/heart` với dòng đầu của CSV

```json
{"Age":40,"Sex":"M","ChestPainType":"ATA","RestingBP":140,"Cholesterol":289,"FastingBS":0,"RestingECG":"Normal","MaxHR":172,"ExerciseAngina":"N","Oldpeak":0,"ST_Slope":"Up"}
```

API trả điểm lớp 1 trong [0,1], nhãn tại ngưỡng 0,5, chỉ số kiểm thử, nguồn giải thích và cảnh báo. HTTP 400 trả lỗi từng trường, HTTP 503 khi không nạp được mô hình. Không gửi HeartDisease. Tất cả trường bắt buộc. Khoảng nhập là miền quan sát hợp lệ trong CSV. Không tự suy ra ECG hay số liệu gắng sức.

### Dữ liệu và giới hạn

Đã so sánh nội dung 918 dòng với [bản fedesoriano trên Kaggle](https://www.kaggle.com/datasets/fedesoriano/heart-failure-prediction) ngày 24/12/2026. Bộ dữ liệu gộp Cleveland, Hungarian, Switzerland, Long Beach VA và Statlog. Kaggle ghi “Database: Open Database, Contents: © Original Authors”. Kiểm tra quyền nội dung gốc trước khi phân phối. HeartDisease là nhãn nhị phân 1 (bệnh tim) và 0 (bình thường theo nhãn gốc), không phản ánh biến cố tương lai. Không xác minh được tiêu chí gán nhãn đồng nhất cho từng đoàn hệ. RestingBP dùng mmHg, FastingBS bằng 1 khi đường huyết lúc đói trên 120 mg/dL. Kaggle ghi đơn vị Cholesterol là “mm/dl”, chưa đủ cơ sở để quy đổi. Dùng số gốc của CSV. Oldpeak có thể âm, tài liệu không xác định rõ đơn vị.

Không có dòng trùng hoặc ô trống. Có 508 nhãn 1 và 410 nhãn 0. Giả định 172 số 0 Cholesterol và 1 số 0 RestingBP là thiếu khi huấn luyện. Điền trung vị trong từng fold. Giữ số 0 hợp lệ ở các trường khác. Không nhận giá trị thiếu ở API. Không loại các cực trị còn lại. Đánh giá độ nhạy của giả định trên train cho ROC-AUC 0,922 khi điền trung vị và 0,925 khi giữ số 0. Khác biệt nhỏ này chưa chứng minh phương án nào tốt hơn.

Chia phân tầng 734/184, seed 42. So sánh ROC-AUC trung bình 5 fold trên train với ngưỡng phân loại cố định 0,5. LogisticRegression đạt 0,922 và MLPClassifier đạt 0,837. Chỉ đánh giá mô hình đã chọn trên 184 dòng giữ lại. ROC-AUC 0,933, balanced accuracy 0,883, precision 0,886, recall 0,912, specificity 0,854, F1 0,899. Ma trận nhầm lẫn theo hàng thực tế, cột dự đoán, thứ tự 0/1 là [[70,12],[9,93]]. Xem `models/heart_metrics.json` và `models/heart_model.joblib`. Chia ngẫu nhiên trên dữ liệu gộp không đánh giá được khả năng áp dụng sang bệnh viện khác.

### KB tim mạch

[WHO](https://www.who.int/news-room/fact-sheets/detail/cardiovascular-diseases-%28cvds%29) cung cấp thông tin phòng ngừa, [CDC](https://www.cdc.gov/heart-disease/about/index.html) về yếu tố nguy cơ, [NHLBI](https://www.nhlbi.nih.gov/health/coronary-heart-disease/diagnosis) về xét nghiệm và [NHS](https://www.nhs.uk/conditions/heart-attack/) về dấu hiệu cấp cứu. Đây là tài liệu giáo dục độc lập với dữ liệu huấn luyện.

`POST /api/chat` nhận ví dụ `{"question":"ECG là gì?","disease":"heart"}`. Chủ đề tùy chọn là heart, diabetes hoặc both. Chat lưu chủ đề trên trang, không chuyển chỉ số biểu mẫu. Các câu hỏi rõ bệnh được định tuyến theo nội dung. Truy xuất giới hạn theo bệnh trước khi xếp hạng, dùng KB cục bộ khi Neo4j không có kết quả. Cảnh báo khẩn cấp theo quy tắc chạy trước truy xuất và LLM. Quy tắc có thể bỏ sót hoặc hiểu sai ngữ cảnh, không dùng cho phân loại cấp cứu thực tế.

Để chạy toàn bộ kiểm thử, cần cả hai artifact. Nếu thiếu, chạy hai script huấn luyện trước. Kiểm thử nguồn kiểm tra ID bắt buộc và URL không trùng thay vì cố định 5 nguồn. Kiểm thử sàng lọc kiểm tra ModAsian FINDRISC đã bật và cảnh báo không chẩn đoán.

## PredictionAgent (Deep Learning)

Cài dependency ML và huấn luyện mô hình từ CSV:

```powershell
python -m pip install -r requirements.txt
python scripts/train_dl_model.py
python app.py
```

Mô hình MLP được lưu tại `models/diabetes_mlp.joblib`; kết quả đánh giá holdout ở `models/diabetes_mlp_metrics.json`. Form riêng ở mục “Dự đoán tiểu đường” gọi `POST /api/predict` và dùng đúng tám feature trong CSV. Số phần trăm là đầu ra cho nhãn `Outcome`, không được hiệu chỉnh thành xác suất nguy cơ cá nhân và không dùng để chẩn đoán.

## Neo4j và file Cypher

`knowledge_base/kb.cypher` tạo Source, Document, KnowledgeChunk, Topic và MedicalEntity (Disease, Symptom, RiskFactor, MedicalTest, Complication, Prevention), cùng quan hệ có `source_id`/`source_url`. Lệnh tạo lại file:

```powershell
python knowledge_base/build_kb.py

```

Muốn dùng Neo4j:

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
# Đảm bảo NEO4J_URI=bolt://localhost:7687 và đặt mật khẩu tương ứng
python -m pip install neo4j
python knowledge_base/import_kb.py
```

Hoặc mở Neo4j Browser, chọn đúng database và chạy nội dung file `knowledge_base/kb.cypher`. Kiểm tra:

```cypher
MATCH (n) RETURN labels(n) AS labels, count(*) AS count ORDER BY labels;
MATCH ()-[r]->() RETURN type(r) AS relationship, count(*) AS count ORDER BY relationship;
MATCH (c:KnowledgeChunk)-[:REFERENCES]->(s:Source) RETURN c.title, s.name, s.url LIMIT 20;
```



## Dataset CSV trong KB

File `diabetes_practice.csv` được nạp bằng:

```powershell
python knowledge_base/import_dataset.py
python knowledge_base/build_kb.py
```

Importer kiểm tra schema, giữ 768 bản ghi thành các chunk riêng trong `knowledge_base/dataset_chunks.json`, đồng thời tạo một chunk tổng quan với phân bố Outcome và số giá trị 0 trong các cột đo lường. Các bản ghi gốc không bị sửa hay tự động loại bỏ. Hỏi chatbot về “dataset”, “CSV”, “Pima”, “Outcome” hoặc “bản ghi” để truy xuất các hàng; câu hỏi sức khỏe thông thường không đưa hàng thô vào ngữ cảnh. Endpoint `/api/dataset` trả metadata và thống kê, không trả nguyên dữ liệu hàng.

Nếu Neo4j đang dùng, chạy `python knowledge_base/import_kb.py` sau khi tạo Cypher để nạp dataset vào graph. Neo4j sẽ có thêm 769 KnowledgeChunk. Dataset dạng Pima thường có 0 làm dấu hiệu giá trị đo không có ở một số cột (Glucose, BloodPressure, SkinThickness, Insulin, BMI); importer giữ nguyên số 0 và ghi số lượng trong chunk tổng quan để tránh tự suy diễn.

Dataset này dùng cho phân tích/thực hành, không phải bằng chứng y khoa hoặc hướng dẫn điều trị. Nó không được dùng để thay thế chẩn đoán hay làm tỷ lệ nguy cơ cá nhân cho người Việt Nam.

## Docker (tùy chọn)

Cài Docker Desktop trước, sau đó:

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
docker compose up --build
```

Web `http://localhost:8000`; Neo4j Browser `http://localhost:7474`. Cấu hình dev mặc định không dành cho máy chủ công khai; đổi mật khẩu trước khi chia sẻ.

## Thu thập và cập nhật nguồn

Các nguồn y khoa và ngày truy cập được ghi trong `sources/source_manifest.json`. Nội dung KB là paraphrase tiếng Việt có gắn source id/URL, không sao chép toàn bài. Có thể chạy `python data_collection/extract_content.py` để lưu bản trích xuất từng trang trong `sources/extracted_documents/`; kết quả lỗi được ghi rõ là failed. Hãy rà soát bản trích xuất và cập nhật chunks thủ công trước khi phát hành KB.

1. WHO — Diabetes: https://www.who.int/news-room/fact-sheets/detail/diabetes
2. NIDDK — Symptoms & Causes of Diabetes: https://www.niddk.nih.gov/health-information/diabetes/overview/symptoms-causes.
3. NIDDK — Diabetes Tests & Diagnosis: https://www.niddk.nih.gov/health-information/diabetes/overview/tests-diagnosis?dkrd=www2.niddk.nih.gov
4. CDC — Diabetes Risk Factors: https://www.cdc.gov/diabetes/risk-factors/index.html
5. NHS — Diabetes: https://www.nhs.uk/conditions/diabetes/

## Cấu trúc chính

```text
agents/             5 tác tử hỏi đáp + 2 tác tử dự đoán + orchestrator
knowledge_base/     curated chunks, Cypher generator, importer
graph/              Neo4j queries, search and graph lookup
rag/                retrieval, context and LLM generation
sources/             five-source manifest and extracted pages
screening/           safe non-diagnostic screening notice
templates/ static/   Vietnamese web interface and agent trace
tests/               source, KB, retrieval, safety and multi-agent checks
```

## Kiểm tra

```powershell
python -m unittest discover -s tests -v
```
