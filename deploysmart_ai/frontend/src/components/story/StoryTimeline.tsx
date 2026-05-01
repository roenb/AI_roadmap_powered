import React, { useEffect, useMemo, useState } from 'react';
import {
  Box,
  VStack,
  Heading,
  Text,
  Badge,
  HStack,
  Icon,
} from '@chakra-ui/react';
import { useTranslation } from 'next-i18next';
import { motion, AnimatePresence } from 'framer-motion';
import { FaBolt, FaMicrochip } from 'react-icons/fa';
import { useVOS } from '../vos/VOSEngine';
import { InsightAttractor } from '../vos/InsightBridge';
import { VisualDataFactory } from '../vos/VisualDataFactory';

const StoryTimeline = ({ activeSection }: { activeSection: number }) => {
  const { t: tf } = useTranslation('framework');
  const { t: tfc } = useTranslation('forecast');
  const { backProp } = useVOS();

  const [hasMounted, setHasMounted] = useState(false);
  useEffect(() => setHasMounted(true), []);

  const frameworkSectionsRaw = tf('sections', { returnObjects: true }) as Record<string, any>;
  const forecastSectionsRaw = tfc('sections', { returnObjects: true }) as Record<string, any>;

  const frameworkSections = useMemo(() => (
    Object.entries(frameworkSectionsRaw).map(([id, s]) => ({ id: Number(id), ...s }))
  ), [frameworkSectionsRaw]);

  const forecastSections = useMemo(() => (
    Object.entries(forecastSectionsRaw).map(([id, s]) => ({ id: Number(id), ...s }))
  ), [forecastSectionsRaw]);

  const currentFramework = frameworkSections.find((s) => s.id === activeSection) ?? null;
  const currentForecast = forecastSections.find((s) => s.id === activeSection) ?? null;

  if (!hasMounted || !currentFramework || !currentForecast) {
    return (
      <Box className="vos-glass" p={12} textAlign="center" color="red.400">
        ⚠️ Section missing or invalid (id: {activeSection})
      </Box>
    );
  }

  const { id, title = 'Untitled', forecast_insight } = currentFramework;
  const metaphor = currentForecast.metaphor || '';
  const prose = currentForecast.storyline || '';
  const immersive_hook = currentForecast.immersive_hook || '';
  const chartFocusPath = currentForecast.chart_focus || forecast_insight?.chart_focus || '';

  return (
    <Box position="relative" minH="600px" py={10} w="full" maxW="100%">
      <AnimatePresence mode="wait">
        <motion.div
          key={id}
          initial={{ opacity: 0, x: 50 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -50 }}
          transition={{ duration: backProp ? 0.25 : 0.5 }}
        >
          <Box
            className="vos-glass"
            p={10}
            border="1px solid"
            borderColor="brand.electricBlue"
            position="relative"
            borderRadius="2xl"
            shadow="lg"
            w="full"
            maxW="100%"
          >
            <VStack align="start" spacing={6}>
              {/* Section Header */}
              <HStack w="full" justify="space-between">
                <Badge colorScheme="purple" variant="solid" px={3} borderRadius="sm">
                  SECTION_ID: {id}
                </Badge>
                <HStack color="whiteAlpha.400" fontSize="xs" fontFamily="monospace">
                  <Icon as={FaMicrochip} />
                  <Text>INVARIANT_LOCK_ACTIVE</Text>
                </HStack>
              </HStack>

              {/* Title */}
              <Heading size="xl" color="white" letterSpacing="tight">
                {title}
              </Heading>

              {/* Metaphor Label */}
              {metaphor && (
                <HStack spacing={4} color="brand.neonPink">
                  <Icon as={FaBolt} />
                  <Text fontWeight="900" fontSize="xs" letterSpacing="widest">
                    {metaphor.toUpperCase()}
                  </Text>
                </HStack>
              )}

              {/* Prose Narrative */}
              {prose && (
                <Text fontSize="lg" color="whiteAlpha.900" lineHeight="1.8" maxW="3xl">
                  {prose}
                </Text>
              )}

              {/* Immersive Insight Box */}
              {immersive_hook && (
                <Box
                  p={6}
                  bg="whiteAlpha.50"
                  borderRadius="md"
                  w="full"
                  borderLeft="4px solid"
                  borderColor="brand.electricBlue"
                >
                  <Text color="brand.electricBlue" fontWeight="bold" fontSize="sm" mb={1}>
                    KEY INSIGHT
                  </Text>
                  <Text color="white" fontSize="md" fontStyle="italic">
                    &ldquo;{immersive_hook}&rdquo;
                  </Text>
                </Box>
              )}

              {/* Chart or Visual Data */}
              {chartFocusPath && (
                <Box w="full" mt={4}>
                  <VisualDataFactory type="pressure_gauge" path={chartFocusPath} />
                </Box>
              )}

              {/* Strategic Prompt Tooltip */}
              {forecast_insight?.hover_question && (
                <InsightAttractor
                  guidance={metaphor}
                  question={forecast_insight.hover_question}
                />
              )}
            </VStack>
          </Box>
        </motion.div>
      </AnimatePresence>
    </Box>
  );
};

export default StoryTimeline;
