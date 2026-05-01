import React from 'react';
import { Box, VStack, Text, Heading, SimpleGrid, Icon } from '@chakra-ui/react';
import { FaLayerGroup, FaCogs } from 'react-icons/fa';

interface LayerVisualizerProps {
  registry: any;
  tier: string;
}

export const LayerVisualizer = ({ registry, tier }: LayerVisualizerProps) => {
  // FIX: Use type-safe filtering and optional chaining to prevent build error
  const activeSections = registry?.sections?.filter((s: any) => {
    // Check if roadmap_tier exists and is an array before calling includes
    if (Array.isArray(s.roadmap_tier)) {
      return s.roadmap_tier.includes(tier);
    }
    // Fallback: if it's a string, compare directly; otherwise exclude
    return s.roadmap_tier === tier;
  }) ?? [];

  return (
    <Box w="full" py={10}>
      <VStack spacing={8} align="stretch">
        <HStack spacing={3}>
          <Icon as={FaLayerGroup} color="purple.400" />
          <Heading size="md" color="white">Active Neural Layers: {tier.toUpperCase()}</Heading>
        </HStack>

        {activeSections.length > 0 ? (
          <SimpleGrid columns={{ base: 1, md: 2 }} gap={6}>
            {activeSections.map((section: any) => (
              <Box 
                key={section.id} 
                p={5} 
                bg="whiteAlpha.50" 
                borderRadius="lg" 
                border="1px solid" 
                borderColor="whiteAlpha.200"
              >
                <Text fontWeight="bold" color="cyan.300" mb={2}>
                  {section.content?.en?.title || 'Untitled Layer'}
                </Text>
                <Text fontSize="sm" color="gray.400">
                  {section.content?.en?.hook}
                </Text>
              </Box>
            ))}
          </SimpleGrid>
        ) : (
          <Box p={10} textAlign="center" border="1px dashed" borderColor="whiteAlpha.300" borderRadius="xl">
            <Text color="gray.500">No layers active for the current protocol level.</Text>
          </Box>
        )}
      </VStack>
    </Box>
  );
};

const HStack = ({ children, ...props }: any) => (
  <Box display="flex" alignItems="center" {...props}>
    {children}
  </Box>
);