import { Link, useSearchParams } from "react-router-dom";
import { useRef } from "react";
import { Icon } from "../components/ui/Icon";
import benchmark from "./benchmark.svg";
import "./SystemMap.css";

const destinations = {
  "Thư viện": "/library?tab=images", "Mô hình": "/library?tab=models",
  "Custom API": "/library?tab=api", "Docker Images": "/library?tab=docker",
  Benchmark: "/benchmark", "Duyệt nhãn": "/workspace", "Lịch sử job": "/reports?tab=jobs",
  Series: "/reports", "Nhật ký": "/logs",
};

type Stop = [name: string, page: keyof typeof destinations, service: string, action: string, result: string, tip: string];

const routes: {id: string; title: string; goal: string; stops: Stop[]}[] = [
  {id: "bench", title: "Benchmark", goal: "Từ bộ ảnh đến lựa chọn model", stops: [
    ["Ảnh và GT", "Thư viện", "POST /uploads · /uploads/pair", "Chọn ảnh hoặc ZIP. Bật Kèm GT để tải thêm bộ nhãn chuẩn. Với YOLO, ghép a.jpg với a.txt và khai báo lớp trong classes.txt.", "Bộ ảnh có thể chọn trong Benchmark. GT quyết định thứ tự ID lớp.", "Thiếu GT vẫn tạo được nhãn và xem tốc độ. Muốn tính độ chính xác, hãy kiểm tra tên và đường dẫn tương đối của từng cặp."],
    ["Nguồn model", "Mô hình", "GET /models · /runners", "Tải trọng số PT, ONNX hoặc ZIP dự đoán sẵn. Với dịch vụ HTTP hoặc image, xem tuyến Custom API hoặc Docker Registry.", "Thư viện liệt kê các nguồn dùng được. ZIP dùng kết quả có sẵn và bỏ qua suy luận.", "Đối chiếu runner với kiến trúc thật của model. Tên file PT chưa đủ để xác định runner."],
    ["Cấu hình", "Benchmark", "Frontend · POST /jobs", "Chọn bộ ảnh và 1–8 model. Đối chiếu lớp với GT, đặt ngưỡng rồi bấm Chạy benchmark.", "Backend tạo một job cho mỗi model và gom theo group_id.", "Giữ cùng ảnh, GT, lớp và ngưỡng khi so sánh. Chỉ xác nhận gửi ảnh đến dịch vụ được phép."],
    ["Hàng đợi", "Nhật ký", "Backend · GET /jobs/{job_id}/logs", "Theo dõi tiến trình trong Benchmark. Backend giao từng job cho worker trống. Dùng ID job để lọc Nhật ký khi cần.", "Worker chạy runner đã chọn và trả khung, điểm tin cậy cùng ID lớp.", "Job chờ có thể do worker bận. Nếu thiếu quyền đọc log máy chủ, xem log từng job trong Benchmark."],
    ["Chấm điểm", "Benchmark", "Pipeline · GET /jobs/{job_id}/result", "Pipeline ánh xạ lớp và lọc khung theo Confidence Threshold. Khi có GT, hệ thống ghép khung để đếm lỗi và ước tính công sửa.", "Nhãn YOLO để duyệt. Với GT có thêm Precision, Recall, F1 và mAP.", "Min Confidence thấp giúp giữ dự đoán để tính mAP. Vì vậy một khung tham gia đánh giá có thể vắng trong nhãn xuất."],
    ["So sánh", "Lịch sử job", "GET /compare · POST /compare/analysis", "Chọn ít nhất hai job đã xong và đặt model làm mốc. Đọc mAP, tốc độ và số thao tác sửa ước tính. Có thể yêu cầu Qwen phân tích.", "Bảng chênh lệch để chọn model và xuất CSV. Đổi mốc không chạy lại job.", "Số lần sửa không đo thời gian lao động. Kiểm tra giả thuyết của Qwen trên ảnh thật. Khi Qwen tắt, bảng vẫn dùng được."],
  ]},
  {id: "api", title: "Custom API", goal: "Kết nối dịch vụ dự đoán qua HTTP", stops: [
    ["Địa chỉ gốc", "Custom API", "POST /models/connect-api", "Dán URL gốc, đặt tên hiển thị nếu cần rồi chọn Kiểm tra và thêm.", "Backend nhận địa chỉ dịch vụ để kiểm tra trước khi lưu.", "Bỏ /predict, query và thông tin đăng nhập. Dùng địa chỉ mà worker truy cập được."],
    ["Quyền truy cập", "Custom API", "Backend · model_service", "Backend đối chiếu URL với chính sách máy chủ. Chế độ thường yêu cầu URL đã duyệt.", "Địa chỉ hợp lệ được chuyển đến worker.", "Ở chế độ demo, dùng URL đã duyệt hoặc HTTPS công khai qua IPv4 cổng 443. Tránh đăng ký trùng URL."],
    ["Kết nối", "Custom API", "Worker · GET /health", "Worker yêu cầu dịch vụ báo trạng thái trước khi hỏi danh sách lớp.", "Dịch vụ trả JSON với status bằng ok. Chưa có ảnh nào của bộ dữ liệu được gửi.", "Nếu thất bại, kiểm tra dịch vụ từ môi trường worker. localhost trên máy người dùng có thể khác localhost của worker."],
    ["Danh sách lớp", "Custom API", "GET /classes · PUT /models/{name}/api", "Đối chiếu từng ID với tên lớp. Khi kiểm tra thành công, backend lưu cấu hình .api trong Thư viện.", "Model có thể chọn trong Benchmark. Sửa API sẽ kiểm tra lại trước khi lưu.", "Chờ job kết thúc trước khi sửa hoặc xóa. Xóa API chỉ gỡ kết nối khỏi M25, dịch vụ gốc vẫn chạy."],
    ["Gửi ảnh", "Benchmark", "ExternalAPIRunner · POST /predict", "Chọn một ảnh được phép chia sẻ và xác nhận chạy. Worker gửi từng ảnh PNG kèm conf và iou.", "Mỗi prediction có bbox theo pixel [x1, y1, x2, y2], confidence và class_id.", "Kết nối thành công chưa đảm bảo /predict hoạt động. Xem log job nếu dữ liệu phản hồi sai định dạng."],
    ["Đối chiếu", "Duyệt nhãn", "Worker · prediction_sources", "Pipeline kiểm tra khung, ánh xạ lớp theo GT nếu có và lưu nhãn. Mở job để đối chiếu vị trí và tên lớp.", "Có thể chỉnh nhãn, xuất YOLO và so sánh trong Báo cáo khi có GT.", "Nếu khung lệch, kiểm tra thứ tự tọa độ và kích thước ảnh gốc. Kết thúc job không tắt server."],
  ]},
  {id: "docker", title: "Docker Registry", goal: "Từ image đã phát hành đến thu hồi container", stops: [
    ["Registry", "Docker Images", "POST /image-submissions/registry", "Chọn Docker Registry. Nhập tên, phiên bản và địa chỉ đầy đủ kèm tag hoặc digest. Bấm Tải và kiểm tra.", "Image Manager nhận yêu cầu tải image đã có trên Registry.", "Chức năng này cần chế độ docker và quyền gửi. Mô phỏng bằng Python không tải image thật."],
    ["Image ID", "Docker Images", "Image Manager · pull / inspect", "Docker Engine tải image. Manager kiểm tra nền tảng và so Image ID cục bộ với danh sách tin cậy.", "Chỉ image đúng kiến trúc và ID được tin cậy mới chuyển sang chạy thử.", "Digest trên Registry có thể khác Image ID cục bộ. Xem Báo cáo kiểm tra nếu bị từ chối."],
    ["Kiểm thử", "Docker Images", "Adapter · health / classes / predict", "Manager tạo container thử, đọc lớp và dự đoán trên ảnh đen và ảnh kiểm tra theo model rồi dọn container.", "Báo cáo ghi kết quả từng phép thử để người duyệt kiểm tra.", "Mẫu cần đọc JSON qua stdin và trả kết quả qua stdout. Dùng tuyến Custom API cho HTTP server có sẵn."],
    ["Xét duyệt", "Docker Images", "GET /image-submissions/{uid}/report", "Người duyệt đối chiếu Image ID, lớp và kết quả kiểm thử với bản đã xác minh trước khi duyệt.", "Bản Sẵn sàng xuất hiện trong Benchmark. Sửa image yêu cầu kiểm thử và duyệt lại.", "Ở chế độ thường, thu hồi bản Sẵn sàng trước khi sửa. Xóa đăng ký không xóa image trên Registry."],
    ["Chạy riêng", "Benchmark", "Manager · POST /runtimes/{job}", "Chọn bản đã duyệt. Backend xin container riêng theo job và Image ID. Worker gọi adapter nội bộ, adapter chuyển yêu cầu qua stdin.", "Container tắt mạng, dùng hệ thống tệp chỉ đọc và trả dự đoán qua stdout cho pipeline.", "Kiểm tra log khi container thoát sớm. GPU có trên worker không đảm bảo image sử dụng GPU."],
    ["Thu hồi", "Docker Images", "Manager · DELETE /runtimes/{job}", "Khi job xong, lỗi, bị hủy hoặc hết hạn, Manager thu hồi container. Kiểm tra mục Runtime.", "Job thành công giữ kết quả trong M25. Image đã duyệt có thể dùng cho lượt khác.", "Nếu runtime còn hoạt động, đối chiếu ID job với Nhật ký trước khi sửa hoặc xóa đăng ký."],
  ]},
  {id: "review", title: "Duyệt nhãn", goal: "Kiểm tra và xuất nhãn từng ảnh", stops: [
    ["Chọn job", "Duyệt nhãn", "GET /jobs", "Chọn job hoàn tất có ảnh và nhãn cần duyệt. Kiểm tra đúng tên model và bộ ảnh.", "Danh sách ảnh thuộc đúng lần chạy.", "Nếu chưa có kết quả, xem trạng thái và log ở Benchmark."],
    ["Chọn ảnh", "Duyệt nhãn", "GET /jobs/{job_id}/images", "Chọn ảnh trong danh sách và xem bản preview đã vẽ khung.", "Xác định ảnh cần kiểm tra kỹ.", "Chuyển sang Chỉnh nhãn để thao tác trên khung."],
    ["Đọc nhãn", "Duyệt nhãn", "GET /jobs/{job_id}/files/{path}", "Mở Chỉnh nhãn. Web ghép ảnh và nhãn theo đường dẫn tương đối, ưu tiên tên lớp đầu ra.", "Các khung có thể chọn và chỉnh trên ảnh.", "Nhãn rỗng có thể hợp lệ. Nếu báo lỗi đọc file, chọn Thử lại."],
    ["Đối chiếu", "Duyệt nhãn", "Workspace · GT và dự đoán", "Bật tắt lớp dự đoán và GT nếu có. Kiểm tra khung dư, thiếu, lệch hoặc sai lớp.", "Xác định từng khung cần giữ, sửa hoặc bỏ.", "Không có GT thì kiểm tra trực tiếp trên ảnh."],
    ["Sửa khung", "Duyệt nhãn", "Workspace · Chỉnh nhãn", "Kéo khung và thay đổi kích thước. Chọn Accept để giữ hoặc Reject để loại khung.", "Thay đổi tạm theo từng ảnh trong job đang mở.", "Xuất trước khi đổi job, rời trang hoặc tải lại. Thao tác sửa không tính lại metrics gốc."],
    ["Xuất YOLO", "Duyệt nhãn", "Trình duyệt · YOLO", "Xuất nhãn cho từng ảnh đã kiểm tra. Đối chiếu tên tệp và ID lớp trước khi dùng lại.", "File giữ cả khung pending và accepted, bỏ khung rejected.", "Kiểm tra các khung pending trước khi bàn giao. CSV chỉ số không thay thế file nhãn."],
  ]},
  {id: "series", title: "Series", goal: "Theo dõi model qua nhiều lần chạy", stops: [
    ["Điều kiện", "Benchmark", "Benchmark · Chạy riêng", "Chọn ảnh có GT, phạm vi lớp và ngưỡng dùng chung cho các phiên bản model.", "Bộ điều kiện để đối chiếu giữa các lượt.", "Khi đổi ảnh, GT hoặc phạm vi lớp, hãy tạo Series khác."],
    ["Tạo Series", "Benchmark", "POST /series", "Ở ô Series chọn Chạy riêng, bấm + Tạo series mới, nhập tên và xác nhận.", "Series mới được lưu để gom các vòng chạy.", "Tạo Series chưa chạy model. Kiểm tra lại tên đang chọn trước khi chạy."],
    ["Lượt đầu", "Benchmark", "POST /jobs", "Chọn phiên bản đầu và slot A nếu chạy một model. Bấm Chạy benchmark.", "Lượt đầu cung cấp mốc cho những lần sau.", "Khi chạy nhiều model, ghi lại thứ tự các slot để so đúng cặp."],
    ["Lượt sau", "Benchmark", "GET /series/{series_id}", "Mở Benchmark mới và chọn lại Series. Đặt bản mới vào đúng slot trước rồi chạy.", "Các lượt cùng Series có thể đối chiếu A với A, B với B.", "Nếu không thấy lượt chạy, kiểm tra Lịch sử job xem có chọn Chạy riêng hay không."],
    ["Chọn mốc", "Series", "GET /compare · format=json", "Chọn Series trong Báo cáo. Dùng first để so với lượt đầu hoặc previous để so với lượt liền trước.", "Bảng chênh lệch theo từng slot và mốc đã chọn.", "Đọc cả Recall khi số thao tác sửa giảm để tránh bỏ qua lỗi bỏ sót."],
    ["Tải CSV", "Series", "GET /compare · format=csv", "Để trống danh sách lượt để lấy toàn bộ hoặc nhập số lượt cách nhau bằng dấu phẩy rồi bấm Tải CSV.", "Backend xuất bảng theo Series, lượt và mốc so sánh.", "Kiểm tra bộ lọc nếu thiếu lượt. CSV của Lịch sử job có phạm vi khác."],
  ]},
];

