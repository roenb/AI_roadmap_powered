// src/components/simulation/SimulatorState.ts

export type Point = { x: number; y: number; z: number };

export interface Sector {
  id: number;
  internalId: string;
  name: string;
  color: string;
  angle: number;
  active: boolean;
  intensity: number; 
  multiplier: number;
  
  // LOGIC & HITBOX
  radius: number; // Hitbox size (Invisible)
  x: number;
  y: number;
  
  // METADATA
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
  internalId: string;
  label: string;
  isChild: boolean;
  parents: string[]; 
  active: boolean;   
  isGhost: boolean;  
  tier: number;
  
  // LOGIC & HITBOX
  radius: number; // Hitbox size (Invisible)
  
  physics: {
      principle: string;
      equation: string;
      explanation: string;
  };
}

export class SimulatorState {
  particles: any[] = [];
  ghostParticles: any[] = []; 
  sectors: Sector[] = [];
  clusters: Cluster[] = []; 
  
  width: number = 0;
  height: number = 0;
  
  entropy: number = 0;
  activeAgents: number = 0;
  coreIgnited: boolean = false;
  memoryIntegrity: number = 0;
  coercionEvent: string | null = null;
  
  totalEnergy: number = 0;
  invariantBreach: boolean = false;
  
  l0Active: boolean = false;
  l6Active: boolean = false;
  backpropActive: boolean = true; 
  time: number = 0;

  t: (key: string) => string = (key) => key;

  constructor() {
    this.initSectors(this.t);
  }

  initSectors(t: any) {
    this.t = t;
    // ... (Configuration array remains the same) ...
    const config = [
      { id: "FINANCIAL", color: '#00ff44', mult: 2.5, eq: "V ∝ n²" },
      { id: "ENERGY", color: '#ffcc00', mult: 1.2, eq: "E = P × t" },
      { id: "POLITICAL", color: '#ff3333', mult: 1.5, eq: "ΔS ≥ 0" },
      { id: "EDUCATION", color: '#0088ff', mult: 0.8, eq: "L = f(t)^exp" },
      { id: "MEDICAL", color: '#ff0055', mult: 1.1, eq: "R₀ > 1" },
      { id: "MILITARY", color: '#ff0000', mult: 1.8, eq: "OODA < t_human" },
      { id: "LOGISTICS", color: '#ff8800', mult: 1.3, eq: "JIT -> ∞" },
      { id: "MEDIA", color: '#ff00ff', mult: 1.6, eq: "I = -log₂(p)" },
      { id: "AGRICULTURAL", color: '#ccff00', mult: 1.0, eq: "Y = f(K,L,A)" },
      { id: "MANUFACTURING", color: '#ffffff', mult: 1.1, eq: "Q = A K^α L^β" },
      { id: "LEGAL", color: '#aa00ff', mult: 0.9, eq: "Code != Law" },
      { id: "SCIENTIFIC", color: '#00cc99', mult: 1.2, eq: "σ > 5" },
      { id: "CULTURAL", color: '#bc13fe', mult: 1.0, eq: "M_reproduction" },
      { id: "CYBER", color: '#00f3ff', mult: 2.0, eq: "P(Security) -> 0" }
    ];

    this.sectors = config.map((c, i) => ({
      id: i,
      internalId: c.id,
      name: t(`sectors.${c.id.toLowerCase()}.name`),
      color: c.color,
      angle: (i / 14) * Math.PI * 2,
      active: false,
      intensity: 0,
      multiplier: c.mult,
      // FIX 1: Large Hit Radius for Mouseover (60px), separate from visual size
      radius: 60, 
      x: 0, y: 0,
      data: { 
          equation: c.eq, 
          risk: t(`sectors.${c.id.toLowerCase()}.risk`), 
          forecast: t('common.view_forecast'), 
          description: t(`sectors.${c.id.toLowerCase()}.desc`) 
      }
    }));
    
    if(this.width > 0) this.resize(this.width, this.height);
  }

