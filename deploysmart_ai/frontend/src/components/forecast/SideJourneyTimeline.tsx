import React from 'react';
import { Box, VStack } from '@chakra-ui/react';
import { TimelineMilestone } from './TimelineMilestone';

const MILESTONES = [
  {
    year: "2024",
    title: "The Awakening",
    description: "Generative AI reaches consumer mass adoption. Initial disruption in creative and support sectors.",
    impact: "MODERATE"
  },
  {
    year: "2025",
    title: "Agentic Integration",
    description: "AI agents begin handling complex, multi-step workflows autonomously. Middle management roles affected.",
    impact: "HIGH"
  },
  {
    year: "2026",
    title: "The Great Displacement",
    description: "Standardized cognitive labor is fully automated. Reskilling becomes a survival necessity.",
    impact: "CRITICAL"
  },
  {
    year: "2028",
    title: "Synthetic Economy",
    description: "AI-generated value surpasses human-generated GDP in digital sectors. New 'Human-in-the-Loop' roles emerge.",
    impact: "TRANSFORMATIVE"
  }
];

export const SideJourneyTimeline = () => {
  return (
    <Box position="relative" w="full" maxW="container.xl" mx="auto" py={10}>
      {/* Central Line */}
      <Box 
        position="absolute" 
        left={{ base: "20px", md: "50%" }} 
        top={0} 
        bottom={0} 
        w="2px" 
        bgGradient="linear(to-b, cyan.500, purple.500, transparent)" 
        transform={{ md: "translateX(-50%)" }}
      />
      
      <VStack spacing={0} w="full">
        {MILESTONES.map((m, i) => (
          <TimelineMilestone 
            key={i} 
            {...m} 
            isLeft={i % 2 === 0} 
          />
        ))}
      </VStack>
    </Box>
  );
};

export default SideJourneyTimeline;