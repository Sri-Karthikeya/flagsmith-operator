// The tricky one: the flag name is built at runtime, so text search cannot see it.
export function themeEnabled(flagsmith, theme) {
  return flagsmith.hasFeature("dark-" + theme);
}
