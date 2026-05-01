import React, { createContext, useContext, useState, ReactNode } from 'react';

// Define the valid stages of the user journey
export type JourneyStage = 'LANDING' | 'ONBOARDING' | 'STORY' | 'CONVERSION' | 'DASHBOARD';

interface JourneyContextType {
  currentStage: JourneyStage;
  setCurrentStage: (stage: JourneyStage) => void;
  advanceStage: () => void;
}

const JourneyContext = createContext<JourneyContextType | undefined>(undefined);

export const JourneyProvider = ({ children }: { children: ReactNode }) => {
  const [currentStage, setCurrentStage] = useState<JourneyStage>('LANDING');

  const advanceStage = () => {
    const stages: JourneyStage[] = ['LANDING', 'ONBOARDING', 'STORY', 'CONVERSION', 'DASHBOARD'];
    const currentIndex = stages.indexOf(currentStage);
    if (currentIndex < stages.length - 1) {
      setCurrentStage(stages[currentIndex + 1]);
    }
  };

  return (
    <JourneyContext.Provider value={{ currentStage, setCurrentStage, advanceStage }}>
      {children}
    </JourneyContext.Provider>
  );
};

export const useJourney = () => {
  const context = useContext(JourneyContext);
  if (!context) {
    throw new Error('useJourney must be used within a JourneyProvider');
  }
  return context;
};