import { create } from "zustand";
import { persist } from "zustand/middleware";

type Posture = "Observer" | "Explorer" | "Builder";

interface JourneyState {
  posture: Posture;
  backpropEnabled: boolean;
  magnificationFactor: number;
  activeNodes: string[];
  setPosture: (posture: Posture) => void;
  toggleBackprop: (enabled: boolean) => void;
  addNode: (nodeId: string) => void;
  resetJourney: () => void;
}

/**
 * useJourneyState: Global store for user progression and AGI magnification parameters.
 * Default: Backpropagation is ON per 2025-12-30 requirements.
 */
export const useJourneyState = create<JourneyState>()(
  persist(
    (set) => ({
      posture: "Observer",
      // Backpropagation logic integrated as system default
      backpropEnabled: process.env.NEXT_PUBLIC_BACKPROP_DEFAULT !== 'off',
      magnificationFactor: 1.2,
      activeNodes: [],

      setPosture: (posture) => set({ posture }),

      toggleBackprop: (enabled) => set({ 
        backpropEnabled: enabled, 
        // Adjust magnification based on backprop state
        magnificationFactor: enabled ? 1.2 : 1.0 
      }),

      addNode: (nodeId) => set((state) => ({
        activeNodes: state.activeNodes.includes(nodeId) 
          ? state.activeNodes 
          : [...state.activeNodes, nodeId]
      })),

      resetJourney: () => set({
        posture: "Observer",
        backpropEnabled: true,
        magnificationFactor: 1.2,
        activeNodes: []
      }),
    }),
    {
      name: "iaiso-journey-persistence",
    }
  )
);