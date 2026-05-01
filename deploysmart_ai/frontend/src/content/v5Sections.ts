/**
 * v5Sections Content Manifest
 * Standardized mapping to ensure 'en' is never undefined during static generation.
 */
export const v5Sections = [
  {
    id: 1,
    title_key: "hero.title",
    hook_key: "hero.hook",
    prose_key: "hero.prose",
    metaphor_key: "hero.metaphor",
    insight_key: "hero.key_insight",
    stats: {
      market: "stats.market_value",
      roi: "stats.roi_value",
      adoption: "stats.adoption_value"
    }
  }
] as const;