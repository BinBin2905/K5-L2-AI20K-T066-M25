// Canvas react-konva: ảnh gốc + GT (read-only) + Prediction (editable).
import { useEffect, useMemo, useRef, useState } from "react";
import {
  Stage,
  Layer,
  Image as KImage,
  Rect,
  Text,
  Transformer,
  Group,
} from "react-konva";
import type Konva from "konva";
import type { YoloBox } from "../../lib/yolo";
import { classColor } from "../../lib/colors";
import { normToPixel, pixelToNorm } from "../../lib/yolo";

export interface CanvasBox extends YoloBox {
  id: string;
  status: "pending" | "accepted" | "rejected";
}

export function AnnotationCanvas({
  imageUrl,
  width,
  height,
  gtBoxes,
  predBoxes,
  classNames,
  showGt = true,
  showPred = true,
  onChange,
}: {
  imageUrl: string;
  width: number;
  height: number;
  gtBoxes: YoloBox[];
  predBoxes: CanvasBox[];
  classNames: Record<string, string>;
  showGt?: boolean;
  showPred?: boolean;
  onChange: (boxes: CanvasBox[]) => void;
}) {
  const [img, setImg] = useState<HTMLImageElement | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const trRef = useRef<Konva.Transformer | null>(null);
  const rectRefs = useRef<Record<string, Konva.Rect | null>>({});

  useEffect(() => {
    const i = new window.Image();
    i.crossOrigin = "anonymous";
    i.src = imageUrl;
    i.onload = () => setImg(i);
    return () => {
      i.onload = null;
    };
  }, [imageUrl]);

  // Fit image into canvas
  const scale = img ? Math.min(width / img.width, height / img.height) : 1;
  const drawW = img ? img.width * scale : width;
  const drawH = img ? img.height * scale : height;

  const gtPixels = useMemo(
    () =>
      gtBoxes.map((b, i) => ({
        ...normToPixel(b, drawW, drawH),
        id: `gt_${i}`,
      })),
    [gtBoxes, drawW, drawH],
  );

  useEffect(() => {
    const node = selected ? rectRefs.current[selected] : null;
    trRef.current?.nodes(node && showPred ? [node] : []);
    trRef.current?.getLayer()?.batchDraw();
  }, [img, selected, showPred]);

  function updateBox(id: string, patch: Partial<CanvasBox>) {
    onChange(predBoxes.map((b) => (b.id === id ? { ...b, ...patch } : b)));
  }

  function commitBox(id: string, node: Konva.Rect) {
    const b = predBoxes.find((x) => x.id === id);
    if (!b) return;
    const box = clampBox(node.x(), node.y(), node.width() * node.scaleX(), node.height() * node.scaleY(),
      drawW, drawH);
    node.scaleX(1);
    node.scaleY(1);
    node.setAttrs(box);
    updateBox(id, pixelToNorm({ classId: b.classId, conf: b.conf, x: box.x, y: box.y, w: box.width, h: box.height }, drawW, drawH));
  }

  if (!img) {
    return <div className="skeleton" style={{ width, height }} />;
  }

  return (
    <div>
    <Stage
      width={width}
      height={height}
      onPointerDown={(e) => {
        if (e.target === e.target.getStage()) setSelected(null);
      }}
    >
      <Layer>
        <KImage image={img} width={drawW} height={drawH} listening={false} />
      </Layer>
      {showGt && (
        <Layer listening={false}>
          {gtPixels.map((b) => (
            <Group key={b.id}>
              <Rect
                x={b.x}
                y={b.y}
                width={b.w}
                height={b.h}
                stroke={classColor(
                  classNames[String(b.classId)] ?? String(b.classId),
                )}
                strokeWidth={1.5}
                dash={[5, 4]}
                fillEnabled={false}
              />
              <Text
                x={b.x + 2}
                y={b.y + 2}
                text={`${classNames[String(b.classId)] ?? b.classId}`}
                fontSize={12}
                fill="#fff"
                stroke="#111827"
                strokeWidth={3}
                fillAfterStrokeEnabled
                padding={2}
              />
            </Group>
          ))}
        </Layer>
      )}
      {showPred && (
        <Layer>
          {predBoxes.map((b) => {
            const p = normToPixel(b, drawW, drawH);
            const color = classColor(
              classNames[String(b.classId)] ?? String(b.classId),
            );
            const opacity =
              b.status === "rejected"
                ? 0.35
                : b.status === "accepted"
                  ? 1
                  : 0.85;
            return (
              <Rect
                key={b.id}
                ref={(node) => {
                  rectRefs.current[b.id] = node;
                }}
                x={p.x}
                y={p.y}
                width={p.w}
                height={p.h}
                stroke={color}
                strokeWidth={2}
                fill="transparent"
                opacity={opacity}
                draggable
                onPointerDown={() => setSelected(b.id)}
                onDragEnd={(e) => commitBox(b.id, e.target as Konva.Rect)}
                onTransformEnd={(e) => commitBox(b.id, e.target as Konva.Rect)}
              />
            );
          })}
          <Transformer ref={trRef} rotateEnabled={false} keepRatio={false} flipEnabled={false}
            boundBoxFunc={(old, next) => next.width < 4 || next.height < 4 ? old : next} />
        </Layer>
      )}
    </Stage>
    {showPred && selected && predBoxes.some((box) => box.id === selected) && (
      <p className="mt-2 text-xs text-muted">Kéo nút ở cạnh hoặc góc để đổi kích thước box.</p>
    )}
    </div>
  );
}

function clampBox(x: number, y: number, width: number, height: number, maxW: number, maxH: number) {
  const w = Math.min(maxW, Math.max(1, width));
  const h = Math.min(maxH, Math.max(1, height));
  return { x: Math.min(Math.max(0, x), maxW - w), y: Math.min(Math.max(0, y), maxH - h), width: w, height: h };
}
