import React, { useEffect, useRef } from 'react';
import { Box } from '@chakra-ui/react';
import { useVOS } from './VOSEngine';

export const ParticlesLayer = () => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  // Safe VOS hook usage
  let particleColor = '#ffffff';
  try {
    const vosContext = useVOS();
    if (vosContext?.particleColor) particleColor = vosContext.particleColor;
  } catch (e) {}

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let animationFrameId: number;
    let particles: Array<{x: number, y: number, vx: number, vy: number, size: number, alpha: number}> = [];

    const CONNECTION_DIST = 120;
    const PARTICLE_DENSITY = 15000;

    const resize = () => {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
      initParticles();
    };

    const initParticles = () => {
      particles = [];
      const count = Math.floor((canvas.width * canvas.height) / PARTICLE_DENSITY);
      for (let i = 0; i < count; i++) {
        particles.push({
          x: Math.random() * canvas.width,
          y: Math.random() * canvas.height,
          vx: (Math.random() - 0.5) * 0.3,
          vy: (Math.random() - 0.5) * 0.3,
          size: Math.random() * 2 + 0.5,
          alpha: Math.random() * 0.5 + 0.1
        });
      }
    };

    const draw = () => {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        particles.forEach(p => {
            p.x += p.vx;
            p.y += p.vy;
            if (p.x < 0 || p.x > canvas.width) p.vx *= -1;
            if (p.y < 0 || p.y > canvas.height) p.vy *= -1;
            ctx.beginPath();
            ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
            ctx.fillStyle = particleColor;
            ctx.globalAlpha = p.alpha;
            ctx.fill();
        });
        ctx.strokeStyle = particleColor;
        ctx.lineWidth = 0.5;
        for(let i=0; i<particles.length; i++) {
            for(let j=i+1; j<particles.length; j++) {
                const dx = particles[i].x - particles[j].x;
                const dy = particles[i].y - particles[j].y;
                const dist = Math.sqrt(dx*dx + dy*dy);
                if (dist < CONNECTION_DIST) {
                    ctx.beginPath();
                    ctx.moveTo(particles[i].x, particles[i].y);
                    ctx.lineTo(particles[j].x, particles[j].y);
                    ctx.globalAlpha = (1 - dist/CONNECTION_DIST) * 0.15;
                    ctx.stroke();
                }
            }
        }
        animationFrameId = requestAnimationFrame(draw);
    };

    window.addEventListener('resize', resize);
    resize();
    draw();
    return () => {
        window.removeEventListener('resize', resize);
        cancelAnimationFrame(animationFrameId);
    };
  }, [particleColor]);

  return (
    <Box position="fixed" top={0} left={0} w="full" h="full" zIndex={0} pointerEvents="none" bg="transparent" opacity={0.6}>
        <canvas ref={canvasRef} style={{ display: 'block' }} />
    </Box>
  );
};

export default ParticlesLayer;