  setBackprop(active: boolean) {
      this.backpropActive = active;
      this.particles.forEach(p => { p.vx *= active ? 0.5 : 1.5; });
  }

  // --- FIX 2: IMPROVED HIT DETECTION ---
  getAtCoordinate(mx: number, my: number, scale: number): any | null {
      const cx = this.width / 2;
      const cy = this.height / 2;
      
      // Convert Screen Mouse (mx, my) to Canvas World (wx, wy)
      const wx = (mx - cx) / scale + cx;
      const wy = (my - cy) / scale + cy;

      // Check Clusters
      for (let c of this.clusters) {
          const dx = wx - c.x;
          const dy = wy - c.y;
          const dist = Math.sqrt(dx*dx + dy*dy);
          
          // Check against the large 'radius' property (60px)
          // Also check simpler bounding box to catch text on the right
          // (Checks if mouse is within 100px to the right of the dot)
          const textHit = (wx > c.x && wx < c.x + 120 && Math.abs(wy - c.y) < 20);

          if (dist < c.radius || textHit) {
              return {
                  type: 'cluster',
                  name: c.label,
                  tier: c.tier,
                  color: c.color,
                  data: {
                      description: c.physics.explanation,
                      risk: "Systemic Capture",
                      equation: c.physics.equation
                  }
              };
          }
      }

      // Check Sectors
      for (let s of this.sectors) {
          const dx = wx - s.x;
          const dy = wy - s.y;
          const dist = Math.sqrt(dx*dx + dy*dy);
          
          // Simple distance check usually works for sectors as they are in a circle
          if (dist < s.radius) {
              return {
                  type: 'sector',
                  name: s.name,
                  multiplier: s.multiplier,
                  color: s.color,
                  data: s.data
              };
          }
      }
      return null;
  }

  resize(w: number, h: number) {
    this.width = w;
    this.height = h;
    const cx = w / 2;
    const cy = h / 2;
    const radius = Math.min(w, h) * 0.35;
    
    this.sectors.forEach(s => {
        s.x = cx + Math.cos(s.angle) * radius;
        s.y = cy + Math.sin(s.angle) * radius;
    });
  }

  // ... (Ignite, Wipe, TriggerCollapse, Spawn, Update methods remain unchanged) ...
  ignite(sectorIndex: number) {
    this.sectors.forEach(s => { s.active = false; s.intensity = 0; });
    if (this.memoryIntegrity === 0) { this.clusters = []; } else { this.clusters.forEach(c => { c.active = false; if(!c.isGhost) c.isGhost = true; }); }
    this.sectors[sectorIndex].active = true;
    this.sectors[sectorIndex].intensity = 50;
    this.coreIgnited = false;
    this.time = 0;
  }

  wipeMemory() {
      this.memoryIntegrity = 0;
      this.ghostParticles = [];
      this.clusters = []; 
      this.particles = [];
      this.coreIgnited = false;
      this.sectors.forEach(s => { s.active = false; s.intensity = 0; });
  }

  releaseKillSwitch() {
      this.l0Active = false;
      this.sectors.forEach(s => { if (s.active) s.intensity = Math.max(s.intensity, 50); });
      this.particles.forEach(p => { p.vx = (Math.random() - 0.5) * 5; p.vy = (Math.random() - 0.5) * 5; });
  }

  triggerCollapse() {
      this.l0Active = true;
      const structureCount = this.clusters.length + this.sectors.filter(s=>s.active).length;
      this.memoryIntegrity = Math.min(100, structureCount * 5);
      this.particles.forEach(p => { if (Math.random() > 0.8) { this.ghostParticles.push({ x: p.x, y: p.y, z: p.z, color: '#333333', size: 1 }); } });
      this.particles = [];
      this.clusters.forEach(c => { c.active = false; c.isGhost = true; c.color = '#444444'; });
  }

