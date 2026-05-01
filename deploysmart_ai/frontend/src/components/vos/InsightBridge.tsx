import React from 'react';
import { Box, Text, VStack, Icon, Tooltip } from '@chakra-ui/react';
import { keyframes } from '@emotion/react';
import { FaFingerprint } from 'react-icons/fa';

const shhhPulse = keyframes`
  0% { transform: scale(1); box-shadow: 0 0 0 0 rgba(255, 90, 95, 0.7); }
  70% { transform: scale(1.15); box-shadow: 0 0 0 10px rgba(255, 90, 95, 0); }
  100% { transform: scale(1); box-shadow: 0 0 0 0 rgba(255, 90, 95, 0); }
`;

export const InsightAttractor = ({ guidance, question }: { guidance: string; question: string }) => (
  <Tooltip 
    label={
      <VStack align="start" p={3} spacing={2}>
        <Text fontWeight="bold" color="#FF7A7E">{guidance}</Text>
        <Text fontSize="xs" color="whiteAlpha.900">{question}</Text>
      </VStack>
    }
    bg="rgba(2, 6, 23, 0.95)" border="1px solid #FF5A5F" hasArrow backdropFilter="blur(10px)"
  >
    <Box
      as="button" 
      animation={`${shhhPulse} 3s infinite`} 
      bg="#FF5A5F" 
      p={3}
      borderRadius="full" 
      color="white" 
      zIndex={100} 
      boxShadow="0 0 20px #FF5A5F"
      _hover={{ transform: 'scale(1.2)' }}
      transition="transform 0.2s"
    >
      <Icon as={FaFingerprint} />
    </Box>
  </Tooltip>
);