import React from 'react';
import { Box, VStack, HStack, Text, Badge, Divider, SimpleGrid } from '@chakra-ui/react';

const DayColumn = ({ year, tasks, color }: { year: string, tasks: any[], color: string }) => (
  <Box flex={1} bg="whiteAlpha.50" p={4} borderRadius="lg" border="1px solid" borderColor="whiteAlpha.100">
    <Badge colorScheme={color} mb={4} fontSize="md">{year}</Badge>
    <VStack align="stretch" spacing={3}>
      {tasks.map((t, i) => (
        <Box key={i} position="relative">
            <HStack justify="space-between" mb={1}>
                <Text fontSize="xs" color="gray.500">{t.time}</Text>
                <Text fontSize="xs" color="gray.500">{t.duration}</Text>
            </HStack>
            <Box bg={t.isAi ? "purple.900" : "blackAlpha.400"} p={2} borderRadius="md" borderLeft="3px solid" borderColor={t.isAi ? "purple.400" : "gray.600"}>
                <Text fontSize="xs" fontWeight="bold" color="white">{t.title}</Text>
                {t.isAi && <Badge size="xs" colorScheme="purple" mt={1}>AGENT ACTIVE</Badge>}
            </Box>
        </Box>
      ))}
    </VStack>
  </Box>
);

export const CalendarInversion = () => {
  const day2024 = [
    { time: "09:00", duration: "1h", title: "Drafting Client Emails", isAi: false },
    { time: "10:00", duration: "2h", title: "Data Entry & Excel Format", isAi: false },
    { time: "13:00", duration: "1h", title: "Team Status Sync", isAi: false },
    { time: "14:00", duration: "3h", title: "Writing Code / Copy", isAi: false },
  ];

  const day2027 = [
    { time: "09:00", duration: "30m", title: "Approve Agent Outbox", isAi: true },
    { time: "09:30", duration: "4h", title: "Strategic System Architecture", isAi: false },
    { time: "14:00", duration: "15m", title: "Sync: Review Metrics", isAi: true },
    { time: "14:15", duration: "3h", title: "High-Level Problem Solving", isAi: false },
  ];

  return (
    <Box mt={6} p={1} bgGradient="linear(to-r, cyan.900, purple.900)" borderRadius="xl">
        <Box bg="black" p={5} borderRadius="xl">
            <Text fontSize="sm" fontWeight="bold" color="white" mb={1}>TEMPORAL INVERSION</Text>
            <Text fontSize="xs" color="gray.400" mb={4}>Where did the 'doing' go? It became 'defining'.</Text>
            
            <SimpleGrid columns={2} spacing={4}>
                <DayColumn year="2024 (MAKER)" color="gray" tasks={day2024} />
                <DayColumn year="2027 (MANAGER)" color="purple" tasks={day2027} />
            </SimpleGrid>
        </Box>
    </Box>
  );
};