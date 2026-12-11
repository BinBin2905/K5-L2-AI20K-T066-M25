// Nền khói động phía sau toàn bộ app: vài khối sáng mờ trôi chậm, một dải lụa sáng cong
// với đốm sáng chạy dọc, lớp hạt nhiễu. Nghiêng nhẹ theo con trỏ.
// Chỉ animate transform/opacity; lớp có blur nằm riêng để không bị vẽ lại mỗi frame.
import { useEffect, useRef, type CSSProperties } from "react";

// Đường cong chính: từ trên-trái vòng xuống giữa rồi sang phải (toạ độ viewBox 1440×900).
const SILK =
  "M -140 170 C 160 110, 400 280, 540 460 S 790 780, 1040 730 S 1400 610, 1600 800";
// Đường phụ mờ hơn, cắt chéo từ trên-phải xuống dưới-trái để tạo chiều sâu.
const SILK_2 =
  "M 1600 30 C 1260 130, 1140 350, 940 420 S 560 560, 240 960";

const smoke = (alpha: number) => `rgb(var(--smoke) / ${alpha})`;

function Blob({
  className,
  alpha,
}: {
  className: string;
  alpha: number;
}) {
  return (
    <div
      className={`absolute rounded-full will-change-transform ${className}`}
      style={{
        background: `radial-gradient(closest-side, ${smoke(alpha)}, ${smoke(alpha * 0.35)} 45%, transparent)`,
      }}
    />
  );
}

// Lớp parallax: dịch theo --px/--py (−0.5…0.5) với hệ số riêng.
const parallax = (k: number): CSSProperties => ({
  transform: `translate3d(calc(var(--px, 0) * ${k}px), calc(var(--py, 0) * ${k * 0.7}px), 0)`,
});

export function SmokeBackdrop() {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const touch = window.matchMedia("(pointer: coarse)").matches;
    if (still || touch) return;
    let raf = 0;
    function onMove(e: PointerEvent) {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => {
        el!.style.setProperty("--px", (e.clientX / window.innerWidth - 0.5).toFixed(3));
        el!.style.setProperty("--py", (e.clientY / window.innerHeight - 0.5).toFixed(3));
      });
    }
    window.addEventListener("pointermove", onMove, { passive: true });
    return () => {
      window.removeEventListener("pointermove", onMove);
      cancelAnimationFrame(raf);
    };
  }, []);

  return (
    <div
      ref={ref}
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-0 overflow-hidden"
    >
      <div className="absolute inset-0" style={{ opacity: "var(--smoke-alpha)" }}>
        {/* khối khói lớn, trôi chậm */}
        <div
          className="absolute inset-0 transition-transform duration-[1800ms] ease-out"
          style={parallax(-28)}
        >
          <Blob
            className="-left-[18%] -top-[30%] h-[80vmax] w-[80vmax] animate-drift-a"
            alpha={0.1}
          />
          <Blob
            className="-right-[22%] top-[18%] h-[62vmax] w-[62vmax] animate-drift-b"
            alpha={0.06}
          />
          <Blob
            className="-bottom-[35%] left-[20%] h-[55vmax] w-[90vmax] animate-drift-c"
            alpha={0.045}
          />
        </div>

        {/* dải lụa sáng */}
        <div
          className="absolute inset-0 transition-transform duration-[1400ms] ease-out"
          style={parallax(44)}
        >
          <div className="absolute -inset-[6%] animate-sway will-change-transform">
            <svg
              className="absolute inset-0 h-full w-full will-change-transform"
              viewBox="0 0 1440 900"
              preserveAspectRatio="xMidYMid slice"
            >
              <defs>
                <linearGradient id="silk-fade" x1="0" y1="0" x2="1" y2="0">
                  <stop offset="0" style={{ stopColor: smoke(1), stopOpacity: 0 }} />
                  <stop offset="0.3" style={{ stopColor: smoke(1), stopOpacity: 1 }} />
                  <stop offset="0.72" style={{ stopColor: smoke(1), stopOpacity: 0.7 }} />
                  <stop offset="1" style={{ stopColor: smoke(1), stopOpacity: 0 }} />
                </linearGradient>
                <filter id="silk-blur-lg" x="-30%" y="-30%" width="160%" height="160%">
                  <feGaussianBlur stdDeviation="42" />
                </filter>
                <filter id="silk-blur-md" x="-20%" y="-20%" width="140%" height="140%">
                  <feGaussianBlur stdDeviation="14" />
                </filter>
                <filter id="silk-blur-sm" x="-10%" y="-10%" width="120%" height="120%">
                  <feGaussianBlur stdDeviation="3" />
                </filter>
              </defs>
              <g fill="none" strokeLinecap="round" stroke="url(#silk-fade)">
                <path d={SILK_2} strokeWidth="150" opacity="0.05" filter="url(#silk-blur-lg)" />
                <path d={SILK_2} strokeWidth="1" opacity="0.18" />
                <path d={SILK} strokeWidth="200" opacity="0.09" filter="url(#silk-blur-lg)" />
                <path d={SILK} strokeWidth="60" opacity="0.13" filter="url(#silk-blur-md)" />
                <path d={SILK} strokeWidth="7" opacity="0.28" filter="url(#silk-blur-sm)" />
                <path d={SILK} strokeWidth="1.2" opacity="0.7" />
              </g>
            </svg>
            {/* đốm sáng chạy dọc đường cong — SVG riêng để chỉ lớp này vẽ lại */}
            <svg
              className="absolute inset-0 h-full w-full"
              viewBox="0 0 1440 900"
              preserveAspectRatio="xMidYMid slice"
            >
              <g fill="none" strokeLinecap="round">
                <path
                  d={SILK}
                  pathLength={1000}
                  strokeWidth="7"
                  strokeDasharray="70 930"
                  className="animate-comet"
                  style={{ stroke: smoke(0.14) }}
                />
                <path
                  d={SILK}
                  pathLength={1000}
                  strokeWidth="1.6"
                  strokeDasharray="44 956"
                  className="animate-comet"
                  style={{ stroke: smoke(0.85) }}
                />
              </g>
            </svg>
          </div>
        </div>
      </div>

      {/* tối dần về mép + đáy để nội dung luôn dễ đọc */}
      <div
        className="absolute inset-0"
        style={{
          background:
            "radial-gradient(120% 85% at 50% 10%, transparent 35%, rgb(var(--bg) / 0.55) 75%, rgb(var(--bg) / 0.9) 100%)",
        }}
      />
      {/* hạt nhiễu kiểu phim */}
      <div className="bg-grain absolute inset-0" style={{ opacity: "var(--grain-opacity)" }} />
    </div>
  );
}
