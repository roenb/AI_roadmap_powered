import React from 'react';
import {
  Box,
  VStack,
  Heading,
  Text,
  Button,
  useColorModeValue,
  HStack,
  Icon,
  Divider,
} from '@chakra-ui/react';
import { FaHistory, FaArrowRight, FaLock } from 'react-icons/fa';
import { useUserProfile } from '../context/UserProfileContext';
import { useJourney } from '../context/JourneyContext';
import { motion } from 'framer-motion';

const MotionBox = motion(Box);

export const TimelineSection = ({ viewMode }: { viewMode: 'story' | 'mechanics' }) => {
  const { analysis, manualProfile, clearProfile, setManualProfile } = useUserProfile();
  // FIX: Destructure 'currentStage' and 'setCurrentStage' to match JourneyContextType
  const { currentStage, setCurrentStage } = useJourney();
  
  const isMember = !!analysis;

  const handleProceed = () => {
    setCurrentStage('CONVERSION');
  };

  return (
    <VStack spacing={10} w="full" py={20}>
      <VStack spacing={4} textAlign="center">
        <HStack color="cyan.400">
          <Icon as={FaHistory} />
          <Text fontWeight="bold" letterSpacing="widest" fontSize="xs">
            TEMPORAL TRAJECTORY
          </Text>
        </HStack>
        <Heading color="white" size="xl">
          The Road to 2028
        </Heading>
        <Text color="gray.400" maxW="2xl">
          Analyze the projected milestones as agentic intelligence scales across the global professional landscape.
        </Text>
      </VStack>

      <Box position="relative" w="full" maxW="4xl">
        <Divider orientation="vertical" position="absolute" left="50%" h="full" borderColor="whiteAlpha.200" />
        
        {/* Timeline Items would go here */}
        
        <MotionBox
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true }}
          pt={10}
          textAlign="center"
        >
          {!isMember ? (
            <VStack bg="whiteAlpha.50" p={8} borderRadius="xl" border="1px dashed" borderColor="whiteAlpha.300">
              <Icon as={FaLock} color="gray.500" w={8} h={8} />
              <Text color="gray.400">Initialize your profile to unlock specific role trajectories.</Text>
              <Button colorScheme="cyan" onClick={() => setCurrentStage('ONBOARDING')}>
                Begin Initialization
              </Button>
            </VStack>
          ) : (
            <Button 
              rightIcon={<FaArrowRight />} 
              colorScheme="purple" 
              size="lg" 
              onClick={handleProceed}
            >
              Continue to Strategic Integration
            </Button>
          )}
        </MotionBox>
      </Box>
    </VStack>
  );
};