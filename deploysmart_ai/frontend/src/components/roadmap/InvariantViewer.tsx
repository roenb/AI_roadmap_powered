import React from 'react';
import { Box, VStack, HStack, Text, Badge, Icon, IconButton, Tooltip } from '@chakra-ui/react';
import { FaFingerprint, FaCog, FaExclamationTriangle } from 'react-icons/fa';
import { useTranslation } from 'next-i18next';
import { ORG_PROFILES } from '../../data/orgProfiles';

interface Props {
  selectedId: string;
}

export const InvariantViewer = ({ selectedId }: Props) => {
  const { t } = useTranslation('roadmap');
  const profile = ORG_PROFILES[selectedId];

  if (!profile) return null;

  return (
    <Box 
        className="vos-glass" 
        p={6} 
        borderRadius="2xl" 
        border="1px solid" 
        borderColor="whiteAlpha.100"
        minH="300px"
    >
      {/* Header: Fingerprint + Title + Settings */}
      <HStack justify="space-between" mb={6} align="start">
        <HStack spacing={4}>
            {/* Pulsing Fingerprint Icon */}
            <Box 
                position="relative" 
                p={3} 
                borderRadius="full" 
                bg="whiteAlpha.50"
                border="1px solid"
                borderColor="cyan.500"
                animation="borderPulse 2s infinite"
            >
                <Icon as={FaFingerprint} color="cyan.400" boxSize={6} />
            </Box>
            <Box>
                <Text fontSize="sm" color="cyan.500" fontWeight="bold" letterSpacing="widest" textTransform="uppercase">
                    {t('viewer.system_analysis', 'SYSTEM ANALYSIS')}
                </Text>
                <Text fontSize="2xl" color="white" fontWeight="bold" className="font-burst">
                    {t(profile.translationKey)}
                </Text>
            </Box>
        </HStack>

        {/* Settings Lightbox Trigger */}
        <Tooltip label={t('viewer.settings_tooltip', 'Configure Layer Parameters')} hasArrow>
            <IconButton 
                aria-label="Settings" 
                icon={<FaCog />} 
                variant="ghost" 
                color="gray.400" 
                _hover={{ color: "cyan.400", transform: "rotate(90deg)" }}
                transition="all 0.4s"
            />
        </Tooltip>
      </HStack>

      {/* Invariants List */}
      <VStack spacing={3} align="stretch">
        {profile.invariants.map((inv) => (
            <Box 
                key={inv.id} 
                bg="whiteAlpha.50" 
                p={4} 
                borderRadius="lg" 
                borderLeft="4px solid" 
                borderColor={inv.criticality === 'critical' ? 'red.500' : 'cyan.500'}
                transition="all 0.2s"
                _hover={{ bg: "whiteAlpha.100", transform: "translateX(5px)" }}
            >
                <HStack justify="space-between">
                    <VStack align="start" spacing={1}>
                        <Text fontWeight="bold" color="white" fontSize="md">
                            {t(inv.key)}
                        </Text>
                        <Text fontSize="sm" color="gray.400">
                            {t(inv.descKey)}
                        </Text>
                    </VStack>
                    
                    {/* Criticality Badge */}
                    <Badge 
                        colorScheme={inv.criticality === 'critical' ? 'red' : 'cyan'} 
                        variant="subtle"
                        fontSize="xs"
                    >
                        {inv.criticality.toUpperCase()}
                    </Badge>
                </HStack>
            </Box>
        ))}

        {/* Warning if Critical Infrastructure */}
        {profile.id === 'kritis' && (
            <Box mt={4} p={3} bg="red.900" borderRadius="md" border="1px solid" borderColor="red.500">
                <HStack>
                    <Icon as={FaExclamationTriangle} color="red.200" />
                    <Text fontSize="xs" color="red.100">
                        {t('viewer.kritis_warning', 'High-value target protocol active. Latency requirements absolute.')}
                    </Text>
                </HStack>
            </Box>
        )}
      </VStack>
    </Box>
  );
};