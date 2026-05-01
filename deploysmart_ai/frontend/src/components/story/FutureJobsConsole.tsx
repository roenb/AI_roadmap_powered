import React, { useState, useEffect } from 'react';
import { Box, Heading, Text, VStack, HStack, Button, Icon, Tabs, TabList, Tab, Badge, useToast } from '@chakra-ui/react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from 'recharts';
import { FaUserCog, FaUserTie, FaThumbsUp, FaThumbsDown, FaCheckCircle } from 'react-icons/fa';
import { useUserProfile } from '../context/UserProfileContext';

const DATA_IC = [
  { year: '2024', human: 100, ai: 10 },
  { year: '2025', human: 85, ai: 30 },
  { year: '2026', human: 50, ai: 80 },
  { year: '2027', human: 20, ai: 140 },
  { year: '2028', human: 5, ai: 200 },
];

const DATA_MANAGER = [
  { year: '2024', human: 100, ai: 5 },
  { year: '2025', human: 95, ai: 15 },
  { year: '2026', human: 80, ai: 40 },
  { year: '2027', human: 60, ai: 70 },
  { year: '2028', human: 40, ai: 110 },
];

export const FutureJobsConsole = () => {
  const { isLoaded, analysis } = useUserProfile();
  const [role, setRole] = useState<'IC' | 'MANAGER'>('IC');
  const [voted, setVoted] = useState(false);
  const toast = useToast();

  // [FIX] Auto-select track based on analyzed profile
  useEffect(() => {
    if (isLoaded && analysis) {
        setRole(analysis.track);
    }
  }, [isLoaded, analysis]);

  const handleVote = (type: 'agree' | 'disagree') => {
    setVoted(true);
    toast({ title: "Feedback Recorded", status: "success", duration: 2000 });
  };

  return (
    <Box className="vos-glass" p={6} borderRadius="xl" border="1px solid" borderColor="brand.electricBlue" w="full" h="full" display="flex" flexDirection="column" bg="rgba(5, 10, 20, 0.8)">
        
        <HStack justify="space-between" align="start" mb={4} wrap="wrap" gap={2}>
            <VStack align="start" spacing={0}>
                <HStack>
                    <Heading size="sm" color="brand.electricBlue">ROLE FORECAST</Heading>
                    <Badge colorScheme={role === 'IC' ? "pink" : "purple"}>SIMULATION</Badge>
                </HStack>
                <Text fontSize="xs" color="gray.400">
                    {isLoaded ? `Projecting for: ${analysis?.currentRole}` : "Select track to view displacement."}
                </Text>
            </VStack>
            {/* Controlled Tabs */}
            <Tabs 
                index={role === 'IC' ? 0 : 1} 
                variant="soft-rounded" 
                colorScheme="cyan" 
                size="sm" 
                onChange={(idx) => setRole(idx === 0 ? 'IC' : 'MANAGER')}
            >
                <TabList bg="blackAlpha.600" p={1} borderRadius="full">
                    <Tab color="gray.400" _selected={{ color: 'white', bg: 'pink.600' }}><Icon as={FaUserCog} mr={2}/>Maker</Tab>
                    <Tab color="gray.400" _selected={{ color: 'white', bg: 'purple.600' }}><Icon as={FaUserTie} mr={2}/>Manager</Tab>
                </TabList>
            </Tabs>
        </HStack>
        
        <Box flex={1} w="full" h="250px" minH="250px" bg="blackAlpha.400" borderRadius="lg" p={2} border="1px dashed" borderColor="whiteAlpha.200">
            <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={role === 'IC' ? DATA_IC : DATA_MANAGER} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                    <defs>
                        <linearGradient id="colorHuman" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#FF5A5F" stopOpacity={0.8}/>
                            <stop offset="95%" stopColor="#FF5A5F" stopOpacity={0}/>
                        </linearGradient>
                        <linearGradient id="colorAi" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#4A90E2" stopOpacity={0.8}/>
                            <stop offset="95%" stopColor="#4A90E2" stopOpacity={0}/>
                        </linearGradient>
                    </defs>
                    <XAxis dataKey="year" stroke="#718096" tick={{fontSize: 10}} />
                    <YAxis stroke="#718096" tick={{fontSize: 10}} />
                    <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" vertical={false} />
                    <Tooltip contentStyle={{ backgroundColor: '#050a14', border: '1px solid #4A90E2', borderRadius: '8px' }} itemStyle={{ fontSize: '12px' }} />
                    <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '10px' }}/>
                    <Area type="monotone" dataKey="human" stackId="1" stroke="#FF5A5F" fill="url(#colorHuman)" name="Human Effort" animationDuration={1000} />
                    <Area type="monotone" dataKey="ai" stackId="1" stroke="#4A90E2" fill="url(#colorAi)" name="AI Output" animationDuration={1000} />
                </AreaChart>
            </ResponsiveContainer>
        </Box>

        <HStack mt={4} justify="space-between" bg="whiteAlpha.100" p={2} borderRadius="lg">
            <Text fontSize="xs" color="gray.300">Does this match your reality?</Text>
            {!voted ? (
                <HStack>
                    <Button size="xs" leftIcon={<FaThumbsUp />} colorScheme="green" variant="ghost" onClick={() => handleVote('agree')}>Yes</Button>
                    <Button size="xs" leftIcon={<FaThumbsDown />} colorScheme="red" variant="ghost" onClick={() => handleVote('disagree')}>No</Button>
                </HStack>
            ) : (
                <HStack color="green.300">
                    <Icon as={FaCheckCircle} />
                    <Text fontSize="xs" fontWeight="bold">VOTE SAVED</Text>
                </HStack>
            )}
        </HStack>
    </Box>
  );
};