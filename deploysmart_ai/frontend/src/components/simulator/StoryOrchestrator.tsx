import React from 'react';
import { VStack, Text, Heading, Box, Badge } from '@chakra-ui/react';
import { useUserProfile } from '../context/UserProfileContext';

export const StoryOrchestrator = () => {
  const { profile } = useUserProfile() as any;
  
  const isEmpowered = !!profile?.linkedinData || !!profile?.hasHistory;
  const isGuest = !!profile?.industry && !isEmpowered;
  const accentColor = isEmpowered ? "#FF007A" : isGuest ? "#00F2FF" : "#4A5568";

  return (
    <VStack align="start" spacing={8} p={10} position="relative" className="glass-panel">
      <Box position="absolute" left={0} top={0} bottom={0} w="2px" bgGradient={`linear(to-b, ${accentColor}, transparent)`} />
      <VStack align="start" spacing={2}>
        <Badge variant="outline" borderColor={accentColor} color={accentColor} px={3} py={1} borderRadius="0px" fontSize="9px">
          {isEmpowered ? "PHASE: EMPOWERED" : isGuest ? "PHASE: ALIGNED" : "PHASE: ENTROPY"}
        </Badge>
        <Heading className="font-burst" size="2xl" lineHeight="0.9">
          {!isGuest && !isEmpowered ? "NEURAL DISPLACEMENT" : isGuest ? "STRUCTURAL ALIGNMENT" : "EMPIRICAL DOMINANCE"}
        </Heading>
      </VStack>
      <Text fontSize="xl" maxW="xl" color="whiteAlpha.800" fontWeight="medium">
        {!isGuest && !isEmpowered ? "The wave is moving. Without industry calibration, your trajectory remains stochastic. Select your professional node to reveal your IAIso containment path." : isGuest ? `Pattern recognition confirmed for ${profile.industry}. Individual history required for calibration.` : "Structural alignment achieved. Your voice is now data-backed and secured."}
      </Text>
    </VStack>
  );
};