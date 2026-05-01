import React, { useState, useEffect, useMemo } from 'react';
import {
  Box, VStack, HStack, Text, Slider, SliderTrack, SliderFilledTrack, 
  SliderThumb, Icon, Badge, Switch, Grid, GridItem, Tabs, TabList, 
  Tab, TabPanels, TabPanel, Tooltip, Fade, SliderMark, Popover, 
  PopoverTrigger, PopoverContent, PopoverBody, PopoverArrow, Heading 
} from '@chakra-ui/react';
import {
  FaWifi, FaMicrochip, FaAtom, FaBalanceScale, FaRobot, FaCheck, 
  FaTimes, FaChartArea, FaListUl, FaFingerprint, FaExchangeAlt, 
  FaLayerGroup, FaHistory, FaNewspaper, FaQuoteLeft, FaLock, 
  FaBriefcase, FaCompass, FaInfoCircle 
} from 'react-icons/fa';
import { useJourney } from '../context/JourneyContext';
import { analyzeTextVector, scoreSkills } from '../../utils/ClientSideML';
import {
  AreaChart, Area, Line, BarChart, Bar, XAxis, YAxis, 
  ResponsiveContainer, Tooltip as RechartsTooltip, CartesianGrid, 
  Cell, ComposedChart 
} from 'recharts';
import { useUserProfile } from '../context/UserProfileContext';
import { getJobProfile, JobProfile } from '../../data/DefaultJobData';
import { motion, AnimatePresence } from 'framer-motion';

export const SimulationCockpit = ({ roleText = "" }) => {
  const { currentStage } = useJourney();
  const { analysis } = useUserProfile();
  
  const [simulationSpeed, setSimulationSpeed] = useState(1);
  const [isNeuralLinkActive, setIsNeuralLinkActive] = useState(true);

  const activeProfile = useMemo(() => {
    return getJobProfile(analysis?.currentRole || "Generic Specialist");
  }, [analysis]);

  return (
    <Box w="full" minH="100vh" bg="black" p={6} color="white">
      <Grid templateColumns="repeat(12, 1fr)" gap={6}>
        <GridItem colSpan={{ base: 12, lg: 8 }}>
          {/* FIXED: Added missing closing brace to spacing={6} */}
          <VStack align="stretch" spacing={6}>
            <HStack justify="space-between">
              <VStack align="start" spacing={0}>
                <Text fontSize="xs" color="cyan.500" fontWeight="bold" letterSpacing="widest">
                  SYSTEM: COCKPIT_V1
                </Text>
                <Heading size="md">Neural Simulation Engine</Heading>
              </VStack>
              <Badge colorScheme={isNeuralLinkActive ? "green" : "red"}>
                {isNeuralLinkActive ? "LINK_ACTIVE" : "LINK_OFFLINE"}
              </Badge>
            </HStack>

            <Box bg="gray.900" p={4} borderRadius="md" border="1px solid" borderColor="whiteAlpha.200">
               <ResponsiveContainer width="100%" height={300}>
                <AreaChart data={activeProfile.growthData || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                  <XAxis dataKey="year" stroke="#666" />
                  <YAxis stroke="#666" />
                  <RechartsTooltip />
                  <Area type="monotone" dataKey="value" stroke="#0BC5EA" fill="rgba(11, 197, 234, 0.2)" />
                </AreaChart>
              </ResponsiveContainer>
            </Box>
          </VStack>
        </GridItem>

        <GridItem colSpan={{ base: 12, lg: 4 }}>
          <VStack align="stretch" spacing={4}>
            <Box p={4} bg="whiteAlpha.100" borderRadius="md">
              <Text fontSize="sm" mb={2}>Neural Process Speed</Text>
              <Slider value={simulationSpeed} min={0.5} max={3} step={0.1} onChange={setSimulationSpeed}>
                <SliderTrack bg="gray.700">
                  <SliderFilledTrack bg="cyan.400" />
                </SliderTrack>
                <SliderThumb />
              </Slider>
            </Box>
            
            <Box p={4} border="1px solid" borderColor="cyan.900" borderRadius="md">
               <HStack justify="space-between">
                  <Text fontSize="sm">Autonomous Sync</Text>
                  <Switch isChecked={isNeuralLinkActive} onChange={(e) => setIsNeuralLinkActive(e.target.checked)} />
               </HStack>
            </Box>
          </VStack>
        </GridItem>
      </Grid>
    </Box>
  );
};