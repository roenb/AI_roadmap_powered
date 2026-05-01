import { AnalysisResult } from './ProfileAnalyzer';
import { getPipelineManifest } from '../lib/PipelineArchitect';

/**
 * ForecastExportEngine: Generates high-fidelity PDF reports of neural trajectories.
 * Integrates AGI magnification metrics into the exported data.
 */
export const ForecastExportEngine = {
  generatePDF: async (analysis: AnalysisResult, token: string) => {
    const manifest = getPipelineManifest();

    const pdfPayload = {
      title: "Agentic Evolution Forecast",
      timestamp: new Date().toISOString(),
      data: analysis,
      metadata: {
        // Reflecting the 2025-12-30 backprop defaults in the report
        backprop_active: manifest.backpropEnabled,
        magnification_ratio: manifest.magnificationFactor,
        system_id: manifest.id
      }
    };

    try {
      /**
       * FIX: Grouped arguments to satisfy the 1-3 argument limit.
       * Using a standard POST structure: (url, body, config)
       */
      const response = await fetch('/api/export/pdf', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify(pdfPayload)
      });

      if (!response.ok) throw new Error("Export Link Failed");

      const result = await response.json();

      if (result.pdf_url) {
        window.open(result.pdf_url, '_blank');
        return { success: true, url: result.pdf_url };
      }
      
      return { success: false };
    } catch (error) {
      console.error("[EXPORT ENGINE] Failed to generate PDF:", error);
      return { success: false, error };
    }
  }
};