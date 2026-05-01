export type Point = { x: number; y: number; z: number };

export interface Sector {
  id: number;
  name: string;
  color: string;
  angle: number;
  active: boolean;
  intensity: number;
  multiplier: number;
  data: {
      equation: string;
      risk: string;
      forecast: string;
      description: string;
  };
}

export interface Cluster {
  x: number; y: number;
  color: string;
  label: string;
  isChild: boolean;
  parents: string[];
  active: boolean;
  isGhost: boolean;
  tier: number;
  physics: {
      principle: string;
      equation: string;
      explanation: string;
  };
}

export class BrainPhysics {
  particles: Array<{x: number, y: number, vx: number, vy: number, size: number, color: string}> = [];

  constructor() {
    this.reset();
  }

  reset() {
    this.particles = [];
    // Initialize neural nodes
    for (let i = 0; i < 60; i++) {
      this.particles.push({
        x: Math.random() * 300,
        y: Math.random() * 300,
        vx: (Math.random() - 0.5) * 1.5,
        vy: (Math.random() - 0.5) * 1.5,
        size: Math.random() * 2 + 1,
        color: Math.random() > 0.5 ? '#0BC5EA' : '#9F7AEA' // Cyan and Purple brand colors
      });
    }
  }

  update(width: number, height: number) {
    this.particles.forEach(p => {
      p.x += p.vx;
      p.y += p.vy;

      // Bounce off walls
      if (p.x < 0 || p.x > width) p.vx *= -1;
      if (p.y < 0 || p.y > height) p.vy *= -1;
    });
  }

  draw(ctx: CanvasRenderingContext2D, width: number, height: number) {
    ctx.clearRect(0, 0, width, height);
    
    // Draw neural connections (synapses)
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.05)';
    ctx.lineWidth = 1;
    for (let i = 0; i < this.particles.length; i++) {
        for (let j = i + 1; j < this.particles.length; j++) {
            const dx = this.particles[i].x - this.particles[j].x;
            const dy = this.particles[i].y - this.particles[j].y;
            const dist = Math.sqrt(dx * dx + dy * dy);
            // Connect if close enough
            if (dist < 100) {
                ctx.beginPath();
                ctx.moveTo(this.particles[i].x, this.particles[i].y);
                ctx.lineTo(this.particles[j].x, this.particles[j].y);
                ctx.stroke();
            }
        }
    }

    // Draw nodes
    this.particles.forEach(p => {
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
      ctx.fillStyle = p.color;
      ctx.fill();
    });
  }

  calculateEntropy() {
    // Simulate system entropy calculation
    return 12 + Math.random() * 3; 
  }
}