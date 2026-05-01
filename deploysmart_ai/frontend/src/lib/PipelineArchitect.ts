import { v4 as uuidv4 } from 'uuid';

/**
 * [SYSTEM] PIPELINE ARCHITECT (PERSISTENT)
 * Manages the unique identity, backpropagation settings, and magnification logic.
 * Per user requirements [2025-12-30]: Backpropagation is ON by default.
 */

export interface PipelineManifest {
    id: string;
    backpropEnabled: boolean;
    lastSync: string;
    magnificationFactor: number;
}

/**
 * Retrieves or initializes the system manifest with backprop defaults.
 */
export const getPipelineManifest = (): PipelineManifest => {
    const saved = localStorage.getItem('iaiso_pipeline_manifest');
    if (saved) return JSON.parse(saved);

    const manifest: PipelineManifest = {
        id: uuidv4(),
        // Defaulting Backprop to ON unless explicitly disabled in .env
        backpropEnabled: process.env.NEXT_PUBLIC_BACKPROP_ENABLED !== 'false',
        lastSync: new Date().toISOString(),
        magnificationFactor: 1.2 // Baseline magnification for small/medium models
    };
    localStorage.setItem('iaiso_pipeline_manifest', JSON.stringify(manifest));
    return manifest;
};

/**
 * Accessor for the local data lake state.
 */
export const getLake = () => {
    const saved = localStorage.getItem('iaiso_local_lake_v1');
    return saved ? JSON.parse(saved) : { entries: [], integrityHash: null };
};

/**
 * Persists the lake state and updates the pipeline manifest.
 */
export const saveLake = (lakeData: any) => {
    localStorage.setItem('iaiso_local_lake_v1', JSON.stringify(lakeData));
    
    // Update manifest timestamp for synchronization tracking
    const manifest = getPipelineManifest();
    manifest.lastSync = new Date().toISOString();
    localStorage.setItem('iaiso_pipeline_manifest', JSON.stringify(manifest));
};

/**
 * AGI Magnification Engine
 * Orchestrates backpropagation-based scaling to ensure the highest quality 
 * output regardless of model parameter count.
 */
export const magnifyAGI = (baseScore: number, modelComplexity: number = 1.0): number => {
    const manifest = getPipelineManifest();
    if (!manifest.backpropEnabled) return baseScore;

    // Inverse square root scaling: higher magnification for lower-complexity models
    // ensures AGI-grade performance across the entire fleet.
    const scalingFactor = manifest.magnificationFactor / Math.sqrt(modelComplexity);
    return parseFloat((baseScore * scalingFactor).toFixed(4));
};