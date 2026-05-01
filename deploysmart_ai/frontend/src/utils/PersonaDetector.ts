import { UserPersona } from '../data/StoryContentMatrix';

/**
 * Heuristic engine to infer user persona based on session telemetry.
 */
export class PersonaDetector {
  private static startTime = Date.now();
  private static scrollEvents = 0;
  private static clickEvents = 0;
  private static maxScrollDepth = 0;

  static init() {
    if (typeof window === 'undefined') return;
    this.startTime = Date.now();
    window.addEventListener('scroll', this.handleScroll);
    window.addEventListener('click', this.handleClick);
  }

  static handleScroll = () => {
    this.scrollEvents++;
    const scrollPercent = (window.scrollY + window.innerHeight) / document.body.scrollHeight * 100;
    if (scrollPercent > this.maxScrollDepth) this.maxScrollDepth = scrollPercent;
  };

  static handleClick = () => {
    this.clickEvents++;
  };

  static getPersona(): UserPersona {
    const duration = (Date.now() - this.startTime) / 1000; // seconds

    // 1. SKIMMER: Fast scroll, low time, deep reach
    if (duration < 30 && this.maxScrollDepth > 80) return 'SKIMMER';

    // 2. ENGAGED: High time, high interaction, reasonable depth
    if (duration > 60 && this.clickEvents > 3) return 'ENGAGED';

    // 3. SKEPTIC: Low interaction, stays at top (Hero/HUD), low scroll depth
    if (duration > 45 && this.maxScrollDepth < 30) return 'SKEPTIC';

    // 4. CURIOUS: Moderate stats (Default behavior)
    if (duration > 15) return 'CURIOUS';

    return 'DEFAULT';
  }
}