import React from 'react';
import { Box, VStack, Heading, Text, SimpleGrid, Badge, Progress, HStack } from '@chakra-ui/react';
import { motion } from 'framer-motion';

const MotionBox = motion(Box);

const JOBS = [
    { role: "Neural Interface Designer", growth: 95, color: "cyan" },
    { role: "AI Compliance Auditor", growth: 88, color: "green" },
    { role: "Synthetic Data Architect", growth: 92, color: "purple" },
    { role: "Human-Loop Supervisor", growth: 75, color: "orange" },
    { role: "Algorithm Ethicist", growth: 80, color: "pink" }
];

export const FutureJobsChart = () => {
  return (
    <Box py={10} w="full">
        <VStack spacing={8} w="full">
            <Heading size="lg" color="white" textAlign="left" w="full" className="font-burst">
                EMERGING ROLES (2026-2030)
            </Heading>
            <SimpleGrid columns={{ base: 1, md: 2 }} spacing={6} w="full">
                {JOBS.map((j, i) => (
                    <MotionBox 
                        key={i} 
                        p={5} 
                        bg="rgba(255,255,255,0.03)" 
                        borderRadius="lg"
                        border="1px solid rgba(255,255,255,0.05)"
                        whileHover={{ scale: 1.02, backgroundColor: "rgba(255,255,255,0.06)" }}
                        transition={{ duration: 0.2 }}
                    >
                        <HStack justify="space-between" mb={3}>
                            <Text color="white" fontWeight="bold" fontSize="sm">{j.role}</Text>
                            <Badge colorScheme={j.color} variant="subtle" fontSize="xs">+{j.growth}% Growth</Badge>
                        </HStack>
                        <Progress 
                            value={j.growth} 
                            colorScheme={j.color} 
                            size="xs" 
                            borderRadius="full" 
                            bg="whiteAlpha.100"
                        />
                    </MotionBox>
                ))}
            </SimpleGrid>
        </VStack>
    </Box>
  );
};

export default FutureJobsChart;