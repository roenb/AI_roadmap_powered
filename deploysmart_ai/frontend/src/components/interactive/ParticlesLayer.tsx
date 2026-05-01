import dynamic from "next/dynamic";

const ParticlesBackground = dynamic(() => import("../ParticlesBackground"), {
  ssr: false,
});

export default function ParticlesLayer() {
  return <ParticlesBackground />;
}
