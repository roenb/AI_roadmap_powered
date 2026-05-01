import React, { useState, useMemo } from 'react';
import {
  SimpleGrid, Box, VStack, Badge, Text, Heading, HStack, Icon,
  Button, Tabs, TabList, TabPanels, Tab, TabPanel, Code,
  useDisclosure, Modal, ModalOverlay, ModalContent, ModalHeader, ModalBody, ModalCloseButton,
  UnorderedList, ListItem // FIX: Import semantic list components
} from '@chakra-ui/react';
import { useVOS } from './VOSEngine';
import { InsightAttractor } from './InsightBridge';
import { FaCode, FaShieldAlt, FaBook, FaFingerprint } from 'react-icons/fa';

export const RoadmapEngine = ({ frameworkData, onSectionChange }: { frameworkData: any; onSectionChange?: (id: number) => void }) => {
  const { orgSize, stageRank, setStageRank } = useVOS();
  const { isOpen, onOpen, onClose } = useDisclosure();
  const [selectedNode, setSelectedNode] = useState<any>(null);
  const [activeTab, setActiveTab] = useState(0);

  const priorityLogic: any = {
    startup: [1, 2, 5],
    'mid-size': [1, 3, 4, 8],
    enterprise: [1, 6, 9, 12, 14],
    government: [1, 7, 10, 11, 13, 14],
    kritis: [1, 4, 6, 9, 11, 13, 14],
  };

  const activeSet = useMemo(() => priorityLogic[orgSize] || [1, 5, 14], [orgSize]);

  const handleNodeClick = (section: any) => {
    setSelectedNode(section);
    setStageRank(section.id);
    if (onSectionChange) onSectionChange(section.id);
    onOpen();
  };

  if (!frameworkData || !frameworkData.sections) return <Box p={10}><Text color="red.400">CRITICAL: Localized Framework Data Missing</Text></Box>;

  return (
    <Box w="full">
      <SimpleGrid columns={{ base: 1, md: 2, lg: 3 }} spacing={8} w="full" role="list" aria-label="Roadmap Modules">
        {frameworkData.sections.map((section: any) => {
          const isPriority = activeSet.includes(section.id);
          const isActive = stageRank === section.id;

          return (
            <Box
              key={section.id}
              role="button" // FIX: Identify as interactive
              tabIndex={0}  // FIX: Make focusable via keyboard
              aria-label={`View details for ${section.title}`} // FIX: Description for screen readers
              onClick={() => handleNodeClick(section)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  handleNodeClick(section);
                }
              }}
              cursor="pointer" p={8} borderRadius="4xl" position="relative"
              bg={isPriority ? 'rgba(2, 6, 23, 0.75)' : 'rgba(2, 6, 23, 0.4)'}
              backdropFilter="blur(20px)" border="2px solid"
              borderColor={isActive ? 'cyan.400' : isPriority ? '#FF5A5F' : 'whiteAlpha.100'}
              opacity={isPriority ? 1 : 0.3} transition="all 0.4s"
              _hover={{ transform: 'translateY(-10px)', borderColor: 'white' }}
              _focusVisible={{ boxShadow: "0 0 0 3px rgba(66, 153, 225, 0.6)", borderColor: "cyan.400" }}
            >
              {isPriority && (
                <Box position="absolute" top="-3" right="-3">
                  <InsightAttractor
                    guidance={orgSize === 'kritis' ? 'KRITIS MANDATORY' : 'PRIORITY'}
                    question={section.metaphor || 'Mechanical Invariant'}
                  />
                </Box>
              )}
              <VStack align="start" spacing={4}>
                <HStack w="full" justify="space-between">
                  <Badge variant="solid" bg={isPriority ? '#FF5A5F' : 'whiteAlpha.200'} borderRadius="full" px={3}>NODE {section.id}</Badge>
                  <Text fontSize="10px" color="whiteAlpha.400" fontWeight="bold">LAYER {section.layer}</Text>
                </HStack>
                <VStack align="start" spacing={1}>
                  <Heading size="md" color="white" fontWeight="900">{section.title}</Heading>
                  <Text fontSize="xs" color="cyan.300" fontWeight="bold">{section.metaphor?.toUpperCase()}</Text>
                </VStack>
                <Text color="whiteAlpha.800" fontSize="sm" noOfLines={3}>{section.immersive_hook || section.prose}</Text>
              </VStack>
            </Box>
          );
        })}
      </SimpleGrid>

      <Modal isOpen={isOpen} onClose={onClose} size="5xl" isCentered>
        <ModalOverlay backdropFilter="blur(20px)" />
        <ModalContent 
          bg="rgba(2, 6, 23, 0.95)" borderRadius="5xl" border="1px solid" borderColor="#FF5A5F" color="white"
          aria-label="Roadmap Detail View" // FIX: ARIA Label
        >
          <ModalHeader p={8}>
            <Badge colorScheme="red" mb={2}>L{selectedNode?.layer} INVARIANT</Badge>
            <Heading size="lg">{selectedNode?.title}</Heading>
            <Text color="cyan.400" fontSize="xs">{selectedNode?.metaphor?.toUpperCase()}</Text>
          </ModalHeader>
          <ModalCloseButton />
          <ModalBody p={8}>
            <Tabs variant="soft-rounded" colorScheme="pink" index={activeTab} onChange={setActiveTab}>
              <TabList aria-label="Module Detail Tabs"> {/* FIX: Label the TabList */}
                <Tab fontSize="xs" aria-label="Narrative Tab"><Icon as={FaBook} mr={2} /> NARRATIVE</Tab>
                <Tab fontSize="xs" aria-label="Technical Tab"><Icon as={FaShieldAlt} mr={2} /> TECHNICAL</Tab>
                <Tab fontSize="xs" aria-label="Integration Tab"><Icon as={FaCode} mr={2} /> INTEGRATION</Tab>
              </TabList>
              <TabPanels>
                {/* Narrative Panel */}
                <TabPanel>
                  <VStack align="start" spacing={6}>
                    <Text fontSize="xl" fontStyle="italic">"{selectedNode?.immersive_hook}"</Text>
                    <Text color="whiteAlpha.800">{selectedNode?.prose}</Text>
                  </VStack>
                </TabPanel>

                {/* Technical Panel */}
                <TabPanel>
                  <SimpleGrid columns={2} spacing={10}>
                    <VStack align="start">
                      <Heading size="xs" color="whiteAlpha.600">SPECIFICATION</Heading>
                      <Text fontSize="sm">{selectedNode?.technical_deep_dive?.raw_spec || 'System analysis in progress...'}</Text>
                    </VStack>
                    <VStack align="start" w="full">
                      <Heading size="xs" color="whiteAlpha.600">INVARIANTS</Heading>
                      
                      {/* FIX: Use Semantic UnorderedList instead of VStack loop */}
                      <UnorderedList spacing={3} styleType="none" m={0} w="full">
                        {selectedNode?.technical_deep_dive?.invariants?.map((inv: string, i: number) => (
                          <ListItem key={i}>
                            <HStack align="start">
                              <Badge colorScheme="cyan" mt={0.5}>INV-{i+1}</Badge>
                              <Text fontSize="xs">{inv}</Text>
                            </HStack>
                          </ListItem>
                        ))}
                      </UnorderedList>

                    </VStack>
                  </SimpleGrid>
                </TabPanel>

                {/* Integration Panel */}
                <TabPanel>
                  <VStack align="start" spacing={4}>
                    <Badge variant="outline" color="orange.400">ECOSYSTEM: {selectedNode?.examples?.hardware || selectedNode?.examples?.saas || 'General Integration'}</Badge>
                    <Code w="full" p={6} borderRadius="2xl" bg="#020617" color="green.300" fontSize="xs" whiteSpace="pre-wrap">
                      {selectedNode?.examples?.code || selectedNode?.examples?.code_snippet || '// Invariant Logic Encrypted'}
                    </Code>
                  </VStack>
                </TabPanel>
              </TabPanels>
            </Tabs>
          </ModalBody>
        </ModalContent>
      </Modal>
    </Box>
  );
};