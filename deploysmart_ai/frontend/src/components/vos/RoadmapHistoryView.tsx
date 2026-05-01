import React, { useMemo, useState } from 'react';
import {
  Box,
  VStack,
  HStack,
  Heading,
  Text,
  SimpleGrid,
  Badge,
  Icon,
  Tabs,
  TabList,
  Tab,
  Tooltip,
  Modal,
  ModalOverlay,
  ModalContent,
  ModalHeader,
  ModalBody,
  ModalCloseButton,
  Divider,
  useDisclosure
} from '@chakra-ui/react';
import {
  FaFingerprint,
  FaShieldAlt,
  FaRocket,
  FaBuilding,
  FaGavel,
  FaUniversity
} from 'react-icons/fa';
import { motion } from 'framer-motion';
import { useVOS } from './VOSEngine';

const MotionBox = motion(Box);

type Section = {
  id: number;
  title: string;
  metaphor?: string;
  immersive_hook?: string;
  prose?: string;
  layer?: number;
  examples?: Record<string, any>;
  forecast_insight?: {
    chips?: string[];
    hover_question?: string;
  };
};

type Props = {
  sections: Section[];
};

const RoadmapHistoryView: React.FC<Props> = ({ sections }) => {
  const { orgSize, setOrgSize } = useVOS();
  const { isOpen, onOpen, onClose } = useDisclosure();
  const [activeSection, setActiveSection] = useState<Section | null>(null);

  const tiers = [
    { id: 'startup', label: 'STARTUP', icon: FaRocket, priority: [1, 2, 5] },
    { id: 'mid', label: 'MID‑MARKET', icon: FaBuilding, priority: [1, 3, 4, 8] },
    { id: 'enterprise', label: 'ENTERPRISE', icon: FaShieldAlt, priority: [1, 6, 9, 12] },
    { id: 'gov', label: '.GOV', icon: FaUniversity, priority: [1, 7, 11, 12, 13] },
    { id: 'kritis', label: 'KRITIS', icon: FaGavel, priority: [1, 7, 11, 13, 14] }
  ];

  const currentIndex = Math.max(tiers.findIndex(t => t.id === orgSize), 0);
  const currentPriority = tiers[currentIndex]?.priority || [];

  const sortedSections = useMemo(() => {
    if (!Array.isArray(sections)) return [];
    return [...sections].sort((a, b) => {
      const la = a.layer ?? 99;
      const lb = b.layer ?? 99;
      if (la !== lb) return la - lb;
      return a.id - b.id;
    });
  }, [sections]);

  if (!sortedSections.length) {
    return <Text color="red.400">Framework sections failed to load.</Text>;
  }

  const openSection = (section: Section) => {
    setActiveSection(section);
    onOpen();
  };

  return (
    /* 🌐 OUTER POSITIONING WRAPPER (no background) */
    <Box w="full" position="relative" zIndex={1}>
      
      {/* 🧊 GLASS LAYER — THIS is what needed to move */}
      <Box
        className="vos-glass"
        mt="120px"                // ✅ pushes entire glass below nav
        px={{ base: 4, md: 10, xl: 20 }}
        pb={{ base: 10, md: 20 }}
      >
        <VStack spacing={14} maxW="1600px" mx="auto">

          {/* ───────────── ORG SELECTOR ───────────── */}
          <Box px={3} py={2} borderRadius="full">
            <Tabs
              index={currentIndex}
              onChange={(i) => setOrgSize(tiers[i].id)}
              variant="soft-rounded"
            >
              <TabList>
                {tiers.map(t => (
                  <Tab
                    key={t.id}
                    px={5}
                    py={2}
                    fontSize="xs"
                    fontWeight="900"
                    _selected={{ bg: 'brand.neonPink', color: 'white' }}
                  >
                    <HStack spacing={2}>
                      <Icon as={t.icon} />
                      <Text>{t.label}</Text>
                    </HStack>
                  </Tab>
                ))}
              </TabList>
            </Tabs>
          </Box>

          {/* ───────────── GRID ───────────── */}
          <SimpleGrid
            columns={{ base: 1, sm: 2, lg: 3 }}
            spacing={{ base: 5, md: 8 }}
            w="full"
          >
            {sortedSections.map((section, idx) => {
              const isHighPriority = currentPriority.includes(section.id);

              return (
                <MotionBox
                  key={section.id}
                  className={`vos-glass ${isHighPriority ? 'pulsing-red' : ''}`}
                  p={6}
                  cursor="pointer"
                  position="relative"
                  whileHover={{ scale: 1.02 }}
                  initial={{ opacity: 0, y: 30 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: idx * 0.04 }}
                  onClick={() => openSection(section)}
                >
                  {isHighPriority && (
                    <Tooltip
                      label={
                        section.forecast_insight?.hover_question ||
                        'This layer is mission‑critical for AI containment.'
                      }
                      placement="top"
                      hasArrow
                    >
                      <Box position="absolute" top="-10px" right="-10px">
                        <Icon as={FaFingerprint} color="brand.neonPink" boxSize={5} />
                      </Box>
                    </Tooltip>
                  )}

                  <VStack align="start" spacing={3}>
                    <Badge colorScheme={isHighPriority ? 'red' : 'blue'}>
                      LAYER {section.layer ?? '—'}
                    </Badge>
                    <Heading size="sm">{section.title}</Heading>
                    <Text fontSize="sm" opacity={0.85} noOfLines={4}>
                      {section.prose}
                    </Text>
                    {section.immersive_hook && (
                      <Text fontSize="xs" fontStyle="italic" color="cyan.300">
                        “{section.immersive_hook}”
                      </Text>
                    )}
                  </VStack>
                </MotionBox>
              );
            })}
          </SimpleGrid>
        </VStack>
      </Box>

      {/* ───────────── MODAL ───────────── */}
      <Modal isOpen={isOpen} onClose={onClose} size="2xl" isCentered>
        <ModalOverlay backdropFilter="blur(8px)" />
        <ModalContent className="vos-glass">
          <ModalHeader>
            {activeSection?.title}
            <Text fontSize="sm" opacity={0.7}>
              Layer {activeSection?.layer}
            </Text>
          </ModalHeader>
          <ModalCloseButton />
          <ModalBody pb={6}>
            <VStack align="start" spacing={4}>
              {activeSection?.metaphor && (
                <Text fontWeight="bold">{activeSection.metaphor}</Text>
              )}
              <Divider />
              <Text>{activeSection?.prose}</Text>

              {activeSection?.examples && (
                <>
                  <Divider />
                  <Heading size="xs">Implementation Signals</Heading>
                  {Object.entries(activeSection.examples).map(([k, v]) => (
                    <Text key={k} fontSize="sm">
                      <strong>{k}:</strong> {String(v)}
                    </Text>
                  ))}
                </>
              )}
            </VStack>
          </ModalBody>
        </ModalContent>
      </Modal>
    </Box>
  );
};

export default RoadmapHistoryView;
