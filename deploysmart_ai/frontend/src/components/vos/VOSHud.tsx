import React from 'react';
import { useVOS } from './VOSEngine';

/**
 * VOSHud: Reality Engine Instrumentation Overlay
 */
const VOSHud = () => {
  const { status, version } = useVOS();

  return (
    <div className="vos-hud-container">
      {/* HUD Content */}
    </div>
  );
};

// FIX: Ensure default export so VOSEngine can import it without braces
export { VOSHud };
export default VOSHud;