import React from 'react';
import { Box, Text, Tooltip, SimpleGrid } from '@chakra-ui/react';
import { useVOS } from './VOSEngine';

const PortalDial = ({ currentStage, onNavigate }: any) => {
  const { seenNodes = [], orgSize = 'all' } = useVOS();

  // Spec v4.3 Priority Mapping
  const priorityNodes: any = {
    startup: [1, 2, 5], 
    'mid-size': [1, 3, 4, 8], 
    enterprise: [1, 6, 9, 12, 14],
    government: [1, 7, 11, 13, 14]
  };

  return (
    <SimpleGrid columns={14} spacing={2} w="full" px={4}>
      {Array.from({ length: 14 }).map((_, i) => {
        const n = i + 1;
        const isPriority = priorityNodes[orgSize]?.includes(n);
        const isSeen = seenNodes.includes(n);

        return (
          <Tooltip key={n} label={`Node ${n}: ${isPriority ? 'High Priority' : 'Protocol'}`} hasArrow>
            <Box
              height="40px"
              borderRadius="md"
              border="1px solid"
              borderColor={isPriority ? "#FF5A5F" : "whiteAlpha.300"}
              bg={currentStage === n ? "#FF5A5F" : isSeen ? "rgba(74, 144, 226, 0.2)" : "transparent"}
              boxShadow={isPriority ? "0 0 15px rgba(255, 90, 95, 0.4)" : "none"}
              cursor="pointer"
              display="flex"
              alignItems="center"
              justifyContent="center"
              transition="all 0.3s"
              onClick={() => onNavigate && onNavigate(n)}
              _hover={{ transform: "scale(1.1)", borderColor: "white" }}
            >
              <Text fontSize="xs" fontWeight="bold" color="white">{n}</Text>
            </Box>
          </Tooltip>
        );
      })}
    </SimpleGrid>
  );
};
export default PortalDial;