import React from 'react';
import { Box, VStack, Heading, Text, Icon, Badge } from '@chakra-ui/react';
import { motion } from 'framer-motion';
import { FaExclamationTriangle, FaBroadcastTower } from 'react-icons/fa';

// [FIX] Use Framer Motion v10 compatible syntax: motion(Component)
// 'motion.create' was introduced in v11 and causes build errors in v10 environments.
const MotionBox = motion(Box);

type Props = {
  textOverride?: {
    title?: string;
    desc?: string;
  };
};

export const AutonomousFinanceCollapse: React.FC<Props> = ({ textOverride }) => {
  return (
    <MotionBox
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.5 }}
      p={6}
      border="1px solid"
      borderColor="red.500"
      borderRadius="lg"
      bg="rgba(255, 0, 0, 0.05)"
    >
      <VStack align="start" spacing={4}>
        <Badge colorScheme="red" variant="solid" px={2} py={1} borderRadius="md">
          <Icon as={FaExclamationTriangle} mr={2} />
          CRITICAL WARNING
        </Badge>
        
        <Heading size="md" color="red.300">
          {textOverride?.title || "Autonomous Finance Collapse"}
        </Heading>
        
        <Text color="red.100" fontSize="sm">
          {textOverride?.desc || "Algorithmic trading loops have detected a resonance cascade in global liquidity markets. Immediate manual intervention required."}
        </Text>
        
        <Box w="full" h="2px" bg="red.900" my={2} />
        
        <Icon as={FaBroadcastTower} w={6} h={6} color="red.500" alignSelf="flex-end" />
      </VStack>
    </MotionBox>
  );
};

export default AutonomousFinanceCollapse;