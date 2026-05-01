// src/components/story/HistoricalGhost.tsx
import React from 'react';
import { Box, HStack, Text, Icon, VStack } from '@chakra-ui/react';
import { FaGhost } from 'react-icons/fa';

export const HistoricalGhost = ({ title, desc }: { title: string, desc: string }) => {
  return (
    <HStack 
      bg="linear-gradient(90deg, rgba(20,20,30,0) 0%, rgba(50,50,70,0.4) 50%, rgba(20,20,30,0) 100%)" 
      p={4} 
      borderRadius="md" 
      justify="center"
      spacing={4}
      mb={4}
    >
      <Icon as={FaGhost} color="whiteAlpha.400" />
      <VStack align="start" spacing={0}>
        <Text fontSize="xs" color="brand.electricBlue" letterSpacing="widest" textTransform="uppercase">
          Historical Parallel
        </Text>
        <Text fontSize="sm" color="whiteAlpha.800" fontWeight="bold">
          {title}
        </Text>
        <Text fontSize="xs" color="gray.500" maxW="sm">
          {desc}
        </Text>
      </VStack>
    </HStack>
  );
};