import React from 'react';
import { Box, HStack, Icon, Text, Progress } from '@chakra-ui/react';
import { FaGithub, FaExclamationTriangle, FaCheckCircle } from 'react-icons/fa';
import { motion } from 'framer-motion';

// [FIX] Use Framer Motion for animations instead of broken Chakra keyframes import
const MotionBox = motion(Box);

export interface GitHubActionBridgeProps {
  chaosLevel?: number;
  riskLevel?: number;
  variant?: 'standard' | 'minimal';
}

export const GitHubActionBridge: React.FC<GitHubActionBridgeProps> = ({
  chaosLevel,
  riskLevel,
  variant = 'standard',
}) => {
  // Normalize input: Use riskLevel if present, fallback to chaosLevel, default to 0
  const level = riskLevel !== undefined ? riskLevel : (chaosLevel || 0);
  const isCritical = level > 75;
  const colorScheme = isCritical ? 'red' : level > 40 ? 'orange' : 'green';

  return (
    <MotionBox
      p={3}
      bg="whiteAlpha.100"
      borderRadius="lg"
      border="1px solid"
      borderColor={isCritical ? 'red.500' : 'whiteAlpha.200'}
      // [FIX] Pulse animation using Framer Motion props
      animate={isCritical ? {
        opacity: [0.8, 1, 0.8],
        boxShadow: [
          "0 0 0px rgba(255, 0, 0, 0)",
          "0 0 12px rgba(255, 0, 0, 0.4)",
          "0 0 0px rgba(255, 0, 0, 0)"
        ]
      } : {}}
      transition={isCritical ? {
        duration: 2,
        repeat: Infinity,
        ease: "easeInOut"
      } : undefined}
    >
      <HStack justify="space-between" mb={2}>
        <HStack>
          <Icon as={FaGithub} color={isCritical ? 'red.400' : 'white'} />
          <Text fontSize="xs" fontWeight="bold" color="gray.300" letterSpacing="wide">
            CI/CD BRIDGE
          </Text>
        </HStack>
        <Icon 
          as={isCritical ? FaExclamationTriangle : FaCheckCircle} 
          color={isCritical ? 'red.400' : 'green.400'} 
          w={3} h={3}
        />
      </HStack>

      <Progress
        value={level}
        size="xs"
        colorScheme={colorScheme}
        borderRadius="full"
        bg="whiteAlpha.200"
      />

      <Text fontSize="xx-small" color="gray.500" mt={1} textAlign="right">
        INTEGRITY: {100 - Math.min(level, 100)}%
      </Text>
    </MotionBox>
  );
};

export default GitHubActionBridge;