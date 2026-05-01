import React, { useState, useMemo, useEffect } from 'react';
import {
  Box, VStack, Heading, Text, SimpleGrid, Badge, Flex,
  Button, Icon, Tabs, TabList, TabPanels, Tab, TabPanel,
  HStack, Divider, Slider, SliderTrack, SliderFilledTrack, SliderThumb,
  Avatar, useToast, Modal, ModalOverlay, ModalContent, ModalHeader,
  ModalBody, ModalCloseButton, useDisclosure, Circle, Select,
  FormControl, Progress, ScaleFade, Collapse, Input, List, ListItem,
  Stack, Center, Container
} from '@chakra-ui/react';
import { motion } from 'framer-motion';
import { useUserProfile } from '../context/UserProfileContext';
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  ResponsiveContainer, BarChart, Bar, Tooltip as RechartsTooltip
} from 'recharts';
import {
  FaSkull, FaLock, FaLinkedin, FaInfoCircle, FaBolt, FaNewspaper,
  FaQuoteLeft, FaGlobe, FaIndustry, FaUserSecret, FaCheckCircle,
  FaArrowRight, FaEye, FaBuilding, FaUserShield, FaBrain, FaSearch, FaHistory, FaNetworkWired, FaUndo
} from 'react-icons/fa';

const MotionBox = motion(Box);

// HIGH-FIDELITY CLOPAQUE GLASS COMPONENT
const GlassBox = ({ children, ...props }: any) => (
  <MotionBox
    initial={{ opacity: 0, y: 40 }}
    whileInView={{ opacity: 1, y: 0 }}
    viewport={{ once: true, margin: "-150px" }}
    backdropFilter="blur(28px) saturate(200%)"
    bg="rgba(10, 15, 28, 0.45)"
    border="1px solid rgba(255, 255, 255, 0.08)"
    borderRadius="3xl"
    boxShadow="0 30px 60px -15px rgba(0, 0, 0, 0.8)"
    p={14}
    transition="all 0.6s cubic-bezier(0.175, 0.885, 0.32, 1.275)"
    {...props}
  >
    {children}
  </MotionBox>
);

const INDUSTRIES = [
  "Aerospace", "Automotive", "Banking", "Chemicals", "Construction",
  "Consumer Goods", "Cybersecurity", "Energy", "Healthcare", "Insurance",
  "Manufacturing", "Pharmaceuticals", "Retail", "Technology"
];

