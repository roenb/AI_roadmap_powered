import React from 'react';
import { Box, VStack, Heading, Text, Badge, Divider } from '@chakra-ui/react';
import { motion } from 'framer-motion';

const MotionBox = motion(Box);

export const ReadinessHeader = ({ role, riskScore }: { role: string, riskScore: number }) => {
  const color = riskScore > 70 ? "red" : riskScore > 40 ? "orange" : "green";
  
  return (
    <VStack spacing={6} textAlign="center" mb={12} pt={10}>
        <MotionBox 
            initial={{ opacity: 0, y: -20 }} 
            animate={{ opacity: 1, y: 0 }} 
            transition={{ duration: 0.8 }}
        >
            <Badge colorScheme={color} variant="outline" fontSize="sm" px={3} py={1} mb={4}>
                VOS ANALYSIS v5.0
            </Badge>
            
            <Heading 
                as="h1" 
                size="2xl" 
                color="white" 
                className="font-burst" 
                letterSpacing="tight"
                textShadow={`0 0 30px ${color}`}
            >
                YOUR READINESS REPORT
            </Heading>
            
            <Text color="gray.400" fontSize="lg" maxW="2xl">
                We have analyzed the vector for <Box as="span" color="cyan.400" fontWeight="bold">{role}</Box> against the 2026 Agentic Horizon.
            </Text>
        </MotionBox>

        <Divider borderColor="whiteAlpha.200" maxW="md" />
    </VStack>
  );
};