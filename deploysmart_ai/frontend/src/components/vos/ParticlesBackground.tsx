import React, { useCallback } from 'react';
import Particles from 'react-tsparticles';
import { loadFull } from 'tsparticles';
import type { Engine } from 'tsparticles-engine';
import { Box } from '@chakra-ui/react';

const ParticlesBackground = () => {
  const particlesInit = useCallback(async (engine: Engine) => {
    await loadFull(engine);
  }, []);

  return (
    <Box position="fixed" inset={0} zIndex={-1} pointerEvents="none" bg="brand.void">
      <Particles
        id="tsparticles"
        init={particlesInit}
        options={{
          fullScreen: { enable: false, zIndex: -1 },
          background: { color: { value: 'transparent' } },
          fpsLimit: 60,
          particles: {
            number: { value: 60, density: { enable: true, area: 800 } },
            color: { value: ['#4A90E2', '#FF5A5F', '#FFFFFF'] },
            opacity: { value: 0.4, random: true },
            size: { value: { min: 1, max: 3 } },
            links: {
              enable: true,
              distance: 150,
              color: '#4A90E2',
              opacity: 0.15,
              width: 1
            },
            move: {
              enable: true,
              speed: 0.8,
              direction: 'none',
              random: false,
              straight: false,
              outModes: { default: 'bounce' }
            }
          },
          interactivity: {
            events: {
              onHover: { enable: true, mode: 'repulse' },
              resize: true
            },
            modes: {
              repulse: { distance: 100, duration: 0.4 }
            }
          }
        }}
        style={{ width: '100%', height: '100%', position: 'absolute' }}
      />
    </Box>
  );
};

export default ParticlesBackground;