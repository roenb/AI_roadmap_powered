import React, { useState } from 'react';
import { Box, VStack, HStack, Heading, Text, Badge, IconButton, Tooltip, Collapse, Code, Icon } from '@chakra-ui/react';
import { motion } from 'framer-motion';
import { FaCog, FaAtom } from 'react-icons/fa';
import { SocialShareCard } from './SocialShareCard';
import { FutureJobsConsole } from './FutureJobsConsole';
import { CommunityPulse } from './CommunityPulse';
import { CorporateChallenge } from './CorporateChallenge';
import { DeepAnalysisReport } from './DeepAnalysisReport'; // [FIX] Import New Report
import { LeadershipAudit } from './LeadershipAudit';
import { CalendarInversion } from './CalendarInversion';

const MotionBox = motion(Box);
const MotionIconButton = motion(IconButton);

interface LayerProps {
  id: number;
  year: string;
  title: string;
  storyline: string;
  mechanical_context?: string;
  physics_anchor?: { concept: string; math: string; desc: string };
  social_challenge?: { q: string; a: string; tag: string };
  pulse_data?: { question: string; options: any[] };
  rich_content?: 'corporate_stats' | 'future_jobs' | 'emerging_roles' | 'leadership_audit' | 'calendar_inversion' | null;
  globalViewMode: 'story' | 'mechanics';
}

export const ForecastLayer = ({ 
  id, year, title, storyline, mechanical_context, physics_anchor, 
  social_challenge, pulse_data, rich_content, globalViewMode 
}: LayerProps) => {
  const [isMechanicsOpen, setIsMechanicsOpen] = useState(false);
  const showSystem = globalViewMode === 'mechanics' || isMechanicsOpen;

  return (
    <MotionBox
      layout
      initial={{ opacity: 0, y: 30 }} 
      whileInView={{ opacity: 1, y: 0 }} 
      viewport={{ once: true, margin: "-10%" }}
      transition={{ duration: 0.6 }}
      className="vos-glass"
      p={8}
      borderRadius="2xl"
      border="1px solid"
      borderColor={showSystem ? "red.500" : "whiteAlpha.200"}
      bg={showSystem ? "blackAlpha.900" : "rgba(5, 10, 20, 0.6)"}
      position="relative"
      _hover={{ borderColor: showSystem ? "red.400" : "cyan.400", zIndex: 10 }}
    >
      <HStack justify="space-between" mb={4}>
        <VStack align="start" spacing={0}>
            <Text fontSize="xs" fontWeight="bold" color={showSystem ? "red.400" : "cyan.400"} letterSpacing="widest">
                {year}
            </Text>
            <Heading size="lg" className="font-burst" color={showSystem ? "red.100" : "white"} lineHeight="1.2">
                {title}
            </Heading>
        </VStack>
        <Tooltip label={showSystem ? "Hide System Logic" : "Reveal System Logic"} hasArrow>
            <MotionIconButton
                icon={<FaCog />}
                variant="ghost"
                color={showSystem ? "red.400" : "whiteAlpha.400"}
                onClick={() => setIsMechanicsOpen(!isMechanicsOpen)}
                animate={showSystem ? { rotate: 180 } : { rotate: 0 }}
                whileHover={{ scale: 1.1, color: "white" }}
                aria-label="Toggle Mechanics"
            />
        </Tooltip>
      </HStack>

      <Text fontSize="md" color="gray.300" lineHeight="tall">
        {storyline}
      </Text>

      {/* --- RICH CONTENT SLOTS --- */}
      {rich_content === 'corporate_stats' && <Box mt={6} mb={8}><CorporateChallenge /></Box>}
      {rich_content === 'future_jobs' && <Box mt={6} h="400px" w="full" mb={12}><FutureJobsConsole /></Box>}
      
      {/* [FIX] REPLACED EMERGING ROLES WITH DEEP ANALYSIS */}
      {rich_content === 'emerging_roles' && <Box mt={6} mb={8}><DeepAnalysisReport /></Box>}
      
      {rich_content === 'leadership_audit' && <Box mt={6} mb={8}><LeadershipAudit /></Box>}
      {rich_content === 'calendar_inversion' && <Box mt={6} mb={8}><CalendarInversion /></Box>}

      {pulse_data && <Box mt={4}><CommunityPulse question={pulse_data.question} options={pulse_data.options} /></Box>}
      {social_challenge && <Box mt={4}><SocialShareCard question={social_challenge.q} answer={social_challenge.a} hashtag={social_challenge.tag} /></Box>}

      <Collapse in={showSystem} animateOpacity>
        <Box mt={6} p={5} bg="blackAlpha.600" borderLeft="4px solid" borderColor="red.500" borderRadius="md">
            <VStack align="start" spacing={4}>
                <HStack color="red.300">
                    <Icon as={FaAtom} />
                    <Text fontWeight="bold" fontSize="xs" letterSpacing="wider">SYSTEM INVARIANT</Text>
                </HStack>
                <Text fontSize="sm" color="red.100" fontStyle="italic">{mechanical_context || "System logic hidden."}</Text>
            </VStack>
        </Box>
      </Collapse>
    </MotionBox>
  );
};