import React, { useState } from 'react';
import { Box, VStack, Text, Radio, RadioGroup, Stack, Button, Progress, Badge, HStack } from '@chakra-ui/react';
import { motion } from 'framer-motion';

interface Option {
  label: string;
  value: string;
  percent: number;
}

interface PulseProps {
  question: string;
  options: Option[];
}

export const CommunityPulse = ({ question, options }: PulseProps) => {
  const [voted, setVoted] = useState(false);
  const [value, setValue] = useState('');

  return (
    <Box mt={6} p={5} bg="whiteAlpha.100" borderRadius="xl" border="1px solid" borderColor="cyan.800">
      <Badge colorScheme="cyan" mb={2}>COMMUNITY PULSE</Badge>
      <Text fontWeight="bold" color="white" mb={4}>{question}</Text>

      {!voted ? (
        <VStack align="stretch" spacing={4}>
          <RadioGroup onChange={setValue} value={value}>
            <Stack direction="column" spacing={3}>
              {options.map((opt) => (
                <Radio key={opt.value} value={opt.value} colorScheme="cyan">
                  <Text color="gray.300" fontSize="sm">{opt.label}</Text>
                </Radio>
              ))}
            </Stack>
          </RadioGroup>
          <Button 
            size="sm" colorScheme="cyan" variant="outline" 
            isDisabled={!value} 
            onClick={() => setVoted(true)}
          >
            SUBMIT VOTE
          </Button>
        </VStack>
      ) : (
        <VStack align="stretch" spacing={4}>
          {options.map((opt) => (
            <Box key={opt.value}>
              <HStack justify="space-between" mb={1}>
                <Text fontSize="xs" color={value === opt.value ? "cyan.300" : "gray.400"}>
                  {opt.label} {value === opt.value && "(YOU)"}
                </Text>
                <Text fontSize="xs" fontWeight="bold" color="white">{opt.percent}%</Text>
              </HStack>
              <Progress 
                value={opt.percent} 
                size="xs" 
                colorScheme={value === opt.value ? "cyan" : "gray"} 
                borderRadius="full"
              />
            </Box>
          ))}
          <Text fontSize="xs" color="gray.500" textAlign="center" pt={2}>Based on 12,403 engineer responses.</Text>
        </VStack>
      )}
    </Box>
  );
};