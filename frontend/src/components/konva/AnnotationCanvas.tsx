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
    if (selected && rectRefs.current[selected] && trRef.current) {
      trRef.current.nodes([rectRefs.current[selected]!]);
      trRef.current.getLayer()?.batchDraw();
    }
  }, [selected]);

  function updateBox(id: string, patch: Partial<CanvasBox>) {
    onChange(predBoxes.map((b) => (b.id === id ? { ...b, ...patch } : b)));
  }

  function onDragEnd(id: string, e: Konva.KonvaEventObject<DragEvent>) {
    const node = e.target;
    const b = predBoxes.find((x) => x.id === id);
    if (!b) return;
    const px = normToPixel(b, drawW, drawH);
    const nx = node.x();
    const ny = node.y();
    // Convert back: box x,y is top-left
    const nb: CanvasBox = {
      ...b,
      ...pixelToNorm(
        { classId: b.classId, x: nx, y: ny, w: px.w, h: px.h },
        drawW,
        drawH,
      ),
    };
    updateBox(id, nb);
  }

  function onTransformEnd(id: string, e: Konva.KonvaEventObject<Event>) {
    const node = e.target as Konva.Rect;
    const b = predBoxes.find((x) => x.id === id);
    if (!b) return;
    const w = Math.max(1, node.width() * node.scaleX());
    const h = Math.max(1, node.height() * node.scaleY());
    node.scaleX(1);
    node.scaleY(1);
    const nb = {
      ...b,
      ...pixelToNorm(
        { classId: b.classId, x: node.x(), y: node.y(), w, h },
        drawW,
        drawH,
      ),
    };
    updateBox(id, nb);
  }

  if (!img) {
    return <div className="skeleton" style={{ width, height }} />;
  }

  return (
    <Stage
      width={width}
      height={height}
      onMouseDown={(e) => {
        if (e.target === e.target.getStage()) setSelected(null);
      }}
    >
      <Layer>
        <KImage image={img} width={drawW} height={drawH} />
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
                fontSize={11}
                fill="#e6edf7"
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
                opacity={opacity}
                draggable
                onClick={() => setSelected(b.id)}
                onDragEnd={(e) => onDragEnd(b.id, e)}
                onTransformEnd={(e) => onTransformEnd(b.id, e)}
              />
            );
          })}
          <Transformer ref={trRef} rotateEnabled={false} />
        </Layer>
      )}
    </Stage>
  );
}
