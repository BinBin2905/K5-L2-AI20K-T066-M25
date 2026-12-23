import { Link, useSearchParams } from "react-router-dom";
import { Card } from "../components/ui/Card";
import { Tabs } from "../components/ui/Tabs";
import { useDemoMode, useImageAvailability } from "../hooks/useQueries";
import { SystemMap, type Phase } from "./SystemMap";

const guides = [
  {
    id: "images", label: "Chức năng chính", title: "Tạo nhãn và so sánh model",
    intro: "Dùng cùng ảnh, Ground Truth (GT) và ngưỡng để so sánh các model. Nếu chưa có GT, bạn vẫn có thể tạo và duyệt nhãn.",
    actions: [
      "Tải ảnh ở Thư viện. Bật Kèm GT để thêm nhãn chuẩn. Với YOLO, ảnh a.jpg đi cùng a.txt và classes.txt.",
      "Mở Benchmark, chọn dataset và 1–8 model. Kiểm tra runner, lớp và ngưỡng rồi bấm Chạy benchmark.",
      "Mở Duyệt nhãn để sửa khung và xuất YOLO. Vào Báo cáo để chọn model làm mốc, so sánh và tải CSV.",
    ],
    flow: [
      { title: "Tạo nhóm Benchmark", nodes: [
        ["Nhập dữ liệu", "Thư viện", "Tải ảnh, GT tùy chọn và chọn nguồn model.", "Ảnh, nhãn và nguồn model có thể chọn trong Benchmark.", "Thư viện"],
        ["Cấu hình chạy", "Frontend", "Chọn 1–8 model cùng dữ liệu, lớp và ngưỡng.", "Danh sách model và thông số dùng chung đã sẵn sàng để gửi.", "Benchmark"],
        ["Tạo job", "Backend API", "POST /jobs kiểm tra cấu hình, tạo một job cho mỗi model.", "Mỗi model có ID job riêng để theo dõi và tra cứu lỗi.", "Benchmark"],
        ["Phân công", "Hàng đợi", "Gom job theo group_id và giao cho worker trống.", "Worker nhận cấu hình cùng đường dẫn dữ liệu của job.", "Benchmark"],
      ]},
      { title: "Suy luận và trả kết quả", nodes: [
        ["Suy luận", "Worker · Runner", "Chạy PT, ONNX, đọc ZIP hoặc gọi Model API.", "Mỗi ảnh có danh sách khung, điểm tin cậy và ID lớp. ZIP dùng dự đoán sẵn.", "Benchmark"],
        ["Chuẩn hóa", "Pipeline", "Chuẩn hóa box, lọc confidence và ánh xạ ID lớp theo GT.", "Nhãn YOLO dùng thứ tự lớp đầu ra. Khi có GT, pipeline tính thêm các chỉ số đánh giá.", "Duyệt nhãn"],
        ["Trả kết quả", "Backend API", "Lưu nhãn và kết quả. Gửi cập nhật tiến trình cho web.", "Web nhận tiến trình và đọc kết quả sau khi job hoàn tất.", "Benchmark"],
        ["Đánh giá", "Frontend", "Duyệt, sửa khung và tải YOLO. So sánh các job trong Báo cáo.", "Chọn mốc để đọc chênh lệch. Bản sửa trong Duyệt nhãn không thay đổi điểm gốc.", "Lịch sử job"],
      ]},
    ] satisfies Phase[],
    branches: [
      ["Có GT", "Đối chiếu dự đoán với GT, tính mAP, Precision, Recall và số lần sửa. Có thể theo dõi Series, xuất CSV và hỏi Qwen về giả thuyết cần kiểm chứng."],
      ["Không có GT", "Tạo nhãn dự đoán, xem tốc độ và duyệt từng ảnh. Không tính các chỉ số cần nhãn chuẩn."],
    ],
    notes: [
      ["Confidence Threshold · conf_threshold", "Mặc định 0.25. Giữ khung có confidence score từ 0.25 để xuất nhãn và tính Precision, Recall, F1 khi có GT."],
      ["Min Confidence (mAP) · eval_conf", "Mặc định 0.001. Giữ dự đoán điểm thấp khi suy luận để tính mAP. Khung có điểm 0.20 có thể được tính vào mAP dù không xuất thành nhãn."],
      ["NMS IoU Threshold · iou_threshold", "Mặc định 0.70. So sánh hai khung dự đoán để loại khung trùng nếu runner hỗ trợ NMS."],
      ["Matching IoU Threshold · correction_iou", "Mặc định 0.50. Ghép khung dự đoán với GT để đếm lỗi và ước tính số lần sửa. mAP dùng dải IoU từ 0.50 đến 0.95."],
      ["Confusion Matrix", "confusion_matrix có hàng là GT, cột là dự đoán. Hàng background cho biết báo dư, cột background cho biết bỏ sót."],
      ["mAP và Correction rate", "mAP tổng hợp AP theo lớp và các ngưỡng IoU. Đọc cùng số thao tác sửa ước tính để chọn model. Số thao tác không đo thời gian làm việc."],
    ],
  },
  {
    id: "api", label: "Custom API", title: "Kết nối dịch vụ dự đoán",
    intro: "Model chạy trên server của bạn. Worker kết nối trực tiếp với dịch vụ qua HTTP. Image Manager không tham gia.",
    actions: [
      "Trong Thư viện · Custom API, chọn Kiểm tra kết nối nếu đã có dịch vụ. Để thêm mới, nhập tên hiển thị tùy chọn, dán URL gốc, bỏ /predict, mật khẩu, token và query rồi bấm Kiểm tra và thêm.",
      "Đối chiếu danh sách lớp. Mở Benchmark, chọn một ảnh được phép chia sẻ và xác nhận gửi ảnh để thử /predict.",
      "Chọn Sửa API để đổi tên hiển thị hoặc URL rồi bấm Kiểm tra và lưu. Nếu dịch vụ mới không phản hồi đúng, cấu hình cũ vẫn còn. Hủy sửa để bỏ thay đổi.",
      "Xóa API gỡ kết nối trong thư viện chung. Dịch vụ gốc vẫn hoạt động. Chỉ sửa hoặc xóa kết nối web còn được phép và không có job sử dụng.",
    ],
    flow: [
      { title: "Đăng ký dịch vụ", nodes: [
        ["Nhập URL", "Frontend", "Thêm bằng POST /models/connect-api. Sửa bằng PUT /models/{name}/api kèm SHA-256 hiện tại.", "Yêu cầu chỉ chứa cấu hình kết nối. Chưa gửi ảnh của bộ dữ liệu.", "Custom API"],
        ["Kiểm tra URL", "Backend API", "Kiểm tra quyền và URL. Khi lưu, chặn URL trùng, phiên bản đã đổi hoặc model đang bận.", "Địa chỉ hợp lệ được chuyển tới worker. Nếu sửa thất bại, cấu hình cũ được giữ lại.", "Custom API"],
        ["Kiểm tra lớp", "Worker · Model API", "ExternalAPIRunner gọi GET /health rồi GET /classes.", "Dịch vụ báo trạng thái ok và trả danh sách ID cùng tên lớp.", "Custom API"],
        ["Lưu kết nối", "Thư viện", "Backend lưu cấu hình .api và trả danh sách lớp cho web.", "Model xuất hiện trong danh sách của Benchmark. Xóa kết nối chỉ gỡ cấu hình tại M25.", "Custom API"],
      ]},
      { title: "Chạy sau khi xác nhận gửi ảnh", nodes: [
        ["Xác nhận chạy", "Backend API", "Tạo job. Worker kiểm tra lại kết nối và lớp.", "Khi lớp khớp và dịch vụ sẵn sàng, worker bắt đầu gửi ảnh được phép chia sẻ.", "Benchmark"],
        ["Gửi ảnh", "ExternalAPIRunner", "Gửi từng ảnh PNG cùng conf và iou qua POST /predict.", "Dịch vụ nhận multipart/form-data gồm image, conf và iou cho từng ảnh.", "Benchmark"],
        ["Nhận khung", "Model API", "Trả predictions gồm bbox, confidence và class_id.", "Mỗi bbox chứa bốn tọa độ pixel theo thứ tự x1, y1, x2, y2 trên ảnh gốc.", "Benchmark"],
        ["Chấm điểm", "Pipeline · Báo cáo", "Kiểm tra kết quả, ánh xạ lớp và tính metrics nếu có GT.", "Có thể duyệt nhãn và so sánh với các job cùng dữ liệu. Thiếu GT vẫn xem được tốc độ.", "Lịch sử job"],
      ]},
    ] satisfies Phase[],
    branches: [
      ["Lỗi đăng ký", "Nếu URL, /health hoặc /classes không hợp lệ, M25 dừng trước khi lưu và chưa gửi ảnh dataset."],
      ["Lỗi dự đoán", "Đã kết nối chưa xác nhận được /predict. Kiểm tra phản hồi và nhật ký job. Kết thúc job không dừng server bên ngoài."],
    ],
    notes: [
      ["GET /health", '{"status":"ok"}'],
      ["GET /classes", '{"classes":{"0":"person"}}'],
      ["POST /predict", "multipart/form-data gồm image (PNG), conf và iou. bbox dùng tọa độ pixel [x1, y1, x2, y2]."],
      ["Response", '{"predictions":[{"bbox":[10,20,90,80],"confidence":0.99,"class_id":0}]}'],
    ],
  },
  {
    id: "docker", label: "Docker Registry", title: "Tải và kiểm tra Docker Image",
    intro: "Image Manager tải image về máy chủ. Trình duyệt chỉ gửi địa chỉ, tên và phiên bản. Registry cần có sẵn image đã được push.",
    actions: [
      "Mở Thư viện · Docker Images. Chọn Docker Registry, nhập tên, phiên bản và reference đầy đủ rồi bấm Tải và kiểm tra.",
      "Mở Báo cáo kiểm tra. Đối chiếu Image ID, kiến trúc, lớp và kết quả kiểm thử với bản đã xác minh rồi mới duyệt.",
      "Mở Benchmark khi Sẵn sàng. Kiểm tra Runtime đã thu hồi sau job.",
      "Người gửi chọn Sửa image để đổi tên, phiên bản hoặc reference rồi bấm Lưu và kiểm tra lại. Image phải qua kiểm thử và duyệt lại. Ở chế độ thường, người duyệt cần thu hồi bản Sẵn sàng trước khi sửa.",
      "Người duyệt hoặc người dùng demo chọn Xóa image để gỡ đăng ký M25 khi không bận. Registry và cache Docker vẫn giữ image.",
    ],
    flow: [
      { title: "Từ Registry đến thư viện", nodes: [
        ["Gửi image", "Frontend · Backend", "POST /image-submissions/registry gửi tên, phiên bản và reference.", "Manager nhận địa chỉ image đã có trên Registry. Trình duyệt không tải các lớp của image.", "Docker Images"],
        ["Đối chiếu ID", "Image Manager", "Docker Engine tải image từ Registry. Manager đọc nền tảng và đối chiếu Image ID.", "Chỉ image đúng nền tảng và có Image ID tin cậy mới được phép chạy thử.", "Docker Images"],
        ["Chạy thử", "Container thử", "Adapter kiểm tra health, lớp và dự đoán trên ảnh đen và ảnh kiểm tra theo model rồi dọn container.", "Báo cáo ghi kết quả từng phép thử. Container thử được dọn sau kiểm tra.", "Docker Images"],
        ["Phê duyệt", "Xét duyệt", "Đối chiếu báo cáo với Image ID tin cậy. Chỉ bản Sẵn sàng mới chạy được.", "Bản được duyệt xuất hiện trong Benchmark. Khi sửa phải kiểm thử và duyệt lại.", "Docker Images"],
      ]},
      { title: "Vòng đời một job Docker", nodes: [
        ["Xin runtime", "Backend API", "Xin runtime từ Image Manager theo job ID và Image ID đã duyệt.", "Manager nhận ID job cùng định danh chính xác của image được phép chạy.", "Benchmark"],
        ["Tạo container", "Docker Engine", "Tạo container riêng cho job, tắt mạng và dùng filesystem chỉ đọc.", "Mỗi job có môi trường riêng. Adapter kết nối với tiến trình qua luồng chuẩn.", "Docker Images"],
        ["Dự đoán", "Worker · Adapter", "ExternalAPIRunner gọi HTTP nội bộ. Adapter trao đổi với container qua stdin và stdout.", "Adapter nhận predictions qua stdout và chuyển kết quả về worker để chuẩn hóa.", "Benchmark"],
        ["Thu hồi", "Pipeline · Manager", "Pipeline lưu kết quả. Manager thu hồi container khi xong, lỗi, hủy hoặc hết hạn.", "Kiểm tra Runtime đã thu hồi. Báo cáo của job hoàn tất vẫn còn trong M25.", "Docker Images"],
      ]},
    ] satisfies Phase[],
    branches: [
      ["ID chưa tin cậy", "Dừng sau inspect, trước khi chạy container. Xem Image ID và lý do trong Báo cáo kiểm tra."],
      ["Kiểm thử thất bại", "Dọn container thử và dừng trước bước duyệt. Kiểm tra giao thức, lớp và dự đoán của image."],
    ],
    notes: [
      ["Image reference", "Ví dụ cú pháp ghcr.io/nhom/detector:v1 hoặc docker.io/nhom/detector@sha256:… với 64 ký tự hex. Tên ví dụ cần được thay bằng repository thực."],
      ["Image tương thích", "Linux amd64 hoặc arm64 tương thích với host. Dùng examples/custom_model_api/Dockerfile và server.py. Container đọc [png_base64, conf, iou] theo dòng JSON qua stdin và trả predictions qua stdout. Mẫu chỉ nhận lớp person, thử 2 ảnh 100 × 100."],
      ["Image bị từ chối", "Dockerfile.invalid chỉ in một dòng rồi thoát. Image ID chưa được ghim bị từ chối trước khi chạy container. Digest của manifest trên Registry khác với Image ID cục bộ."],
      ["Lỗi kiểm thử", "Một HTTP server thông thường không đáp ứng giao thức stdin/stdout của mẫu. Nếu đã có server HTTP, hãy dùng Custom API."],
    ],
  },
];

