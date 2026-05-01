import React from 'react';
import {
  Box,
  Heading,
  Text,
  Progress,
  Tooltip,
  VStack,
  useColorModeValue,
} from '@chakra-ui/react';

interface AgentTakeoverClockProps {
  forecast: {
    avgRisk?: number;
  };
}

const AgentTakeoverClock: React.FC<AgentTakeoverClockProps> = ({ forecast }) => {
  const risk = typeof forecast?.avgRisk === 'number' ? forecast.avgRisk : null;
  const color = risk !== null && risk > 65 ? 'pink' : 'cyan';
  const bg = useColorModeValue('whiteAlpha.800', 'whiteAlpha.100');
  const riskText =
    risk === null
      ? '—'
      : risk < 40
      ? 'Low Automation Risk'
      : risk < 70
      ? 'Accelerating Automation'
      : '⚠️ Critical Takeover Risk';

  return (
    <Tooltip
      label="Represents projected global AI automation risk saturation"
      placement="top"
      hasArrow
      bg="whiteAlpha.900"
      color="black"
      fontSize="xs"
    >
      <Box
        p={6}
        borderRadius="xl"
        bg="rgba(0,0,0,0.25)"
        border="1px solid"
        borderColor="brand.electricBlue"
        backdropFilter="blur(10px)"
        w="full"
      >
        <VStack align="start" spacing={3}>
          <Heading size="sm" color="brand.neonPink">
            Agent Takeover Clock
          </Heading>

          <Text fontSize="sm" color="whiteAlpha.800">
            {riskText}
          </Text>

          <Progress
            value={risk ?? 0}
            size="sm"
            borderRadius="full"
            colorScheme={color}
            bg="whiteAlpha.300"
          />

          <Text fontSize="xs" color="whiteAlpha.600">
            {risk !== null ? `Automation Risk Level: ${risk}%` : 'No data available'}
          </Text>
        </VStack>
      </Box>
    </Tooltip>
  );
};

export default AgentTakeoverClock;
