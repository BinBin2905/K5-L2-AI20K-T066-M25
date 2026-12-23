import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import { expect, test, vi } from "vitest";
import Docs from "./Docs";

vi.mock("../hooks/useQueries", () => ({
  useDemoMode: () => false,
  useImageAvailability: () => ({}),
}));

function render(query: string) {
  return renderToStaticMarkup(
    createElement(MemoryRouter, { initialEntries: [`/docs?${query}`] }, createElement(Docs))
  );
}

test("Mỗi liên kết trên bản đồ mở đúng điểm và có đường đến chức năng", () => {
  const overview = (route: string, stop: number) => render(`tab=overview&route=${route}&stop=${stop}`);
  const titles = new Set<string>();
  for (const route of ["bench", "api", "docker", "review", "series"]) {
    titles.add(overview(route, 1).match(/<h2[^>]*>([^<]+)</)![1]);
    const names = new Set<string>();
    for (let stop = 1; stop <= 6; stop++) {
      const html = overview(route, stop);
      expect(html).toContain(`Điểm ${stop} / 6`);
      expect(html).toMatch(/href="\/[^"]+"[^>]*>Mở /);
      names.add(html.match(/<h3[^>]*>([^<]+)</)![1]);
    }
    expect(names.size).toBe(6);
  }
  expect(titles.size).toBe(5);
  expect(overview("unknown", 99)).toBe(overview("bench", 1));
});

test.each(["images", "api", "docker"])("Tab %s mở đủ 8 bước và đánh dấu các bước kề", tab => {
  const titles = new Set<string>();
  for (let stop = 1; stop <= 8; stop++) {
    const html = render(`tab=${tab}&stop=${stop}`);
    expect(html).toContain(`Điểm ${stop} / 8`);
    expect(html.match(/aria-pressed="true"/g)).toHaveLength(1);
    expect(html.match(/class="neighbor"/g)).toHaveLength(stop === 1 || stop === 8 ? 1 : 2);
    titles.add(html.match(/<h3[^>]*>([^<]+)</)![1]);
  }
  expect(titles.size).toBe(8);
});
