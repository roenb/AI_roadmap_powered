import { AnalysisResult } from '../utils/ProfileAnalyzer';
import { LocalDataLake } from './LocalDataLake';
import { getLake } from './PipelineArchitect';

const API_BASE = '/api/proxy/ai_pod';

/**
 * DataFabric orchestrates the flow between the UI and the underlying AI services.
 */
export const processNeuralVector = async (payload: AnalysisResult) => {
  try {
    // Attempt to utilize the high-speed backend bridge
    const response = await fetch(`${API_BASE}/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    if (!response.ok) throw new Error("Backend Link Interrupted");

    const result = await response.json();
    return LocalDataLake.ingestVector(result);

  } catch (error) {
    console.warn("[DATA FABRIC] Offline Mode. Using Client-Side Heuristics.");
    
    // Trigger AGI magnification on client-side even in offline mode
    const fallbackEntry = LocalDataLake.ingestVector(payload);
    
    // FIX: Queue for later synchronization when connection is restored
    LocalDataLake.queueForSync(payload, 'backend');

    return { ...fallbackEntry, queued: true };
  }
};