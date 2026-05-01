import { useMemo } from 'react';

interface Section {
  id: number;
  content: any;
  [key: string]: any;
}

/**
 * useForecastMerger combines static registry sections with dynamic labor market insights.
 * Updated to reflect correct property path 'global_automation_risk_by_year'.
 */
export const useForecastMerger = (registry: any, laborInsights: any) => {
  return useMemo(() => {
    if (!registry?.sections || !laborInsights) return registry?.sections || [];

    return registry.sections.map((section: Section) => {
      // 1. Deep copy the section to avoid mutating the registry
      const merged = JSON.parse(JSON.stringify(section));

      // 2. Resolve Labor Stats
      // FIX: Changed from .global_averages to .global_automation_risk_by_year per build error logs
      const stats = section.id === 4 ? laborInsights.global_automation_risk_by_year : null;

      if (stats) {
        // Merge stats into the data_visualization or enrichment layer of the section
        merged.dynamic_stats = stats;
        
        // Optionally update text content with the latest year's adoption rate
        if (stats['2025'] && merged.content?.en) {
           merged.content.en.key_insight += ` (Current Adoption: ${stats['2025'].automation_adoption_rate}%)`;
        }
      }

      return merged;
    });
  }, [registry, laborInsights]);
};