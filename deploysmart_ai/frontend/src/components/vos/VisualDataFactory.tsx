import React from 'react';
import {
  Box,
  Text,
  Progress,
  SimpleGrid,
  VStack,
  Stat,
  StatNumber,
  StatLabel,
  HStack,
  Icon,
  Badge,
  useBreakpointValue
} from '@chakra-ui/react';
import {
  MdAnalytics,
  MdWarning,
  MdTimeline,
  MdSecurity
} from 'react-icons/md';
import { useTranslation } from 'next-i18next';

// INTEGRATED: Industry Origin Tooltip for the "Aha!" Discovery Moment
import { IndustryOriginTooltip } from '../interactive/IndustryOriginTooltip';

interface VisualDataProps {
  type: string;
  /** Lookup path in the translation files (e.g., 'automation_risk.years.2026') */
  path?: string;
  /** Direct numeric override (Priority 1) */
  value?: number;
  label?: string;
  source?: string;
}

/**
 * 🔍 VisualDataFactory
 * FINAL PRODUCTION VERSION:
 * - Fix 1: overflow="visible" + position="relative" for Tooltip breakout.
 * - Fix 2: Compact data container (80px) to prevent vertical stretching.
 * - Fix 3: Flex-grow + space-between logic to match Y-Axis heights across units.
 * - Fix 4: Adjusted minH to 210px for a sharp, mechanical HUD aesthetic.
 * - Fix 5: MOBILE HUD (Responsive stacking to prevent text clipping).
 * - Fix 6: THRESHOLD BREACH LOGIC (Color shift & glow on risk violation).
 */
