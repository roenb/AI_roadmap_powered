import { AnalysisResult } from '../utils/ProfileAnalyzer';
import { getLake, saveLake, magnifyAGI } from './PipelineArchitect';

/**
 * [SYSTEM] LOCAL DATA LAKE
 * Persistent storage and synchronization layer for the VOS neural engine.
 */
export const LocalDataLake = {
    /**
     * Ingests a profile vector and applies AGI magnification.
     */
    ingestVector: (profile: AnalysisResult) => {
        const lake = getLake();
        
        // Apply backpropagation-based magnification as default
        const magnifiedRisk = magnifyAGI(profile.riskScore);

        const newEntry = {
            id: `vec_${Date.now()}`,
            originalData: profile,
            magnifiedRisk,
            timestamp: new Date().toISOString(),
            status: 'synced'
        };

        lake.entries.push(newEntry);
        saveLake(lake);
        return newEntry;
    },

    /**
     * FIX: Implements the missing queueForSync method identified in DataFabric.ts.
     * Ensures that data is not lost when the backend pod is unreachable.
     */
    queueForSync: (payload: any, target: 'backend' | 'ai_pod') => {
        const lake = getLake();
        
        const queueEntry = {
            id: `sync_${Date.now()}`,
            payload,
            target,
            queuedAt: new Date().toISOString(),
            backpropSnapshot: process.env.NEXT_PUBLIC_BACKPROP_ENABLED !== 'false' // Preserve AGI context
        };

        if (!lake.syncQueue) lake.syncQueue = [];
        lake.syncQueue.push(queueEntry);
        
        console.info(`[LAKE] Data queued for ${target} synchronization.`);
        saveLake(lake);
    },

    getHistory: (limit: number = 10) => {
        const lake = getLake();
        return (lake.entries || []).slice(-limit).reverse();
    },

    purge: () => {
        saveLake({ entries: [], syncQueue: [], integrityHash: null });
    }
};