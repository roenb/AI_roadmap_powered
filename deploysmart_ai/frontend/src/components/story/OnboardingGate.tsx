import React, { useState } from 'react';
import {
  Box,
  VStack,
  Heading,
  Text,
  Input,
  Button,
  useToast,
  FormControl,
  FormLabel,
  Select,
} from '@chakra-ui/react';
import { useUserProfile } from '../context/UserProfileContext';
import { useJourney } from '../context/JourneyContext';

export const OnboardingGate = () => {
  const { manualProfile, setManualProfile } = useUserProfile();
  // FIX: Changed 'stage' to 'currentStage' to match JourneyContextType
  const { currentStage, advanceStage } = useJourney();
  const toast = useToast();

  const [industry, setIndustry] = useState('');
  const [role, setRole] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!industry || !role) {
      toast({
        title: "Required Fields",
        description: "Please select your industry and current role.",
        status: "warning",
        duration: 3000,
      });
      return;
    }

    setIsSubmitting(true);
    
    // Simulate processing delay for effect
    setTimeout(() => {
        setManualProfile({ industry, role, years: 5 });
        advanceStage(); // Move to the next stage (e.g., STORY)
        setIsSubmitting(false);
    }, 800);
  };

  return (
    <Box maxW="md" mx="auto" mt={20} p={8} bg="gray.900" borderRadius="xl" border="1px solid" borderColor="cyan.900">
      <form onSubmit={handleSubmit}>
        <VStack spacing={6} align="stretch">
          <Heading size="lg" color="cyan.400">Initialize Neural Profile</Heading>
          <Text color="gray.400" fontSize="sm">
            Input your current professional parameters to begin the agentic evolution forecast.
          </Text>

          <FormControl isRequired>
            <FormLabel color="gray.300">Industry</FormLabel>
            <Select 
              placeholder="Select industry" 
              color="white" 
              onChange={(e) => setIndustry(e.target.value)}
            >
              <option value="finance">Finance</option>
              <option value="tech">Technology</option>
              <option value="healthcare">Healthcare</option>
              <option value="manufacturing">Manufacturing</option>
            </Select>
          </FormControl>

          <FormControl isRequired>
            <FormLabel color="gray.300">Current Role</FormLabel>
            <Input 
              placeholder="e.g. Operations Manager" 
              color="white"
              value={role}
              onChange={(e) => setRole(e.target.value)}
            />
          </FormControl>

          <Button
            type="submit"
            colorScheme="cyan"
            isLoading={isSubmitting}
            loadingText="Syncing..."
            width="full"
          >
            Begin Simulation
          </Button>
        </VStack>
      </form>
    </Box>
  );
};