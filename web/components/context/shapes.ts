// The shape of each entity type, so a type reads without its colour (a colour-blind reader, a
// grey print, or two close hues). The same shape is drawn in 2D (an SVG mask Sigma tints), in 3D
// (a solid) and in the legend. Paths are drawn in a 100 x 100 box with similar areas.

import type { Hue } from "./kinds";

export type Shape = { name: string; path: string; solid: "sphere" | "cube" | "octahedron" | "cone" | "hexagon" | "dodecahedron" };

const hexagon = [0, 1, 2, 3, 4, 5]
  .map((i) => { const a = (Math.PI / 3) * i + Math.PI / 6; return `${(50 + 48 * Math.cos(a)).toFixed(1)} ${(50 + 48 * Math.sin(a)).toFixed(1)}`; })
  .join(" L");
const pentagon = [0, 1, 2, 3, 4]
  .map((i) => { const a = ((2 * Math.PI) / 5) * i - Math.PI / 2; return `${(50 + 48 * Math.cos(a)).toFixed(1)} ${(54 + 48 * Math.sin(a)).toFixed(1)}`; })
  .join(" L");

export const SHAPES: Record<Hue, Shape> = {
  company: { name: "circle", path: "M50 4a46 46 0 1 0 0.01 0Z", solid: "sphere" },
  debt: { name: "square", path: "M12 12H88V88H12Z", solid: "cube" },
  rating: { name: "diamond", path: "M50 0L100 50L50 100L0 50Z", solid: "octahedron" },
  firm: { name: "triangle", path: "M50 4L98 92H2Z", solid: "cone" },
  person: { name: "hexagon", path: `M${hexagon}Z`, solid: "hexagon" },
  other: { name: "pentagon", path: `M${pentagon}Z`, solid: "dodecahedron" },
};

/** The shape as an SVG image, filled black: Sigma's image program tints it with the node colour. */
export function shapeImage(hue: Hue): string {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="128" height="128"><path d="${SHAPES[hue].path}" fill="#000"/></svg>`;
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
}
