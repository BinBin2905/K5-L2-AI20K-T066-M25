import { renderToStaticMarkup } from "react-dom/server";
import { expect, it, vi } from "vitest";
import { useReducedMotion } from "../hooks/useReducedMotion";
import { RobotMascot } from "./RobotMascot";
import { SvgStatus } from "./ui/SvgStatus";

vi.mock("../hooks/useReducedMotion", () => ({ useReducedMotion: vi.fn() }));

it("renders SVG animations for active and completed states", () => {
  vi.mocked(useReducedMotion).mockReturnValue(false);
  expect(renderToStaticMarkup(<RobotMascot state="running" />)).toContain('type="translate"');
  expect(renderToStaticMarkup(<RobotMascot state="done" />)).toContain('attributeName="stroke-dashoffset"');
  expect(renderToStaticMarkup(<SvgStatus state="running" />)).toContain('type="rotate"');
});

it("keeps the SVG visible without animation when reduced motion is enabled", () => {
  vi.mocked(useReducedMotion).mockReturnValue(true);
  const markup = renderToStaticMarkup(<><RobotMascot state="running" /><SvgStatus state="running" /></>);
  expect(markup).toContain('aria-label="Robot đang xử lý"');
  expect(markup).not.toContain("<animate");
});
