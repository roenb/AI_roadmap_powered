// components/vos/VOSEngine.tsx
import React, {
  createContext,
  useContext,
  useState,
  ReactNode,
} from 'react';

const VOSContext = createContext<any>(null);

/**
 * Global state provider for stageRank, orgSize, etc.
 * ❌ No layout logic (padding, backgrounds) included.
 */
export const VOSEngine = ({ children }: { children: ReactNode }) => {
  const [magnification, setMagnification] = useState(8.4);
  const [stageRank, setStageRank] = useState(1);
  const [orgSize, setOrgSize] = useState('mid'); // ✅ clean key
  const [backProp, setBackProp] = useState(true);

  return (
    <VOSContext.Provider
      value={{
        magnification,
        setMagnification,
        stageRank,
        setStageRank,
        orgSize,
        setOrgSize,
        backProp,
        setBackProp,
      }}
    >
      {children} {/* ❌ No layout box here */}
    </VOSContext.Provider>
  );
};

/**
 * Hook to access VOS state with safe defaults.
 */
export const useVOS = () => {
  const context = useContext(VOSContext);
  return (
    context || {
      magnification: 8.4,
      stageRank: 1,
      orgSize: 'mid',
      backProp: true,
    }
  );
};
