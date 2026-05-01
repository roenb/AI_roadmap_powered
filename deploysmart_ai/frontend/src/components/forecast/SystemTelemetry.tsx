import React from 'react';
import { 
  Box, 
  SimpleGrid, 
  VStack, 
  HStack, 
  Text, 
  Icon, 
  Badge, 
  Stat, 
  StatLabel, 
  StatNumber, 
  StatHelpText, 
  StatArrow,
  Tooltip
} from '@chakra-ui/react';
import { FaServer, FaNetworkWired, FaShieldAlt, FaBolt, FaCode } from 'react-icons/fa';
import { motion } from 'framer-motion';
import { useTranslation } from 'next-i18next';
import { GitHubActionBridge } from '../GitHubActionBridge';

// [FIX] Use motion(Box) for v10 compatibility
const MotionBox = motion(Box);

export interface TelemetryData {
  risk: number;
  stability: number;
  entropy: number;
  activeNodes: number;
}

interface SystemTelemetryProps {
  data?: TelemetryData;
}

export const SystemTelemetry: React.FC<SystemTelemetryProps> = ({ 
  data = { risk: 12, stability: 98, entropy: 4, activeNodes: 142 } 
}) => {
  const { t } = useTranslation('forecast');

  return (
    <Box p={6} bg="whiteAlpha.50" borderRadius="xl" border="1px solid" borderColor="whiteAlpha.200">
      <VStack spacing={6} align="stretch">
        <HStack justify="space-between">
          <HStack>
            <Icon as={FaServer} color="cyan.400" />
            <Text fontWeight="bold" color="white">Live Telemetry</Text>
          </HStack>
          <Badge colorScheme={data.risk > 50 ? 'red' : 'green'} variant="solid">
            {data.risk > 50 ? 'UNSTABLE' : 'NOMINAL'}
          </Badge>
        </HStack>

        <SimpleGrid columns={[1, 3]} spacing={4}>
          <Stat>
            <StatLabel color="gray.400">Risk Index</StatLabel>
            <StatNumber color={data.risk > 50 ? 'red.300' : 'green.300'}>
              {data.risk}%
            </StatNumber>
            <StatHelpText>
              <StatArrow type={data.risk > 50 ? 'increase' : 'decrease'} />
              vs last epoch
            </StatHelpText>
          </Stat>

          <Stat>
            <StatLabel color="gray.400">System Stability</StatLabel>
            <StatNumber color="cyan.300">{data.stability}%</StatNumber>
            <StatHelpText>Uptime: 99.99%</StatHelpText>
          </Stat>

          <Stat>
            <StatLabel color="gray.400">Network Entropy</StatLabel>
            <StatNumber color="purple.300">{data.entropy.toFixed(2)}</StatNumber>
            <StatHelpText>Theta Variant</StatHelpText>
          </Stat>
        </SimpleGrid>

        <Box pt={4} borderTop="1px solid" borderColor="whiteAlpha.100">
          <Text fontSize="sm" color="gray.400" mb={3}>Infrastructure Health</Text>
          <GitHubActionBridge 
            // [FIX] Passing riskLevel correctly now that component accepts it
            riskLevel={data.risk} 
            variant="standard" 
          />
        </Box>
      </VStack>
    </Box>
  );
};

export default SystemTelemetry;