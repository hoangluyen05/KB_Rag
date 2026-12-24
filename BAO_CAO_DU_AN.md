# BÁO CÁO DỰ ÁN

## Hệ thống đa agent hỗ trợ tra cứu kiến thức về bệnh tiểu đường bằng Knowledge Base, Knowledge Graph và RAG

**Sinh viên:** …………………………………  
**Mã sinh viên:** ……………………………  
**Lớp:** …………………………………………  
**Giảng viên hướng dẫn:** ……………………  
**Ngày thực hiện:** ……………………………

---

## Tóm tắt

Dự án xây dựng ứng dụng web tiếng Việt để tra cứu kiến thức giáo dục sức khỏe về bệnh tiểu đường. Hệ thống tổ chức tri thức trong Knowledge Base (KB), mô hình hóa thực thể và quan hệ trong Knowledge Graph (KG) bằng Neo4j, sau đó sử dụng Retrieval-Augmented Generation (RAG) để tìm thông tin liên quan và tạo câu trả lời có nguồn tham khảo. Quy trình xử lý câu hỏi được chia cho năm agent chuyên trách: kiểm tra an toàn, phân loại câu hỏi, truy xuất KB, tra cứu KG và tổng hợp câu trả lời.

Ứng dụng không chẩn đoán, không kê đơn và không thay thế tư vấn của nhân viên y tế. Khi Neo4j hoặc Ollama không hoạt động, hệ thống có thể quay về KB cục bộ để trả nội dung đã biên soạn kèm nguồn.

## 1. Giới thiệu

### 1.1. Bối cảnh

Thông tin về tiểu đường nằm rải rác ở nhiều tài liệu. Người dùng cần cách hỏi đáp dễ sử dụng và có thể kiểm tra câu trả lời đến từ nguồn nào. KB lưu nội dung có cấu trúc và nguồn gốc; KG thể hiện mối quan hệ giữa bệnh, triệu chứng, yếu tố nguy cơ, xét nghiệm và biến chứng; RAG tạo câu trả lời dựa trên tri thức đã truy xuất.

### 1.2. Mục tiêu

- Xây dựng ứng dụng web hỏi đáp tiếng Việt về kiến thức tiểu đường.
- Chuẩn hóa nội dung từ đúng năm tài liệu y tế chính thức.
- Lưu tri thức theo chunk có ID và liên kết đến nguồn.
- Tạo Cypher có thể import vào Neo4j.
- Xây dựng pipeline đa agent và RAG, hiển thị nguồn tham khảo.
- Không dùng CSV, Pima Indians Diabetes Database hoặc công thức chấm điểm nguy cơ chưa được kiểm chứng.

### 1.3. Phạm vi

Ứng dụng hỗ trợ tra cứu tổng quan, loại bệnh, triệu chứng, yếu tố nguy cơ, xét nghiệm, biến chứng và phòng ngừa. Mục sàng lọc hiện giải thích giới hạn y khoa và hướng người dùng đến nhân viên y tế; hệ thống chưa chấm điểm nguy cơ cá nhân.

## 2. Nguồn tri thức

Năm trang sau được kiểm tra và ghi trong `sources/source_manifest.json` ngày **26/11/2026**. KB lưu nội dung tóm tắt/paraphrase tiếng Việt, không sao chép nguyên văn toàn bộ tài liệu.

