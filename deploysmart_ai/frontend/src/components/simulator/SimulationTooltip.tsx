// src/components/simulation/SimulationTooltip.tsx
import React from 'react';
import { Box, HStack, VStack, Text, Icon, Badge, Code } from '@chakra-ui/react';
import { motion, AnimatePresence } from 'framer-motion';
import { FaExclamationTriangle, FaMicrochip } from 'react-icons/fa';

const MotionBox = motion(Box);

// React.memo is vital here to prevent flickering during canvas updates
export const SimulationTooltip = React.memo(({ entity }: { entity: any }) => {
  return (
    <AnimatePresence>
      {entity && (
        <MotionBox
          initial={{ opacity: 0, scale: 0.95, y: 15 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.95 }}
          transition={{ duration: 0.2 }}
          position="absolute"
          left="50%"
          top="140px"
          // Force centering regardless of parent
          style={{ transform: 'translateX(-50%)' }} 
          bg="rgba(3, 6, 12, 0.95)"
          border="1px solid"
          borderColor={entity.color || 'cyan.500'}
          boxShadow={`0 0 40px ${entity.color ? entity.color + '30' : 'rgba(0,255,255,0.15)'}`}
          borderRadius="xl"
          zIndex={9999}
          w="450px"
          pointerEvents="none"
        >
          <Box p={4} borderBottom="1px solid" borderColor="whiteAlpha.100" bg={entity.color ? entity.color + '15' : 'transparent'}>
            <HStack justify="space-between">
              <HStack>
                <Icon as={entity.type === 'cluster' ? FaExclamationTriangle : FaMicrochip} color={entity.color} boxSize={5} />
                <VStack align="start" spacing={0}>
                  <Text fontWeight="bold" color="white" fontSize="md">{entity.name}</Text>
                  <Text fontSize="xx-small" color="gray.400">{entity.type === 'sector' ? 'INDUSTRY NODE' : 'EMERGENT ANOMALY'}</Text>
                </VStack>
              </HStack>
              {entity.active && <Badge colorScheme="green" fontSize="xx-small">ACTIVE</Badge>}
            </HStack>
          </Box>
          <Box p={5}>
            <VStack align="start" spacing={4}>
              <Text fontSize="sm" color="gray.300">{entity.data?.description}</Text>
              <Box w="full" bg="black" p={3} borderRadius="md" borderLeft="3px solid" borderColor={entity.color}>
                <Code bg="transparent" color={entity.color} fontSize="xs">{entity.data?.equation}</Code>
              </Box>
              <Text fontSize="xs" color="red.300"><strong>RISK:</strong> {entity.data?.risk}</Text>
            </VStack>
          </Box>
        </MotionBox>
      )}
    </AnimatePresence>
  );
}, (prev, next) => prev.entity?.name === next.entity?.name); // Only re-render on entity change