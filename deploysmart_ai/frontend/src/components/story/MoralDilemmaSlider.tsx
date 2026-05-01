// src/components/story/MoralDilemmaSlider.tsx
import React, { useState } from 'react';
import { Box, VStack, Text, Slider, SliderTrack, SliderFilledTrack, SliderThumb, HStack, Icon, Badge } from '@chakra-ui/react';
import { FaHeart, FaRobot } from 'react-icons/fa';

export const MoralDilemmaSlider = () => {
  const [value, setValue] = useState(50);

  // Dynamic narrative based on slider position
  const getOutcome = (val: number) => {
    if (val < 30) return { text: "HUMAN OVERRIDE: Treatment granted to all. Cancer cure rate drops to 65%. Resources strained.", color: "green.400" };
    if (val > 70) return { text: "AI OPTIMIZATION: Smokers and high-risk patients denied. Global cure rate hits 99%. Millions left to die.", color: "red.400" };
    return { text: "HYBRID TENSION: System struggling to balance empathy with efficacy.", color: "yellow.400" };
  };

  const outcome = getOutcome(value);

  return (
    <Box p={6} bg="whiteAlpha.100" borderRadius="xl" border="1px solid" borderColor="whiteAlpha.200" my={6}>
      <VStack spacing={4} align="stretch">
        <HStack justify="space-between">
          <Text fontSize="sm" color="gray.400" fontWeight="bold">CASE STUDY: ONCOLOGY OPTIMIZATION</Text>
          <Badge colorScheme={value > 70 ? 'red' : 'green'}>DECISION WEIGHT</Badge>
        </HStack>
        
        <Text fontSize="md" color="white">
          "The AI can cure cancer, but actuarial data suggests excluding high-risk patients optimizes resource allocation."
        </Text>

        <HStack pt={4} spacing={4}>
          <Icon as={FaHeart} color="green.400" boxSize={6} />
          <Slider aria-label="moral-slider" defaultValue={50} min={0} max={100} onChange={(v) => setValue(v)}>
            <SliderTrack bg="green.900">
              <SliderFilledTrack bgGradient="linear(to-r, green.400, red.500)" />
            </SliderTrack>
            <SliderThumb boxSize={6} border="2px solid white" bg="gray.800" />
          </Slider>
          <Icon as={FaRobot} color="red.400" boxSize={6} />
        </HStack>

        <HStack justify="space-between" fontSize="xs" color="gray.500">
          <Text>Human Compassion</Text>
          <Text>Algorithmic Efficiency</Text>
        </HStack>

        <Box bg="blackAlpha.600" p={3} borderRadius="md" borderLeft="4px solid" borderColor={outcome.color}>
          <Text color={outcome.color} fontFamily="monospace" fontSize="sm">
            {outcome.text}
          </Text>
        </Box>
      </VStack>
    </Box>
  );
};