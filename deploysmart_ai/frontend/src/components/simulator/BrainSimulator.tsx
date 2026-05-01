import React, { useRef, useEffect, useState, useCallback } from 'react';
import { Box, Button, HStack, Text, VStack, useColorModeValue, Icon, Badge } from '@chakra-ui/react';
import { motion } from 'framer-motion';
import { FaPlay, FaPause, FaRedo, FaMicrochip } from 'react-icons/fa';
import { BrainPhysics } from './BrainState';

// [FIX] Use Framer Motion v10 compatible syntax: motion(Component)
const MotionButton = motion(Button);
const MotionBox = motion(Box);
const MotionHStack = motion(HStack);

export default function BrainSimulator() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  // Initialize physics engine safely
  const [physics] = useState(() => {
    try {
      return new BrainPhysics();
    } catch (e) {
      console.error("Failed to init BrainPhysics", e);
      return null;
    }
  });
  const [isRunning, setIsRunning] = useState(true);
  const [stats, setStats] = useState({ entropy: 0, coherence: 100 });

  const animate = useCallback(() => {
    if (!canvasRef.current || !containerRef.current || !physics) return;
    const ctx = canvasRef.current.getContext('2d');
    if (!ctx) return;

    // Responsive Canvas Resizing
    const { clientWidth, clientHeight } = containerRef.current;
    if (canvasRef.current.width !== clientWidth || canvasRef.current.height !== clientHeight) {
       canvasRef.current.width = clientWidth;
       canvasRef.current.height = clientHeight;
    }

    // Physics Loop
    if (isRunning) {
       if (physics.update) physics.update(clientWidth, clientHeight);
    }
    if (physics.draw) physics.draw(ctx, clientWidth, clientHeight);

    // Mock stats if physics doesn't provide them yet
    const currentEntropy = (physics as any).calculateEntropy ? (physics as any).calculateEntropy() : Math.random() * 15;
    setStats(prev => ({
       entropy: currentEntropy,
       coherence: 100 - currentEntropy
    }));

    requestAnimationFrame(animate);
  }, [physics, isRunning]);

  useEffect(() => {
    const handle = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(handle);
  }, [animate]);

  return (
    <MotionBox
       ref={containerRef}
       initial={{ opacity: 0 }}
       animate={{ opacity: 1 }}
       transition={{ duration: 1 }}
       w="100%"
       h="600px"
       position="relative"
       bg="black"
       borderRadius="xl"
       overflow="hidden"
       border="1px solid"
       borderColor="whiteAlpha.200"
       boxShadow="0 0 40px rgba(0, 0, 0, 0.5)"
    >
       <canvas ref={canvasRef} style={{ display: 'block', width: '100%', height: '100%' }} />

       {/* Heads-Up Display (HUD) */}
       <Box position="absolute" top={4} left={4} pointerEvents="none">
          <VStack align="start" spacing={1}>
             <Badge colorScheme="purple" variant="solid" fontSize="0.6em">NEURAL ENGINE V5.0</Badge>
             <Text color="cyan.400" fontSize="xs" fontFamily="monospace">ENTROPY: {stats.entropy.toFixed(2)}%</Text>
             <Text color={stats.coherence > 80 ? "green.400" : "red.400"} fontSize="xs" fontFamily="monospace">
               COHERENCE: {stats.coherence.toFixed(1)}%
             </Text>
          </VStack>
       </Box>

       {/* Controls */}
       <MotionHStack position="absolute" bottom={4} right={4} spacing={2}>
          <MotionButton
             size="xs"
             colorScheme={isRunning ? "cyan" : "green"}
             onClick={() => setIsRunning(!isRunning)}
             whileHover={{ scale: 1.05 }}
             whileTap={{ scale: 0.95 }}
             leftIcon={isRunning ? <Icon as={FaPause} /> : <Icon as={FaPlay} />}
          >
             {isRunning ? "FREEZE STATE" : "RESUME SIM"}
          </MotionButton>
          <MotionButton
             size="xs"
             variant="outline"
             colorScheme="whiteAlpha"
             onClick={() => physics && physics.reset && physics.reset()}
             whileHover={{ scale: 1.05 }}
             whileTap={{ scale: 0.95 }}
             leftIcon={<Icon as={FaRedo} />}
          >
             RESET
          </MotionButton>
       </MotionHStack>
    </MotionBox>
  );
}