export const JourneyOrchestrator = () => {
  const { profile, updateProfile, clearProfile } = useUserProfile() as any;
  const toast = useToast();
  const { isOpen, onOpen, onClose } = useDisclosure();

  const [industry, setIndustry] = useState("");
  const [industrySearch, setIndustrySearch] = useState("");
  const [showHud, setShowHud] = useState(false);
  const [scenario, setScenario] = useState("STANDARD");
  const [entropy, setEntropy] = useState(45);
  const [autonomy, setAutonomy] = useState(35);

  const tier = useMemo(() => {
    if (profile?.isLinkedInSynced) return "LINKEDIN_ARCHITECT";
    if (industry) return "GUEST_NODE";
    return "ANONYMOUS_OBSERVER";
  }, [profile, industry]);

  const progress = useMemo(() => {
    if (tier === "LINKEDIN_ARCHITECT") return 100;
    if (tier === "GUEST_NODE") return 75;
    return 25;
  }, [tier]);

  const chartData = useMemo(() => {
    return [2025, 2026, 2027, 2028, 2029, 2030].map((y) => {
      const t = (y - 2025) / 5;
      let curve = 1.0;
      if (scenario === "POWER_LAW") curve = 1.8 * Math.pow(t + 1, 1.3);
      if (scenario === "CHAOS") curve = 2.5 * (Math.random() * 0.5 + 0.8);

      const ai = Math.min(99, autonomy * 1.6 + t * 65 * curve);
      const human = Math.max(2, 100 - ai * (entropy / 50));
      return { year: y, ai: Math.round(ai), human: Math.round(human) };
    });
  }, [autonomy, entropy, scenario]);

  const handleIndustrySelect = (ind: string) => {
    setIndustry(ind);
    toast({
      title: "Sector Mapped",
      description: `Targeting ${ind} sector for agentic displacement projection.`,
      status: "info",
      duration: 5000,
      position: "bottom-right"
    });
  };

  return (
    <Box color="white" minH="150vh" pb={60} px={6}>
      {/* FIXED SYSTEM STATUS TELEMETRY */}
      <Box position="fixed" left={10} top="180px" w="260px" display={{ base: "none", xl: "block" }} zIndex={100}>
        <GlassBox p={8} borderLeft="6px solid" borderColor="brand.electricCyan">
          <VStack align="stretch" spacing={6}>
            <HStack justify="space-between">
              <Text fontSize="12px" fontWeight="900" color="cyan.300 !important" letterSpacing="2px">TELEMETRY</Text>
              <Badge colorScheme="cyan" fontSize="11px">{progress}%</Badge>
            </HStack>
            <Progress value={progress} size="xs" colorScheme="cyan" bg="whiteAlpha.100" borderRadius="full" boxShadow="0 0 10px #00F2FF" />
            <VStack align="start" spacing={1}>
              <Text fontSize="10px" color="whiteAlpha.500 !important">CURRENT PROTOCOL</Text>
              <Text fontSize="sm" fontWeight="900" color="white !important" letterSpacing="1px">{tier.replace(/_/g, ' ')}</Text>
            </VStack>
            <Divider borderColor="whiteAlpha.200" />
            <VStack align="start" spacing={3} fontSize="11px">
              <HStack color={industry ? "green.300 !important" : "whiteAlpha.400 !important"}><Icon as={FaCheckCircle} /><Text>SECTOR MAPPED</Text></HStack>
              <HStack color={profile?.isLinkedInSynced ? "green.300 !important" : "whiteAlpha.400 !important"}><Icon as={FaCheckCircle} /><Text>HISTORY CAPTURED</Text></HStack>
              <HStack color={showHud ? "green.300 !important" : "whiteAlpha.400 !important"}><Icon as={FaCheckCircle} /><Text>HUD ENGAGED</Text></HStack>
            </VStack>
          </VStack>
        </GlassBox>
      </Box>

      <Container maxW="900px" mx="auto">
        <VStack spacing={40} align="center" pt={20}>
          {/* ANONYMOUS TRACK: MANDATORY 3-CARD BUILD-UP */}
          <GlassBox w="full">
            <VStack align="start" spacing={10}>
              <HStack w="full" justify="space-between"><Icon as={FaUserSecret} boxSize={12} color="brand.electricCyan" /><Badge variant="outline" p={2} colorScheme="cyan">PHASE_01</Badge></HStack>
              <VStack align="start" spacing={5}>
                <Heading size="xl" letterSpacing="-1px">The Quiet Playground</Heading>
                <Text fontSize="xl" color="whiteAlpha.800 !important" lineHeight="tall">
                  You are currently one of 8 billion data nodes. In the IAIso framework, we call this the 'Silent Phase'. Robot sharks (Agentic Swarms) are entering your sector's water. McKinsey data confirms that 30% of your manual workday is already visible signal-noise for AI.
                </Text>
              </VStack>
              <Box w="full" h="180px" p={8} bg="blackAlpha.400" borderRadius="2xl" border="1px solid rgba(255,255,255,0.05)">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={[{ n: 'Human', v: 70 }, { n: 'Agentic', v: 30 }]}>
                    <Bar dataKey="v" fill="#00F2FF" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </Box>
            </VStack>
          </GlassBox>

          <GlassBox w="full" borderLeft="8px solid" borderColor="brand.neonPink">
            <VStack align="start" spacing={10}>
              <HStack w="full" justify="space-between"><Icon as={FaSkull} boxSize={12} color="brand.neonPink" /><Badge variant="outline" p={2} colorScheme="pink">PHASE_02</Badge></HStack>
              <VStack align="start" spacing={5}>
                <Heading size="xl" letterSpacing="-1px">The Copycat Protocol</Heading>
                <Text fontSize="xl" color="whiteAlpha.800 !important" lineHeight="tall">
                  AI agents are the copycats of your professional logic. If a $20/month model can simulate your 10-year career reasoning, what remains of your professional sovereignty? You are being 3D-printed in real-time, one cognitive task at a time.
                </Text>
              </VStack>
              <HStack spacing={4} color="brand.neonPink !important" fontStyle="italic" bg="rgba(255,0,122,0.1)" p={4} borderRadius="md" w="full">
                <Icon as={FaQuoteLeft} />
                <Text fontSize="md">"Sovereignty is not what you do, but what the machine cannot yet explain."</Text>
              </HStack>
            </VStack>
          </GlassBox>

          <GlassBox w="full" borderLeft={!industry ? "8px solid" : undefined} borderColor="brand.electricCyan">
            <VStack align="start" spacing={10}>
              <HStack w="full" justify="space-between"><Icon as={FaBuilding} boxSize={12} color="cyan.400" /><Badge variant="outline" p={2} colorScheme="cyan">PHASE_03</Badge></HStack>
              <VStack align="start" spacing={5}>
                <Heading size="xl" letterSpacing="-1px">Claim Your Voice in the Market</Heading>
                <Text fontSize="xl" color="whiteAlpha.800 !important">
                  To help you navigate what's coming, we need to know which corner of the market you're standing in. This isn't about being a data point; it's about preparing your future. Identify your industry so we can show you how to lead the conversation.
                </Text>
              </VStack>

              {!industry ? (
                <FormControl w="full">
                  <Input
                    size="lg" h="90px" fontSize="2xl" fontWeight="bold"
                    placeholder="Search Industry Pond (Banking, Tech...)"
                    bg="black" borderColor="whiteAlpha.300" borderRadius="2xl" px={8}
                    value={industrySearch}
                    onChange={(e) => setIndustrySearch(e.target.value)}
                  />
                  {industrySearch && (
                    <List bg="#0A0F1C" mt={3} borderRadius="2xl" border="1px solid" borderColor="whiteAlpha.200" overflow="hidden" boxShadow="xl">
                      {INDUSTRIES.filter((ind) => ind.toLowerCase().includes(industrySearch.toLowerCase())).map((ind) => (
                        <ListItem key={ind} px={8} py={5} fontSize="lg" cursor="pointer" _hover={{ bg: "whiteAlpha.100" }} onClick={() => handleIndustrySelect(ind)}>
                          {ind}
                        </ListItem>
                      ))}
                    </List>
                  )}
                </FormControl>
              ) : (
                <HStack color="green.300 !important" bg="rgba(237,137,54,0.05)" p={6} borderRadius="xl" w="full" border="1px solid rgba(237,137,54,0.2)">
                  <Icon as={FaCheckCircle} boxSize={6} />
                  <Text fontWeight="900" fontSize="xl" letterSpacing="1px">SECTOR LOCKED: {industry.toUpperCase()}</Text>
                </HStack>
              )}
            </VStack>
          </GlassBox>

          {/* GUEST TRACK */}
          {industry && (
            <ScaleFade in={true}>
              <VStack spacing={40} w="full">
                <GlassBox w="full" borderLeft="8px solid" borderColor="brand.neonPink">
                  <VStack align="start" spacing={12}>
                    <HStack w="full" justify="space-between"><Icon as={FaIndustry} boxSize={12} color="pink.400" /><Badge colorScheme="pink" p={2}>GUEST_STATUS</Badge></HStack>
                    <VStack align="start" spacing={6}>
                      <Heading size="xl">The {industry} Wave</Heading>
                      <Text fontSize="xl" color="whiteAlpha.800 !important" lineHeight="tall">
                        In the {industry} pond, agents are mastering your sub-tasks while you watch. Your career history is a diary locked in a safe at LinkedIn. Syncing it unlocks the IAIso physics cockpit and specific questions for your management.
                      </Text>
                    </VStack>

                    <SimpleGrid columns={{ base: 1, md: 2 }} spacing={8} w="full">
                      <Button h="85px" leftIcon={<FaNewspaper />} variant="outline" colorScheme="cyan" fontSize="lg">Join Audit Newsletter</Button>
                      <Button h="85px" leftIcon={<FaLinkedin />} colorScheme="linkedin" onClick={onOpen} fontSize="lg">Liberate LinkedIn Diary</Button>
                    </SimpleGrid>
                  </VStack>
                </GlassBox>

                <GlassBox w="full" bgGradient="linear(to-br, rgba(0, 242, 255, 0.1), rgba(255, 0, 122, 0.1))">
                  <VStack spacing={12} textAlign="center">
                    <Icon as={FaEye} boxSize={24} color="brand.electricCyan" filter="drop-shadow(0 0 15px #00F2FF)" />
                    <VStack spacing={6}>
                      <Heading size="2xl" letterSpacing="-3px">VOS Simulation Cockpit</Heading>
                      <Text fontSize="xl" color="whiteAlpha.700 !important">IAIso v5.0.2 detected enough signal. Activate the HUD to manipulate the displacement physics of your role and visualize the Atrophy Horizon.</Text>
                    </VStack>
                    <Button size="lg" h="100px" w="full" colorScheme="cyan" fontSize="2xl" fontWeight="900" onClick={() => setShowHud(!showHud)} rightIcon={showHud ? <FaUndo /> : <FaArrowRight />}>
                      {showHud ? "COLLAPSE SYSTEM" : "ACTIVATE VOS HUD"}
                    </Button>
                  </VStack>
                </GlassBox>
              </VStack>
            </ScaleFade>
          )}
        </VStack>
      </Container>

      {/* VOS HUD INTERFACE */}
      <Collapse in={showHud} animateOpacity>
        <Box maxW="1400px" mx="auto" px={10} pb={40} pt={20}>
          <SimpleGrid columns={{ base: 1, lg: 12 }} spacing={10}>
            <Box gridColumn="span 4">
              <GlassBox h="full" p={12}>
                <VStack align="stretch" spacing={12}>
                  <Heading size="xs" color="cyan.300 !important" letterSpacing="4px">IAIso PHYSICS ENGINE</Heading>
                  <Box>
                    <Text fontSize="12px" fontWeight="900" mb={5} color="whiteAlpha.500 !important" letterSpacing="1px">TASK ENTROPY</Text>
                    <Slider value={entropy} onChange={setEntropy} min={10} max={90}>
                      <SliderTrack h="6px" bg="whiteAlpha.200"><SliderFilledTrack bg="cyan.400" /></SliderTrack>
                      <SliderThumb boxSize={6} />
                    </Slider>
                  </Box>
                  <Box>
                    <Text fontSize="12px" fontWeight="900" mb={5} color="whiteAlpha.600 !important" letterSpacing="1px">AGENT AUTONOMY</Text>
                    <Slider value={autonomy} onChange={setAutonomy} min={10} max={100}>
                      <SliderTrack h="6px" bg="whiteAlpha.200"><SliderFilledTrack bg="pink.400" /></SliderTrack>
                      <SliderThumb boxSize={6} />
                    </Slider>
                  </Box>

                  <Divider borderColor="whiteAlpha.300" />

                  <VStack align="start" spacing={6}>
                    <Text fontSize="12px" fontWeight="900" color="whiteAlpha.500 !important" letterSpacing="1px">PROJECTION SCENARIO</Text>
                    <SimpleGrid columns={1} spacing={4} w="full">
                      <Button size="md" variant={scenario === "STANDARD" ? "solid" : "outline"} colorScheme="cyan" onClick={() => setScenario("STANDARD")}>STANDARD DISTRIBUTION</Button>
                      <Button size="md" variant={scenario === "POWER_LAW" ? "solid" : "outline"} colorScheme="orange" onClick={() => setScenario("POWER_LAW")}>POWER LAW MAGNIFICATION</Button>
                      <Button size="md" variant={scenario === "CHAOS" ? "solid" : "outline"} colorScheme="red" onClick={() => setScenario("CHAOS")}>STOCHASTIC CHAOS</Button>
                    </SimpleGrid>
                  </VStack>
                </VStack>
              </GlassBox>
            </Box>

            <Box gridColumn="span 8">
              <GlassBox h="650px" p={12}>
                <VStack h="full" align="stretch" spacing={10}>
                  <HStack justify="space-between" align="start">
                    <VStack align="start" spacing={1}>
                      <Heading size="md" color="whiteAlpha.600 !important" letterSpacing="2px">2030 ATROPHY HORIZON</Heading>
                      <Text fontSize="sm" color="cyan.400 !important" fontWeight="bold">Scenario Engine: {scenario}</Text>
                    </VStack>
                    <HStack bg="rgba(0,242,255,0.1)" p={3} borderRadius="lg" border="1px solid rgba(0,242,255,0.2)">
                      <Icon as={FaBrain} color="cyan.400" />
                      <Text fontSize="10px" fontWeight="900" letterSpacing="1px">BACKPROP ACTIVE</Text>
                    </HStack>
                  </HStack>

                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={chartData}>
                      <defs>
                        <linearGradient id="colorAi" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#00F2FF" stopOpacity={0.4}/><stop offset="95%" stopColor="#00F2FF" stopOpacity={0}/></linearGradient>
                        <linearGradient id="colorHuman" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#FF007A" stopOpacity={0.2}/><stop offset="95%" stopColor="#FF007A" stopOpacity={0}/></linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                      <XAxis dataKey="year" stroke="#666" fontSize={12} tickMargin={10} />
                      <YAxis stroke="#666" fontSize={12} tickMargin={10} />
                      <RechartsTooltip contentStyle={{ background: '#0A0F1C', border: '1px solid #1A202C', borderRadius: '16px', padding: '15px' }} />
                      <Area type="monotone" dataKey="ai" stroke="#00F2FF" fillOpacity={1} fill="url(#colorAi)" strokeWidth={6} />
                      <Area type="monotone" dataKey="human" stroke="#FF007A" fillOpacity={1} fill="url(#colorHuman)" strokeWidth={3} strokeDasharray="8 8" />
                    </AreaChart>
                  </ResponsiveContainer>

                  <HStack justify="space-between" pt={10} borderTop="1px solid rgba(255,255,255,0.08)">
                    <VStack align="start" spacing={0}>
                      <Text fontSize="12px" fontWeight="900" color="cyan.300 !important" letterSpacing="2px">AGENTIC SIGNAL</Text>
                      <Text fontSize="4xl" fontWeight="900">{chartData[5].ai}%</Text>
                    </VStack>
                    <VStack align="end" spacing={0}>
                      <Text fontSize="12px" fontWeight="900" color="pink.300 !important" letterSpacing="2px">HUMAN SOVEREIGNTY</Text>
                      <Text fontSize="4xl" fontWeight="900">{chartData[5].human}%</Text>
                    </VStack>
                  </HStack>
                </VStack>
              </GlassBox>
            </Box>
          </SimpleGrid>
        </Box>
      </Collapse>

      <Modal isOpen={isOpen} onClose={onClose} isCentered size="xl">
        <ModalOverlay backdropFilter="blur(40px)" />
        <ModalContent bg="#0A0F1C" border="1px solid" borderColor="cyan.900" borderRadius="3xl">
          <ModalHeader color="cyan.300 !important" fontSize="3xl" fontWeight="900" pt={10} textAlign="center">Carrier History Sovereignty</ModalHeader>
          <ModalCloseButton mt={8} mr={4} />
          <ModalBody pb={16} px={12}>
            <VStack spacing={12} align="start">
              <Heading size="md" color="white !important">Your career history is a secret diary...</Heading>
              <Text color="whiteAlpha.700 !important" fontSize="xl" lineHeight="tall">
                Under the IAIso framework, you own your career signal. EU mandates instant API access; global users wait 24h for a manual audit. Sync now to move from Victim of Displacement to a Neural Architect of Integration.
              </Text>
              <GlassBox w="full" p="10" borderLeft="8px solid" borderColor="orange.400" bg="rgba(237,137,54,0.05)">
                <HStack spacing={8}>
                  <Icon as={FaGlobe} boxSize={10} color="orange.400" />
                  <VStack align="start" spacing={1}>
                    <Text fontWeight="900" fontSize="md" letterSpacing="2px">GDPR SOVEREIGNTY ACTIVE</Text>
                    <Text fontSize="sm" color="whiteAlpha.600 !important">Audit process ensures 100% data fidelity for backpropagation magnification physics.</Text>
                  </VStack>
                </HStack>
              </GlassBox>
              <Button w="full" h="100px" colorScheme="linkedin" leftIcon={<FaLinkedin />} fontSize="2xl" fontWeight="900" onClick={() => { updateProfile({ isLinkedInSynced: true, name: 'Verified Architect' }); onClose(); toast({ title: 'Signal Acquired', status: 'success' }); }}>
                REQUEST FREE PHILANTHROPIC AUDIT
              </Button>
            </VStack>
          </ModalBody>
        </ModalContent>
      </Modal>
    </Box>
  );
};

export default JourneyOrchestrator;