export type Phase = {
  title: string;
  nodes: [name: string, owner: string, action: string, result: string, page: keyof typeof destinations][];
};

type Guide = { id: string; label: string; intro: string; flow: Phase[] };

export function SystemMap({ guide }: { guide?: Guide }) {
  const [params, setParams] = useSearchParams();
  const detail = useRef<HTMLDivElement>(null);
  const route = routes.find(r => r.id === params.get("route")) ?? routes[0];
  const nodes = guide ? guide.flow.flatMap(phase => phase.nodes.map(
    ([name, owner, action, result, page]): Stop => [name, page, owner, action, result, phase.title]
  )) : route.stops;
  const index = Math.max(0, nodes.findIndex((_, i) => String(i+1) === params.get("stop")));
  const [name, page, service, action, result, note] = nodes[index];

  function select(i: number, id = route.id) {
    const query = guide ? {tab: guide.id} : {tab: "overview", route: id};
    setParams({...query, stop: String(i+1)}, {replace: true});
  }

  return <section className="mt-5">
    {!guide && <div role="group" aria-label="Chọn tuyến" className="mb-4 flex flex-wrap gap-2">
      {routes.map((r, i) => <button key={r.id} aria-pressed={route === r} onClick={() => select(0, r.id)}
        className="rounded-full border border-border px-3 py-2 text-[13px] font-medium hover:border-accent aria-pressed:border-accent aria-pressed:bg-accent aria-pressed:text-accent-fg">
        <span className="mr-2 font-mono text-xs">0{i+1}</span>{r.title}
      </button>)}
    </div>}
    <div className="m25-map overflow-hidden rounded-2xl border border-border bg-surface">
      <div className="m25-board">
        <header>
          <img src={benchmark} alt="" />
          <p className="font-mono text-[11px] uppercase tracking-widest text-teal-200">M25 / AI Prelabel</p>
          <h2 className="mt-1 font-semibold">{guide?.label ?? route.title}</h2>
          <p className="mt-1 text-xs leading-relaxed text-slate-200">{guide ? "Chọn từng bước để xem luồng dữ liệu" : route.goal}</p>
        </header>
        <ol aria-label="Các bước xử lý">
          {nodes.map(([label, screen, owner], i) => {
            const distance = Math.abs(i-index);
            return <li key={i} className={i === index || i === index-1 ? "connected" : ""}>
              <button aria-pressed={i === index} className={distance === 1 ? "neighbor" : ""}
                onClick={event => {
                  select(i);
                  if (event.detail && detail.current && detail.current.getBoundingClientRect().top >= window.innerHeight-160)
                    detail.current.scrollIntoView({block:"nearest"});
                }}>
                <span className="flex items-center justify-between font-mono text-xs">
                  0{i+1}<Icon name={(["upload","layers","chip","library","terminal","model","compare","reports"] as const)[i]} size={16}/>
                </span>
                <strong>{label}</strong>
                <small>{guide ? owner : screen}</small>
              </button>
            </li>;
          })}
        </ol>
      </div>
      <div ref={detail} className="flex min-w-0 flex-col gap-4 p-5 sm:p-6">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold uppercase tracking-widest text-accent">Điểm {index+1} / {nodes.length}</span>
          <div className="flex gap-2">
            <button className="pager px-3" disabled={!index} onClick={() => select(index-1)}>Trước</button>
            <button className="pager px-3" disabled={index === nodes.length-1} onClick={() => select(index+1)}>Tiếp</button>
          </div>
        </div>
        <div aria-live="polite" aria-atomic="true" className="space-y-3 text-sm leading-relaxed text-fg-dim">
          {guide && <p className="text-xs font-semibold text-accent">{note}</p>}
          <h3 className="text-xl font-semibold text-fg">{name}</h3>
          <code className="block text-xs text-accent [overflow-wrap:anywhere]">{service}</code>
          <p>{action}</p>
          <p><strong className="block text-fg">Kết quả</strong>{result}</p>
          {!guide && <p className="border-t border-dashed border-border pt-3"><strong className="block text-fg">Lưu ý</strong>{note}</p>}
        </div>
        <div className="mt-auto border-t border-border pt-3">
          <p className="mb-2 text-xs font-semibold text-fg-dim">Liên kết trực tiếp</p>
          <div className="flex flex-wrap gap-2">
            {nodes.map(([label], i) => Math.abs(index-i) === 1 &&
              <button className="pager" key={i} onClick={() => select(i)}>0{i+1} · {label}</button>)}
          </div>
        </div>
        <Link className="primary-link self-start" to={destinations[page]}>Mở {page}</Link>
      </div>
    </div>
    <p className="mt-3 text-sm leading-relaxed text-fg-dim">{guide?.intro ?? "Sơ đồ mô tả quy trình. Theo dõi job thực tế tại Benchmark."}</p>
  </section>;
}