const tabs = [{ id: "overview", label: "Tổng quan hệ thống" }, ...guides];

export default function Docs() {
  const [params, setParams] = useSearchParams();
  const guide = guides.find(g => g.id === params.get("tab"));
  const demo = useDemoMode();
  const availability = useImageAvailability();
  const mode = availability.data?.mode;
  return <div className="page">
    <h1 className="mb-5 text-2xl font-semibold">Tài liệu và Workflow</h1>
    <Tabs label="Quy trình" items={tabs} value={guide?.id ?? "overview"} select={tab => setParams({tab})}>
      <SystemMap guide={guide} />
      {guide && <div className="mt-5 space-y-5">
        <Card title="Điều kiện và kết quả" icon="layers">
          {guide.id === "docker" && (availability.isError || mode === "disabled" || mode === "simulation") &&
            <p role="status" className="mt-3 text-sm text-warn">{availability.isError ? "Không kết nối được Image Manager." :
              mode === "disabled" ? "Image Manager đang tắt trên máy chủ này." : "Máy chủ đang mô phỏng bằng Python, chưa thể pull từ Registry."}</p>}
          <dl className="grid gap-4 text-[13px] leading-relaxed sm:grid-cols-2">
            {guide.branches.map(([label, detail]) => <div key={label} className="border-l-2 border-accent/50 pl-3">
              <dt className="font-semibold">{label}</dt><dd className="mt-1 text-fg-dim">{detail}</dd>
            </div>)}
          </dl>
        </Card>
        <div className="grid items-start gap-5 lg:grid-cols-2">
          <Card title={guide.title} icon="file">
            <ol className="mb-4 list-decimal space-y-3 pl-5 text-sm leading-relaxed marker:font-semibold marker:text-accent">
              {guide.actions.map(a => <li key={a} className="pl-1">{a}</li>)}
            </ol>
            <Link className="primary-link" to={"/library?tab=" + guide.id}>Mở {guide.id === "images" ? "Thư viện" : guide.id === "api" ? "Custom API" : "Docker Images"}</Link>
          </Card>
          <Card title={guide.id === "images" ? "Cách đọc chỉ số" : "Yêu cầu kỹ thuật"}>
            {demo && guide.id === "api" && <p className="mb-4 text-sm text-fg-dim">Nếu đã bật YOLO nội bộ, chọn <code>yolo-person</code> để thử lớp <code>person</code>. Nếu chưa đăng ký, dùng URL từ worker <code className="break-all">http://127.0.0.1:19100</code>.</p>}
            {demo && guide.id === "docker" && mode === "docker" && <p className="mb-4 break-words text-sm text-fg-dim">Chọn <strong>Điền YOLO26n</strong> cho detector person thật đã được cấp quyền, <strong>Điền mẫu hợp lệ</strong> (<code className="break-all">127.0.0.1:15000/m25/person:v1</code>) để thử duyệt hoặc <strong>Điền mẫu bị từ chối</strong> (<code className="break-all">127.0.0.1:15000/m25/invalid:v1</code>) để xem lỗi Image ID.</p>}
            <dl className="space-y-4 text-sm">{guide.notes.map(([key, value]) => <div key={key}>
              <dt className="font-semibold">{key}</dt>
              <dd className="mt-1 leading-relaxed text-fg-dim [overflow-wrap:anywhere]">{value}</dd>
            </div>)}</dl>
          </Card>
        </div>
        <p className="text-sm leading-relaxed text-muted">{demo
          ? "Demo local · Thư viện dùng chung. Custom API nhận HTTPS công khai trên IPv4 cổng 443 hoặc URL đã duyệt."
          : "Chế độ thường · Custom API cần URL đã duyệt. Docker dùng khóa người gửi và người duyệt riêng."}</p>
      </div>}
    </Tabs>
  </div>;
}
