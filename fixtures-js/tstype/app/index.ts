import type { Shape } from "agpl-shapes";
export type { Opts } from "gpl-opts";
export * from "mit-helpers";

export const lazy = async (name: string) => {
  const fixed = await import("lazy-mit");
  const chosen = await import(name);
  return [fixed, chosen];
};

export const area = (s: Shape): number => s.width * s.height;
