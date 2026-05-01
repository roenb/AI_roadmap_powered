import React, { useState, useEffect, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import {
  Box, Flex, Text, VStack, HStack, Heading, Container, Button, Icon, Badge, 
  IconButton, Select, Checkbox, Progress, Input, SimpleGrid, 
  Tooltip, Center, Slider, SliderTrack, SliderFilledTrack, SliderThumb, Divider
} from '@chakra-ui/react';
import {
  AreaChart, Area, XAxis, ResponsiveContainer, CartesianGrid, YAxis
} from 'recharts';
import {
  FaCogs, FaChevronDown, FaFingerprint, FaHistory, FaBolt, 
  FaUserSecret, FaCheckCircle, FaUndo, FaChartLine, FaTools, FaInfoCircle, FaBrain, FaExclamationTriangle, FaQuoteLeft, FaLinkedin, FaEnvelopeOpenText
} from 'react-icons/fa';

import ParticlesBackground from '../components/vos/ParticlesBackground';
import { EntropyField } from '../components/landing/EntropyField';

// --- DYNAMIC PIPELINE CONNECTOR ---
const NodeConnector = ({ type }: { type: 'lr' | 'rl' | 'center' }) => {
  const quotes = [
    "Convenience is the first stage of decommissioning.",
    "The Algorithm interprets inaction as acceptance.",
    "Context is the only asset that doesn't scale.",
    "Synaptic density drops by 40% in 180 days of offloading."
  ];
  const randomQuote = quotes[Math.floor(Math.random() * quotes.length)];

  const getPath = () => {
    if (type === 'lr') return "M 20 0 C 20 50, 80 50, 80 100";
    if (type === 'rl') return "M 80 0 C 80 50, 20 50, 20 100";
    return "M 50 0 L 50 100";
  };

  return (
    <Box h="180px" w="full" position="relative" overflow="hidden">
      <svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none">
        <motion.path d={getPath()} stroke="#FF007A" strokeWidth="0.5" strokeDasharray="2,2" fill="none" initial={{ pathLength: 0 }} whileInView={{ pathLength: 1 }} transition={{ duration: 1.5 }} />
      </svg>
      <Center position="absolute" inset={0}>
        <Box className="glass-vos" p={4} maxW="280px" border="1px solid" borderColor="#FF007A55">
           <HStack color="cyan.400" mb={1}><Icon as={FaQuoteLeft} boxSize={2} /><Text fontSize="9px" fontWeight="bold">SYSTEM_LEAK</Text></HStack>
           <Text fontSize="11px" fontStyle="italic" color="whiteAlpha.800">{randomQuote}</Text>
        </Box>
      </Center>
    </Box>
  );
};

const HomePage = () => {
  const { t, i18n } = useTranslation('common');
  const [isReady, setIsReady] = useState(false);
  const [step, setStep] = useState(1);
  const [industry, setIndustry] = useState('');
  const [jobTitle, setJobTitle] = useState('');
  
  const [entropy, setEntropy] = useState(58);
  const [sophistication, setSophistication] = useState(82);
  const [acceptance, setAcceptance] = useState(35);

  const [actualClicks, setActualClicks] = useState(0);
  const [visibleCount, setVisibleCount] = useState(5);
  const [turingState, setTuringState] = useState<'idle' | 'testing' | 'error' | 'success'>('idle');
  const [surveyChecked, setSurveyChecked] = useState(false);

  useEffect(() => { if (i18n.isInitialized) setIsReady(true); }, [i18n.isInitialized]);

  const handlePrimaryClick = () => {
    setActualClicks(prev => prev + 1);
    if (visibleCount > 0) setVisibleCount(v => v - 1);
    setTuringState('testing');
  };

  const validateHumanity = () => {
    if (actualClicks === 1) { setTuringState('success'); setStep(3); } else { setTuringState('error'); }
  };

  const forecastData = useMemo(() => {
    const multiplier = (acceptance / 50);
    return [
      { year: '2026', human: 95, ai: 15 },
      { year: '2027', human: 85 - (entropy/5 * multiplier), ai: 20 + (sophistication/4 * multiplier) },
      { year: '2028', human: 60 - (entropy/3 * multiplier), ai: 55 + (sophistication/2 * multiplier) },
      { year: '2029', human: 35 - (entropy/2 * multiplier), ai: 95 + (sophistication * multiplier) },
      { year: '2030', human: Math.max(2, 20 - (entropy * multiplier)), ai: Math.min(240, 160 + (sophistication * multiplier)) }
    ];
  }, [entropy, sophistication, acceptance]);

  if (!isReady) return <Box bg="#020408" minH="100vh" />;

  return (
    <Box id="vos-root" position="relative" minH="100vh" w="full" overflowX="hidden" bg="#020408">
      <style>{` .font-burst { background: linear-gradient(to right, #FF007A, #00F2FF, #FFFFFF, #FF007A); background-size: 300% auto; color: transparent !important; -webkit-background-clip: text !important; background-clip: text !important; animation: vos-wash 8s linear infinite !important; } .glass-vos { backdrop-filter: blur(40px) saturate(220%); background: rgba(10, 15, 28, 0.4) !important; border: 1px solid rgba(255, 255, 255, 0.1) !important; border-radius: 32px; } @keyframes vos-wash { 0% { background-position: 0% 50%; } 100% { background-position: 300% 50%; } } `}</style>
      <Box position="fixed" inset={0} zIndex={0} pointerEvents="none"><ParticlesBackground /></Box>

      <Box position="relative" zIndex={1}>
        <Flex position="fixed" top={0} w="full" zIndex={100} px={10} py={6} justify="space-between" backdropFilter="blur(20px)" borderBottom="1px solid" borderColor="whiteAlpha.100">
          <Heading fontSize="md" letterSpacing="0.2em" className="font-burst">DEPLOYSMART_AI</Heading>
          <Icon as={FaCogs} color="cyan.400" />
        </Flex>

        <Container maxW="container.lg" pt={48} pb={40}>
          <VStack spacing={0} align="stretch">
            
            <VStack spacing={10} textAlign="center" mb={20}>
              <Heading className="font-burst" fontSize={{base: "4xl", md: "7xl"}}>{t('hero_main', 'If you had only 6 months to save your career, what would you do?')}</Heading>
              <Text fontSize="2xl" color="whiteAlpha.800" maxW="3xl">{t('hero_sub', "COVID proved work can be digital. AI is now harvesting those signals to build your replacement.")}</Text>
            </VStack>

            <NodeConnector type="lr" />

            <Box className="glass-vos" p={16} as={motion.div} whileInView={{ opacity: 1 }}>
               <HStack mb={8} spacing={4}><Icon as={FaHistory} color="cyan.400" boxSize={8} /><Heading size="lg">The Industrial Ghost</Heading></HStack>
               <Text fontSize="xl" lineHeight="2.0" color="whiteAlpha.800" mb={12}>Before alarm clocks, 'Knocker-Uppers' earned a living tapping on windows. Electricity killed that trade in a year. Today, the mind-worker faces the same vertical curve.</Text>
               <VStack align="stretch" spacing={6} p={10} bg="blackAlpha.400" borderRadius="3xl">
                  <HStack justify="space-between"><Text fontWeight="bold">AUTOMATION RISK</Text><Badge colorScheme="pink">LIVE</Badge></HStack>
                  {[2026, 2027, 2028, 2029].map((year, idx) => (
                    <HStack key={year} w="full" spacing={4}><Text w="60px">{year}</Text><Progress value={28 + idx * 14} size="sm" colorScheme="cyan" flex={1} rounded="full" bg="whiteAlpha.100" /><Text fontSize="sm" w="150px">{28 + idx * 14}%</Text></HStack>
                  ))}
               </VStack>
            </Box>

            <NodeConnector type="rl" />

            <Box className="glass-vos" p={16} borderLeft="10px solid" borderColor="cyan.400">
               <Heading size="lg" mb={8} color="cyan.300">Select Sector Node:</Heading>
               <Select placeholder="Industry..." h={20} bg="whiteAlpha.100" border="none" rounded="3xl" onChange={(e) => {setIndustry(e.target.value); setStep(2);}}>
                  <option style={{background: '#0a0f1c'}} value="Technology">Technology</option>
                  <option style={{background: '#0a0f1c'}} value="Finance">Finance</option>
               </Select>
            </Box>

            {step >= 2 && <NodeConnector type="center" />}

            {step >= 2 && (
               <Box className="glass-vos" p={16} as={motion.div} initial={{opacity:0}} animate={{opacity:1}}>
                  <VStack spacing={8} align="start" p={12} bg="whiteAlpha.50" borderRadius="3xl">
                     <Checkbox colorScheme="cyan" isChecked={surveyChecked} onChange={(e) => setSurveyChecked(e.target.checked)}>
                        <Text fontSize="xl">I accept the professional shift from 'doing' to 'directing'.</Text>
                     </Checkbox>
                     <HStack w="full" spacing={8}>
                        <Tooltip label="Subtract seasons (4) from clicks to remain unseen." hasArrow placement="top"><Box position="relative"><Icon as={FaFingerprint} boxSize={14} color="brand.neonPink" cursor="help" style={{animation: 'pulse-red 2s infinite'}} /></Box></Tooltip>
                        <VStack w="full" align="start">
                           <Button isDisabled={!surveyChecked} w="full" h={16} colorScheme="pink" rounded="2xl" onClick={handlePrimaryClick}>{turingState === 'success' ? 'VERIFIED' : `BYPASS: ${visibleCount}`}</Button>
                           {turingState === 'testing' && <Button mt={2} w="full" variant="outline" colorScheme="cyan" h={10} onClick={validateHumanity}>CONFIRM INTENT</Button>}
                        </VStack>
                     </HStack>
                  </VStack>
               </Box>
            )}

            {step >= 3 && <NodeConnector type="lr" />}

            {step >= 3 && (
               <Box className="glass-vos" p={16} borderLeft="10px solid" borderColor="pink.400">
                  <Heading size="lg" mb={8} color="pink.300">Identify Task Node (Job Title):</Heading>
                  <VStack spacing={8} p={10} bg="cyan.900/10" border="1px solid" borderColor="cyan.500/30" borderRadius="3xl">
                     <Input placeholder="Your Job Title..." h={16} bg="whiteAlpha.100" border="none" rounded="2xl" onChange={(e)=>setJobTitle(e.target.value)} />
                     {jobTitle && <Button w="full" h={16} colorScheme="pink" rounded="2xl" onClick={()=>setStep(4)}>MAPPING REVEALED</Button>}
                  </VStack>
               </Box>
            )}

            {step >= 4 && <NodeConnector type="center" />}

            {step >= 4 && (
               <Box className="glass-vos" p={12} as={motion.div} initial={{opacity:0, scale:0.98}} animate={{opacity:1, scale:1}}>
                  <HStack justify="space-between" mb={12}><VStack align="start"><Heading size="lg">Sovereignty Cockpit</Heading><Text color="cyan.400">Simulation: {industry} / {jobTitle}</Text></VStack><Badge colorScheme="pink">2026-2030 FORECAST</Badge></HStack>
                  <SimpleGrid columns={{base: 1, md: 2}} spacing={16}>
                     <VStack spacing={12} align="stretch">
                        <Box><HStack justify="space-between" mb={2}><HStack><Text fontWeight="bold">Agent Sophistication</Text><Tooltip label="The raw cognitive density of the model. High values trigger exponential task handover."><Box><Icon as={FaInfoCircle} opacity={0.4} /></Box></Tooltip></HStack><Text color="cyan.400">{sophistication}%</Text></HStack>
                        <Slider value={sophistication} onChange={setSophistication} min={0} max={100} colorScheme="cyan"><SliderTrack><SliderFilledTrack /></SliderTrack><SliderThumb /></Slider></Box>
                        <Box><HStack justify="space-between" mb={2}><HStack><Text fontWeight="bold">Chaos Vector</Text><Tooltip label="External market unpredictability. In high chaos, human intuition is more valuable but harder to scale."><Box><Icon as={FaInfoCircle} opacity={0.4} /></Box></Tooltip></HStack><Text color="pink.400">{entropy}%</Text></HStack>
                        <Slider value={entropy} onChange={setEntropy} min={0} max={100} colorScheme="pink"><SliderTrack><SliderFilledTrack /></SliderTrack><SliderThumb /></Slider></Box>
                        <Box><HStack justify="space-between" mb={2}><HStack><Text fontWeight="bold">Market Acceptance</Text><Tooltip label="Societal trust levels. Low values act as a 'Brake'; High values act as a 'Magnifier' for displacement."><Box><Icon as={FaInfoCircle} opacity={0.4} /></Box></Tooltip></HStack><Badge colorScheme={acceptance > 50 ? 'red' : 'green'}>{acceptance > 50 ? 'MAGNIFIER' : 'BRAKE'}</Badge></HStack>
                        <Slider value={acceptance} onChange={setAcceptance} min={10} max={100} colorScheme="whiteAlpha"><SliderTrack><SliderFilledTrack /></SliderTrack><SliderThumb /></Slider></Box>
                     </VStack>
                     <Box h="320px" bg="blackAlpha.400" p={4} rounded="2xl" border="1px solid" borderColor="whiteAlpha.100">
                        <ResponsiveContainer width="100%" height="100%">
                           <AreaChart data={forecastData}><XAxis dataKey="year" stroke="#4A5568" /><Area name="Human" type="monotone" dataKey="human" stroke="#00F2FF" fill="#00F2FF" fillOpacity={0.1} /><Area name="Agent" type="monotone" dataKey="ai" stroke="#FF007A" fill="#FF007A" fillOpacity={0.2} strokeWidth={4} /></AreaChart>
                        </ResponsiveContainer>
                     </Box>
                  </SimpleGrid>

                  <Divider my={16} borderColor="whiteAlpha.200" />

                  <VStack spacing={10} align="center">
                    <Heading size="md" className="font-burst">THE FORENSIC NEXT STEP</Heading>
                    <SimpleGrid columns={{base: 1, md: 2}} spacing={8} w="full">
                       <Box p={8} bg="whiteAlpha.50" borderRadius="3xl" border="1px solid" borderColor="cyan.500/30" textAlign="center">
                          <Icon as={FaEnvelopeOpenText} boxSize={10} color="cyan.400" mb={4} />
                          <Heading size="md" mb={2}>Secure the Timeline</Heading>
                          <Text fontSize="sm" opacity={0.6} mb={6}>Receive weekly forensic alerts on sector-specific handover vectors.</Text>
                          <Input placeholder="email@system.live" mb={4} rounded="xl" border="none" bg="blackAlpha.400" />
                          <Button w="full" colorScheme="cyan" rounded="xl">JOIN MISSION</Button>
                       </Box>
                       <Box p={8} bg="whiteAlpha.50" borderRadius="3xl" border="1px solid" borderColor="pink.500/30" textAlign="center">
                          <Icon as={FaLinkedin} boxSize={10} color="pink.400" mb={4} />
                          <Heading size="md" mb={2}>Synaptic Audit</Heading>
                          <Text fontSize="sm" opacity={0.6} mb={6}>Upload your professional history for a 24-hour physics simulation.</Text>
                          <Button w="full" colorScheme="pink" variant="outline" rounded="xl" leftIcon={<Icon as={FaBolt} />}>START UPLOAD</Button>
                       </Box>
                    </SimpleGrid>
                  </VStack>
               </Box>
            )}
          </VStack>
        </Container>
      </Box>
    </Box>
  );
};

export default HomePage;