import React, { useState, useEffect } from 'react';
import { Box, VStack, Heading, Text, Button, Progress, HStack, Badge } from '@chakra-ui/react';
import { motion, AnimatePresence } from 'framer-motion';
import { FaPlay, FaPause, FaForward } from 'react-icons/fa';

// [FIX] Use Framer Motion v10 compatible syntax
const MotionBox = motion(Box);

const TIMELINE_DATA = [
  { year: 2025, title: "Algorithmic Displacement", impact: "Low", desc: "Junior analysis roles absorbed by LLMs. Efficiency gains mask structural erosion." },
  { year: 2026, title: "Agentic Swarms", impact: "Medium", desc: "Autonomous agents begin managing cross-platform workflows without human oversight." },
  { year: 2027, title: "Structural Decoupling", impact: "High", desc: "Capital efficiency decouples from headcount. Traditional organizational charts fail." },
  { year: 2028, title: "Recursive Improvement", impact: "Critical", desc: "Systems self-optimize. The 'Human-in-the-Loop' becomes the bottleneck." }
];

export const ForecastStory = () => {
  const [currentYear, setCurrentYear] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);

  useEffect(() => {
    let interval: any;
    if (isPlaying) {
      interval = setInterval(() => {
        setCurrentYear(prev => (prev + 1) % TIMELINE_DATA.length);
      }, 4000);
    }
    return () => clearInterval(interval);
  }, [isPlaying]);

  const activeData = TIMELINE_DATA[currentYear];

  return (
    <Box p={6} bg="whiteAlpha.50" borderRadius="xl" border="1px solid" borderColor="whiteAlpha.200">
      <VStack spacing={8} align="stretch">
        <HStack justify="space-between">
            <Heading size="md" color="cyan.400">Forecast Timeline: {activeData.year}</Heading>
            <HStack>
                <Button size="sm" onClick={() => setIsPlaying(!isPlaying)} leftIcon={isPlaying ? <FaPause /> : <FaPlay />}>
                    {isPlaying ? "Pause" : "Auto-Play"}
                </Button>
                <Button size="sm" onClick={() => setCurrentYear((currentYear + 1) % TIMELINE_DATA.length)}>
                    <FaForward />
                </Button>
            </HStack>
        </HStack>

        <Progress value={((currentYear + 1) / TIMELINE_DATA.length) * 100} colorScheme="cyan" size="xs" borderRadius="full" />

        <AnimatePresence mode="wait">
            <MotionBox
                key={activeData.year}
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                transition={{ duration: 0.5 }}
            >
                <VStack align="start" spacing={4} p={6} bg="blackAlpha.500" borderRadius="lg" border="1px solid" borderColor="whiteAlpha.100">
                    <Badge colorScheme={activeData.impact === 'Critical' ? 'red' : 'blue'}>
                        IMPACT: {activeData.impact}
                    </Badge>
                    <Heading size="lg" color="white">{activeData.title}</Heading>
                    <Text fontSize="xl" color="gray.300">{activeData.desc}</Text>
                </VStack>
            </MotionBox>
        </AnimatePresence>
      </VStack>
    </Box>
  );
};

export default ForecastStory;