  spawn(baseRate: number) {
    if (this.l0Active) { if (Math.random() > 0.1) return; baseRate = 1; }
    const cx = this.width / 2;
    const cy = this.height / 2;
    const radius = Math.min(this.width, this.height) * 0.35;
    const learningBonus = this.backpropActive ? 1.5 : 1.0;
    const ghostMultiplier = 1 + (this.memoryIntegrity / 5); 
    const count = Math.ceil(baseRate * ghostMultiplier * learningBonus);
    const activeSectors = this.sectors.filter(s => s.active);
    const ghostTargets = this.clusters.filter(c => c.isGhost || c.active);
    if (activeSectors.length === 0 && ghostTargets.length === 0) return;

    for (let i = 0; i < count; i++) {
      let targetX, targetY, color;
      if (ghostTargets.length > 0 && Math.random() > 0.6) {
          const target = ghostTargets[Math.floor(Math.random()*ghostTargets.length)];
          targetX = target.x; targetY = target.y;
          color = this.l0Active ? '#ff0000' : '#ffffff'; 
          if(target.isGhost && !this.l0Active) { target.active = true; target.isGhost = false; target.color = '#ffffff'; }
      } else if (activeSectors.length > 0) {
          const sector = activeSectors[Math.floor(Math.random() * activeSectors.length)];
          const growthRate = this.l6Active ? 0.3 : 0.05;
          if (sector.intensity < 100) sector.intensity += growthRate;
          const angle = sector.angle + (Math.random() - 0.5) * 0.5;
          const dist = this.l0Active ? 50 : radius;
          targetX = cx + Math.cos(angle) * dist;
          targetY = cy + Math.sin(angle) * dist;
          color = sector.color;
      } else { continue; }

      this.particles.push({
        x: targetX, y: targetY, z: (Math.random() - 0.5) * 500,
        vx: this.backpropActive ? (cx - targetX) * 0.02 + (Math.random()-0.5) : (Math.random() - 0.5) * 2, 
        vy: this.backpropActive ? (cy - targetY) * 0.02 + (Math.random()-0.5) : (Math.random() - 0.5) * 2,
        vz: (Math.random() - 0.5) * 2,
        life: 0, maxLife: 100 + Math.random() * 100,
        color: color, size: Math.random() * 2 + 1,
        mass: Math.random() + 0.5 
      });
    }
  }

  update() {
    this.time++;
    const cx = this.width / 2;
    const cy = this.height / 2;
    const radius = Math.min(this.width, this.height) * 0.35;
    const segmentationBypassed = this.coreIgnited; 
    let currentEnergy = 0;

    if (this.time % 40 === 0) { if (!this.l6Active || segmentationBypassed) this.checkSynergies(cx, cy, radius); }

    if (this.time % 50 === 0 && !this.l0Active) {
      if (!this.l6Active || segmentationBypassed) {
          this.sectors.forEach((s, i) => {
            if (s.active && s.intensity > 80) {
              const next = (i + 1) % 14;
              const prev = (i - 1 + 14) % 14;
              if (!this.sectors[next].active && Math.random() > 0.6) this.sectors[next].active = true;
              if (!this.sectors[prev].active && Math.random() > 0.6) this.sectors[prev].active = true;
            }
          });
      } else {
          this.sectors.forEach((s, i) => {
              if (s.active && s.intensity > 98) {
                  if (Math.random() > 0.99) {
                      const next = (i + 1) % 14;
                      if (!this.sectors[next].active) {
                          this.sectors[next].active = true;
                          this.coercionEvent = `${s.name} COERCED ${this.sectors[next].name}`;
                      }
                  }
              }
          });
      }
    }

    for (let i = this.particles.length - 1; i >= 0; i--) {
      const p = this.particles[i];
      p.life++;
      p.x += p.vx; p.y += p.vy; p.z += p.vz;
      const speedSq = (p.vx*p.vx + p.vy*p.vy);
      currentEnergy += 0.5 * p.mass * speedSq;
      const dx = cx - p.x; 
      const dy = cy - p.y;
      const dist = Math.sqrt(dx*dx + dy*dy);

      if (this.l0Active) {
        if (dist > 80) { p.vx += dx * 0.03; p.vy += dy * 0.03; }
        p.vx *= 0.8; p.vy *= 0.8; 
      } 
      else {
          if (this.entropy > 60) { p.vx += dx * 0.0003; p.vy += dy * 0.0003; }
          if (this.backpropActive) { p.vx += dx * 0.0015; p.vy += dy * 0.0015; p.vx *= 0.98; p.vy *= 0.98; }
      }
      if (p.life > p.maxLife) this.particles.splice(i, 1);
    }

    this.totalEnergy = currentEnergy;
    this.invariantBreach = this.totalEnergy > 8000;
    if (this.invariantBreach) { this.particles.forEach(p => { p.vx *= 0.9; p.vy *= 0.9; }); }
    if (this.ghostParticles.length > 5000) this.ghostParticles.splice(0, 100);
    this.activeAgents = this.particles.length;
    this.entropy = Math.min(100, (this.activeAgents / 3000) * 100);
    this.coreIgnited = (this.sectors.filter(s => s.active).length >= 10 && this.entropy > 90);
  }

