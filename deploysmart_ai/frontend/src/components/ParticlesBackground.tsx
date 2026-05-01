import React, { useCallback, useState } from 'react';
import Particles from 'react-tsparticles';
import { loadFull } from 'tsparticles';
import type { Engine } from 'tsparticles-engine';

/**
 * Default global particle background.
 * 🚫 NO Brain Engine / VOS coupling
 * 🚫 NO dynamic state tied to navigation
 * ✅ Deterministic, stable, route-safe
 */
const ParticlesBackground = () => {
  const [initError, setInitError] = useState(false);

  const particlesInit = useCallback(async (engine: Engine) => {
    try {
      await loadFull(engine);
    } catch (err) {
      console.error('[ParticlesBackground] init error:', err);
      setInitError(true);
    }
  }, []);

  // Fallback: solid background if particles fail
  if (initError) {
    return (
      <div
        style={{
          position: 'fixed',
          inset: 0,
          backgroundColor: '#050a14',
          zIndex: -1,
          pointerEvents: 'none'
        }}
      />
    );
  }

  return (
    <Particles
      id="tsparticles"
      init={particlesInit}
      options={{
        fullScreen: {
          enable: true,
          zIndex: -1
        },
        background: {
          color: { value: '#050a14' }
        },
        fpsLimit: 60,
        detectRetina: true,

        particles: {
          number: {
            value: 70,
            density: {
              enable: true,
              area: 900
            }
          },
          color: {
            value: ['#4A90E2', '#FF5A5F', '#FFFFFF']
          },
          opacity: {
            value: 0.35
          },
          size: {
            value: { min: 1, max: 3 }
          },
          links: {
            enable: true,
            distance: 140,
            color: '#4A90E2',
            opacity: 0.25,
            width: 1
          },
          move: {
            enable: true,
            speed: 0.6,
            direction: 'none',
            outModes: {
              default: 'bounce'
            }
          }
        },

        interactivity: {
          detectsOn: 'window',
          events: {
            onHover: {
              enable: true,
              mode: 'repulse'
            },
            resize: true
          },
          modes: {
            repulse: {
              distance: 120,
              duration: 0.4
            }
          }
        }
      }}
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: -1,
        pointerEvents: 'none'
      }}
    />
  );
};

export default ParticlesBackground;
