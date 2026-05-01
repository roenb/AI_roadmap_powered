import React, { createContext, useContext, useEffect, useState } from 'react';

// --- VOS ENGINE (Visual Operating System) ---
// Handles the 'Matrix-like' visual overlays and system states.

interface VOSContextType {
  isActive: boolean;
  toggleVOS: () => void;
  scanlinesEnabled: boolean;
}

const VOSContext = createContext<VOSContextType | undefined>(undefined);

export const useVOS = () => {
  const context = useContext(VOSContext);
  if (!context) {
    // Return a safe default if used outside provider to prevent crashes
    return { isActive: false, toggleVOS: () => {}, scanlinesEnabled: false };
  }
  return context;
};

export const VOSEngineProvider = ({ children }: { children: React.ReactNode }) => {
  const [isActive, setIsActive] = useState(false);
  const [scanlinesEnabled, setScanlinesEnabled] = useState(false);

  const toggleVOS = () => {
    setIsActive((prev) => !prev);
    setScanlinesEnabled((prev) => !prev);
  };

  return (
    <VOSContext.Provider value={{ isActive, toggleVOS, scanlinesEnabled }}>
      {children}
    </VOSContext.Provider>
  );
};

// Default export to satisfy page routing if imported dynamically
export default function VOSEnginePage() {
  return <div>VOS Engine System Module Loaded</div>;
}