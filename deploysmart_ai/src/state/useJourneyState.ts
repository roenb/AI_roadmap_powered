import { create } from "zustand";

/**
 * Posture represents the behavioral classification of the user based on engagement signals.
 */
export type UserPosture = "Observer" | "Explorer" | "Builder";

interface JourneyState {
  posture: UserPosture;
  engagementScore: number;
  scrollDepth: number;
  hasSurveySignals: boolean;
  permissions: {
    canShare: boolean;
    canDownload: boolean;
  };
  // Actions
  setScrollDepth: (depth: number) => void;
  recordInteraction: (weight: number) => void;
  resetJourney: () => void;
}

/**
 * Global hook providing a single source of truth for the user's journey state.
 * Orchestrates consistency between header, timeline, and results components.
 */
export const useJourneyState = create<JourneyState>((set) => ({
  posture: "Observer",
  engagementScore: 0,
  scrollDepth: 0,
  hasSurveySignals: false,
  permissions: {
    canShare: false,
    canDownload: false,
  },

  setScrollDepth: (depth: number) => set({ scrollDepth: depth }),

  recordInteraction: (weight: number) =>
    set((state) => {
      const newScore = state.engagementScore + weight;

      // Posture logic: Observer (Low), Explorer (Mid), Builder (High/Active)
      let newPosture: UserPosture = "Observer";
      if (newScore > 10) {
        newPosture = "Builder";
      } else if (newScore > 3) {
        newPosture = "Explorer";
      }

      return {
        engagementScore: newScore,
        posture: newPosture,
        hasSurveySignals: true,
        permissions: {
          canShare: newScore > 2,
          canDownload: newScore > 7,
        },
      };
    }),

  resetJourney: () =>
    set({
      posture: "Observer",
      engagementScore: 0,
      scrollDepth: 0,
      hasSurveySignals: false,
      permissions: { canShare: false, canDownload: false },
    }),
}));
