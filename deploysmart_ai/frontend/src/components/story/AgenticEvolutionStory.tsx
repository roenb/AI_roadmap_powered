import React from 'react';
import { Box, VStack, HStack, Text, Heading, Icon, Badge, Progress, Circle } from '@chakra-ui/react';
import { motion } from 'framer-motion';
import { FaUserClock, FaRobot, FaHandshake, FaChartLine, FaChessKing } from 'react-icons/fa';
import SurveyComponent from './SurveyComponent';
import CorporateFinanceCard from './CorporateFinanceCard';
import HRPerformanceCard from './HRPerformanceCard';
import DecisionMakingCard from './DecisionMakingCard';
import { AtomicContent } from '../../data/StoryContentMatrix';

const MotionBox = motion(Box);

interface StoryProps {
  role?: string;
  industry?: string;
  content?: AtomicContent['story'];
}

export const AgenticEvolutionStory = ({ role = "Professional", industry = "General" }: StoryProps) => {
  const displayRole = role || "Your Role";

  const PHASES = [
    {
      year: "NOW",
      title: "The Human Bottleneck",
      icon: FaUserClock,
      color: "gray.400",
      content: `Currently, 60% of time in ${industry} roles is spent on data gathering, coordination, and formatting. You are the engine, but you are also the bottleneck.`,
      stat: { label: "Human Task Load", value: 100, color: "gray" },
      survey: {
        id: "survey-now",
        question: "How much of your day is spent on repetitive admin tasks?",
        options: ["< 20%", "20-50%", "> 50%", "Almost All"]
      }
    },
    {
      year: "2025",
      title: "The Agentic Handshake",
      icon: FaHandshake,
      color: "cyan.400",
      content: `Co-pilot tools begin to handle the 'drudgery'. For a ${displayRole}, this means email drafting, scheduling, and basic research happen automatically. You approve, you don't generate.`,
      stat: { label: "Agent Augmentation", value: 30, color: "cyan" },
      survey: {
        id: "survey-2025",
        question: "Do you trust AI to draft emails to your boss?",
        options: ["Yes, completely", "With review", "No, never"]
      }
    },
    {
      year: "2026",
      title: "The Inversion Point",
      icon: FaChartLine,
      color: "purple.400",
      content: `Critical Shift: AI agents start executing multi-step workflows. McKinsey estimates 50% of today's work activities could be automated by this year. Your value shifts from 'doing' to 'defining'.`,
      stat: { label: "Workflow Autonomy", value: 55, color: "purple" },
      extraComponent: <CorporateFinanceCard />
    },
    {
      year: "2027",
      title: "Domain Magnification",
      icon: FaRobot,
      color: "pink.400",
      content: `One ${displayRole} can now output the volume of ten. You are no longer a worker; you are a manager of synthetic labor pools. The skills required are purely strategic and ethical.`,
      stat: { label: "Output Multiplier", value: 90, color: "pink" },
      extraComponent: <HRPerformanceCard />,
      survey: {
         id: "survey-2027",
         question: "Will you trust an AI to manage your performance review?",
         options: ["Yes, data is fair", "No, I need human context", "Unsure"]
      }
    },
    {
      year: "2029+",
      title: "The Sovereign Monitor",
      icon: FaChessKing,
      color: "orange.400",
      content: `The Loop is closed. Agents optimize agents. Humans remain only for 'Sovereign Intervention'—deciding the 'Why' while the machines handle the 'How'. Will you be the one holding the keys?`,
      stat: { label: "Strategic Control", value: 100, color: "orange" },
      extraComponent: <DecisionMakingCard />
    }
  ];

  return (
    <Box py={20} position="relative">
      <Box position="absolute" left={{ base: "24px", md: "50%" }} top={0} bottom={0} w="2px" bgGradient="linear(to-b, transparent, cyan.500, purple.500, transparent)" transform={{ md: "translateX(-50%)" }} />

      <VStack spacing={24} w="full">
        {PHASES.map((phase, i) => (
          <MotionBox key={i} initial={{ opacity: 0, y: 50 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, margin: "-100px" }} w="full" position="relative">
            <HStack align="flex-start" justify={{ base: "flex-start", md: i % 2 === 0 ? "flex-end" : "flex-start" }} w="full" pl={{ base: 16, md: 0 }} pr={{ base: 0, md: 0 }}>
              <Box position="absolute" left={{ base: "24px", md: "50%" }} transform="translateX(-50%)" zIndex={2} mt={8}>
                <Circle size="12px" bg={phase.color} boxShadow={`0 0 20px ${phase.color}`} />
              </Box>
              <Box w={{ base: "full", md: "45%" }} mr={{ base: 0, md: i % 2 === 0 ? 12 : 0 }} ml={{ base: 0, md: i % 2 !== 0 ? 12 : 0 }} p={8} bg="rgba(20, 20, 30, 0.6)" backdropFilter="blur(12px)" border="1px solid" borderColor="whiteAlpha.100" borderRadius="2xl" boxShadow="0 10px 40px rgba(0,0,0,0.4)" _hover={{ borderColor: phase.color, transform: "scale(1.01)" }} transition="all 0.4s ease">
                <HStack justify="space-between" mb={4}>
                    <Badge colorScheme={phase.color.split('.')[0]} variant="outline" fontSize="sm">{phase.year}</Badge>
                    <Icon as={phase.icon} w={6} h={6} color={phase.color} />
                </HStack>
                <Heading size="lg" color="white" mb={4} lineHeight="1.2">{phase.title}</Heading>
                <Text color="gray.300" fontSize="md" lineHeight="1.7" mb={6}>{phase.content}</Text>

                <Box bg="blackAlpha.400" p={4} borderRadius="lg" mb={4}>
                    <HStack justify="space-between" mb={2}>
                        <Text fontSize="xs" color="gray.400" fontWeight="bold" letterSpacing="wide">{phase.stat.label.toUpperCase()}</Text>
                        <Text fontSize="xs" color={phase.color} fontWeight="bold">{phase.stat.value}%</Text>
                    </HStack>
                    <Progress value={phase.stat.value} size="xs" colorScheme={phase.stat.color} borderRadius="full" hasStripe isAnimated={true} />
                </Box>

                {phase.survey && (
                  <SurveyComponent id={phase.survey.id} question={phase.survey.question} options={phase.survey.options} />
                )}
              </Box>
            </HStack>
            {phase.extraComponent && (
                <Box w="full" maxW="4xl" mx="auto" mt={12} px={{ base: 4, md: 0 }}>
                    {phase.extraComponent}
                </Box>
            )}
          </MotionBox>
        ))}
      </VStack>
    </Box>
  );
};

export default AgenticEvolutionStory;