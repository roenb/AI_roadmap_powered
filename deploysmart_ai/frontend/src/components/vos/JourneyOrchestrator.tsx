import React, { useState } from 'react';
import { Box, Container, Fade } from '@chakra-ui/react';
import { useJourney } from '../context/JourneyContext';

// Placeholder imports for the components we built earlier
import AgenticEvolutionStory from '../story/AgenticEvolutionStory';
// FIX: Changed to named import to resolve "Module has no default export" error
import { ConversionGateway } from '../story/ConversionGateway'; 

interface UserState {
  id: number;
  activeStage: string;
}

export const JourneyOrchestrator = () => {
  const { currentStage } = useJourney();

  return (
    <Box minH="100vh" bg="black">
       {currentStage === 'STORY' && <AgenticEvolutionStory />}
       {currentStage === 'CONVERSION' && <ConversionGateway />}
    </Box>
  );
};