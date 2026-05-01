import React from 'react';
import { Box, VStack, Text, HStack, Tooltip, Flex, Badge } from '@chakra-ui/react';
import { useTranslation } from 'next-i18next';

type YearData = {
  automation_adoption_rate: number;
  jobs_at_high_risk_percent: number;
  // source_notes will now come from the translation file via the year key
};

type ChartProps = {
  data: Record<string, YearData>; // Numeric values still passed in as data
  isRedPill: boolean;
};

export const RealWorldChart = ({ data, isRedPill }: ChartProps) => {
  // Use the 'charts' namespace we just created
  const { t } = useTranslation('charts');

  if (!data) return null;

  const years = Object.keys(data).sort();

  return (
    <Box 
      w="full" 
      p={6} 
      bg={isRedPill ? "blackAlpha.600" : "whiteAlpha.50"} 
      borderRadius="xl" 
      border="1px solid" 
      borderColor={isRedPill ? "red.900" : "whiteAlpha.200"}
      backdropFilter="blur(5px)"
    >
      {/* Header */}
      <HStack justify="space-between" mb={6} align="start">
        <VStack align="start" spacing={0}>
          <Text 
            fontSize="xs" 
            fontWeight="bold" 
            color={isRedPill ? "red.400" : "gray.400"} 
            textTransform="uppercase" 
            letterSpacing="wider"
          >
            {/* Translated Header Labels */}
            {isRedPill 
               ? t('automation_risk.system_vectors', { defaultValue: 'SYSTEM_ADOPTION_VECTORS' }) 
               : t('automation_risk.title')
            }
          </Text>
          <Text fontSize="md" fontWeight="bold" color="white">
            {/* Dynamic subtitle or static key */}
            {t('automation_risk.subtitle', { defaultValue: 'Adoption vs. Risk (2025–2028)' })}
          </Text>
        </VStack>
        <Badge 
          variant="outline" 
          colorScheme={isRedPill ? "red" : "cyan"} 
          fontSize="0.6em"
        >
          {t('metadata.live_badge', { defaultValue: 'LIVE DATA' })}
        </Badge>
      </HStack>

      {/* Chart Bars */}
      <VStack spacing={5} align="stretch">
        {years.map((year) => {
          const stats = data[year];
          const adoption = stats.automation_adoption_rate;
          const risk = stats.jobs_at_high_risk_percent;

          // Fetch the localized source notes for this specific year
          const localizedNotes = t(`automation_risk.years.${year}.notes`);

          return (
            <Box key={year} position="relative">
              
              {/* Labels */}
              <Flex justify="space-between" mb={1} fontSize="sm">
                <Text color="whiteAlpha.900" fontFamily={isRedPill ? "monospace" : "sans-serif"}>
                  {year}
                </Text>
                <HStack spacing={3}>
                  <Text color={isRedPill ? "red.300" : "brand.electricBlue"} fontWeight="bold">
                    {adoption}% {t('automation_risk.label_adoption', { defaultValue: 'Adoption' })}
                  </Text>
                  <Text color="orange.300" fontSize="xs">
                    ({risk}% {t('automation_risk.label_risk', { defaultValue: 'Risk' })})
                  </Text>
                </HStack>
              </Flex>

              {/* The Bar with Tooltip */}
              <Tooltip 
                label={localizedNotes} 
                hasArrow 
                bg="gray.800" 
                color="white" 
                fontSize="xs" 
                p={2} 
                maxW="250px"
              >
                <Box position="relative" h="8px" bg="whiteAlpha.100" borderRadius="full" overflow="hidden">
                  {/* Adoption Layer */}
                  <Box 
                    position="absolute" 
                    left={0} 
                    top={0} 
                    bottom={0} 
                    w={`${adoption}%`} 
                    bgGradient={isRedPill 
                      ? "linear(to-r, red.900, red.500)" 
                      : "linear(to-r, cyan.900, brand.electricBlue)"
                    }
                    transition="width 1s ease-in-out"
                  />
                  {/* Risk Marker (The thin orange line inside the bar) */}
                  <Box 
                    position="absolute" 
                    left={`${risk}%`} 
                    top={0} 
                    bottom={0} 
                    w="2px" 
                    bg="orange.400" 
                    zIndex={2}
                  />
                </Box>
              </Tooltip>

              {/* Red Pill: Raw Data Exposure with Localized Metadata */}
              {isRedPill && (
                <Text fontSize="10px" color="red.700" mt={1} fontFamily="monospace" noOfLines={1}>
                  &gt; {t('metadata.source_label').toUpperCase()}: {localizedNotes.substring(0, 50)}... // DELTA: +{(adoption - risk).toFixed(1)}
                </Text>
              )}
            </Box>
          );
        })}
      </VStack>

      {/* Legend - Pulled from localized series names */}
      <HStack mt={6} spacing={4} fontSize="10px" color="gray.500" justify="flex-end">
        <Flex align="center" gap={1}>
          <Box w="8px" h="8px" bg={isRedPill ? "red.500" : "brand.electricBlue"} borderRadius="full" />
          <Text>{t('automation_risk.series_adoption')}</Text>
        </Flex>
        <Flex align="center" gap={1}>
          <Box w="2px" h="8px" bg="orange.400" />
          <Text>{t('automation_risk.series_risk')}</Text>
        </Flex>
      </HStack>
    </Box>
  );
};