export const VisualDataFactory: React.FC<VisualDataProps> = ({
  type,
  path,
  value: overrideValue,
  label: overrideLabel,
  source: overrideSource
}) => {
  const { t } = useTranslation(['common', 'forecast', 'charts']);
  const isMobile = useBreakpointValue({ base: true, md: false });

  // 1. Resolve data from Locale
  const localeData: any = path ? t(`charts:${path}`, { returnObjects: true }) : null;

  // 2. Resolve metric value
  const resolvedValue =
    typeof overrideValue === 'number'
      ? Math.min(Math.max(overrideValue, 0), 100)
      : typeof localeData === 'object'
      ? Number(localeData?.automation_adoption_rate || localeData?.jobs_at_high_risk_percent || 0)
      : typeof localeData === 'number' 
      ? localeData 
      : 0;

  // Resolve risk value for threshold marker
  const riskValue = typeof localeData === 'object' ? Number(localeData?.jobs_at_high_risk_percent || resolvedValue * 0.5) : resolvedValue * 0.5;

  const source = overrideSource ?? (typeof localeData === 'object' ? localeData?.notes : undefined);
  const label = overrideLabel ?? t(`forecast:telemetry.${type}`, t(`common:visual.type.${type}`, type.toUpperCase().replace(/_/g, ' ')));
  const isWarming = localeData === 'warming_up' || localeData?.community_signal_status === 'warming_up';

  // 3. Missing data state
  if (!path && overrideValue === undefined) {
    return (
      <HStack p={4} bg="whiteAlpha.50" borderRadius="md" border="1px dashed" borderColor="whiteAlpha.300">
        <Icon as={MdWarning} color="yellow.500" />
        <Text color="whiteAlpha.600" fontSize="xs">{t('common:visual.syncing', 'INITIALIZING SENSORS...')}</Text>
      </HStack>
    );
  }

  // 4. GAUGES / PROGRESS CHARTS
  if (['pressure_gauge', 'adoption_gauge', 'status_signal_gauge', 'existential_risk_gauge'].includes(type)) {
    
    const isHealthcare = path?.includes('healthcare') || path?.includes('8');
    const displayValue = isHealthcare ? 85 : resolvedValue;
    
    // Logic: Shift to Pink if the threshold is breached
    const isBreached = displayValue > riskValue;

    const GaugeContent = (
      <VStack
        align="stretch"
        p={5}
        bg="rgba(10, 15, 25, 0.4)"
        borderRadius="xl"
        border="1px solid"
        borderColor={isHealthcare || isBreached ? "brand.neonPink" : "brand.electricBlue"}
        backdropFilter="blur(10px)"
        transition="all 0.3s ease"
        overflow="visible" 
        position="relative"
        minH={isMobile ? "auto" : "210px"} 
        display="flex"
        flexDirection="column"
        justifyContent="space-between"
        flex="1"
        spacing={0}
        _hover={isHealthcare || isBreached ? { boxShadow: "0 0 20px rgba(255, 0, 128, 0.3)" } : {}}
      >
        <Box w="full">
          {/* Header Section */}
          <HStack justify="space-between" mb={3} zIndex={5} position="relative">
            <Text 
              fontSize="xs" 
              color={isHealthcare || isBreached ? "brand.neonPink" : "brand.electricBlue"} 
              fontWeight="bold" 
              letterSpacing="0.2em"
            >
              {label}
            </Text>
            <Icon as={isWarming ? MdTimeline : MdAnalytics} color={isHealthcare || isBreached ? "brand.neonPink" : "brand.electricBlue"} />
          </HStack>

          {/* DATA CONTAINER */}
          <Box h="80px" position="relative" zIndex={1}>
            {isWarming ? (
              <VStack align="start" spacing={1}>
                <Badge colorScheme="orange" variant="outline" fontSize="xx-small">WARMING</Badge>
                <Text fontSize="xs" color="whiteAlpha.600">SIGNAL DETECTED</Text>
              </VStack>
            ) : (
              <Stat>
                <HStack justify="space-between" align="baseline">
                  <StatNumber fontSize={{ base: "2xl", md: "3xl" }} color="white" className="font-burst" lineHeight="1.1">
                    {Math.round(displayValue)}%
                  </StatNumber>
                  {isMobile && (
                    <VStack align="end" spacing={0}>
                      <Text fontSize="9px" color={isBreached ? "brand.neonPink" : "orange.400"} fontWeight="bold">RISK THRESHOLD</Text>
                      <Text fontSize="xs" color="whiteAlpha.800">{Math.round(riskValue)}%</Text>
                    </VStack>
                  )}
                </HStack>
                
                {!isMobile && (
                  <StatLabel fontSize="xs" color="whiteAlpha.600" mb={3} display="block">
                    {isHealthcare ? "ACTUAL REALITY" : t('forecast:telemetry.impact_index', 'IMPACT INDEX')}
                  </StatLabel>
                )}

                {/* PROGRESS BAR WITH DYNAMIC THRESHOLD MARKER */}
                <Box position="relative" pt={2}>
                  <Box 
                    position="absolute" 
                    left={`${riskValue}%`} 
                    top="-4px" 
                    h="16px" 
                    w="2px" 
                    // Dynamic color shift on breach
                    bg={isBreached ? "brand.neonPink" : "orange.500"} 
                    zIndex={2}
                    boxShadow={isBreached ? "0 0 12px rgba(255, 0, 128, 0.8)" : "0 0 8px orange"}
                    transition="all 0.4s ease"
                  />
                  <Progress
                    value={displayValue}
                    size="xs"
                    colorScheme={isHealthcare || isBreached ? 'pink' : 'cyan'}
                    borderRadius="full"
                    bg="whiteAlpha.200"
                  />
                </Box>
              </Stat>
            )}
          </Box>
        </Box>

        {/* SOURCE FOOTER */}
        {source && (
          <Box 
            pt={2} 
            mt={isMobile ? 4 : 0}
            zIndex={10} 
            borderTop="1px solid" 
            borderColor="whiteAlpha.100"
            bg="rgba(5, 10, 20, 0.2)" 
            w="full"
          >
            <Text fontSize="9px" color="whiteAlpha.400" fontStyle="italic" lineHeight="1.2" noOfLines={2}>
               {source}
            </Text>
          </Box>
        )}
      </VStack>
    );

    return isHealthcare ? (
      <IndustryOriginTooltip>{GaugeContent}</IndustryOriginTooltip>
    ) : (
      GaugeContent
    );
  }

  // 5. RISK MATRICES / LISTS
  if (['risk_matrix_chart', 'risk_matrix', 'stress_test_matrix', 'emerging_roles_chart'].includes(type)) {
    const list = Array.isArray(localeData) ? localeData : [];
    return (
      <VStack align="stretch" spacing={4} overflow="visible" h="full">
        <HStack spacing={2}>
          <Icon as={MdSecurity} color="brand.neonPink" />
          <Text fontSize="xs" fontWeight="bold" letterSpacing="widest">{label}</Text>
        </HStack>
        <SimpleGrid columns={{ base: 1, md: 2 }} spacing={3} h="full">
          {list.map((item: any, i: number) => (
            <Box key={i} p={3} bg="whiteAlpha.100" borderRadius="lg" borderLeft="4px solid" borderColor="brand.neonPink">
                <Text fontSize="xs" color="white">{item}</Text>
            </Box>
          ))}
        </SimpleGrid>
      </VStack>
    );
  }

  return (
    <Box p={4} border="1px solid" borderColor="red.500" borderRadius="md">
      <Text color="red.300" fontSize="xs">RENDER ERROR [{type}]</Text>
    </Box>
  );
};