import { getPipelineManifest } from '../lib/PipelineArchitect';

interface ForecastTier {
  title: string;
  match_probability: number;
  risk_multiplier: number;
  emerging_tasks: string[];
}

interface JobCluster {
  base_disruption_index: number;
  tiers: ForecastTier[];
}

/**
 * SmartJobForecaster: Predicts career trajectories using neural market clusters.
 * Integration: Applies AGI Magnification via Backpropagation logic by default.
 */
export const SmartJobForecaster = {
  calculateForecast: (cluster: JobCluster, selectedTierIndex: number) => {
    const manifest = getPipelineManifest();
    
    // FIX: Explicitly type tierData to avoid 'never' type error
    const tierData: ForecastTier | undefined = cluster.tiers[selectedTierIndex];

    if (!tierData) {
      throw new Error(`[FORECASTER] Invalid tier index: ${selectedTierIndex}`);
    }

    /**
     * AGI Magnification Logic [2025-12-30]
     * The disruption score is magnified when backprop is enabled to provide
     * high-fidelity AGI impact analysis.
     */
    const baseDisruption = cluster.base_disruption_index * tierData.risk_multiplier;
    const magnificationFactor = manifest.backpropEnabled ? manifest.magnificationFactor : 1.0;
    
    const magnifiedDisruption = parseFloat((baseDisruption * magnificationFactor).toFixed(4));

    return {
      targetRole: tierData.title,
      confidence: tierData.match_probability,
      disruptionScore: magnifiedDisruption,
      keyTasks: tierData.emerging_tasks,
      metadata: {
        backpropActive: manifest.backpropEnabled,
        magnificationApplied: magnificationFactor > 1.0
      }
    };
  }
};