| Mã nguồn | Tổ chức | Tài liệu | Chủ đề chính |
|---|---|---|---|
| `WHO_DIABETES` | World Health Organization (WHO) | [Diabetes](https://www.who.int/news-room/fact-sheets/detail/diabetes) | Tổng quan, loại bệnh, triệu chứng, biến chứng, phòng ngừa |
| `NIDDK_SYMPTOMS` | National Institute of Diabetes and Digestive and Kidney Diseases (NIDDK) | [Symptoms & Causes of Diabetes](https://www.niddk.nih.gov/health-information/diabetes/overview/symptoms-causes.) | Triệu chứng, nguyên nhân, yếu tố nguy cơ, dấu hiệu cấp cứu |
| `NIDDK_TESTS` | NIDDK | [Diabetes Tests & Diagnosis](https://www.niddk.nih.gov/health-information/diabetes/overview/tests-diagnosis?dkrd=www2.niddk.nih.gov) | Xét nghiệm và nguyên tắc chẩn đoán |
| `CDC_RISK` | Centers for Disease Control and Prevention (CDC) | [Diabetes Risk Factors](https://www.cdc.gov/diabetes/risk-factors/index.html) | Yếu tố nguy cơ và giảm nguy cơ |
| `NHS_DIABETES` | National Health Service (NHS) | [Diabetes](https://www.nhs.uk/conditions/diabetes/) | Loại bệnh, triệu chứng, điều trị, biến chứng |

Khuyến nghị hoặc ngưỡng trong nguồn có thể phụ thuộc vào hướng dẫn của từng quốc gia. Người đọc có thể mở tài liệu gốc từ từng câu trả lời.

## 3. Kiến trúc tổng thể

```mermaid
flowchart LR
    U[Người dùng] --> W[Web Flask]
    W --> O[Multi-Agent Orchestrator]
    O --> S[SafetyAgent]
    O --> Q[QueryAgent]
    O --> R[RetrievalAgent]
    O --> G[GraphAgent]
    O --> A[ResponseAgent]
    R -->|Ưu tiên| N[(Neo4j KB/KG)]
    R -->|Dự phòng| L[KB cục bộ JSON]
    G --> N
    R --> C[Context RAG]
    G --> C
    C --> A
    A -->|Nếu sẵn sàng| M[Ollama LLM]
    A -->|Nếu không sẵn sàng| F[Câu trả lời từ KB]
    A --> W
```

| Thành phần | Công nghệ |
|---|---|
| Backend/API | Python, Flask |
| Knowledge Graph | Neo4j, Cypher |
| Knowledge Base | JSON chunks; có thể nạp vào Neo4j |
| Retrieval | Matching từ khóa cục bộ và tìm kiếm Neo4j |
| Generation | Ollama tùy chọn; có trả lời dự phòng từ KB |
| Frontend | HTML, CSS, JavaScript |
| Triển khai | Python local hoặc Docker Compose |

## 4. Thiết kế hệ đa agent

Các agent được điều phối tuần tự bởi `MultiAgentOrchestrator` trong thư mục `agents/`.

| Agent | Nhiệm vụ | Đầu ra |
|---|---|---|
| `SafetyAgent` | Nhận diện yêu cầu chẩn đoán và một số dấu hiệu cấp cứu | Hướng dẫn an toàn cho bước trả lời |
| `QueryAgent` | Phân loại câu hỏi theo triệu chứng, nguy cơ, xét nghiệm, phòng ngừa, biến chứng hoặc loại bệnh | Chủ đề ưu tiên cho truy xuất |
| `RetrievalAgent` | Tìm chunk phù hợp từ Neo4j; nếu không có thì dùng KB cục bộ | Chunks có nội dung và metadata nguồn |
| `GraphAgent` | Tra cứu thực thể và quan hệ khi Neo4j khả dụng | Các dữ kiện graph liên quan |
| `ResponseAgent` | Tổng hợp câu trả lời dựa trên context; gọi Ollama nếu sẵn sàng | Câu trả lời, nguồn và trạng thái LLM |

Giao diện hiển thị trace và thời gian xử lý của từng agent. Agent kiểm tra, phân loại và truy xuất dùng logic Python; Ollama được gọi ở bước tổng hợp, không phải mỗi agent chạy một LLM riêng.

## 5. Knowledge Base và Knowledge Graph

### 5.1. Knowledge Base

Dữ liệu được lưu trong `knowledge_base/curated_chunks.json`. Mỗi chunk có `id`, `source_id`, `category`, `title` và `content`. Khi truy xuất, metadata về tổ chức, tiêu đề tài liệu và URL gốc được bổ sung từ manifest. Phiên bản hiện tại có **11 chunk**.

### 5.2. Knowledge Graph

`knowledge_base/build_kb.py` sinh `knowledge_base/kb.cypher`, gồm:

- Node `Source`, `Document`, `KnowledgeChunk` và `Topic`.
- Thực thể `MedicalEntity` với các loại `Disease`, `Symptom`, `RiskFactor`, `MedicalTest`, `Complication`, `Prevention`.
- Quan hệ nguồn/tài liệu: `PUBLISHED_BY`, `REFERENCES`, `PART_OF`, `ABOUT`.
- Quan hệ tri thức: `HAS_TYPE`, `HAS_SYMPTOM`, `HAS_RISK_FACTOR`, `ASSESSED_BY`, `MAY_CAUSE_COMPLICATION`, `RISK_REDUCED_BY` và các quan hệ liên quan.

Các quan hệ có `source_id` và `source_url` để giữ provenance. ID quan trọng có unique constraint; các node/quan hệ dùng `MERGE` để hỗ trợ import lặp lại.

## 6. Quy trình RAG

1. Người dùng nhập câu hỏi.
2. `SafetyAgent` kiểm tra yêu cầu chẩn đoán và tín hiệu khẩn cấp.
3. `QueryAgent` phân loại chủ đề.
4. `RetrievalAgent` lấy tối đa năm chunk từ Neo4j hoặc KB cục bộ.
5. `GraphAgent` tra cứu thực thể và quan hệ nếu Neo4j hoạt động.
6. Hệ thống tạo context từ chunk và dữ kiện graph có nguồn.
7. `ResponseAgent` gọi Ollama để sinh câu trả lời. Nếu Ollama không sẵn sàng, ứng dụng trả tóm tắt từ KB.
8. Giao diện hiển thị câu trả lời, nguồn và trace agent.

Retrieval hiện dùng matching từ khóa, chưa dùng embedding hoặc vector index. Cách này giữ demo gọn và không cần tải model embedding.

## 7. Giao diện và chức năng

- Dashboard hiển thị số nguồn, số chunk và trạng thái Neo4j/LLM.
- Chatbot hỏi đáp tiếng Việt, có citations và trace đa agent.
- Danh sách năm nguồn kèm liên kết tài liệu gốc.
- Endpoint `/api/graph` để xem dữ liệu graph.
- Mục sàng lọc nêu rõ hệ thống không tự chấm điểm hoặc chẩn đoán.
- Chatbox được mở rộng để dễ đọc các câu trả lời dài.

## 8. Cài đặt và chạy

### Chạy cục bộ trên Windows

```powershell
cd D:\A_05_LuyenHT_521\KB_RAG
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python app.py
```

Mở `http://localhost:8000`. Nếu `.venv` và dependencies đã được cài, bỏ qua các bước tạo môi trường và cài thư viện.

### Bật Ollama (tùy chọn)

Cài và chạy Ollama, sau đó tải model:

```powershell
ollama pull llama3.2
```

Đặt `OLLAMA_BASE_URL=http://localhost:11434` trong `.env`. Khi Ollama chưa chạy, ứng dụng vẫn trả nội dung từ KB.

### Import vào Neo4j

Khởi động Neo4j, cấu hình `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD` trong `.env`, sau đó:

```powershell
python knowledge_base/build_kb.py
Copy-Item knowledge_base\kb.cypher C:\db_diabet.cypher
python knowledge_base/import_kb.py
```

Hoặc mở Neo4j Browser và chạy nội dung `knowledge_base/kb.cypher`. File gốc vẫn nằm trong workspace; copy sang `C:\db_diabet.cypher` là tùy chọn.

### Docker (tùy chọn)

Cài Docker Desktop trước, rồi chạy:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Web: `http://localhost:8000`. Neo4j Browser: `http://localhost:7474`.

## 9. Kiểm thử

Chạy:

```powershell
python -m unittest discover -s tests -v
```

Bộ kiểm tra xác nhận đúng năm URL riêng, sinh Cypher từ chunk, retrieval giữ source ID, ứng dụng không tự chấm điểm/chẩn đoán và pipeline đa agent trả nguồn khi Neo4j/LLM offline. Kiểm tra offline không thay thế việc xác minh import trên Neo4j server thật.

## 10. Kết quả và giới hạn

### Kết quả

- Ứng dụng web Flask tiếng Việt.
- Năm nguồn y khoa chính thức và 11 chunk tri thức có nguồn.
- File Cypher tạo KB/KG, có quan hệ nguồn gốc.
- Pipeline năm agent phối hợp với RAG và citations.
- Fallback KB cục bộ khi Neo4j/Ollama không sẵn sàng.
- Không sử dụng CSV hoặc Pima dataset.

### Giới hạn

- Tìm kiếm từ khóa có thể bỏ sót từ đồng nghĩa hoặc câu hỏi diễn đạt khác.
- Chưa có embedding/vector search.
- Chất lượng câu trả lời tổng hợp phụ thuộc model Ollama; fallback là nội dung KB, không phải LLM generation.
- Chưa xác minh kết nối và import trên Neo4j server thật.
- Nội dung y khoa có thể thay đổi; cần rà soát lại nguồn định kỳ.
- Đây không phải công cụ chẩn đoán hoặc thiết bị y tế.

## 11. Hướng phát triển

- Bổ sung retrieval lai: từ khóa, embedding và Neo4j vector index.
- Đánh giá retrieval và grounding bằng bộ câu hỏi được chuyên gia rà soát.
- Trực quan hóa graph node/relationship trên giao diện.
- Thiết lập quy trình định kỳ kiểm tra và cập nhật nguồn.
- Chỉ thêm thang sàng lọc sau khi xác minh công cụ, đối tượng, cách tính và ngưỡng áp dụng.

## 12. Tài liệu tham khảo

1. WHO. *Diabetes*. https://www.who.int/news-room/fact-sheets/detail/diabetes
2. NIDDK. *Symptoms & Causes of Diabetes*. https://www.niddk.nih.gov/health-information/diabetes/overview/symptoms-causes.
3. NIDDK. *Diabetes Tests & Diagnosis*. https://www.niddk.nih.gov/health-information/diabetes/overview/tests-diagnosis?dkrd=www2.niddk.nih.gov
4. CDC. *Diabetes Risk Factors*. https://www.cdc.gov/diabetes/risk-factors/index.html
5. NHS. *Diabetes*. https://www.nhs.uk/conditions/diabetes/
