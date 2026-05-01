import React from 'react';
import { Box, VStack, HStack, Text, Progress, SimpleGrid, Badge, Icon, Divider } from '@chakra-ui/react';
import { FaExclamationTriangle, FaCheckCircle, FaArrowRight, FaBrain, FaTrashAlt } from 'react-icons/fa';
import { useUserProfile } from '../context/UserProfileContext';
import { getScenario } from '../../data/IndustryMatrix';

export const DeepAnalysisReport = () => {
  const { analysis, manualProfile } = useUserProfile();
  
  // 1. Resolve Data
  const role = analysis?.currentRole || manualProfile?.role || 'Professional';
  const riskScore = analysis?.riskScore || 50;
  const scenario = getScenario(role);
  
  // 2. Skill Logic (Heuristic Matching)
  // In a real app, this would use vector embeddings. Here, we simulate the find.
  const userSkills = analysis?.topSkills || [];
  
  // Identify "Atrophy" skills (User has them, but they are Legacy)
  const atrophyDetected = userSkills.filter(s => 
    scenario.skills.legacy.some(l => s.toLowerCase().includes(l.toLowerCase()))
  );

  // Identify "Gap" skills (User lacks them, but they are Future)
  const missingSkills = scenario.skills.future.filter(f => 
    !userSkills.some(u => u.toLowerCase().includes(f.toLowerCase()))
  );

  return (
    <Box mt={6} p={1} bgGradient="linear(to-br, red.900, purple.900)" borderRadius="xl" boxShadow="0 0 40px rgba(255, 0, 80, 0.2)">
      <Box bg="#050A14" p={6} borderRadius="xl" position="relative" overflow="hidden">
        {/* Header */}
        <HStack justify="space-between" mb={6}>
            <VStack align="start" spacing={0}>
                <HStack color="brand.neonPink">
                    <Icon as={FaBrain} />
                    <Text fontSize="sm" fontWeight="bold" letterSpacing="widest">DEEP VECTOR ANALYSIS</Text>
                </HStack>
                <Text fontSize="xs" color="gray.500">Target: {role.toUpperCase()}</Text>
            </VStack>
            <VStack align="end" spacing={0}>
                <Text fontSize="3xl" fontWeight="bold" color={riskScore > 60 ? "red.500" : "orange.400"} lineHeight={1}>
                    {riskScore}%
                </Text>
                <Text fontSize="xx-small" color="gray.500">DISPLACEMENT PROBABILITY</Text>
            </VStack>
        </HStack>

        <Divider borderColor="whiteAlpha.200" mb={6} />

        {/* 1. SKILL GAP VISUALIZER */}
        <SimpleGrid columns={{ base: 1, md: 2 }} spacing={8} mb={8}>
            {/* ATROPHY ZONE */}
            <Box>
                <HStack mb={3} color="red.400">
                    <Icon as={FaTrashAlt} size="xs" />
                    <Text fontSize="xs" fontWeight="bold">ATROPHY ZONE (DEPRECATING)</Text>
                </HStack>
                <VStack align="stretch" spacing={2}>
                    {(atrophyDetected.length > 0 ? atrophyDetected : scenario.skills.legacy.slice(0, 3)).map((s, i) => (
                        <HStack key={i} justify="space-between" bg="whiteAlpha.50" p={2} borderRadius="md" borderLeft="2px solid" borderColor="red.500">
                            <Text fontSize="xs" color="gray.400">{s}</Text>
                            <Badge colorScheme="red" variant="solid" fontSize="xx-small">-15% VAL</Badge>
                        </HStack>
                    ))}
                </VStack>
            </Box>

            {/* SOVEREIGN GAP */}
            <Box>
                <HStack mb={3} color="green.400">
                    <Icon as={FaCheckCircle} size="xs" />
                    <Text fontSize="xs" fontWeight="bold">SOVEREIGN GAP (REQUIRED)</Text>
                </HStack>
                <VStack align="stretch" spacing={2}>
                    {missingSkills.slice(0, 3).map((s, i) => (
                        <HStack key={i} justify="space-between" bg="whiteAlpha.50" p={2} borderRadius="md" borderLeft="2px solid" borderColor="green.500">
                            <Text fontSize="xs" color="white">{s}</Text>
                            <Badge colorScheme="green" variant="outline" fontSize="xx-small">MISSING</Badge>
                        </HStack>
                    ))}
                </VStack>
            </Box>
        </SimpleGrid>

        {/* 2. ROLE EVOLUTION PATH */}
        <Box bg="whiteAlpha.50" p={4} borderRadius="lg" border="1px dashed" borderColor="whiteAlpha.200">
            <Text fontSize="xs" color="gray.500" mb={3} textAlign="center">CALCULATED EVOLUTION VECTOR</Text>
            <HStack justify="space-between" align="center">
                <VStack spacing={1}>
                    <Badge colorScheme="gray">NOW</Badge>
                    <Text fontSize="xs" fontWeight="bold" color="white" maxW="100px" textAlign="center">{role}</Text>
                </VStack>
                
                <Icon as={FaArrowRight} color="gray.600" />
                
                <VStack spacing={1}>
                    <Badge colorScheme="purple">2026 PIVOT</Badge>
                    <Text fontSize="xs" fontWeight="bold" color="purple.300" maxW="120px" textAlign="center">{scenario.pivot_roles[2] || 'Bridge Specialist'}</Text>
                </VStack>

                <Icon as={FaArrowRight} color="brand.neonPink" />

                <VStack spacing={1}>
                    <Badge colorScheme="pink">2028 TARGET</Badge>
                    <Text fontSize="xs" fontWeight="bold" color="brand.neonPink" maxW="120px" textAlign="center">{scenario.pivot_roles[0]}</Text>
                </VStack>
            </HStack>
        </Box>

      </Box>
    </Box>
  );
};