import { useState } from "react";
import { useUploadModel } from "../hooks/useQueries";
import { MetricLabel } from "./ui/MetricLabel";
import { UploadForm } from "./ui/UploadForm";

export function ModelUpload() {
  const upload = useUploadModel();
  const [displayName, setDisplayName] = useState("");

  return (
    <div className="space-y-4">
      <label className="block max-w-sm">
        <span className="form-label"><MetricLabel k="display_name" name="Tên hiển thị" /></span>
        <input className="w-full field" value={displayName} onChange={(e) => setDisplayName(e.target.value)} />
      </label>
      <UploadForm pickers={[{ label: "Model (.pt, .onnx) hoặc dự đoán (.zip)", accept: ".pt,.onnx,.zip", limit: 1 }]}
        send={async ([[file]], transfer) => {
          const result = await upload.mutateAsync({ file, displayName: displayName || null, transfer });
          return `${result.name} · 1 file`;
        }} />
      <p className="text-xs text-warn">Chỉ chọn file tin cậy. Bấm Tải lên, sau đó chọn mô hình trong Benchmark và kiểm tra Runner.</p>
      <details className="space-y-2 text-sm text-fg-dim">
        <summary className="cursor-pointer text-accent">Chọn đúng runner, đóng gói ZIP hoặc kết nối API</summary>
        <p>Với .pt, chọn Ultralytics cho YOLO hoặc RT-DETR (giữ rtdetr trong tên file), Torchvision cho Faster R-CNN v1 hoặc Custom cho TorchScript. ONNX hỗ trợ YOLO26 FP32 raw, đầu vào cố định 640 × 640.</p>
        <p>ZIP tối đa 32 MiB. Đặt file ở gốc ZIP và giữ tên, thư mục con tương ứng với từng ảnh.</p>
        <p>YOLO · classes.txt và mỗi ảnh một file .txt gồm class_id cx cy w h confidence, tọa độ chuẩn hóa. Để trống file nếu không có box.</p>
        <p>COCO · instances.json chứa images, categories và results.json chứa danh sách dự đoán.</p>
        <p>M25 · predictions.json dùng tọa độ pixel x1, y1, x2, y2, điểm và ID lớp.</p>
        <code className="block break-all">{'{"classes":["car"],"predictions":{"a.jpg":[[10,20,90,80,0.95,0]]}}'}</code>
        <p>API · Vào Thư viện → Custom API để kiểm tra dịch vụ đã có hoặc thêm URL được duyệt. Chỉ xác nhận gửi ảnh khi được phép.</p>
      </details>
    </div>
  );
}
