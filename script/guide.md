# Cơ bản với YOLO

python main.py \
 --model yolov8n.pt \
 --input ./data/images.zip \
 --output ./runs/exp01

# Tùy chỉnh ngưỡng correction và device

python main.py \
 --model ./weights/best.pt \
 --input ./data/test_folder \
 --output ./runs/exp02 \
 --correction-iou 0.6 \
 --device cpu \
 --conf-threshold 0.3

# YOLO

python main.py \
 --model yolov8n.pt \
 --input ./data/images \
 --gt ./data/gt \
 --ann-format yolo \
 --output ./runs/eval_yolov8n

# RT-DETR

python main.py \
 --model rtdetr-l.pt \
 --input ./data/images \
 --gt ./data/gt \
 --ann-format yolo \
 --output ./runs/eval_rtdetr_l \
 --device cuda

# preview ground truth

data/
├── images/ # ảnh gốc
│ └── 0a0a0b1a-7c39d841.jpg
└── gt/ # GT JSON
└── 0a0a0b1a-7c39d841.jpg.json

# Chạy:

python preview_gt.py --gt ./data/gt --images ./data/images --output ./preview

# Kết quả:

preview/
└── 0a0a0b1a-7c39d841.jpg # ảnh đã vẽ box + label + class
