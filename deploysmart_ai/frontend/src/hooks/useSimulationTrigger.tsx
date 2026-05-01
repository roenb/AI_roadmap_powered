import React, { useState, useEffect, useRef } from 'react';
import { useToast, Box, HStack, VStack, Text, Icon } from '@chakra-ui/react';
import { FaMicrochip, FaArrowRight } from 'react-icons/fa';
import { useRouter } from 'next/router';

export const useSimulationTrigger = () => {
  const [interactionCount, setInteractionCount] = useState(0);
  const toast = useToast();
  const hasTriggered = useRef(false);
  const router = useRouter();

  const registerInteraction = () => {
    setInteractionCount(prev => prev + 1);
  };

  useEffect(() => {
    // TRIGGER LOGIC: After 3 interactions, show the toast
    if (interactionCount === 3 && !hasTriggered.current) {
      hasTriggered.current = true;
      
      toast({
        position: 'bottom-right',
        duration: 10000, // Disappears after 10s to not be annoying
        isClosable: true,
        render: () => (
          <Box 
            p={4} 
            bg="rgba(5, 10, 20, 0.95)" 
            borderLeft="4px solid" 
            borderColor="cyan.500"
            borderRadius="md"
            boxShadow="0 0 20px rgba(0, 243, 255, 0.2)"
            cursor="pointer"
            onClick={() => router.push('/simulate-ai-control')}
            transition="all 0.2s"
            _hover={{ transform: 'scale(1.02)' }}
          >
            <HStack align="start" spacing={4}>
              <Icon as={FaMicrochip} color="cyan.400" boxSize={5} mt={1} />
              <VStack align="start" spacing={0}>
                <Text color="white" fontWeight="bold" fontSize="sm">System Cognition Detected</Text>
                <Text color="gray.400" fontSize="xs">You are analyzing the pattern.</Text>
                <HStack spacing={2} mt={1}>
                    <Text color="cyan.400" fontSize="xs" fontWeight="bold">&gt; INITIALIZE SIMULATOR</Text>
                    <Icon as={FaArrowRight} color="cyan.400" boxSize={2} />
                </HStack>
              </VStack>
            </HStack>
          </Box>
        )
      });
    }
  }, [interactionCount, toast, router]);

  return { registerInteraction };
};