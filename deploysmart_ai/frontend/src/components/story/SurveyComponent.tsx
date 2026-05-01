import React, { useState } from 'react';
import { Box, VStack, Text, Button, Radio, RadioGroup, Stack, Progress, useToast, Badge, HStack } from '@chakra-ui/react';
import { motion } from 'framer-motion';

const MotionBox = motion(Box);

interface SurveyProps {
  question: string;
  options: string[];
  onVote?: (option: string) => void;
  id: string;
}

export const SurveyComponent = ({ question, options, onVote, id }: SurveyProps) => {
  const [selected, setSelected] = useState('');
  const [hasVoted, setHasVoted] = useState(false);
  const [results, setResults] = useState<number[]>([]);
  const toast = useToast();

  const handleVote = () => {
    if (!selected) return;
    
    console.log(`[Survey] Voted for: ${selected} in ${id}`);
    
    // Mock distribution
    const mockResults = options.map(() => Math.floor(Math.random() * 100));
    const total = mockResults.reduce((a, b) => a + b, 0);
    const normalized = mockResults.map(v => Math.round((v / total) * 100));
    
    setResults(normalized);
    setHasVoted(true);
    
    if (onVote) onVote(selected);
    
    toast({
      title: "Vote Recorded",
      description: "Your input helps refine the global readiness model.",
      status: "success",
      duration: 2000,
      isClosable: true,
      variant: "subtle"
    });
  };

  return (
    <MotionBox
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      p={5}
      bg="rgba(255, 255, 255, 0.03)"
      border="1px solid rgba(255, 255, 255, 0.08)"
      borderRadius="lg"
      backdropFilter="blur(8px)"
      my={4}
    >
      <VStack align="start" spacing={4} w="full">
        <Badge colorScheme="purple" variant="outline" fontSize="xx-small">COMMUNITY PULSE</Badge>
        <Text color="white" fontWeight="bold" fontSize="sm">
          {question}
        </Text>

        {!hasVoted ? (
          <RadioGroup onChange={setSelected} value={selected} w="full">
            <Stack direction="column" spacing={3}>
              {options.map((opt, i) => (
                <Radio key={i} value={opt} colorScheme="purple" borderColor="whiteAlpha.400">
                  <Text color="gray.300" fontSize="sm">{opt}</Text>
                </Radio>
              ))}
            </Stack>
            <Button 
              mt={4} 
              colorScheme="purple" 
              variant="outline"
              size="xs" 
              onClick={handleVote} 
              isDisabled={!selected}
              w="full"
              _hover={{ bg: "purple.500", color: "white" }}
            >
              SUBMIT VOTE
            </Button>
          </RadioGroup>
        ) : (
          <VStack w="full" spacing={3} align="stretch">
            {options.map((opt, i) => (
              <Box key={i}>
                <HStack justify="space-between" mb={1}>
                    <Text color={opt === selected ? "purple.300" : "gray.400"} fontSize="xs" fontWeight={opt === selected ? "bold" : "normal"}>{opt}</Text>
                    <Text color="gray.500" fontSize="xs">{results[i]}%</Text>
                </HStack>
                <Progress value={results[i]} size="xs" colorScheme={i === options.indexOf(selected) ? "purple" : "gray"} borderRadius="full" />
              </Box>
            ))}
            <Text color="green.400" fontSize="xs" textAlign="center" mt={2} fontStyle="italic">
              Thank you for participating.
            </Text>
          </VStack>
        )}
      </VStack>
    </MotionBox>
  );
};

export default SurveyComponent;