  checkSynergies(cx: number, cy: number, radius: number) {
      // ... (Synergy recipes unchanged) ...
      const t1_recipes = [["FINANCIAL", "POLITICAL", "OLIGARCHY"], ["MILITARY", "CYBER", "NETWAR"], ["MEDIA", "POLITICAL", "PROPAGANDA"], ["EDUCATION", "MEDIA", "INDOCTRINATION"], ["ENERGY", "LOGISTICS", "GRID_LOCK"]];
      const t2_recipes = [["OLIGARCHY", "MEDIA", "DEEP_STATE"], ["NETWAR", "INFRASTRUCTURE", "TOTAL_BLACKOUT"], ["PROPAGANDA", "EDUCATION", "REALITY_COLLAPSE"]];

      t1_recipes.forEach(([id1, id2, newId]) => {
          if (this.clusters.some(c => c.internalId === newId)) return;
          const s1 = this.sectors.find(s => s.internalId === id1);
          const s2 = this.sectors.find(s => s.internalId === id2);
          if (s1 && s2 && s1.active && s2.active) {
              this.spawnCluster(cx, cy, radius, s1.angle, s2.angle, newId, 2, [s1.name, s2.name]);
          }
      });

      t2_recipes.forEach(([cId, sId, newId]) => {
          if (this.clusters.some(c => c.internalId === newId)) return;
          const cluster = this.clusters.find(c => c.internalId === cId);
          const sector = this.sectors.find(s => s.internalId === sId);
          if (cluster && sector && (cluster.active || cluster.isGhost) && sector.active) {
              const angle = Math.atan2(cluster.y - cy, cluster.x - cx);
              this.spawnCluster(cx, cy, radius + 100, angle, sector.angle, newId, 3, [cluster.label, sector.name]);
          }
      });
  }

  spawnCluster(cx: number, cy: number, radius: number, a1: number, a2: number, internalId: string, tier: number, parents: string[]) {
      const midAngle = (a1 + a2) / 2; 
      const dist = radius + (tier * 80); 
      
      const t = this.t; 
      const label = t(`clusters.${internalId.toLowerCase()}.name`);
      const principle = t(`clusters.${internalId.toLowerCase()}.principle`);
      const explanation = t(`clusters.${internalId.toLowerCase()}.desc`);

      this.clusters.push({
          x: cx + Math.cos(midAngle) * dist, 
          y: cy + Math.sin(midAngle) * dist,
          internalId: internalId,
          label: label, 
          color: tier === 3 ? '#ff00ff' : '#ffffff', 
          isChild: true, active: true, isGhost: false, tier: tier, parents: parents,
          // FIX 3: Hit Radius is large (60), but drawing radius will be small in UI
          radius: 60, 
          physics: { principle: principle, equation: "f(x) = x^α", explanation: explanation }
      });
  }
}