import React, { useState, useEffect } from 'react';
import { Box, VStack, HStack, Text, Slider, SliderTrack, SliderFilledTrack, SliderThumb, SimpleGrid, CircularProgress, CircularProgressLabel, Badge, Icon, Tooltip } from '@chakra-ui/react';
import { FaAtom, FaWeightHanging, FaWind, FaExclamationTriangle, FaShieldAlt } from 'react-icons/fa';
import { useUserProfile } from '../context/UserProfileContext';
import { calculatePhysics, PhysicsState } from '../../utils/PhysicsEngine';
import { motion } from 'framer-motion';

const StatDial = ({ label, value, color, icon, help }: any) => (
  <VStack>
    <HStack mb={2} color={`${color}.400`}>
        <Icon as={icon} />
        <Text fontSize="xs" fontWeight="bold" letterSpacing="widest">{label}</Text>
    </HStack>
    <CircularProgress value={value} color={`${color}.400`} size="120px" thickness="8px" trackColor="whiteAlpha.100" capIsRound>
        <CircularProgressLabel color="white" fontWeight="bold" fontSize="xl">{Math.round(value)}%</CircularProgressLabel>
    </CircularProgress>
    <Text fontSize="xx-small" color="gray.500" maxW="120px" textAlign="center">{help}</Text>
  </VStack>
);

export const EntropyDashboard = () => {
  const { analysis } = useUserProfile();
  const [physics, setPhysics] = useState<PhysicsState | null>(null);
  const [simulatedThreshold, setSimulatedThreshold] = useState(50);

  useEffect(() => {
    if (analysis) {
        setPhysics(calculatePhysics(analysis));
    }
  }, [analysis]);

  if (!physics) return null;

  const isSafe = physics.entropy > (simulatedThreshold * 0.8);

  return (
    <Box w="full" py={10}>
        <Box 
            bg="blackAlpha.800" 
            border="1px solid" 
            borderColor={isSafe ? "cyan.500" : "red.500"} 
            borderRadius="2xl" 
            p={8} 
            position="relative"
            boxShadow={isSafe ? "0 0 30px rgba(0, 240, 255, 0.1)" : "0 0 50px rgba(255, 0, 0, 0.2)"}
            transition="all 0.5s ease"
        >
            <HStack justify="space-between" mb={8} borderBottom="1px solid" borderColor="whiteAlpha.200" pb={4}>
                <VStack align="start" spacing={0}>
                    <Text fontSize="xs" color="gray.400">SIMULATION TARGET</Text>
                    <Text fontSize="xl" fontWeight="bold" color="white">{analysis?.currentRole.toUpperCase()}</Text>
                </VStack>
                <Badge 
                    colorScheme={isSafe ? "cyan" : "red"} 
                    fontSize="md" 
                    px={3} 
                    py={1}
                    variant="solid"
                >
                    {isSafe ? "ORBIT STABLE" : "ORBIT DECAYING"}
                </Badge>
            </HStack>

            <SimpleGrid columns={{ base: 1, md: 3 }} spacing={8} mb={12}>
                <StatDial 
                    label="TASK ENTROPY" 
                    value={physics.entropy} 
                    color="purple" 
                    icon={FaAtom} 
                    help="Complexity & Unpredictability of your daily tasks."
                />
                <StatDial 
                    label="AI GRAVITY" 
                    value={physics.gravity} 
                    color="orange" 
                    icon={FaWeightHanging} 
                    help="Downward pressure from LLM automation capability."
                />
                <StatDial 
                    label="FRICTION" 
                    value={physics.friction} 
                    color="green" 
                    icon={FaWind} 
                    help="Regulatory & Social drag slowing down AI adoption."
                />
            </SimpleGrid>

            <Box bg="whiteAlpha.50" p={6} borderRadius="xl">
                <HStack justify="space-between" mb={4}>
                    <HStack>
                        <Icon as={FaShieldAlt} color="cyan.400" />
                        <Text fontSize="sm" fontWeight="bold">SIMULATE: Human-in-the-Loop Threshold</Text>
                    </HStack>
                    <Text fontSize="xs" color="gray.400">{simulatedThreshold}% Required Intervention</Text>
                </HStack>
                
                <Slider 
                    aria-label="threshold-slider" 
                    defaultValue={50} 
                    min={0} 
                    max={100} 
                    onChange={(v) => setSimulatedThreshold(v)}
                >
                    <SliderTrack bg="red.900">
                        <SliderFilledTrack bgGradient="linear(to-r, red.500, cyan.500)" />
                    </SliderTrack>
                    <SliderThumb boxSize={6} borderColor="white" borderWidth={2} />
                </Slider>

                <Text fontSize="xs" color="gray.400" mt={4}>
                    Adjust the slider. If your <b>Task Entropy</b> (Purple Dial) is lower than this threshold, your role is mathematically obsolete.
                </Text>
            </Box>

            <HStack justify="center" mt={8} spacing={2} opacity={0.6}>
                <Text fontFamily="monospace" fontSize="xs" color="gray.500">RISK = ( GRAVITY - FRICTION ) / ENTROPY</Text>
            </HStack>
        </Box>
    </Box>
  );
};